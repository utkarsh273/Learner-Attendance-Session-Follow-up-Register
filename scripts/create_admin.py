"""Create the first local administrator account."""
from getpass import getpass
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from attendance_register.services.auth_service import create_user, list_users


def main() -> int:
    """Prompts for and creates the first active administrator account.

    Args:
        None.

    Returns:
        Process exit code: 0 when the admin was created, otherwise 1.
    """
    users = list_users()
    if any(user.role == "admin" and user.is_active for user in users):
        print("An active admin already exists. Ask an admin to manage accounts in the app.")
        return 1
    username = input("Admin username: ").strip()
    password = getpass("Admin password (at least 12 characters): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 1
    try:
        user = create_user(username, password, "admin")
    except ValueError as error:
        print(error)
        return 1
    print(f"Admin account '{user.username}' created. Start the app with: python -m streamlit run ./main.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
