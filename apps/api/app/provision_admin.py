import argparse
import getpass
import hmac
import sys

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.auth import PASSWORD_MIN_LENGTH, _normalized_username, hash_password
from app.config import Settings
from app.database import build_engine, build_session_factory
from app.models import UserAccount


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Provision the first administrator.")
    parser.add_argument("--stdin", action="store_true",
                        help="Read username, password and confirmation from non-interactive stdin.")
    args = parser.parse_args(argv)
    if args.stdin and sys.stdin.isatty():
        parser.error("--stdin requires a non-interactive input stream")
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
            username = _normalized_username(sys.stdin.readline() if args.stdin else input("Initial administrator username: "))
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1

        if args.stdin:
            password = sys.stdin.readline(1026).rstrip("\r\n")
            confirmation = sys.stdin.readline(1026).rstrip("\r\n")
        else:
            password = getpass.getpass("Initial administrator password (minimum 12 characters): ")
            confirmation = getpass.getpass("Confirm password: ")
        if not PASSWORD_MIN_LENGTH <= len(password) <= 1024:
            print("Password must be between 12 and 1024 characters.", file=sys.stderr)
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
