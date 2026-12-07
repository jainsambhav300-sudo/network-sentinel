import asyncio
import hashlib
import os
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.auth import hash_password, verify_password
from app.config import Settings
from app.database import Base
from app.main import create_app
from app.models import AuthSession, UserAccount


class AuthenticationApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.directory.name) / 'auth.db'}")
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.settings = Settings(
            database_url="sqlite://",
            tenant_id="local-demo",
            eve_log_path=Path(self.directory.name) / "missing-eve.json",
            ingest_interval=1,
        )
        with self.sessions.begin() as session:
            session.add(
                UserAccount(
                    username="admin@example.test",
                    password_hash=hash_password("correct horse battery"),
                    role="administrator",
                    is_active=True,
                )
            )
            session.add(
                UserAccount(
                    username="analyst@example.test",
                    password_hash=hash_password("correct horse battery"),
                    role="analyst",
                    is_active=True,
                )
            )
            session.add(
                UserAccount(
                    username="viewer@example.test",
                    password_hash=hash_password("correct horse battery"),
                    role="viewer",
                    is_active=True,
                )
            )
        self.app = create_app(
            settings=self.settings,
            session_factory=self.sessions,
            start_ingestor=False,
        )

    def tearDown(self):
        self.engine.dispose()
        self.directory.cleanup()

    def request(self, method, path, *, body=None, headers=None):
        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url="http://test",
            ) as client:
                return await client.request(method, path, json=body, headers=headers)
        return asyncio.run(send())

    def login(self, username="admin@example.test", password="correct horse battery"):
        return self.request(
            "POST",
            "/api/auth/login",
            body={"username": username, "password": password},
            headers={"origin": "http://127.0.0.1:3000"},
        )

    def test_production_settings_require_https_and_select_host_cookie(self):
        environment = {
            "DATABASE_URL": "postgresql+psycopg://network_sentinel_runtime:test@localhost/network_sentinel",
            "APP_ENV": "production",
            "WEB_ORIGINS": "https://sentinel.example",
        }
        with patch.dict(os.environ, environment, clear=False):
            settings = Settings.from_env()
        self.assertTrue(settings.session_cookie_secure)
        self.assertEqual(settings.session_cookie_name, "__Host-ns_session")

        environment["WEB_ORIGINS"] = "http://sentinel.example"
        with patch.dict(os.environ, environment, clear=False):
            with self.assertRaisesRegex(ValueError, "HTTPS"):
                Settings.from_env()

    def test_secure_session_cookie_has_host_prefix_and_secure_attribute(self):
        self.settings = replace(self.settings, session_cookie_secure=True)
        self.app = create_app(
            settings=self.settings,
            session_factory=self.sessions,
            start_ingestor=False,
        )
        response = self.login()
        self.assertEqual(response.status_code, 200)
        cookie = response.headers["set-cookie"]
        self.assertIn("__Host-ns_session=", cookie)
        self.assertIn("Secure", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("Path=/", cookie)
        self.assertNotIn("Domain=", cookie)

    def test_login_rejects_untrusted_origin(self):
        response = self.request(
            "POST",
            "/api/auth/login",
            body={"username": "admin@example.test", "password": "correct horse battery"},
            headers={"origin": "https://attacker.example"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("set-cookie", response.headers)

    def test_password_hash_uses_scrypt_and_verifies_without_storing_plaintext(self):
        stored = hash_password("correct horse battery")
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn("correct horse battery", stored)
        self.assertTrue(verify_password("correct horse battery", stored))
        self.assertFalse(verify_password("incorrect password", stored))

    def test_login_sets_http_only_session_cookie_and_me_returns_user(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "administrator")
        cookie = response.headers["set-cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=lax", cookie)
        self.assertIn("Path=/", cookie)
        self.assertNotIn("Domain=", cookie)
        self.assertIn("Max-Age=28800", cookie)
        session_cookie = cookie.split(";", 1)[0]
        me = self.request("GET", "/api/auth/me", headers={"cookie": session_cookie})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["username"], "admin@example.test")

    def test_invalid_credentials_are_generic_and_issue_no_cookie(self):
        response = self.login(username="unknown@example.test", password="wrong password")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Invalid username or password")
        self.assertNotIn("set-cookie", response.headers)

    def test_logout_revokes_session(self):
        login = self.login()
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        response = self.request(
            "POST", "/api/auth/logout", headers={"cookie": cookie, "origin": "http://127.0.0.1:3000"}
        )
        self.assertEqual(response.status_code, 204)
        me = self.request("GET", "/api/auth/me", headers={"cookie": cookie})
        self.assertEqual(me.status_code, 401)

    def test_expired_session_is_rejected(self):
        token = "expired-session-test-token"
        with self.sessions.begin() as session:
            user = session.scalar(select(UserAccount).where(UserAccount.username == "admin@example.test"))
            session.add(
                AuthSession(
                    token_hash=hashlib.sha256(token.encode()).hexdigest(),
                    user_id=user.id,
                    expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
                )
            )
        response = self.request("GET", "/api/auth/me", headers={"cookie": f"ns_session={token}"})
        self.assertEqual(response.status_code, 401)

    def test_sensitive_api_rejects_unauthenticated_requests(self):
        response = self.request("GET", "/api/events")
        self.assertEqual(response.status_code, 401)

    def test_viewer_can_read_dashboard_but_not_event_records(self):
        login = self.login("viewer@example.test")
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        dashboard = self.request("GET", "/api/dashboard", headers={"cookie": cookie})
        events = self.request("GET", "/api/events", headers={"cookie": cookie})
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(events.status_code, 403)

    def test_analyst_cannot_create_or_escalate_users(self):
        login = self.login("analyst@example.test")
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        response = self.request(
            "POST",
            "/api/users",
            body={"username": "attacker@example.test", "password": "a long secure passphrase", "role": "administrator"},
            headers={"cookie": cookie, "origin": "http://127.0.0.1:3000"},
        )
        self.assertEqual(response.status_code, 403)

    def test_state_changing_requests_require_allowed_origin(self):
        login = self.login()
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        missing = self.request(
            "POST",
            "/api/users",
            body={"username": "new@example.test", "password": "a long secure passphrase", "role": "viewer"},
            headers={"cookie": cookie},
        )
        wrong = self.request(
            "POST",
            "/api/users",
            body={"username": "new@example.test", "password": "a long secure passphrase", "role": "viewer"},
            headers={"cookie": cookie, "origin": "https://attacker.example"},
        )
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(wrong.status_code, 403)

    def test_repeated_bad_logins_are_rate_limited(self):
        for _ in range(5):
            self.assertEqual(self.login(password="incorrect password").status_code, 401)
        blocked = self.login(password="incorrect password")
        self.assertEqual(blocked.status_code, 429)

    def test_administrator_can_create_user_without_exposing_hash(self):
        login = self.login()
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        response = self.request(
            "POST",
            "/api/users",
            body={"username": "new@example.test", "password": "a long secure passphrase", "role": "analyst"},
            headers={"cookie": cookie, "origin": "http://127.0.0.1:3000"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], "analyst")
        self.assertNotIn("password_hash", response.json())

    def test_last_active_administrator_cannot_be_disabled(self):
        login = self.login()
        cookie = login.headers["set-cookie"].split(";", 1)[0]
        admin_id = login.json()["id"]
        response = self.request(
            "PATCH",
            f"/api/users/{admin_id}",
            body={"is_active": False},
            headers={"cookie": cookie, "origin": "http://127.0.0.1:3000"},
        )
        self.assertEqual(response.status_code, 409)


if __name__ == "__main__":
    unittest.main()
