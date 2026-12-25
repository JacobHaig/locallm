"""
Single-file REST API for a small library.

Uses only the Python standard library:
- http.server for the HTTP server
- sqlite3 for persistence
- unittest for tests

Endpoints:
- Books:
  GET    /books
  POST   /books
  GET    /books/{id}
  PUT    /books/{id}
  DELETE /books/{id}

- Members:
  GET    /members
  POST   /members
  GET    /members/{id}
  PUT    /members/{id}
  DELETE /members/{id}

- Loans:
  GET    /loans
  POST   /loans
  GET    /loans/{id}
  PUT    /loans/{id}
  DELETE /loans/{id}
  POST   /loans/{id}/return
"""

from __future__ import annotations

import http.client
import json
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
import urllib.parse


#: Global database path. Must be set before handling requests.
DB_PATH: Optional[str] = None

#: Maximum open loans allowed per member.
MAX_OPEN_LOANS_PER_MEMBER = 3


def now_iso() -> str:
    """Return the current local time as an ISO-like string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today_iso() -> str:
    """Return today's date as YYYY-MM-DD."""
    return datetime.now().date().isoformat()


def is_valid_due_date(value: str) -> bool:
    """Return True if value is a valid YYYY-MM-DD date."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def escape_like(value: str) -> str:
    """Escape LIKE wildcards for safe SQL LIKE matching."""
    return value.replace("\\", "\\\\").replace("%", "\%").replace("_", "\_")


def get_connection() -> sqlite3.Connection:
    """Create a new SQLite connection to the configured database."""
    path = DB_PATH or os.devnull
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> None:
    """Initialize the database and create tables if needed."""
    global DB_PATH
    DB_PATH = path

    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_books_title_author ON books(title, author)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_members_name ON members(name)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_loans_member_open ON loans(member_id, returned_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_loans_book_open ON loans(book_id, returned_at)")
        conn.commit()
    finally:
        conn.close()


class LibraryRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the library REST API."""

    def log_message(self, fmt: str, *args: Any) -> None:  # pragma: no cover
        """Suppress default logging to keep test output clean."""
        pass

    def _send(self, status: int, payload: Optional[Dict[str, Any]]) -> None:
        """Send a JSON response."""
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _error(self, status: int, message: str, **extra: Any) -> None:
        """Send a JSON error response."""
        body: Dict[str, Any] = {"error": message}
        if extra:
            body["details"] = extra
        self._send(status, body)

    def _json_body(self) -> Optional[Dict[str, Any]]:
        """
        Parse the request body as JSON.

        Returns None if parsing fails or the body is not an object.
        """
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
        except ValueError:
            self._error(400, "Invalid Content-Length header")
            return None

        if length <= 0:
            return None

        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._error(400, "Invalid JSON body")
            return None

        if not isinstance(data, dict):
            self._error(400, "JSON body must be an object")
            return None

        return data

    def _path_parts(self) -> List[str]:
        """Return non-empty path segments."""
        parsed = urllib.parse.urlparse(self.path)
        return [part for part in parsed.path.split("/") if part]

    def _query(self) -> Dict[str, str]:
        """Return query parameters as a flat map, preserving empty values."""
        parsed = urllib.parse.urlparse(self.path)
        return urllib.parse.parse_qs(parsed.query, keep_blank_values=True)

    def _first_query(self, name: str) -> Optional[str]:
        """Return the first value for a query parameter, if present."""
        values = self._query().get(name)
        return values[0] if values else None

    def _positive_int(self, qs: Dict[str, str], name: str, default: Optional[int]) -> Optional[int]:
        """
        Parse a positive integer query parameter.

        Returns None and sends a 400 error if the parameter is invalid.
        """
        raw = qs.get(name)
        if raw is None:
            return default

        try:
            value = int(raw)
        except ValueError:
            self._error(400, f"Invalid {name}: must be a positive integer")
            return None

        if value < 1:
            self._error(400, f"Invalid {name}: must be a positive integer")
            return None

        return value

    def _optional_string(self, qs: Dict[str, str], name: str) -> Optional[str]:
        """Return an optional non-empty string query parameter."""
        raw = qs.get(name)
        if raw is None or raw == "":
            return None
        return raw

    def do_GET(self) -> None:  # noqa: N802
        self._handle_get()

    def do_POST(self) -> None:  # noqa: N802
        self._handle_post()

    def do_PUT(self) -> None:  # noqa: N802
        self._handle_put()

    def do_DELETE(self) -> None:  # noqa: N802
        self._handle_delete()

    def _handle_get(self) -> None:
        parts = self._path_parts()
        qs = self._query()

        if parts == ["books"]:
            self._list_books(qs)
        elif len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self._get_book(int(parts[1]))
        elif parts == ["members"]:
            self._list_members(qs)
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self._get_member(int(parts[1]))
        elif parts == ["loans"]:
            self._list_loans(qs)
        elif len(parts) == 2 and parts[0] == "loans" and parts[1].isdigit():
            self._get_loan(int(parts[1]))
        else:
            self._error(404, "Not found")

    def _handle_post(self) -> None:
        parts = self._path_parts()

        if parts == ["books"]:
            self._create_book()
        elif parts == ["members"]:
            self._create_member()
        elif parts == ["loans"]:
            self._create_loan()
        elif (
            len(parts) == 3
            and parts[0] == "loans"
            and parts[1].isdigit()
            and parts[2] == "return"
        ):
            self._return_loan(int(parts[1]))
        else:
            self._error(404, "Not found")

    def _handle_put(self) -> None:
        parts = self._path_parts()

        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self._update_book(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self._update_member(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "loans" and parts[1].isdigit():
            self._update_loan(int(parts[1]))
        else:
            self._error(404, "Not found")

    def _handle_delete(self) -> None:
        parts = self._path_parts()

        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self._delete_book(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self._delete_member(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "loans" and parts[1].isdigit():
            self._delete_loan(int(parts[1]))
        else:
            self._error(404, "Not found")

    def _list_books(self, qs: Dict[str, str]) -> None:
        page = self._positive_int(qs, "page", 1)
        per_page = self._positive_int(qs, "per_page", 10)
        title = self._optional_string(qs, "title")
        author = self._optional_string(qs, "author")

        if page is None or per_page is None:
            return

        conn = get_connection()
        try:
            where_books = ["1 = 1"]
            params: List[Any] = []

            if title is not None:
                where_books.append("title LIKE ?")
                params.append(f"%{escape_like(title)}%")

            if author is not None:
                where_books.append("author LIKE ?")
                params.append(f"%{escape_like(author)}%")

            where_clause = " AND ".join(where_books)
            select_query = f"""
                SELECT id, title, author, isbn, created_at, updated_at
                FROM books
                WHERE {where_clause}
                ORDER BY id
            """
            count_query = f"""
                SELECT COUNT(*)
                FROM books
                WHERE {where_clause}
            """

            total = conn.execute(count_query, params).fetchone()[0]
            total_pages = max(1, (total + per_page - 1) // per_page)
            offset = (page - 1) * per_page

            rows = conn.execute(
                select_query + " LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()

            items = [dict(row) for row in rows]
        finally:
            conn.close()

        self._send(
            200,
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": total_pages,
            },
        )

    def _get_book(self, book_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT id, title, author, isbn, created_at, updated_at
                FROM books
                WHERE id = ?
                """,
                (book_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            self._error(404, "Book not found")
        else:
            self._send(200, dict(row))

    def _create_book(self) -> None:
        body = self._json_body()
        if body is None:
            return

        title = body.get("title")
        author = body.get("author")
        isbn = body.get("isbn", None)

        if not isinstance(title, str) or not title.strip():
            self._error(400, "title is required and must be a non-empty string")
            return

        if not isinstance(author, str) or not author.strip():
            self._error(400, "author is required and must be a non-empty string")
            return

        if isbn is not None and not isinstance(isbn, str):
            self._error(400, "isbn must be a string or null")
            return

        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO books (title, author, isbn, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (title.strip(), author.strip(), isbn, now_iso(), now_iso()),
                )
                new_id = cursor.lastrowid

                row = conn.execute(
                    """
                    SELECT id, title, author, isbn, created_at, updated_at
                    FROM books
                    WHERE id = ?
                    """,
                    (new_id,),
                ).fetchone()
        except sqlite3.IntegrityError:
            self._error(409, "A book with the same ISBN already exists")
            return
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(201, dict(row))

    def _update_book(self, book_id: int) -> None:
        body = self._json_body()
        if body is None:
            return

        sentinel = object()
        title = body.get("title", sentinel)
        author = body.get("author", sentinel)
        isbn = body.get("isbn", sentinel)

        if title is not sentinel and (not isinstance(title, str) or not title.strip()):
            self._error(400, "title must be a non-empty string if provided")
            return

        if author is not sentinel and (not isinstance(author, str) or not author.strip()):
            self._error(400, "author must be a non-empty string if provided")
            return

        if isbn is not sentinel and not isinstance(isbn, (str, type(None))):
            self._error(400, "isbn must be a string or null if provided")
            return

        if title is sentinel and author is sentinel and isbn is sentinel:
            self._error(400, "At least one field must be provided")
            return

        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return

            with conn:
                if title is not sentinel:
                    conn.execute(
                        "UPDATE books SET title = ?, updated_at = ? WHERE id = ?",
                        (title.strip(), now_iso(), book_id),
                    )
                if author is not sentinel:
                    conn.execute(
                        "UPDATE books SET author = ?, updated_at = ? WHERE id = ?",
                        (author.strip(), now_iso(), book_id),
                    )
                if isbn is not sentinel:
                    conn.execute(
                        "UPDATE books SET isbn = ?, updated_at = ? WHERE id = ?",
                        (isbn, now_iso(), book_id),
                    )

                row = conn.execute(
                    """
                    SELECT id, title, author, isbn, created_at, updated_at
                    FROM books
                    WHERE id = ?
                    """,
                    (book_id,),
                ).fetchone()
        except sqlite3.IntegrityError:
            self._error(409, "A book with the same ISBN already exists")
            return
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(200, dict(row))

    def _delete_book(self, book_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return

            open_loans = conn.execute(
                """
                SELECT COUNT(*)
                FROM loans
                WHERE book_id = ? AND returned_at IS NULL
                """,
                (book_id,),
            ).fetchone()[0]

            if open_loans > 0:
                self._error(409, "Cannot delete a book with open loans")
                return

            with conn:
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(204, None)

    def _list_members(self, qs: Dict[str, str]) -> None:
        page = self._positive_int(qs, "page", 1)
        per_page = self._positive_int(qs, "per_page", 10)
        name = self._optional_string(qs, "name")
        email = self._optional_string(qs, "email")

        if page is None or per_page is None:
            return

        conn = get_connection()
        try:
            where_members = ["1 = 1"]
            params: List[Any] = []

            if name is not None:
                where_members.append("name LIKE ?")
                params.append(f"%{escape_like(name)}%")

            if email is not None:
                where_members.append("email LIKE ?")
                params.append(f"%{escape_like(email)}%")

            where_clause = " AND ".join(where_members)
            select_query = f"""
                SELECT id, name, email, created_at, updated_at
                FROM members
                WHERE {where_clause}
                ORDER BY id
            """
            count_query = f"""
                SELECT COUNT(*)
                FROM members
                WHERE {where_clause}
            """

            total = conn.execute(count_query, params).fetchone()[0]
            total_pages = max(1, (total + per_page - 1) // per_page)
            offset = (page - 1) * per_page

            rows = conn.execute(
                select_query + " LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()

            items = [dict(row) for row in rows]
        finally:
            conn.close()

        self._send(
            200,
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": total_pages,
            },
        )

    def _get_member(self, member_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT id, name, email, created_at, updated_at
                FROM members
                WHERE id = ?
                """,
                (member_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            self._error(404, "Member not found")
        else:
            self._send(200, dict(row))

    def _create_member(self) -> None:
        body = self._json_body()
        if body is None:
            return

        name = body.get("name")
        email = body.get("email", None)

        if not isinstance(name, str) or not name.strip():
            self._error(400, "name is required and must be a non-empty string")
            return

        if email is not None and not isinstance(email, str):
            self._error(400, "email must be a string or null")
            return

        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO members (name, email, created_at, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (name.strip(), email, now_iso(), now_iso()),
                )
                new_id = cursor.lastrowid

                row = conn.execute(
                    """
                    SELECT id, name, email, created_at, updated_at
                    FROM members
                    WHERE id = ?
                    """,
                    (new_id,),
                ).fetchone()
        except sqlite3.IntegrityError:
            self._error(409, "A member with the same email already exists")
            return
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(201, dict(row))

    def _update_member(self, member_id: int) -> None:
        body = self._json_body()
        if body is None:
            return

        sentinel = object()
        name = body.get("name", sentinel)
        email = body.get("email", sentinel)

        if name is not sentinel and (not isinstance(name, str) or not name.strip()):
            self._error(400, "name must be a non-empty string if provided")
            return

        if email is not sentinel and not isinstance(email, (str, type(None))):
            self._error(400, "email must be a string or null if provided")
            return

        if name is sentinel and email is sentinel:
            self._error(400, "At least one field must be provided")
            return

        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._error(404, "Member not found")
                return

            with conn:
                if name is not sentinel:
                    conn.execute(
                        "UPDATE members SET name = ?, updated_at = ? WHERE id = ?",
                        (name.strip(), now_iso(), member_id),
                    )
                if email is not sentinel:
                    conn.execute(
                        "UPDATE members SET email = ?, updated_at = ? WHERE id = ?",
                        (email, now_iso(), member_id),
                    )

                row = conn.execute(
                    """
                    SELECT id, name, email, created_at, updated_at
                    FROM members
                    WHERE id = ?
                    """,
                    (member_id,),
                ).fetchone()
        except sqlite3.IntegrityError:
            self._error(409, "A member with the same email already exists")
            return
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(200, dict(row))

    def _delete_member(self, member_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._error(404, "Member not found")
                return

            open_loans = conn.execute(
                """
                SELECT COUNT(*)
                FROM loans
                WHERE member_id = ? AND returned_at IS NULL
                """,
                (member_id,),
            ).fetchone()[0]

            if open_loans > 0:
                self._error(409, "Cannot delete a member with open loans")
                return

            with conn:
                conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(204, None)

    def _list_loans(self, qs: Dict[str, str]) -> None:
        page = self._positive_int(qs, "page", 1)
        per_page = self._positive_int(qs, "per_page", 10)
        member_id_raw = qs.get("member_id")
        book_id_raw = qs.get("book_id")
        status = qs.get("status")

        if page is None or per_page is None:
            return

        member_id: Optional[int] = None
        book_id: Optional[int] = None

        if member_id_raw is not None:
            try:
                member_id = int(member_id_raw)
            except ValueError:
                self._error(400, "Invalid member_id: must be a positive integer")
                return
            if member_id < 1:
                self._error(400, "Invalid member_id: must be a positive integer")
                return

        if book_id_raw is not None:
            try:
                book_id = int(book_id_raw)
            except ValueError:
                self._error(400, "Invalid book_id: must be a positive integer")
                return
            if book_id < 1:
                self._error(400, "Invalid book_id: must be a positive integer")
                return

        if status is not None and status not in {"open", "returned", "all"}:
            self._error(400, "Invalid status: must be one of open, returned, or all")
            return

        conn = get_connection()
        try:
            where_loans = ["1 = 1"]
            params: List[Any] = []

            if member_id is not None:
                where_loans.append("member_id = ?")
                params.append(member_id)

            if book_id is not None:
                where_loans.append("book_id = ?")
                params.append(book_id)

            if status == "open":
                where_loans.append("returned_at IS NULL")
            elif status == "returned":
                where_loans.append("returned_at IS NOT NULL")

            where_clause = " AND ".join(where_loans)
            select_query = f"""
                SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, created_at, updated_at
                FROM loans
                WHERE {where_clause}
                ORDER BY id
            """
            count_query = f"""
                SELECT COUNT(*)
                FROM loans
                WHERE {where_clause}
            """

            total = conn.execute(count_query, params).fetchone()[0]
            total_pages = max(1, (total + per_page - 1) // per_page)
            offset = (page - 1) * per_page

            rows = conn.execute(
                select_query + " LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()

            items = [dict(row) for row in rows]
        finally:
            conn.close()

        self._send(
            200,
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": total_pages,
            },
        )

    def _get_loan(self, loan_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, created_at, updated_at
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            self._error(404, "Loan not found")
        else:
            self._send(200, dict(row))

    def _create_loan(self) -> None:
        body = self._json_body()
        if body is None:
            return

        sentinel = object()
        member_id = body.get("member_id", sentinel)
        book_id = body.get("book_id", sentinel)
        due_date = body.get("due_date", sentinel)

        if member_id is sentinel:
            self._error(400, "member_id is required")
            return

        if book_id is sentinel:
            self._error(400, "book_id is required")
            return

        if isinstance(member_id, bool) or not isinstance(member_id, int) or member_id < 1:
            self._error(400, "member_id must be a positive integer")
            return

        if isinstance(book_id, bool) or not isinstance(book_id, int) or book_id < 1:
            self._error(400, "book_id must be a positive integer")
            return

        if due_date is not sentinel:
            if due_date is None or not isinstance(due_date, str):
                self._error(400, "due_date must be a string in YYYY-MM-DD format")
                return

            if not is_valid_due_date(due_date):
                self._error(400, "due_date must be a string in YYYY-MM-DD format")
                return

            if due_date < today_iso():
                self._error(400, "due_date cannot be in the past")
                return

            due_date = due_date
        else:
            due_date = (datetime.now() + timedelta(days=14)).date().isoformat()

        conn = get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")

            member = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                conn.rollback()
                self._error(404, "Member not found")
                return

            book = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                conn.rollback()
                self._error(404, "Book not found")
                return

            open_member_loans = conn.execute(
                """
                SELECT COUNT(*)
                FROM loans
                WHERE member_id = ? AND returned_at IS NULL
                """,
                (member_id,),
            ).fetchone()[0]

            if open_member_loans >= MAX_OPEN_LOANS_PER_MEMBER:
                conn.rollback()
                self._error(409, "Member already has the maximum number of open loans")
                return

            open_book_loans = conn.execute(
                """
                SELECT COUNT(*)
                FROM loans
                WHERE book_id = ? AND returned_at IS NULL
                """,
                (book_id,),
            ).fetchone()[0]

            if open_book_loans > 0:
                conn.rollback()
                self._error(409, "Book is already borrowed")
                return

            cursor = conn.execute(
                """
                INSERT INTO loans (book_id, member_id, borrowed_at, due_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (book_id, member_id, now_iso(), due_date, now_iso(), now_iso()),
            )
            loan_id = cursor.lastrowid
            conn.commit()

            row = conn.execute(
                """
                SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, created_at, updated_at
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()
        except sqlite3.IntegrityError:
            conn.rollback()
            self._error(409, "Loan conflict")
            return
        except Exception:
            conn.rollback()
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(201, dict(row))

    def _return_loan(self, loan_id: int) -> None:
        conn = get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT id, returned_at FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()

            if row is None:
                conn.rollback()
                self._error(404, "Loan not found")
                return

            if row["returned_at"] is not None:
                conn.rollback()
                self._error(409, "Loan already returned")
                return

            conn.execute(
                "UPDATE loans SET returned_at = ?, updated_at = ? WHERE id = ?",
                (now_iso(), now_iso(), loan_id),
            )
            conn.commit()

            row = conn.execute(
                """
                SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, created_at, updated_at
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()
        except Exception:
            conn.rollback()
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(200, dict(row))

    def _update_loan(self, loan_id: int) -> None:
        body = self._json_body()
        if body is None:
            return

        sentinel = object()
        due_date = body.get("due_date", sentinel)

        if due_date is sentinel:
            self._error(400, "due_date is required")
            return

        if due_date is None or not isinstance(due_date, str):
            self._error(400, "due_date must be a string in YYYY-MM-DD format")
            return

        if not is_valid_due_date(due_date):
            self._error(400, "due_date must be a string in YYYY-MM-DD format")
            return

        if due_date < today_iso():
            self._error(400, "due_date cannot be in the past")
            return

        conn = get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT id, returned_at FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()

            if row is None:
                conn.rollback()
                self._error(404, "Loan not found")
                return

            if row["returned_at"] is not None:
                conn.rollback()
                self._error(409, "Cannot update a returned loan")
                return

            conn.execute(
                "UPDATE loans SET due_date = ?, updated_at = ? WHERE id = ?",
                (due_date, now_iso(), loan_id),
            )
            conn.commit()

            row = conn.execute(
                """
                SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, created_at, updated_at
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()
        except Exception:
            conn.rollback()
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(200, dict(row))

    def _delete_loan(self, loan_id: int) -> None:
        conn = get_connection()
        try:
            row = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return

            with conn:
                conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        except Exception:
            self._error(500, "Internal server error")
            return
        finally:
            conn.close()

        self._send(204, None)


class LibraryServer:
    """Run the library API in a background thread."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.server: Optional[ThreadingHTTPServer] = None
        self.thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Start the HTTP server on port 0 (free port)."""
        init_db(self.db_path)

        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            LibraryRequestHandler,
        )
        self.server.daemon_threads = True

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.thread.start()

    @property
    def host(self) -> str:
        """Return the host the server is bound to."""
        assert self.server is not None
        return self.server.server_address[0]

    @property
    def port(self) -> int:
        """Return the free port chosen by the server."""
        assert self.server is not None
        return self.server.server_address[1]

    def stop(self) -> None:
        """Stop the HTTP server."""
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
        self.server = None
        self.thread = None


class LibraryAPITest(unittest.TestCase):
    """Unit tests that start the server on a free port and cover every endpoint."""

    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db_path = self.tmp.name
        self.server = LibraryServer(self.db_path)
        self.server.start()
        self.host = self.server.host
        self.port = self.server.port

        self.book_id: Optional[int] = None
        self.member_id: Optional[int] = None

    def tearDown(self) -> None:
        self.server.stop()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Optional[Dict[str, Any]]]:
        """Send an HTTP request and return (status_code, json_body)."""
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        body = None
        headers = {"Accept": "application/json"}

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        conn.close()

        if response.status == 204:
            return response.status, None

        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            data = {"error": "Invalid JSON response", "raw": raw.decode("utf-8", errors="replace")}

        return response.status, data

    def _create_book(self, title: str, author: str, isbn: Optional[str] = None) -> int:
        status, data = self.request(
            "POST",
            "/books",
            {
                "title": title,
                "author": author,
                "isbn": isbn,
            },
        )
        self.assertEqual(status, 201, data)
        self.assertIsNotNone(data)
        self.assertIsInstance(data.get("id"), int)
        return data["id"]

    def _create_member(self, name: str, email: Optional[str] = None) -> int:
        status, data = self.request(
            "POST",
            "/members",
            {
                "name": name,
                "email": email,
            },
        )
        self.assertEqual(status, 201, data)
        self.assertIsNotNone(data)
        self.assertIsInstance(data.get("id"), int)
        return data["id"]

    def _create_loan(
        self,
        book_id: int,
        member_id: int,
        due_date: Optional[str] = None,
    ) -> int:
        payload: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        if due_date is not None:
            payload["due_date"] = due_date

        status, data = self.request("POST", "/loans", payload)
        self.assertEqual(status, 201, data)
        self.assertIsNotNone(data)
        self.assertIsInstance(data.get("id"), int)
        return data["id"]

    def test_books_create_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.assertIsNotNone(self.book_id)

        status, data = self.request("GET", f"/books/{self.book_id}")
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["title"], "Dune")
        self.assertEqual(data["author"], "Frank Herbert")

    def test_books_create_missing_title(self) -> None:
        status, data = self.request("POST", "/books", {"author": "Frank Herbert"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_create_missing_author(self) -> None:
        status, data = self.request("POST", "/books", {"title": "Dune"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_create_non_string_title(self) -> None:
        status, data = self.request("POST", "/books", {"title": 123, "author": "Frank Herbert"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_create_empty_title(self) -> None:
        status, data = self.request("POST", "/books", {"title": "   ", "author": "Frank Herbert"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_create_invalid_isbn(self) -> None:
        status, data = self.request(
            "POST",
            "/books",
            {"title": "Dune", "author": "Frank Herbert", "isbn": 123},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_create_duplicate_isbn(self) -> None:
        self._create_book("Dune", "Frank Herbert", "111")
        status, data = self.request(
            "POST",
            "/books",
            {"title": "Dune", "author": "Frank Herbert", "isbn": "111"},
        )
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_books_list_paging(self) -> None:
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Neuromancer", "William Gibson")
        self._create_book("Snow Crash", "Neuromancer")

        status, data = self.request("/books", {"page": 1, "per_page": 2})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["per_page"], 2)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(len(data["items"]), 2)

        status, data = self.request("/books", {"page": 2, "per_page": 2})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["page"], 2)
        self.assertEqual(len(data["items"]), 1)

    def test_books_list_invalid_page(self) -> None:
        status, data = self.request("/books", {"page": "abc", "per_page": 10})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_list_invalid_per_page(self) -> None:
        status, data = self.request("/books", {"page": 1, "per_page": -1})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_search_title(self) -> None:
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Neuromancer", "William Gibson")

        status, data = self.request("/books", {"title": "Dune"})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "Dune")

    def test_books_search_author(self) -> None:
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Neuromancer", "William Gibson")

        status, data = self.request("/books", {"author": "Gibson"})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["author"], "William Gibson")

    def test_books_search_title_and_author(self) -> None:
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Neuromancer", "William Gibson")

        status, data = self.request("/books", {"title": "Dune", "author": "Gibson"})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["items"], [])

    def test_books_get_not_found(self) -> None:
        status, data = self.request("GET", "/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_books_update_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request(
            "PUT",
            f"/books/{self.book_id}",
            {"title": "Dune Messiah"},
        )
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["title"], "Dune Messiah")

    def test_books_update_invalid_title(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request(
            "PUT",
            f"/books/{self.book_id}",
            {"title": 123},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_update_empty_body(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request("PUT", f"/books/{self.book_id}", {})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_books_update_not_found(self) -> None:
        status, data = self.request("PUT", "/books/999999", {"title": "New"})
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_books_delete_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request("DELETE", f"/books/{self.book_id}")
        self.assertEqual(status, 204)
        self.assertIsNone(data)

        status, data = self.request("GET", f"/books/{self.book_id}")
        self.assertEqual(status, 404)

    def test_books_delete_not_found(self) -> None:
        status, data = self.request("DELETE", "/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_books_delete_with_open_loan(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("DELETE", f"/books/{self.book_id}")
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_members_create_valid(self) -> None:
        self.member_id = self._create_member("Alice", "alice@example.com")
        self.assertIsNotNone(self.member_id)

        status, data = self.request("GET", f"/members/{self.member_id}")
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["name"], "Alice")
        self.assertEqual(data["email"], "alice@example.com")

    def test_members_create_missing_name(self) -> None:
        status, data = self.request("POST", "/members", {"email": "alice@example.com"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_create_non_string_name(self) -> None:
        status, data = self.request("POST", "/members", {"name": 123})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_create_empty_name(self) -> None:
        status, data = self.request("POST", "/members", {"name": "   "})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_create_invalid_email(self) -> None:
        status, data = self.request("POST", "/members", {"name": "Alice", "email": 123})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_create_duplicate_email(self) -> None:
        self._create_member("Alice", "alice@example.com")
        status, data = self.request("POST", "/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_members_list_paging(self) -> None:
        self._create_member("Alice")
        self._create_member("Bob")
        self._create_member("Cara")

        status, data = self.request("/members", {"page": 1, "per_page": 2})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(len(data["items"]), 2)

    def test_members_search_name(self) -> None:
        self._create_member("Alice")
        self._create_member("Bob")

        status, data = self.request("/members", {"name": "Al"})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["name"], "Alice")

    def test_members_get_not_found(self) -> None:
        status, data = self.request("GET", "/members/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_members_update_valid(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request(
            "PUT",
            f"/members/{self.member_id}",
            {"name": "Alice Johnson"},
        )
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["name"], "Alice Johnson")

    def test_members_update_invalid_name(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("PUT", f"/members/{self.member_id}", {"name": 123})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_update_empty_body(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("PUT", f"/members/{self.member_id}", {})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_members_update_not_found(self) -> None:
        status, data = self.request("PUT", "/members/999999", {"name": "New"})
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_members_delete_valid(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("DELETE", f"/members/{self.member_id}")
        self.assertEqual(status, 204)
        self.assertIsNone(data)

        status, data = self.request("GET", f"/members/{self.member_id}")
        self.assertEqual(status, 404)

    def test_members_delete_not_found(self) -> None:
        status, data = self.request("DELETE", "/members/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_members_delete_with_open_loan(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("DELETE", f"/members/{self.member_id}")
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_loans_list_paging(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        member_1 = self._create_member("Alice")
        member_2 = self._create_member("Bob")

        self._create_loan(self.book_id, member_1, due_date=today_iso())
        self._create_loan(self.book_id, member_2, due_date=today_iso())

        status, data = self.request("/loans", {"page": 1, "per_page": 1})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(len(data["items"]), 1)

    def test_loans_list_filter_member(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        member_1 = self._create_member("Alice")
        member_2 = self._create_member("Bob")

        self._create_loan(self.book_id, member_1, due_date=today_iso())
        self._create_loan(self.book_id, member_2, due_date=today_iso())

        status, data = self.request("/loans", {"member_id": str(member_1)})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["member_id"], member_1)

    def test_loans_list_filter_book(self) -> None:
        book_1 = self._create_book("Dune", "Frank Herbert")
        book_2 = self._create_book("Neuromancer", "William Gibson")
        member_1 = self._create_member("Alice")
        member_2 = self._create_member("Bob")

        self._create_loan(book_1, member_1, due_date=today_iso())
        self._create_loan(book_2, member_2, due_date=today_iso())

        status, data = self.request("/loans", {"book_id": str(book_1)})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["book_id"], book_1)

    def test_loans_list_invalid_member_filter(self) -> None:
        status, data = self.request("/loans", {"member_id": "abc"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_list_invalid_status(self) -> None:
        status, data = self.request("/loans", {"status": "bad"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_valid_with_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")

        future_date = (datetime.now() + timedelta(days=30)).date().isoformat()
        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": future_date},
        )
        self.assertEqual(status, 201)
        self.assertIsNotNone(data)
        self.assertEqual(data["due_date"], future_date)
        self.assertIsNone(data["returned_at"])

    def test_loans_create_valid_default_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")

        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id},
        )
        self.assertEqual(status, 201)
        self.assertIsNotNone(data)
        self.assertIsNotNone(data["due_date"])

    def test_loans_create_missing_member_id(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request("POST", "/loans", {"book_id": self.book_id})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_missing_book_id(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("POST", "/loans", {"member_id": self.member_id})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_invalid_member_id(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request("POST", "/loans", {"book_id": self.book_id, "member_id": "abc"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_invalid_book_id(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("POST", "/loans", {"book_id": -1, "member_id": self.member_id})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_member_not_found(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")

        status, data = self.request("POST", "/loans", {"book_id": self.book_id, "member_id": 999999})
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_loans_create_book_not_found(self) -> None:
        self.member_id = self._create_member("Alice")

        status, data = self.request("POST", "/loans", {"book_id": 999999, "member_id": self.member_id})
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_loans_create_invalid_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")

        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": "not-a-date"},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_past_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")

        past_date = (datetime.now() - timedelta(days=1)).date().isoformat()
        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": past_date},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_create_exceeds_member_limit(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")

        self._create_loan(self.book_id, self.member_id, due_date=today_iso())
        self._create_loan(self.book_id, self.member_id, due_date=today_iso())
        self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": today_iso()},
        )
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_loans_create_book_already_borrowed(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        member_1 = self._create_member("Alice")
        member_2 = self._create_member("Bob")

        self._create_loan(self.book_id, member_1, due_date=today_iso())

        status, data = self.request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": member_2, "due_date": today_iso()},
        )
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_loans_get_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["book_id"], self.book_id)
        self.assertEqual(data["member_id"], self.member_id)
        self.assertEqual(data["due_date"], today_iso())

    def test_loans_get_not_found(self) -> None:
        status, data = self.request("GET", "/loans/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_loans_update_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        future_date = (datetime.now() + timedelta(days=30)).date().isoformat()
        status, data = self.request("PUT", f"/loans/{loan_id}", {"due_date": future_date})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertEqual(data["due_date"], future_date)

    def test_loans_update_missing_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("PUT", f"/loans/{loan_id}", {})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_update_invalid_due_date(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("PUT", f"/loans/{loan_id}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_loans_update_returned_loan(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)

        future_date = (datetime.now() + timedelta(days=30)).date().isoformat()
        status, data = self.request("PUT", f"/loans/{loan_id}", {"due_date": future_date})
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_loans_update_not_found(self) -> None:
        status, data = self.request("PUT", "/loans/999999", {"due_date": today_iso()})
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_loans_delete_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 204)
        self.assertIsNone(data)

        status, data = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_loans_delete_not_found(self) -> None:
        status, data = self.request("DELETE", "/loans/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_loans_return_valid(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        status, data = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(data)
        self.assertIsNotNone(data["returned_at"])

    def test_loans_return_already_returned(self) -> None:
        self.book_id = self._create_book("Dune", "Frank Herbert")
        self.member_id = self._create_member("Alice")
        loan_id = self._create_loan(self.book_id, self.member_id, due_date=today_iso())

        self.request("POST", f"/loans/{loan_id}/return")
        status, data = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_loans_return_not_found(self) -> None:
        status, data = self.request("POST", "/loans/999999/return")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_unknown_endpoint_returns_404(self) -> None:
        status, data = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
