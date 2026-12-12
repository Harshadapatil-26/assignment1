"""Task 1: Fetch book data from the Open Library REST API and store it in SQLite."""

from pathlib import Path
import sqlite3
import time
import requests

API_URL = "https://openlibrary.org/search.json"
DB_PATH = Path(__file__).resolve().parent / "books.db"
REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 3
DEFAULT_QUERY = "python programming"
DEFAULT_LIMIT = 10


def fetch_books(query: str, limit: int = DEFAULT_LIMIT) -> list[dict]:
    """Fetch book search results from the Open Library API with simple retries."""
    params = {
        "q": query,
        "limit": limit,
        "fields": "title,author_name,first_publish_year",
    }
    headers = {
        "User-Agent": "AccuKnoxAssignment/1.0 (Python-Learning-Project)"
    }

    data = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                API_URL,
                params=params,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            # Raise an exception if HTTP status is 4xx or 5xx (e.g., 404 or 500)
            response.raise_for_status()
            data = response.json()
            break
        except requests.exceptions.Timeout:
            print(
                f"Attempt {attempt}/{MAX_RETRIES}: Request timed out after "
                f"{REQUEST_TIMEOUT_SECONDS} seconds."
            )
            if attempt < MAX_RETRIES:
                time.sleep(2)
        except ValueError as error:
            print(f"Error: API did not return valid JSON: {error}")
            return []
        except requests.exceptions.RequestException as error:
            print(f"Error: Failed to fetch books from API: {error}")
            return []

    if data is None:
        print("Error: Open Library API did not respond after all retry attempts.")
        return []

    if not isinstance(data, dict) or not isinstance(data.get("docs"), list):
        print("Error: Unexpected API response structure (missing 'docs' list).")
        return []

    return data["docs"]


def parse_and_validate_books(raw_docs: list[dict]) -> list[tuple[str, str, int]]:
    """Extract and validate (title, author, publication_year) from API records.

    Validation rules:
    - title must be a non-empty string.
    - author_name must be a list with at least one non-empty author string.
    - first_publish_year must be an integer between 1000 and 2030.
    """
    valid_books: list[tuple[str, str, int]] = []

    for index, doc in enumerate(raw_docs, start=1):
        if not isinstance(doc, dict):
            print(f"Skipping record #{index}: expected an object, got {type(doc).__name__}.")
            continue

        raw_title = doc.get("title")
        raw_authors = doc.get("author_name")
        raw_year = doc.get("first_publish_year")

        if not isinstance(raw_title, str) or not raw_title.strip():
            print(f"Skipping record #{index}: missing or invalid title.")
            continue
        title = raw_title.strip()

        if not isinstance(raw_authors, list):
            print(f"Skipping '{title}': missing or invalid author list.")
            continue

        cleaned_authors = [
            author.strip()
            for author in raw_authors
            if isinstance(author, str) and author.strip()
        ]
        if not cleaned_authors:
            print(f"Skipping '{title}': no valid author name found.")
            continue
        author = ", ".join(cleaned_authors)

        # In Python, bool is a subclass of int, so exclude booleans explicitly.
        if (
            not isinstance(raw_year, int)
            or isinstance(raw_year, bool)
            or not (1000 <= raw_year <= 2030)
        ):
            print(f"Skipping '{title}': invalid or missing publication year ({raw_year!r}).")
            continue

        valid_books.append((title, author, raw_year))

    return valid_books


def init_database(db_path: Path) -> None:
    """Create the books table in SQLite if it does not already exist."""
    conn = sqlite3.connect(db_path)
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    publication_year INTEGER NOT NULL,
                    UNIQUE(title, author, publication_year)
                )
                """
            )
    finally:
        conn.close()


def save_books(db_path: Path, books: list[tuple[str, str, int]]) -> int:
    """Insert validated books into SQLite using parameterized queries.

    Returns the number of newly inserted rows (duplicates are ignored).
    """
    if not books:
        return 0

    conn = sqlite3.connect(db_path)
    try:
        before_changes = conn.total_changes
        with conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO books (title, author, publication_year)
                VALUES (?, ?, ?)
                """,
                books,
            )
        return conn.total_changes - before_changes
    finally:
        conn.close()


def get_all_books(db_path: Path) -> list[tuple[int, str, str, int]]:
    """Retrieve all saved books from the SQLite database."""
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute(
            """
            SELECT id, title, author, publication_year
            FROM books
            ORDER BY id ASC
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def display_books(books: list[tuple[int, str, str, int]]) -> None:
    """Print saved book records in a readable terminal table."""
    if not books:
        print("No books found in the database.")
        return

    print("\nSaved Books in SQLite Database:")
    print("-" * 80)
    print(f"{'ID':<4} | {'Year':<6} | {'Title':<35} | {'Author'}")
    print("-" * 80)
    for book_id, title, author, year in books:
        short_title = (title[:32] + "...") if len(title) > 35 else title
        print(f"{book_id:<4} | {year:<6} | {short_title:<35} | {author}")
    print("-" * 80)
    print(f"Total books in database: {len(books)}")


def main() -> None:
    """Run the Task 1 workflow: fetch API data, validate, store, and display."""
    print(f"Fetching books from Open Library API for query: '{DEFAULT_QUERY}'...")
    raw_docs = fetch_books(DEFAULT_QUERY, limit=DEFAULT_LIMIT)

    if not raw_docs:
        print("No records fetched from the API.")
    else:
        print(f"Fetched {len(raw_docs)} raw record(s) from the API.")

    valid_books = parse_and_validate_books(raw_docs)
    print(f"Validated {len(valid_books)} complete book record(s).")

    try:
        init_database(DB_PATH)
        inserted_count = save_books(DB_PATH, valid_books)
        print(f"Inserted {inserted_count} new book(s) into '{DB_PATH.name}'.")

        saved_books = get_all_books(DB_PATH)
        display_books(saved_books)
    except sqlite3.Error as error:
        print(f"Database error: {error}")


if __name__ == "__main__":
    main()
