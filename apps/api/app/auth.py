import base64
import hashlib
import hmac
import secrets
import threading
import time
from collections import OrderedDict, deque
from datetime import datetime, timedelta, timezone
from typing import Callable, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import AuthSession, UserAccount

ScryptParams = (2**15, 8, 1)
PASSWORD_MIN_LENGTH = 12
LOGIN_WINDOW_SECONDS = 15 * 60
LOGIN_USER_LIMIT = 5
LOGIN_SOURCE_LIMIT = 20
SESSION_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=ScryptParams[0],
        r=ScryptParams[1],
        p=ScryptParams[2],
        dklen=32,
        maxmem=64 * 1024 * 1024,
    )
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    digest_text = base64.urlsafe_b64encode(derived).decode("ascii").rstrip("=")
    return "$".join(("scrypt", *(str(value) for value in ScryptParams), salt_text, digest_text))


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n_value, r_value, p_value, salt_value, digest_value = encoded.split("$")
        params = (int(n_value), int(r_value), int(p_value))
        if algorithm != "scrypt" or params != ScryptParams:
            return False
        salt = base64.urlsafe_b64decode(salt_value + "=" * (-len(salt_value) % 4))
        expected = base64.urlsafe_b64decode(digest_value + "=" * (-len(digest_value) % 4))
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=params[0],
            r=params[1],
            p=params[2],
            dklen=len(expected),
            maxmem=64 * 1024 * 1024,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


_DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


def _normalized_username(value: str) -> str:
    username = value.strip().casefold()
    allowed = "abcdefghijklmnopqrstuvwxyz0123456789._@+-"
    if not 3 <= len(username) <= 254 or any(char not in allowed for char in username):
        raise ValueError("username must be 3-254 ASCII letters, digits, or ._@+-")
    return username


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return _normalized_username(value)


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=1024)
    role: Literal["administrator", "analyst", "viewer"]

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return _normalized_username(value)


class UpdateUserRequest(BaseModel):
    role: Literal["administrator", "analyst", "viewer"] | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=PASSWORD_MIN_LENGTH, max_length=1024)


