"""Task 3: Read user data from a CSV file using csv.DictReader and store it in SQLite."""

import csv
from pathlib import Path
import re
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "users.csv"
DB_PATH = BASE_DIR / "users.db"
REQUIRED_COLUMNS = {"name", "email"}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    """Return True if email matches a basic valid email format."""
    return bool(EMAIL_PATTERN.match(email))


def read_and_validate_users(csv_path: Path) -> list[tuple[str, str]] | None:
    """Read users from CSV using csv.DictReader and validate name and email.

    Validation rules:
    - File must exist and be readable UTF-8 text.
    - Header must contain both 'name' and 'email' columns (case-insensitive).
    - 'name' must be a non-empty string.
    - 'email' must be a valid email address (normalized to lowercase).
    - Duplicate emails within the same CSV file are skipped.

    Returns a list of (name, email) tuples, or None if a fatal file/header error occurs.
    """
    try:
        with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)

            if not reader.fieldnames:
                print(f"Error: CSV file '{csv_path.name}' is empty (no header row found).")
                return None

            # Normalize column headers so 'Name' or ' email ' still match cleanly.
            reader.fieldnames = [
                field.strip().lower() if isinstance(field, str) else ""
                for field in reader.fieldnames
            ]

            missing_columns = REQUIRED_COLUMNS - set(reader.fieldnames)
            if missing_columns:
                missing_list = ", ".join(sorted(missing_columns))
                print(
                    f"Error: CSV file '{csv_path.name}' is missing required column(s): "
                    f"{missing_list}."
                )
                return None

            valid_users: list[tuple[str, str]] = []
            seen_emails: set[str] = set()
            row_count = 0

            for row_number, row in enumerate(reader, start=2):
                row_count += 1
                raw_name = row.get("name")
                raw_email = row.get("email")

                if not isinstance(raw_name, str) or not raw_name.strip():
                    print(f"Skipping row #{row_number}: missing or empty name.")
                    continue
                name = raw_name.strip()

                if not isinstance(raw_email, str) or not raw_email.strip():
                    print(f"Skipping row #{row_number} ('{name}'): missing or empty email.")
                    continue
                email = raw_email.strip().lower()

                if not is_valid_email(email):
                    print(f"Skipping row #{row_number} ('{name}'): invalid email '{email}'.")
                    continue

                if email in seen_emails:
                    print(
                        f"Skipping row #{row_number} ('{name}'): "
                        f"duplicate email '{email}' in CSV."
                    )
                    continue

                seen_emails.add(email)
                valid_users.append((name, email))

            if row_count == 0:
                print(f"Notice: CSV file '{csv_path.name}' has headers but no data rows.")

            return valid_users

    except FileNotFoundError:
        print(f"Error: CSV file not found at '{csv_path}'.")
        return None
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        print(f"Error: Failed to read CSV file '{csv_path.name}': {error}")
        return None


def init_database(db_path: Path) -> None:
    """Create the users table in SQLite if it does not already exist."""
    conn = sqlite3.connect(db_path)
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE
                )
                """
            )
    finally:
        conn.close()


def save_users(db_path: Path, users: list[tuple[str, str]]) -> int:
    """Insert validated users into SQLite using parameterized queries.

    Uses INSERT OR IGNORE with a UNIQUE email constraint to avoid duplicate users.
    Returns the number of newly inserted rows.
    """
    if not users:
        return 0

    conn = sqlite3.connect(db_path)
    try:
        before_changes = conn.total_changes
        with conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO users (name, email)
                VALUES (?, ?)
                """,
                users,
            )
        return conn.total_changes - before_changes
    finally:
        conn.close()


def get_all_users(db_path: Path) -> list[tuple[int, str, str]]:
    """Retrieve all saved user records from SQLite ordered by ID."""
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute(
            """
            SELECT id, name, email
            FROM users
            ORDER BY id ASC
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def display_users(users: list[tuple[int, str, str]]) -> None:
    """Print saved user records in a readable terminal table."""
    if not users:
        print("No users found in the database.")
        return

    print("\nSaved Users in SQLite Database:")
    print("-" * 64)
    print(f"{'ID':<4} | {'Name':<22} | {'Email'}")
    print("-" * 64)
    for user_id, name, email in users:
        print(f"{user_id:<4} | {name:<22} | {email}")
    print("-" * 64)
    print(f"Total users in database: {len(users)}")


def process_csv_to_sqlite(csv_path: Path = CSV_PATH, db_path: Path = DB_PATH) -> bool:
    """Read CSV user records, validate them, store them in SQLite, and display saved rows."""
    print(f"Reading user data from '{csv_path.name}'...")
    valid_users = read_and_validate_users(csv_path)

    if valid_users is None:
        return False

    print(f"Validated {len(valid_users)} user record(s) from CSV.")

    try:
        init_database(db_path)
        inserted_count = save_users(db_path, valid_users)
        print(f"Inserted {inserted_count} new user(s) into '{db_path.name}'.")

        saved_users = get_all_users(db_path)
        display_users(saved_users)
        return True
    except sqlite3.Error as error:
        print(f"Database error: {error}")
        return False


def main() -> None:
    """Entry point for Task 3."""
    process_csv_to_sqlite(CSV_PATH, DB_PATH)


if __name__ == "__main__":
    main()
