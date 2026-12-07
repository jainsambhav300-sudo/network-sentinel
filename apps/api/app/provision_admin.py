import getpass
import hmac
import sys

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.auth import PASSWORD_MIN_LENGTH, _normalized_username, hash_password
from app.config import Settings
from app.database import build_engine, build_session_factory
from app.models import UserAccount


def main() -> int:
    settings = Settings.from_env()
    engine = build_engine(settings.database_url)
    sessions = build_session_factory(engine)
    try:
        with sessions() as session:
            existing = session.scalar(
                select(func.count())
                .select_from(UserAccount)
                .where(
                    UserAccount.role == "administrator",
                    UserAccount.is_active.is_(True),
                )
            )
        if existing:
            print("An active administrator already exists; no account was created.", file=sys.stderr)
            return 1

        try:
            username = _normalized_username(input("Initial administrator username: "))
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1

        password = getpass.getpass("Initial administrator password (minimum 12 characters): ")
        confirmation = getpass.getpass("Confirm password: ")
        if len(password) < PASSWORD_MIN_LENGTH:
            print("Password does not meet the minimum length.", file=sys.stderr)
            return 1
        if not hmac.compare_digest(password, confirmation):
            print("Password confirmation did not match.", file=sys.stderr)
            return 1

        with sessions.begin() as session:
            existing = session.scalar(
                select(func.count())
                .select_from(UserAccount)
                .where(
                    UserAccount.role == "administrator",
                    UserAccount.is_active.is_(True),
                )
            )
            if existing:
                print("An active administrator already exists; no account was created.", file=sys.stderr)
                return 1
            session.add(
                UserAccount(
                    username=username,
                    password_hash=hash_password(password),
                    role="administrator",
                    is_active=True,
                )
            )
        print("Initial administrator account created.")
        return 0
    except IntegrityError:
        print("That username already exists; no account was created.", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
