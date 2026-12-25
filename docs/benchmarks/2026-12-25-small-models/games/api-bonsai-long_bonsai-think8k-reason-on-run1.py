"""Library REST API: books, members, loans. Standard library only."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional, Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

MAX_ACTIVE_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
DEFAULT_PER_PAGE: int = 10
MAX_PER_PAGE: int = 100

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    returned_at TEXT,
    CONSTRAINT active_unique_book UNIQUE (book_id, member_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_loans_active
    ON loans(book_id, member_id) WHERE returned_at IS NULL;
"""


def now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a new SQLite connection with row access by column name."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    """Create the schema (idempotent)."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def parse_page(raw: Optional[str]) -> Optional[int]:
    """Parse a 1-based page number or return None if invalid."""
    if raw is None:
        return DEFAULT_PER_PAGE
    try:
        page = int(raw)
    except ValueError:
        return None
    return page if page >= 1 else None


def parse_per_page(raw: Optional[str]) -> Optional[int]:
    """Parse the page size or return None if invalid."""
    if raw is None:
        return DEFAULT_PER_PAGE
    try:
        size = int(raw)
    except ValueError:
        return None
    return size if 1 <= size <= MAX_PER_PAGE else None


class LibraryHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the library API."""

    server: "LibraryHTTPServer"

    # ------------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------------ #

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json_body(self) -> Optional[dict[str, Any]]:
        """Read and parse the JSON request body; None if invalid."""
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            return None
        raw = self.rfile.read(length) if length > 0 else b""
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return body if isinstance(body, dict) else None

    # ------------------------------------------------------------------ #
    # dispatch
    # ------------------------------------------------------------------ #

    def do_GET(self) -> None:
        self._route("GET")

    def do_POST(self) -> None:
        self._route("POST")

    def do_PUT(self) -> None:
        self._route("PUT")

    def do_DELETE(self) -> None:
        self._route("DELETE")

    def _route(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            parts = [p for p in parsed.path.split("/") if p]
            query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            if not parts:
                self._send_json(200, {"service": "library-api"})
                return
            resource = parts[0]
            if resource not in ("books", "members", "loans"):
                self._send_error(404, f"Unknown resource: {resource}")
                return
            if len(parts) == 1:
                self._handle_collection(method, resource, query)
            elif len(parts) == 2:
                self._handle_item(method, resource, parts[1], query)
            elif len(parts) == 3 and resource == "loans":
                self._handle_loan_action(method, parts[1], parts[2], query)
            else:
                self._send_error(404, "Unknown route")
        except sqlite3.Error:
            self._send_error(500, "Internal server error")
        except Exception:  # noqa: BLE001 - catch-all so the server stays up
            self._send_error(500, "Internal server error")

    def _handle_collection(
        self, method: str, resource: str, query: dict[str, str]
    ) -> None:
        if method == "GET":
            self._list_resource(resource, query)
        elif method == "POST":
            self._create_resource(resource)
        else:
            self._send_error(405, f"Method {method} not allowed")

    def _handle_item(
        self, method: str, resource: str, item_id: str, query: dict[str, str]
    ) -> None:
        if not item_id.isdigit() or int(item_id) < 1:
            self._send_error(400, "Item id must be a positive integer")
            return
        if method == "GET":
            self._get_item(resource, int(item_id))
        elif method == "PUT":
            self._update_item(resource, int(item_id))
        elif method == "DELETE":
            self._delete_item(resource, int(item_id))
        else:
            self._send_error(405, f"Method {method} not allowed")

    def _handle_loan_action(
        self, method: str, loan_id: str, action: str, query: dict[str, str]
    ) -> None:
        if not loan_id.isdigit() or int(loan_id) < 1:
            self._send_error(400, "Loan id must be a positive integer")
            return
        if action == "return":
            if method == "POST":
                self._return_loan(int(loan_id))
            else:
                self._send_error(405, f"Method {method} not allowed")
        else:
            self._send_error(404, f"Unknown loan action: {action}")

    # ------------------------------------------------------------------ #
    # listing
    # ------------------------------------------------------------------ #

    def _list_resource(self, resource: str, query: dict[str, str]) -> None:
        page = parse_page(query.get("page"))
        per_page = parse_per_page(query.get("per_page"))
        if page is None or per_page is None:
            self._send_error(400, "Invalid 'page' or 'per_page' parameter")
            return
        conn = get_connection(self.db_path)
        try:
            if resource == "books":
                total, items = self._list_books(conn, page, per_page, query.get("q"))
            elif resource == "members":
                total, items = self._list_members(conn, page, per_page, query.get("q"))
            else:
                total, items = self._list_loans(conn, page, per_page)
        finally:
            conn.close()
        self._send_json(
            200,
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": max(1, (total + per_page - 1) // per_page) if total else 0,
            },
        )

    def _list_books(
        self,
        conn: sqlite3.Connection,
        page: int,
        per_page: int,
        q: Optional[str],
    ) -> tuple[int, list[dict[str, Any]]]:
        offset = (page - 1) * per_page
        if q is not None:
            like = f"%{q}%"
            total = conn.execute(
                "SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?",
                (like, like),
            ).fetchone()[0]
            rows = conn.execute(
                """
                SELECT * FROM books
                WHERE title LIKE ? OR author LIKE ?
                ORDER BY id LIMIT ? OFFSET ?
                """,
                (like, like, per_page, offset),
            ).fetchall()
        else:
            total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            rows = conn.execute(
                "SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?",
                (per_page, offset),
            ).fetchall()
        return int(total), [dict(r) for r in rows]

    def _list_members(
        self,
        conn: sqlite3.Connection,
        page: int,
        per_page: int,
        q: Optional[str],
    ) -> tuple[int, list[dict[str, Any]]]:
        offset = (page - 1) * per_page
        if q is not None:
            like = f"%{q}%"
            total = conn.execute(
                "SELECT COUNT(*) FROM members WHERE name LIKE ?", (like,)
            ).fetchone()[0]
            rows = conn.execute(
                "SELECT * FROM members WHERE name LIKE ? ORDER BY id LIMIT ? OFFSET ?",
                (like, per_page, offset),
            ).fetchall()
        else:
            total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            rows = conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
                (per_page, offset),
            ).fetchall()
        return int(total), [dict(r) for r in rows]

    def _list_loans(
        self, conn: sqlite3.Connection, page: int, per_page: int
    ) -> tuple[int, list[dict[str, Any]]]:
        offset = (page - 1) * per_page
        total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        rows = conn.execute(
            """
            SELECT l.id, l.book_id, l.member_id, l.borrowed_at, l.due_at,
                   l.returned_at, b.title, b.author, m.name AS member_name
            FROM loans l
            JOIN books b ON b.id = l.book_id
            JOIN members m ON m.id = l.member_id
            ORDER BY l.id LIMIT ? OFFSET ?
            """,
            (per_page, offset),
        ).fetchall()
        return int(total), [dict(r) for r in rows]

    # ------------------------------------------------------------------ #
    # item reads
    # ------------------------------------------------------------------ #

    def _get_item(self, resource: str, item_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            if resource == "books":
                row = conn.execute(
                    "SELECT * FROM books WHERE id = ?", (item_id,)
                ).fetchone()
                if row is None:
                    self._send_error(404, "Book not found")
                    return
                available = (
                    conn.execute(
                        "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                        (item_id,),
                    ).fetchone()[0]
                    == 0
                )
                payload: dict[str, Any] = dict(row)
                payload["available"] = available
            elif resource == "members":
                row = conn.execute(
                    "SELECT * FROM members WHERE id = ?", (item_id,)
                ).fetchone()
                if row is None:
                    self._send_error(404, "Member not found")
                    return
                active = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                    (item_id,),
                ).fetchone()[0]
                payload = dict(row)
                payload["active_loans"] = int(active)
            else:
                row = self._fetch_loan_with_details(conn, item_id)
                if row is None:
                    self._send_error(404, "Loan not found")
                    return
                payload = dict(row)
        finally:
            conn.close()
        self._send_json(200, payload)

    def _fetch_loan_with_details(
        self, conn: sqlite3.Connection, loan_id: int
    ) -> Optional[sqlite3.Row]:
        return conn.execute(
            """
            SELECT l.id, l.book_id, l.member_id, l.borrowed_at, l.due_at,
                   l.returned_at, b.title, b.author, m.name AS member_name
            FROM loans l
            JOIN books b ON b.id = l.book_id
            JOIN members m ON m.id = l.member_id
            WHERE l.id = ?
            """,
            (loan_id,),
        ).fetchone()

    # ------------------------------------------------------------------ #
    # create
    # ------------------------------------------------------------------ #

    def _create_resource(self, resource: str) -> None:
        body = self._read_json_body()
        if body is None:
            self._send_error(400, "Request body must be a valid JSON object")
            return
        if resource == "books":
            self._create_book(body)
        elif resource == "members":
            self._create_member(body)
        else:
            self._create_loan(body)

    def _create_book(self, body: dict[str, Any]) -> None:
        title = body.get("title")
        author = body.get("author")
        isbn = body.get("isbn")
        if not isinstance(title, str) or not title.strip():
            self._send_error(400, "Field 'title' is required and must be a non-empty string")
            return
        if not isinstance(author, str) or not author.strip():
            self._send_error(400, "Field 'author' is required and must be a non-empty string")
            return
        if isbn is not None and not isinstance(isbn, str):
            self._send_error(400, "Field 'isbn' must be a string")
            return
        conn = get_connection(self.db_path)
        try:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO books (title, author, isbn, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        title.strip(),
                        author.strip(),
                        isbn.strip() if isbn is not None else None,
                        now_iso(),
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this isbn already exists")
                return
            row = conn.execute(
                "SELECT * FROM books WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        finally:
            conn.close()
        self._send_json(201, dict(row))

    def _create_member(self, body: dict[str, Any]) -> None:
        name = body.get("name")
        email = body.get("email")
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, "Field 'name' is required and must be a non-empty string")
            return
        if not isinstance(email, str) or not email.strip():
            self._send_error(400, "Field 'email' is required and must be a non-empty string")
            return
        if "@" not in email or "." not in email.split("@")[-1]:
            self._send_error(400, "Field 'email' looks invalid")
            return
        conn = get_connection(self.db_path)
        try:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO members (name, email, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (name.strip(), email.strip(), now_iso()),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        finally:
            conn.close()
        self._send_json(201, dict(row))

    def _create_loan(self, body: dict[str, Any]) -> None:
        book_id = body.get("book_id")
        member_id = body.get("member_id")
        due_date = body.get("due_date")
        if isinstance(book_id, bool) or not isinstance(book_id, int) or book_id < 1:
            self._send_error(400, "Field 'book_id' is required and must be a positive integer")
            return
        if isinstance(member_id, bool) or not isinstance(member_id, int) or member_id < 1:
            self._send_error(400, "Field 'member_id' is required and must be a positive integer")
            return
        if due_date is not None and not isinstance(due_date, str):
            self._send_error(400, "Field 'due_date' must be an ISO date string (YYYY-MM-DD)")
            return

        conn = get_connection(self.db_path)
        try:
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                self._send_error(404, "Book not found")
                return
            member = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if member is None:
                self._send_error(404, "Member not found")
                return

            active = conn.execute(
                """
                SELECT COUNT(*) FROM loans
                WHERE member_id = ? AND returned_at IS NULL
                """,
                (member_id,),
            ).fetchone()[0]
            if active >= MAX_ACTIVE_LOANS:
                self._send_error(
                    409,
                    f"Member already has {active} active loans (limit {MAX_ACTIVE_LOANS})",
                )
                return

            duplicate = conn.execute(
                """
                SELECT COUNT(*) FROM loans
                WHERE book_id = ? AND member_id = ? AND returned_at IS NULL
                """,
                (book_id, member_id),
            ).fetchone()[0]
            if duplicate:
                self._send_error(409, "Member already has this book borrowed")
                return

            if due_date is not None:
                try:
                    due = datetime.strptime(due_date, "%Y-%m-%d").date()
                except ValueError:
                    self._send_error(400, "Invalid due_date format, expected YYYY-MM-DD")
                    return
                if due < date.today():
                    self._send_error(400, "due_date must be today or in the future")
                    return
                due_iso = due.isoformat()
            else:
                due_iso = (date.today() + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()

            cur = conn.execute(
                """
                INSERT INTO loans (book_id, member_id, borrowed_at, due_at, returned_at)
                VALUES (?, ?, ?, ?, NULL)
                """,
                (book_id, member_id, now_iso(), due_iso, None),
            )
            conn.commit()
            row = self._fetch_loan_with_details(conn, cur.lastrowid)
        finally:
            conn.close()
        self._send_json(201, dict(row))

    # ------------------------------------------------------------------ #
    # update
    # ------------------------------------------------------------------ #

    def _update_item(self, resource: str, item_id: int) -> None:
        body = self._read_json_body()
        if body is None:
            self._send_error(400, "Request body must be a valid JSON object")
            return
        if resource == "books":
            self._update_book(item_id, body)
        elif resource == "members":
            self._update_member(item_id, body)
        else:
            self._update_loan(item_id, body)

    def _update_book(self, item_id: int, body: dict[str, Any]) -> None:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (item_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            title = body.get("title", row["title"])
            author = body.get("author", row["author"])
            isbn = body.get("isbn", row["isbn"])
            if not isinstance(title, str) or not title.strip():
                self._send_error(400, "Field 'title' must be a non-empty string")
                return
            if not isinstance(author, str) or not author.strip():
                self._send_error(400, "Field 'author' must be a non-empty string")
                return
            if isbn is not None and not isinstance(isbn, str):
                self._send_error(400, "Field 'isbn' must be a string")
                return
            try:
                conn.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ? WHERE id = ?",
                    (
                        title.strip(),
                        author.strip(),
                        isbn.strip() if isbn is not None else None,
                        item_id,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this isbn already exists")
                return
            row = conn.execute("SELECT * FROM books WHERE id = ?", (item_id,)).fetchone()
        finally:
            conn.close()
        self._send_json(200, dict(row))

    def _update_member(self, item_id: int, body: dict[str, Any]) -> None:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (item_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            name = body.get("name", row["name"])
            email = body.get("email", row["email"])
            if not isinstance(name, str) or not name.strip():
                self._send_error(400, "Field 'name' must be a non-empty string")
                return
            if not isinstance(email, str) or not email.strip():
                self._send_error(400, "Field 'email' must be a non-empty string")
                return
            if "@" not in email or "." not in email.split("@")[-1]:
                self._send_error(400, "Field 'email' looks invalid")
                return
            try:
                conn.execute(
                    "UPDATE members SET name = ?, email = ? WHERE id = ?",
                    (name.strip(), email.strip(), item_id),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            row = conn.execute("SELECT * FROM members WHERE id = ?", (item_id,)).fetchone()
        finally:
            conn.close()
        self._send_json(200, dict(row))

    def _update_loan(self, loan_id: int, body: dict[str, Any]) -> None:
        due_date = body.get("due_date")
        if due_date is None:
            self._send_error(400, "Field 'due_date' is required")
            return
        if not isinstance(due_date, str):
            self._send_error(400, "Field 'due_date' must be an ISO date string (YYYY-MM-DD)")
            return
        try:
            due = datetime.strptime(due_date, "%Y-%m-%d").date()
        except ValueError:
            self._send_error(400, "Invalid due_date format, expected YYYY-MM-DD")
            return
        if due < date.today():
            self._send_error(400, "due_date must be today or in the future")
            return
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self._send_error(409, "Loan is already returned")
                return
            conn.execute("UPDATE loans SET due_at = ? WHERE id = ?", (due.isoformat(), loan_id))
            conn.commit()
            row = self._fetch_loan_with_details(conn, loan_id)
        finally:
            conn.close()
        self._send_json(200, dict(row))

    # ------------------------------------------------------------------ #
    # delete / return
    # ------------------------------------------------------------------ #

    def _delete_item(self, resource: str, item_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            if resource == "books":
                row = conn.execute("SELECT * FROM books WHERE id = ?", (item_id,)).fetchone()
                if row is None:
                    self._send_error(404, "Book not found")
                    return
                active = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                    (item_id,),
                ).fetchone()[0]
                if active:
                    self._send_error(409, "Book is currently loaned out and cannot be deleted")
                    return
                conn.execute("DELETE FROM books WHERE id = ?", (item_id,))
                conn.commit()
            elif resource == "members":
                row = conn.execute(
                    "SELECT * FROM members WHERE id = ?", (item_id,)
                ).fetchone()
                if row is None:
                    self._send_error(404, "Member not found")
                    return
                active = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                    (item_id,),
                ).fetchone()[0]
                if active:
                    self._send_error(409, "Member has active loans and cannot be deleted")
                    return
                conn.execute("DELETE FROM members WHERE id = ?", (item_id,))
                conn.commit()
            else:
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id if (loan_id := item_id) else 0)).fetchone()
                if row is None:
                    self._send_error(404, "Loan not found")
                    return
                if row["returned_at"] is None:
                    self._send_error(409, "Only returned loans can be deleted; use POST /loans/{id}/return to return a loan")
                    return
                conn.execute("DELETE FROM loans WHERE id = ?", (item_id,))
                conn.commit()
        finally:
            conn.close()
        self._send_json(200, {"deleted": True, "id": item_id})

    def _return_loan(self, loan_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self._send_error(409, "Loan is already returned")
                return
            conn.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (now_iso(), loan_id))
            conn.commit()
            row = self._fetch_loan_with_details(conn, loan_id)
        finally:
            conn.close()
        self._send_json(200, dict(row))


class LibraryHTTPServer(ThreadingHTTPServer):
    """Threaded HTTP server for the library API. Binds to a free port."""

    db_path: str

    def __init__(self, db_path: str) -> None:
        super().__init__(("127.0.0.1", 0), LibraryHandler)
        self.db_path = db_path


def start_server(db_path: str) -> tuple[LibraryHTTPServer, int]:
    """Start the API on a free port; returns (server, port)."""
    server = LibraryHTTPServer(db_path)
    return server, server.server_address[1]


# ---------------------------------------------------------------------- #
# tests
# ---------------------------------------------------------------------- #


class LibraryAPITest(unittest.TestCase):
    """End-to-end tests against the live server on a free port."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp.name, "library.db")
        init_db(self.db_path)
        self.server, self.port = start_server(self.db_path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.port}"
        self.book_id: Optional[int] = None
        self.member_id: Optional[int] = None

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self._tmp.cleanup()

    # ------------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------------ #

    def _request(
        self, method: str, path: str, payload: Optional[dict[str, Any]] = None
    ) -> tuple[int, dict[str, Any]]:
        """Send an HTTP request and return (status, parsed JSON body)."""
        url = self.base + path
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw) if raw else {}
        except HTTPError as e:
            raw = e.read().decode("utf-8")
            return e.code, json.loads(raw) if raw else {}
        except URLError:
            self.fail(f"Could not reach server at {url}")

    def _create_book(
        self, title: str, author: str, isbn: Optional[str] = None
    ) -> int:
        status, body = self._request("POST", "/books", {"title": title, "author": author, "isbn": isbn})
        self.assertEqual(status, 201, body)
        return body["id"]

    def _create_member(self, name: str, email: str) -> int:
        status, body = self._request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201, body)
        return body["id"]

    def setUpSampleData(self) -> None:
        self.book_id = self._create_book("The Hobbit", "J.R.R. Tolkien", "9780547928227")
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Neuromancer", "William Gibson")
        self.member_id = self._create_member("Alice", "alice@example.com")
        self._create_member("Bob", "bob@example.com")

    # ------------------------------------------------------------------ #
    # books CRUD
    # ------------------------------------------------------------------ #

    def test_create_book_valid(self) -> None:
        status, body = self._request(
            "POST", "/books", {"title": "Dune", "author": "Frank Herbert"}
        )
        self.assertEqual(status, 201)
        self.assertIn("id", body)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")

    def test_create_book_missing_title(self) -> None:
        status, body = self._request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_missing_author(self) -> None:
        status, body = self._request("POST", "/books", {"title": "X"})
        self.assertEqual(status, 400)

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book("A", "A", "123")
        status, body = self._request("POST", "/books", {"title": "B", "author": "B", "isbn": "123"})
        self.assertEqual(status, 409)

    def test_create_book_bad_json(self) -> None:
        status, body = self._request("POST", "/books", None)
        self.assertEqual(status, 400)

    def test_get_book(self) -> None:
        self.setUpSampleData()
        status, body = self._request(f"/books/{self.book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Hobbit")
        self.assertTrue(body["available"])

    def test_get_book_not_found(self) -> None:
        status, body = self._request("/books/99999")
        self.assertEqual(status, 404)

    def test_update_book(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "PUT", f"/books/{self.book_id}", {"title": "The Hobbit (New Edition)"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Hobbit (New Edition)")
        self.assertEqual(body["author"], "J.R.R. Tolkien")

    def test_update_book_missing_fields(self) -> None:
        self.setUpSampleData()
        status, body = self._request("PUT", f"/books/{self.book_id}", {"title": ""})
        self.assertEqual(status, 400)

    def test_update_book_not_found(self) -> None:
        status, body = self._request("PUT", "/books/99999", {"title": "X"})
        self.assertEqual(status, 404)

    def test_delete_book(self) -> None:
        self.setUpSampleData()
        status, body = self._request("DELETE", f"/books/{self.book_id}")
        self.assertEqual(status, 200)
        self.assertTrue(body["deleted"])
        status, _ = self._request(f"/books/{self.book_id}")
        self.assertEqual(status, 404)

    def test_delete_book_loaned(self) -> None:
        self.setUpSampleData()
        self._request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id},
        )
        status, body = self._request("DELETE", f"/books/{self.book_id}")
        self.assertEqual(status, 409)

    def test_delete_book_not_found(self) -> None:
        status, _ = self._request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_list_books_paging(self) -> None:
        self.setUpSampleData()
        for _ in range(10):
            self._create_book(f"Book {_}", "Author")
        status, body = self._request("/books?page=1&per_page=5")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 5)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["per_page"], 5)
        self.assertEqual(body["total"], 13)
        self.assertEqual(body["pages"], 3)
        status, body = self._request("/books?page=3&per_page=5")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 3)
        status, body = self._request("/books?page=4&per_page=5")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 0)

    def test_list_books_bad_paging(self) -> None:
        status, _ = self._request("/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("/books?page=abc")
        self.assertEqual(status, 400)
        status, _ = self._request("/books?per_page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("/books?per_page=999")
        self.assertEqual(status, 400)

    def test_list_books_search(self) -> None:
        self.setUpSampleData()
        status, body = self._request("/books?q=hobbit")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["title"], "The Hobbit")
        status, body = self._request("/books?q=Tolkien")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        status, body = self._request("/books?q=Frank")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["title"], "Dune")
        status, body = self._request("/books?q=nonexistent")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 0)

    def test_books_wrong_method(self) -> None:
        self.setUpSampleData()
        status, _ = self._request("POST", "/books")
        self.assertEqual(status, 201)
        status, _ = self._request("PATCH", "/books")
        self.assertEqual(status, 405)
        status, _ = self._request("PATCH", f"/books/{self.book_id}")
        self.assertEqual(status, 405)

    def test_unknown_route(self) -> None:
        status, _ = self._request("GET", "/nonexistent")
        self.assertEqual(status, 404)

    def test_invalid_id(self) -> None:
        status, _ = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books/0")
        self.assertEqual(status, 400)

    # ------------------------------------------------------------------ #
    # members CRUD
    # ------------------------------------------------------------------ #

    def test_create_member_valid(self) -> None:
        status, body = self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Alice")

    def test_create_member_missing_email(self) -> None:
        status, _ = self._request("POST", "/members", {"name": "Alice"})
        self.assertEqual(status, 400)

    def test_create_member_bad_email(self) -> None:
        status, _ = self._request("POST", "/members", {"name": "A", "email": "no-at-sign"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self._create_member("A", "a@example.com")
        status, _ = self._request("POST", "/members", {"name": "B", "email": "a@example.com"})
        self.assertEqual(status, 409)

    def test_get_member(self) -> None:
        self.setUpSampleData()
        status, body = self._request(f"/members/{self.member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice")
        self.assertEqual(body["active_loans"], 0)

    def test_get_member_not_found(self) -> None:
        status, _ = self._request("/members/99999")
        self.assertEqual(status, 404)

    def test_update_member(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "PUT", f"/members/{self.member_id}", {"name": "Alicia"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alicia")
        self.assertEqual(body["email"], "alice@example.com")

    def test_update_member_conflict_email(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "PUT", f"/members/{self.member_id}", {"email": "bob@example.com"}
        )
        self.assertEqual(status, 409)

    def test_delete_member(self) -> None:
        self.setUpSampleData()
        status, body = self._request("DELETE", f"/members/{self.member_id}")
        self.assertEqual(status, 200)
        status, _ = self._request(f"/members/{self.member_id}")
        self.assertEqual(status, 404)

    def test_delete_member_with_active_loans(self) -> None:
        self.setUpSampleData()
        self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        status, _ = self._request("DELETE", f"/members/{self.member_id}")
        self.assertEqual(status, 409)

    def test_list_members_paging_and_search(self) -> None:
        self.setUpSampleData()
        for i in range(5):
            self._create_member(f"Member {i}", f"m{i}@example.com")
        status, body = self._request("/members?page=1&per_page=3")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(body["total"], 7)
        status, body = self._request("/members?q=Alice")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["name"], "Alice")

    # ------------------------------------------------------------------ #
    # loans
    # ------------------------------------------------------------------ #

    def test_borrow_book(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["book_id"], self.book_id)
        self.assertEqual(body["member_id"], self.member_id)
        self.assertIsNotNone(body["due_at"])
        self.assertIsNone(body["returned_at"])
        self.assertEqual(body["title"], "The Hobbit")
        self.assertEqual(body["member_name"], "Alice")

    def test_borrow_default_due_date(self) -> None:
        self.setUpSampleData()
        _, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        due = datetime.strptime(body["due_at"], "%Y-%m-%d").date()
        self.assertEqual(due, date.today() + timedelta(days=DEFAULT_LOAN_DAYS))

    def test_borrow_custom_due_date(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": "2099-01-01"},
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["due_at"], "2099-01-01")

    def test_borrow_invalid_due_date(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": "2025-13-45"},
        )
        self.assertEqual(status, 400)

    def test_borrow_past_due_date(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "POST",
            "/loans",
            {"book_id": self.book_id, "member_id": self.member_id, "due_date": "1999-01-01"},
        )
        self.assertEqual(status, 400)

    def test_borrow_missing_fields(self) -> None:
        self.setUpSampleData()
        status, _ = self._request("POST", "/loans", {"book_id": self.book_id})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/loans", {"member_id": self.member_id})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/loans", {})
        self.assertEqual(status, 400)

    def test_borrow_non_integer_id(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "POST", "/loans", {"book_id": "abc", "member_id": self.member_id}
        )
        self.assertEqual(status, 400)

    def test_borrow_nonexistent_book(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "POST", "/loans", {"book_id": 99999, "member_id": self.member_id}
        )
        self.assertEqual(status, 404)

    def test_borrow_nonexistent_member(self) -> None:
        self.setUpSampleData()
        status, _ = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": 99999}
        )
        self.assertEqual(status, 404)

    def test_borrow_duplicate(self) -> None:
        self.setUpSampleData()
        self._request("POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id})
        status, _ = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        self.assertEqual(status, 409)

    def test_borrow_loan_limit(self) -> None:
        self.setUpSampleData()
        book2 = self._create_book("B2", "A2")
        book3 = self._create_book("B3", "A3")
        self._request("POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id})
        self._request("POST", "/loans", {"book_id": book2, "member_id": self.member_id})
        self._request("POST", "/loans", {"book_id": book3, "member_id": self.member_id})
        book4 = self._create_book("B4", "A4")
        status, _ = self._request("POST", "/loans", {"book_id": book4, "member_id": self.member_id})
        self.assertEqual(status, 409)

    def test_return_loan(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        status, body = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(body["returned_at"])
        # freed slot
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        self.assertEqual(status, 201)

    def test_return_loan_twice(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        self._request("POST", f"/loans/{loan_id}/return")
        status, _ = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)

    def test_return_loan_not_found(self) -> None:
        status, _ = self._request("POST", "/loans/99999/return")
        self.assertEqual(status, 404)

    def test_get_loan(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        status, body = self._request(f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Hobbit")
        self.assertEqual(body["member_name"], "Alice")

    def test_get_loan_not_found(self) -> None:
        status, _ = self._request("/loans/99999")
        self.assertEqual(status, 404)

    def test_update_loan_due_date(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        status, body = self._request("PUT", f"/loans/{loan_id}", {"due_date": "2099-06-01"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_at"], "2099-06-01")

    def test_update_loan_invalid(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        status, _ = self._request("PUT", f"/loans/{loan_id}", {})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", f"/loans/{loan_id}", {"due_date": "bad"})
        self.assertEqual(status, 400)

    def test_update_loan_returned(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        self._request("POST", f"/loans/{loan_id}/return")
        status, _ = self._request("PUT", f"/loans/{loan_id}", {"due_date": "2099-06-01"})
        self.assertEqual(status, 409)

    def test_delete_loan_active(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        status, _ = self._request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 409)

    def test_delete_loan_returned(self) -> None:
        self.setUpSampleData()
        status, body = self._request(
            "POST", "/loans", {"book_id": self.book_id, "member_id": self.member_id}
        )
        loan_id = body["id"]
        self._request("POST", f"/loans/{loan_id}/return")
        status, _ = self._request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        status, _ = self._request(f"/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_list_loans_paging(self) -> None:
        self.setUpSampleData()
        for i in range(6):
            self._request(
                "POST",
                "/loans",
                {"book_id": self.book_id + i, "member_id": self.member_id},
            )
        status, body = self._request("/loans?page=1&per_page=4")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 4)
        self.assertEqual(body["total"], 6)

    def test_root(self) -> None:
        status, body = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body["service"], "library-api")

    def test_invalid_json_body(self) -> None:
        status, body = self._request("POST", "/members", None)
        self.assertEqual(status, 400)
        self.assertIn("error", body)


def main() -> None:
    unittest.main(verbosity=2)


if __name__ == "__main__":
    main()