class LoginRateLimiter:
    """Single-process limiter for the current one-instance pilot."""

    def __init__(self) -> None:
        self._attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def _bucket(self, key: str, now: float) -> deque[float]:
        attempts = self._attempts.setdefault(key, deque())
        while attempts and now - attempts[0] >= LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        self._attempts.move_to_end(key)
        while len(self._attempts) > 4096:
            self._attempts.popitem(last=False)
        return attempts

    def blocked(self, source: str, username: str) -> bool:
        now = time.monotonic()
        with self._lock:
            return (
                len(self._bucket("source:" + source, now)) >= LOGIN_SOURCE_LIMIT
                or len(self._bucket("user:" + source + ":" + username, now))
                >= LOGIN_USER_LIMIT
            )

    def failed(self, source: str, username: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._bucket("source:" + source, now).append(now)
            self._bucket("user:" + source + ":" + username, now).append(now)

    def succeeded(self, source: str, username: str) -> None:
        with self._lock:
            self._attempts.pop("user:" + source + ":" + username, None)


def public_user(user: UserAccount) -> dict[str, object]:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


def create_auth_router(
    settings: Settings,
    get_session: Callable[..., Session],
) -> tuple[APIRouter, Callable[..., UserAccount], Callable[..., Callable]]:
    router = APIRouter()
    limiter = LoginRateLimiter()

    def require_origin(request: Request) -> None:
        origin = request.headers.get("origin")
        if origin not in settings.web_origins:
            raise HTTPException(status_code=403, detail="request origin is not allowed")

    def current_user(
        request: Request,
        session: Session = Depends(get_session),
    ) -> UserAccount:
        token = request.cookies.get(settings.session_cookie_name)
        if not token:
            raise HTTPException(status_code=401, detail="authentication required")
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc)
        auth_session = session.scalar(
            select(AuthSession).where(
                AuthSession.token_hash == token_hash,
                AuthSession.expires_at > now,
            )
        )
        if auth_session is None:
            raise HTTPException(status_code=401, detail="session is invalid or expired")
        user = session.get(UserAccount, auth_session.user_id)
        if user is None or not user.is_active:
            raise HTTPException(status_code=401, detail="session is invalid or expired")
        return user

    def require_roles(*roles: str):
        def check_role(user: UserAccount = Depends(current_user)) -> UserAccount:
            if user.role not in roles:
                raise HTTPException(status_code=403, detail="permission denied")
            return user

        return check_role

    @router.post("/auth/login")
    def login(
        payload: LoginRequest,
        request: Request,
        response: Response,
        session: Session = Depends(get_session),
    ) -> dict[str, object]:
        require_origin(request)
        source = request.client.host if request.client else "unknown"
        if limiter.blocked(source, payload.username):
            raise HTTPException(status_code=429, detail="too many login attempts")

        user = session.scalar(
            select(UserAccount).where(UserAccount.username == payload.username)
        )
        stored_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
        password_valid = verify_password(payload.password, stored_hash)
        if user is None or not user.is_active or not password_valid:
            session.rollback()
            limiter.failed(source, payload.username)
            raise HTTPException(status_code=401, detail="Invalid username or password")

        now = datetime.now(timezone.utc)
        token = secrets.token_urlsafe(SESSION_TOKEN_BYTES)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        session.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
        session.add(
            AuthSession(
                token_hash=token_hash,
                user_id=user.id,
                expires_at=now + timedelta(seconds=settings.session_ttl_seconds),
            )
        )
        session.commit()
        limiter.succeeded(source, payload.username)
        response.set_cookie(
            key=settings.session_cookie_name,
            value=token,
            max_age=settings.session_ttl_seconds,
            httponly=True,
            secure=settings.session_cookie_secure,
            samesite="lax",
            path="/",
        )
        return public_user(user)

    @router.get("/auth/me")
    def me(user: UserAccount = Depends(current_user)) -> dict[str, object]:
        return public_user(user)

    @router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
    def logout(
        request: Request,
        response: Response,
        session: Session = Depends(get_session),
    ) -> Response:
        require_origin(request)
        token = request.cookies.get(settings.session_cookie_name)
        if token:
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            session.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))
            session.commit()
        response.delete_cookie(
            key=settings.session_cookie_name,
            path="/",
            httponly=True,
            secure=settings.session_cookie_secure,
            samesite="lax",
        )
        response.status_code = status.HTTP_204_NO_CONTENT
        return response

    @router.get("/users")
    def list_users(
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator")),
    ) -> dict[str, object]:
        users = session.scalars(
            select(UserAccount).order_by(UserAccount.username.asc())
        ).all()
        return {"items": [public_user(user) for user in users]}

    @router.post("/users", status_code=status.HTTP_201_CREATED)
    def create_user(
        payload: CreateUserRequest,
        request: Request,
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator")),
    ) -> dict[str, object]:
        require_origin(request)
        user = UserAccount(
            username=payload.username,
            password_hash=hash_password(payload.password),
            role=payload.role,
            is_active=True,
        )
        session.add(user)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(status_code=409, detail="username already exists") from None
        session.refresh(user)
        return public_user(user)

    @router.patch("/users/{user_id}")
    def update_user(
        user_id: int,
        payload: UpdateUserRequest,
        request: Request,
        session: Session = Depends(get_session),
        _: UserAccount = Depends(require_roles("administrator")),
    ) -> dict[str, object]:
        require_origin(request)
        if payload.role is None and payload.is_active is None and payload.password is None:
            raise HTTPException(status_code=422, detail="at least one user field is required")
        user = session.scalar(
            select(UserAccount).where(UserAccount.id == user_id).with_for_update()
        )
        if user is None:
            raise HTTPException(status_code=404, detail="user not found")

        will_remain_admin = (
            (payload.role or user.role) == "administrator"
            and (payload.is_active if payload.is_active is not None else user.is_active)
        )
        is_current_admin = user.role == "administrator" and user.is_active
        if is_current_admin and not will_remain_admin:
            active_admins = session.scalars(
                select(UserAccount)
                .where(
                    UserAccount.role == "administrator",
                    UserAccount.is_active.is_(True),
                )
                .order_by(UserAccount.id)
                .with_for_update()
            ).all()
            if len(active_admins) <= 1:
                session.rollback()
                raise HTTPException(
                    status_code=409,
                    detail="the last active administrator cannot be disabled or demoted",
                )

        if payload.role is not None:
            user.role = payload.role
        if payload.is_active is not None:
            user.is_active = payload.is_active
        if payload.password is not None:
            user.password_hash = hash_password(payload.password)
        user.updated_at = datetime.now(timezone.utc)
        if payload.role is not None or payload.is_active is False or payload.password is not None:
            session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        session.commit()
        return public_user(user)

    return router, current_user, require_roles
