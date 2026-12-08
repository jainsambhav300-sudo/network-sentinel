from __future__ import annotations

import argparse
import hashlib
import re
import secrets

from sqlalchemy import select

from app.config import migration_database_url_from_env
from app.database import build_engine, build_session_factory
from app.models import Sensor


IDENTIFIER = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision one authenticated Suricata sensor")
    parser.add_argument("--sensor-id", required=True)
    parser.add_argument("--tenant-id", required=True)
    args = parser.parse_args()
    if not IDENTIFIER.fullmatch(args.sensor_id):
        raise SystemExit("sensor id must contain only letters, numbers, dot, underscore or hyphen")
    if not IDENTIFIER.fullmatch(args.tenant_id) or len(args.tenant_id) > 80:
        raise SystemExit("tenant id must be a safe identifier no longer than 80 characters")

    credential = secrets.token_urlsafe(32)
    engine = build_engine(migration_database_url_from_env())
    sessions = build_session_factory(engine)
    try:
        with sessions.begin() as session:
            if session.scalar(select(Sensor).where(Sensor.sensor_id == args.sensor_id)) is not None:
                raise SystemExit("sensor id already exists")
            session.add(
                Sensor(
                    sensor_id=args.sensor_id,
                    tenant_id=args.tenant_id,
                    credential_hash=hashlib.sha256(credential.encode("utf-8")).hexdigest(),
                    is_active=True,
                )
            )
    finally:
        engine.dispose()

    print(f"sensor_id={args.sensor_id}")
    print(f"sensor_key={credential}")
    print("Store the sensor key in the sensor securely; it cannot be recovered from the database.")


if __name__ == "__main__":
    main()
