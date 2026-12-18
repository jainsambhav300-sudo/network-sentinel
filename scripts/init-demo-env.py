#!/usr/bin/env python3
"""Create a fresh local demo config; never overwrite existing credentials."""
import argparse
import os
from pathlib import Path
import secrets
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / ".env")
    args = parser.parse_args()
    admin, runtime, migration = (secrets.token_urlsafe(32) for _ in range(3))
    template = (Path(__file__).resolve().parents[1] / ".env.example").read_text()
    config = (template
              .replace("REPLACE_WITH_RANDOM_POSTGRES_ADMIN_PASSWORD", admin)
              .replace("REPLACE_WITH_RANDOM_RUNTIME_PASSWORD", runtime)
              .replace("REPLACE_WITH_RANDOM_MIGRATION_PASSWORD", migration))
    try:
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Configuration already exists; left unchanged.", file=sys.stderr)
        return 1
    with os.fdopen(fd, "w", encoding="utf-8") as output:
        output.write(config)
    print("Created private local configuration. Credentials were not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
