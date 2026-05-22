import argparse

from app.core.database import SessionLocal
from app.models.enums import RoleName
from app.repositories.users import UserRepository


def promote(username: str, role: str) -> None:
    db = SessionLocal()
    try:
        repo = UserRepository(db)
        user = repo.get_by_username(username)
        if not user:
            user = repo.get_or_create_from_username(username)
        repo.update_user_admin(user, {"role": role, "is_active": True})
        db.commit()
        print(f"User {username} is now {role}")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Promote a BC-authenticated HelpDesk user to an admin/support role.")
    parser.add_argument("username", help="Business Central username, for example COASTAL@SABBIR")
    parser.add_argument(
        "--role",
        default=RoleName.IT_ADMIN.value,
        choices=[role.value for role in RoleName],
        help="HelpDesk role to assign",
    )
    args = parser.parse_args()
    promote(args.username, args.role)
