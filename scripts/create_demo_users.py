"""Create password-hashed demo accounts in data/users.csv."""
from __future__ import annotations

import csv
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from core.auth import hash_password  # noqa: E402


USER_COLUMNS = [
    "user_id",
    "username",
    "display_name",
    "role",
    "driver_id",
    "password_hash",
    "is_active",
    "created_at",
]


def create_demo_users() -> None:
    with (config.DATA_DIR / "drivers.csv").open("r", newline="", encoding="utf-8") as file:
        drivers = list(csv.DictReader(file))
    password_from_environment = os.environ.get("DEMO_PASSWORD")
    created_at = datetime.now(timezone.utc).isoformat()
    rows = []
    credentials = []
    usernames = {"manager"}

    accounts = [(config.ROLE_FLEET_MANAGER, "manager", "Fleet Manager", "")]
    for driver in drivers:
        driver_id = driver["driver_id"]
        display_name = driver["name"]
        username = display_name.split()[0].lower()
        if username in usernames:
            raise ValueError(f"Duplicate demo username derived from driver first name: {username}")
        usernames.add(username)
        accounts.append((config.ROLE_DRIVER, username, display_name, driver_id))

    for index, (role, username, display_name, driver_id) in enumerate(accounts, start=1):
        password = password_from_environment or secrets.token_urlsafe(16)
        rows.append(
            {
                "user_id": f"USR-{index:03d}",
                "username": username,
                "display_name": display_name,
                "role": role,
                "driver_id": driver_id,
                "password_hash": hash_password(password),
                "is_active": "true",
                "created_at": created_at,
            }
        )
        if not password_from_environment:
            credentials.append((username, password))

    output_path = config.DATA_DIR / "users.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=USER_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    if credentials:
        print("Generated demo credentials (shown once; save them securely):")
        for username, password in credentials:
            print(f"{username}: {password}")
    else:
        print(f"Created {len(rows)} demo users using DEMO_PASSWORD.")
    print(f"Wrote {len(rows)} users to {output_path}")


if __name__ == "__main__":
    create_demo_users()
