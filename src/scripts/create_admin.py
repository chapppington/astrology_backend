import argparse
import asyncio
import sys
from typing import Optional
from pathlib import Path

# Ensure we can import from backend/src when run directly
SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import bcrypt
from sqlalchemy import select, or_

from database.postgres import async_session_factory as get_session
from models.admins import Admin


async def create_admin(
    username: str,
    email: str,
    password: str,
    first_name: str,
    last_name: Optional[str] = None,
    bio: Optional[str] = None,
) -> None:
    async with get_session() as session:  # type: AsyncSession
        # Check uniqueness by username OR email
        stmt = select(Admin).where(or_(Admin.username == username, Admin.email == email))
        res = await session.execute(stmt)
        existing: Optional[Admin] = res.scalar_one_or_none()

        if existing:
            print(
                f"Admin already exists (id={existing.id}) for username/email. Nothing to do.",
                file=sys.stderr,
            )
            return

        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode(
            "utf-8"
        )

        admin = Admin(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            bio=bio,
            hashed_password=hashed_password,
        )

        session.add(admin)
        # Flush to get PK without triggering post-commit expiration/lazy load
        await session.flush()
        print(f"Admin created with id={admin.id}, username={admin.username}")
        await session.commit()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create an admin user in the database (idempotent by username/email)."
    )
    parser.add_argument("--username", help="Admin username (unique)")
    parser.add_argument("--email", help="Admin email (unique)")
    parser.add_argument("--password", help="Admin password (plaintext; will be hashed)")
    parser.add_argument("--first-name", dest="first_name", help="Admin first name")
    parser.add_argument("--last-name", dest="last_name", default=None, help="Admin last name")
    parser.add_argument("--bio", dest="bio", default=None, help="Admin bio")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Create a base test admin with default credentials (dev only).",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    if args.test:
        username = args.username or "admin"
        email = args.email or "admin@example.com"
        password = args.password or "admin12345"
        first_name = args.first_name or "Admin"
        last_name = args.last_name or "User"
        bio = args.bio or "Test admin user"
        print(
            "[TEST MODE] Creating base admin with default credentials (override with CLI flags if desired)")
    else:
        missing = [
            name
            for name, value in {
                "--username": args.username,
                "--email": args.email,
                "--password": args.password,
                "--first-name": args.first_name,
            }.items()
            if not value
        ]
        if missing:
            print(
                f"Missing required arguments: {' '.join(missing)}\n"
                "Provide them or use --test to create a base admin.",
                file=sys.stderr,
            )
            sys.exit(2)
        username = args.username
        email = args.email
        password = args.password
        first_name = args.first_name
        last_name = args.last_name
        bio = args.bio

    await create_admin(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        bio=bio,
    )


if __name__ == "__main__":
    asyncio.run(main())


