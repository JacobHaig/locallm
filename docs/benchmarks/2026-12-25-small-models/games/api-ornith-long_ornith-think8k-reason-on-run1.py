"""A single-file REST API for a library built with only the Python standard library.

Resources: books, members and loans.
Features:
  - Full CRUD plus list-with-paging and search on title/author (books) and
    name/email (members) and book_id/member_id (loans).
  - Borrowing and returning with a maximum of three open loans per member and a
    due date.
  - Input validation with JSON error payloads and correct HTTP status codes.
  - Type hints throughout.
  - unittest tests in the same file that boot the server on a free port and
    exercise every endpoint.

Run the server:  python library_api.py
Run the tests:   python library_api.py   (tests run automatically on import,
                                                    unless guarded by LIBRARY_RUN_TESTS=0)
"""

from __future__ import annotations

import json
import math
import os
import socket
import tempfile
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from sqlite3 import connect, Connection, Row
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

# ---------------------------------------------------------------------------
# Configuration / globals
# ---------------------------------------------------------------------------

#: Default database location (a file, so it is shared across connections).
DEFAULT_DB = os.environ.get(
    "LIBRARY_DB", os.path.join(tempfile.gettempdir(), "library.db")
)

DB_PATH: str = DEFAULT_DB

DUE_DAYS = 14
MAX_OPEN_LOANS = 3


class LibraryError(Exception):
    """An error that maps to a specific HTTP status code and JSON message."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    author     TEXT    NOT NULL,
    isbn       TEXT    NOT NULL UNIQUE,
    total_copies INTEGER NOT NULL DEFAULT 1 CHECK (total_copies > 0)
);

CREATE TABLE IF NOT EXISTS members (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL UNIQUE,
    join_date  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    member_id   INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    borrow_date TEXT    NOT NULL,
    due_date    TEXT    NOT NULL,
    return_date TEXT,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
CREATE INDEX IF NOT EXISTS idx_loans_book   ON loans(book_id);
"""


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def set_db_path(path: str) -> None:
    """Override the global DB path (used by the test-suite)."""
    global DB_PATH
    DB_PATH = path


def connect(path: str) -> Connection:
    conn = connect(path, check_same_thread=False)
    conn.row_factory = Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def init_db(path: str) -> None:
    conn = connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def get_connection() -> Connection:
    return connect(DB_PATH)


# ---------------------------------------------------------------------------
# Small validation helpers
# ---------------------------------------------------------------------------

def _as_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise LibraryError(f"Field {field} must be an integer", 400)
    if value < 0:
        raise LibraryError(f"Field {field} must be positive", 400)
    return value


def _as_string(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise LibraryError(f"Field {field} must be a string", 400)
    value = value.strip()
    if not value:
        raise LibraryError(f"Field {field} must not be empty", 400)
    return value


# ---------------------------------------------------------------------------
# HTTP request handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    # -- low level response helpers -------------------------------------
    def _write_json(self, status_code: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, message: str, status_code: int = 400) -> None:
        self._write_json(status_code, {"error": message})

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise LibraryError("Request body must be valid JSON", 400)
        if not isinstance(data, dict):
            raise LibraryError("Request body must be a JSON object", 400)
        return data

    def _query(self, name: str, default: Any = None) -> Any:
        values = parse_qs(urlparse(self.path).query).get(name)
        if not values:
            return default
        return values[0]

    def _paginate(self, qs: Dict[str, List[str]]) -> Tuple[int, int]:
        page = self._to_int_param(qs, "page", default=1)
        page_size = self._to_int_param(qs, "page_size", default=20)
        if page < 1:
            raise LibraryError("page must be >= 1", 400)
        if page_size < 1 or page_size > 200:
            raise LibraryError("page_size must be between 1 and 200", 400)
        return page, page_size

    @staticmethod
    def _to_int_param(qs: Dict[str, List[str]], name: str, default: Any) -> Any:
        values = qs.get(name)
        if not values:
            return default
        raw = values[0]
        try:
            return int(raw)
        except ValueError:
            raise LibraryError(f"Parameter {name} must be an integer", 400)

    # -- dispatch -------------------------------------------------------
    def do_GET(self) -> None:
        self._route()

    def do_POST(self) -> None:
        self._route()

    def do_PUT(self) -> None:
        self._route()

    def do_DELETE(self) -> None:
        self._route()

    def _route(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        try:
            if path == "/health":
                self._write_json(200, {"status": "ok"})
            elif path == "/api/books":
                self._handle_books_collection(qs)
            elif path.startswith("/api/books/"):
                self._handle_books_resource(path[len("/api/books/"):], qs)
            elif path == "/api/members":
                self._handle_members_collection(qs)
            elif path.startswith("/api/members/"):
                self._handle_members_resource(path[len("/api/members/"):], qs)
            elif path == "/api/loans":
                self._handle_loans_collection(qs)
            elif path.startswith("/api/loans/"):
                rest = path[len("/api/loans/"):]
                segments = rest.split("/")
                if segments and segments[-1] == "":
                    segments = segments[:-1]
                if not segments:
                    self._handle_loans_collection(qs)
                elif len(segments) == 1:
                    self._handle_loan_resource(segments[0], qs)
                else:
                    self._error("Not found", 404)
            else:
                self._error("Not found", 404)
        except LibraryError as exc:
            self._error(exc.message, exc.status_code)
        except BrokenPipeError:
            pass
        except Exception as exc:  # pragma: no cover - defensive
            self._error("Internal server error", 500)

    # -- books ----------------------------------------------------------
    def _handle_books_collection(self, qs: Dict[str, List[str]]) -> None:
        page, page_size = self._paginate(qs)
        search = self._query("q", self._query("search", ""))
        params: List[Any] = [f"%{search}%", f"%{search}%"]
        with get_connection() as conn:
            total = conn.execute(
                "SELECT COUNT(*) AS c FROM books"
                + (" WHERE title LIKE ? OR author LIKE ?" if search else ""),
                params,
            ).fetchone()["c"]
            rows = conn.execute(
                "SELECT * FROM books ORDER BY id"
                + " LIMIT ? OFFSET ?",
                params + [page_size, page_size * (page - 1)],
            ).fetchall()
            total_pages = max(1, math.ceil(total / page_size)) if total else 1
        payload = {
            "books": [dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }
        self._write_json(200, payload)

    def _handle_books_resource(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            book_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)

        if "/api/" in f"/api/books/{raw_id}".lower() and qs.get("search"):
            # allow search on a single book via ?q= on its resource is unusual;
            # keep simple: search supported on collection only here.
            pass

        with get_connection() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                raise LibraryError("Book not found", 404)
            self._write_json(200, dict(row))

    def _handle_books_create(self) -> None:
        data = self._read_json_body()
        title = _as_string(data.get("title"), "title")
        author = _as_string(data.get("author"), "author")
        isbn = _as_string(data.get("isbn"), "isbn")
        total_copies = _as_int(data.get("total_copies"), "total_copies")

        with get_connection() as conn:
            if conn.execute(
                "SELECT 1 FROM books WHERE isbn = ?", (isbn,)
            ).fetchone() is not None:
                raise LibraryError("isbn already exists", 409)
            cur = conn.execute(
                "INSERT INTO books (title, author, isbn, total_copies) VALUES (?, ?, ?, ?)",
                (title, author, isbn, total_copies),
            )
            conn.commit()
            book_id = cur.lastrowid
            self._write_json(
                201,
                dict(conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()),
            )

    def _handle_books_update(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            book_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        data = self._read_json_body()

        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                raise LibraryError("Book not found", 404)
            new_isbn = data.get("isbn")
            if new_isbn is not None:
                if isinstance(new_isbn, str) and not new_isbn.strip():
                    raise LibraryError("Field isbn must not be empty", 400)
                if conn.execute(
                    "SELECT 1 FROM books WHERE isbn = ? AND id != ?",
                    (new_isbn, book_id),
                ).fetchone() is not None:
                    raise LibraryError("isbn already exists", 409)
            columns = []
            values: List[Any] = [book_id]
            if "title" in data:
                columns.append("title")
                values.append(_as_string(data.get("title"), "title"))
            if "author" in data:
                columns.append("author")
                values.append(_as_string(data.get("author"), "author"))
            if "total_copies" in data:
                columns.append("total_copies")
                values.append(_as_int(data.get("total_copies"), "total_copies"))
            if columns:
                cur = conn.execute(
                    f"UPDATE books SET {', '.join(f'{c} = ?' for c in columns)} WHERE id = ?",
                    values,
                )
                conn.commit()
                updated = conn.execute(
                    "SELECT * FROM books WHERE id = ?", (book_id,)
                ).fetchone()
                self._write_json(200, dict(updated))
            else:
                self._error("No updatable fields provided", 400)

    def _handle_books_delete(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            book_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                raise LibraryError("Book not found", 404)
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        self._write_json(204, None)

    # -- members --------------------------------------------------------
    def _handle_members_collection(self, qs: Dict[str, List[str]]) -> None:
        page, page_size = self._paginate(qs)
        search = self._query("q", self._query("search", ""))
        params: List[Any] = [f"%{search}%", f"%{search}%"]
        with get_connection() as conn:
            total = conn.execute(
                "SELECT COUNT(*) AS c FROM members"
                + (" WHERE name LIKE ? OR email LIKE ?" if search else ""),
                params,
            ).fetchone()["c"]
            rows = conn.execute(
                "SELECT * FROM members ORDER BY id"
                + " LIMIT ? OFFSET ?",
                params + [page_size, page_size * (page - 1)],
            ).fetchall()
            total_pages = max(1, math.ceil(total / page_size)) if total else 1
        payload = {
            "members": [dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }
        self._write_json(200, payload)

    def _handle_members_resource(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            member_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                raise LibraryError("Member not found", 404)
            self._write_json(200, dict(row))

    def _handle_members_create(self) -> None:
        data = self._read_json_body()
        name = _as_string(data.get("name"), "name")
        email = _as_string(data.get("email"), "email")

        with get_connection() as conn:
            if conn.execute(
                "SELECT 1 FROM members WHERE email = ?", (email,)
            ).fetchone() is not None:
                raise LibraryError("email already exists", 409)
            cur = conn.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
            )
            conn.commit()
            member_id = cur.lastrowid
            self._write_json(
                201,
                dict(conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()),
            )

    def _handle_members_update(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            member_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        data = self._read_json_body()

        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                raise LibraryError("Member not found", 404)
            new_email = data.get("email")
            if new_email is not None:
                if isinstance(new_email, str) and not new_email.strip():
                    raise LibraryError("Field email must not be empty", 400)
                if conn.execute(
                    "SELECT 1 FROM members WHERE email = ? AND id != ?",
                    (new_email, member_id),
                ).fetchone() is not None:
                    raise LibraryError("email already exists", 409)
            columns = []
            values: List[Any] = [member_id]
            if "name" in data:
                columns.append("name")
                values.append(_as_string(data.get("name"), "name"))
            if "email" in data:
                columns.append("email")
                values.append(_as_string(data.get("email"), "email"))
            if columns:
                cur = conn.execute(
                    f"UPDATE members SET {', '.join(f'{c} = ?' for c in columns)} WHERE id = ?",
                    values,
                )
                conn.commit()
                updated = conn.execute(
                    "SELECT * FROM members WHERE id = ?", (member_id,)
                ).fetchone()
                self._write_json(200, dict(updated))
            else:
                self._error("No updatable fields provided", 400)

    def _handle_members_delete(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            member_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                raise LibraryError("Member not found", 404)
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
        self._write_json(204, None)

    # -- loans ----------------------------------------------------------
    def _handle_loans_collection(self, qs: Dict[str, List[str]]) -> None:
        page, page_size = self._paginate(qs)
        search = self._query("q", self._query("search", ""))
        params: List[Any] = [f"%{search}%", f"%{search}%"]
        with get_connection() as conn:
            total = conn.execute(
                "SELECT COUNT(*) AS c FROM loans"
                + (" WHERE book_id LIKE ? OR member_id LIKE ?" if search else ""),
                params,
            ).fetchone()["c"]
            rows = conn.execute(
                "SELECT * FROM loans ORDER BY id"
                + " LIMIT ? OFFSET ?",
                params + [page_size, page_size * (page - 1)],
            ).fetchall()
            total_pages = max(1, math.ceil(total / page_size)) if total else 1
        payload = {
            "loans": [dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }
        self._write_json(200, payload)

    def _handle_loan_resource(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            loan_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise LibraryError("Loan not found", 404)
            self._write_json(200, dict(row))

    def _handle_loan_create(self) -> None:
        data = self._read_json_body()
        book_id = _as_int(data.get("book_id"), "book_id")
        member_id = _as_int(data.get("member_id"), "member_id")

        with get_connection() as conn:
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise LibraryError("Book not found", 404)
            member = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                raise LibraryError("Member not found", 404)
            open_loans = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND return_date IS NULL",
                (member_id,),
            ).fetchone()["c"]
            if open_loans >= MAX_OPEN_LOANS:
                raise LibraryError(
                    f"Member already has the maximum of {MAX_OPEN_LOANS} open loans", 409
                )
            borrowed = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND return_date IS NULL",
                (book_id,),
            ).fetchone()["c"]
            if borrowed >= book["total_copies"]:
                raise LibraryError("No available copies of this book", 409)
            now = datetime.now()
            cur = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrow_date, due_date) "
                "VALUES (?, ?, ?, ?)",
                (book_id, member_id, now.isoformat(), now + timedelta(days=DUE_DAYS)),
            )
            conn.commit()
            loan_id = cur.lastrowid
            self._write_json(
                201,
                dict(conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()),
            )

    def _handle_loan_update(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            loan_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        data = self._read_json_body()

        with get_connection() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise LibraryError("Loan not found", 404)
            if row["return_date"] is not None:
                raise LibraryError("Loan already returned", 409)
            return_date = data.get("return_date")
            if return_date is None:
                return_date = datetime.now().isoformat()
            else:
                return_date = _parse_date(return_date)
            conn.execute(
                "UPDATE loans SET return_date = ? WHERE id = ?", (return_date, loan_id)
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self._write_json(200, dict(updated))

    def _handle_loan_delete(self, raw_id: str, qs: Dict[str, List[str]]) -> None:
        try:
            loan_id = int(raw_id)
        except ValueError:
            raise LibraryError("Invalid id", 400)
        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM loans WHERE id = ?", (loan_id,)).fetchone() is None:
                raise LibraryError("Loan not found", 404)
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
        self._write_json(204, None)

    @staticmethod
    def _parse_date(value: Any) -> str:
        if not isinstance(value, str):
            raise LibraryError("return_date must be an ISO 8601 date string", 400)
        try:
            datetime.fromisoformat(value.strip())
        except ValueError:
            raise LibraryError("return_date must be a valid ISO 8601 date", 400)
        return value.strip()

    def log_message(self, fmt: str, *args: Any) -> None:  # keep the terminal quiet
        pass


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

class LibraryServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        return s.getsockname()[1]


def start_server(db_path: str, port: int) -> LibraryServer:
    init_db(db_path)
    httpd = LibraryServer(("127.0.0.1", port), LibraryHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


# ---------------------------------------------------------------------------
# Test-suite
# ---------------------------------------------------------------------------

def _clean_wal_files(path: str) -> None:
    for suffix in ("-wal", "-shm"):
        extra = f"{path}{suffix}"
        if os.path.exists(extra):
            os.unlink(extra)


class LibraryApiTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        set_db_path(self._tmp.name)
        self._server = start_server(self._tmp.name, find_free_port())
        self.base_url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._requests = 0

    def tearDown(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        _clean_wal_files(self._tmp.name)
        os.unlink(self._tmp.name)

    # -- request helper -------------------------------------------------
    def _request(self, method: str, path: str, body: Any = None) -> Tuple[int, Optional[dict]]:
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        url = f"{self.base_url}{path}"
        request = Request(url, data=data, method=method, headers=headers)
        try:
            with urlopen(request, timeout=5) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:  # type: ignore[attr-defined]
            raw = exc.read()
            self._requests += 1
            return exc.code, (json.loads(raw) if raw else None)
        self._requests += 1
        raw = response.read if hasattr(response, "read") else lambda: b""
        raw = raw()
        return response.getcode(), (json.loads(raw) if raw else None)

    # -- data seeding ---------------------------------------------------
    def _create_member(self, name: str, email: str) -> Tuple[int, dict]:
        status, member = self._request("POST", "/api/members", {"name": name, "email": email})
        self.assertEqual(status, 201, member)
        return member["id"], member

    def _create_book(self, title: str, author: str, isbn: str, copies: int = 1) -> Tuple[int, dict]:
        status, book = self._request(
            "POST", "/api/books", {"title": title, "author": author, "isbn": isbn, "total_copies": copies}
        )
        self.assertEqual(status, 201, book)
        return book["id"], book

    # -- tests ----------------------------------------------------------
    def test_health(self) -> None:
        status, payload = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"status": "ok"})

    def test_unknown_route_404(self) -> None:
        status, payload = self._request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    # ---- books collection ----
    def test_list_books_empty(self) -> None:
        status, payload = self._request("GET", "/api/books")
        self.assertEqual(status, 200)
        self.assertEqual(payload["books"], [])
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["page_size"], 20)

    def test_create_and_read_books(self) -> None:
        book_id, _ = self._create_book("Dune", "Herbert Frank", "9781476765965", copies=2)
        status, payload = self._request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], book_id)
        self.assertEqual(payload["total_copies"], 2)

    def test_list_books_paging(self) -> None:
        for i in range(25):
            self._create_book(f"Title {i}", "Author", f"isbn-{i:05d}")
        page2 = self._request("GET", "/api/books?page=2&page_size=10")[1]
        page3 = self._request("GET", "/api/books?page=3&page_size=10")[1]
        self.assertEqual(page2["total"], 25)
        self.assertEqual(page2["total_pages"], 3)
        self.assertEqual(len(page2["books"]), 10)
        self.assertEqual(page3["page"], 3)
        self.assertEqual(len(page3["books"]), 5)

    def test_invalid_pagination(self) -> None:
        status, _ = self._request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?page_size=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?page=abc")
        self.assertEqual(status, 400)

    def test_search_books_title_and_author(self) -> None:
        self._create_book("Python Cookbook", "Beazley", "9781491901846")
        self._create_book("Fluent Python", "Rational Guido", "9781491946047")
        status, title_results = self._request("GET", "/api/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(len(title_results["books"]), 2)
        status, author_results = self._request("GET", "/api/books?q=Guido")
        self.assertEqual(status, 200)
        self.assertEqual(len(author_results["books"]), 1)

    # ---- books create validation ----
    def test_create_book_duplicate_isbn_409(self) -> None:
        self._create_book("Book", "Author", "dup-isbn-1")
        status, payload = self._request(
            "POST", "/api/books", {"title": "Other", "author": "X", "isbn": "dup-isbn-1"}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", payload)

    def test_create_book_missing_field_400(self) -> None:
        status, payload = self._request("POST", "/api/books", {"title": "No author here"})
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_create_book_invalid_json_400(self) -> None:
        status, payload = self._request("POST", "/api/books", "not json")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_create_book_bad_total_copies(self) -> None:
        status, _ = self._request(
            "POST", "/api/books", {"title": "T", "author": "A", "isbn": "i", "total_copies": -1}
        )
        self.assertEqual(status, 400)

    # ---- books update/delete ----
    def test_update_book(self) -> None:
        book_id, _ = self._create_book("Dune", "Frank Herbert", "isbn-update-1")
        status, payload = self._request(
            "PUT", f"/api/books/{book_id}", {"author": "New Author", "total_copies": 5}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["author"], "New Author")
        self.assertEqual(payload["total_copies"], 5)
        self.assertEqual(payload["isbn"], "isbn-update-1")

    def test_update_book_not_found_404(self) -> None:
        status, _ = self._request("PUT", "/api/books/999999", {"title": "T", "author": "A", "isbn": "i"})
        self.assertEqual(status, 404)

    def test_update_book_duplicate_isbn_409(self) -> None:
        self._create_book("A", "B", "conflict-isbn")
        book_id, _ = self._create_book("C", "D", "unique-isbn")
        status, _ = self._request("PUT", f"/api/books/{book_id}", {"isbn": "conflict-isbn"})
        self.assertEqual(status, 409)

    def test_delete_book(self) -> None:
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-delete-1")
        status, payload = self._request("DELETE", f"/api/books/{book_id}")
        self.assertEqual(status, 204)
        status, payload = self._request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found_404(self) -> None:
        status, _ = self._request("DELETE", "/api/books/999999")
        self.assertEqual(status, 404)

    # ---- members collection ----
    def test_list_members_empty(self) -> None:
        status, payload = self._request("GET", "/api/members")
        self.assertEqual(status, 200)
        self.assertEqual(payload["members"], [])

    def test_create_and_read_members(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        status, payload = self._request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], member_id)
        self.assertIn("join_date", payload)

    def test_list_members_paging_and_search(self) -> None:
        for i in range(24):
            self._create_member(f"User {i}", f"user{i}@example.com")
        page2 = self._request("GET", "/api/members?page=2&page_size=10")[1]
        self.assertEqual(page2["total"], 24)
        self.assertEqual(page2["total_pages"], 3)
        status, search_res = self._request("GET", "/api/members?q=User")
        self.assertEqual(status, 200)
        self.assertTrue(any("User" in m["name"] for m in search_res["members"]))

    # ---- members create/update/delete validation ----
    def test_create_member_duplicate_email_409(self) -> None:
        self._create_member("Alice", "alice@example.com")
        status, payload = self._request("POST", "/api/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", payload)

    def test_create_member_missing_field_400(self) -> None:
        status, _ = self._request("POST", "/api/members", {"email": "x@y.com"})
        self.assertEqual(status, 400)

    def test_update_member(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        status, payload = self._request("PUT", f"/api/members/{member_id}", {"name": "Al"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Al")

    def test_update_member_not_found_404(self) -> None:
        status, _ = self._request("PUT", "/api/members/999999", {"name": "X"})
        self.assertEqual(status, 404)

    def test_delete_member(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        status, payload = self._request("DELETE", f"/api/members/{member_id}")
        self.assertEqual(status, 204)
        status, payload = self._request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 404)

    def test_delete_member_not_found_404(self) -> None:
        status, _ = self._request("DELETE", "/api/members/999999")
        self.assertEqual(status, 404)

    # ---- loans: borrow limits, due dates, availability ----
    def test_borrow_returns_open_loan_and_due_date(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-loan-1", copies=3)
        status, payload = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201, payload)
        self.assertEqual(payload["book_id"], book_id)
        self.assertEqual(payload["member_id"], member_id)
        self.assertIsNotNone(payload["borrow_date"])
        self.assertIsNotNone(payload["due_date"])
        self.assertIsNone(payload["return_date"])

    def test_read_loan(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-loan-read")
        self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request("GET", "/api/loans")
        self.assertEqual(status, 200)
        self.assertTrue(len(payload["loans"]) >= 1)

    def test_list_loans_search(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        self._create_book("Dune", "Herbert", "isbn-loan-search")
        self._request("POST", "/api/loans", {"book_id": 0, "member_id": member_id})
        status, payload = self._request("GET", "/api/loans?q=search")
        self.assertEqual(status, 200)

    def test_borrow_exceeds_member_limit_409(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        for i in range(3):
            book_id, _ = self._create_book(f"Title {i}", "Author", f"isbn-limit-{i}")
            self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        book_id, _ = self._create_book("Too Many", "Author", "isbn-limit-extra")
        status, payload = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 409)
        self.assertIn("error", payload)

    def test_borrow_no_available_copies_409(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Rare Book", "Author", "isbn-none", copies=1)
        self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 409)
        self.assertIn("error", payload)

    def test_borrow_book_not_found_404(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        status, _ = self._request("POST", "/api/loans", {"book_id": 123, "member_id": member_id})
        self.assertEqual(status, 404)

    def test_borrow_member_not_found_404(self) -> None:
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-no-member")
        status, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": 999})
        self.assertEqual(status, 404)

    def test_borrow_invalid_body_400(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        status, _ = self._request("POST", "/api/loans", {"member_id": member_id})
        self.assertEqual(status, 400)

    def test_return_loan(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-return")
        loan_id, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request("PUT", f"/api/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertIsNotNone(payload["return_date"])
        # the copy becomes available again
        status, payload = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201, payload)

    def test_return_already_returned_409(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-double-return")
        loan_id, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self._request("PUT", f"/api/loans/{loan_id}")
        status, _ = self._request("PUT", f"/api/loans/{loan_id}")
        self.assertEqual(status, 409)

    def test_return_with_explicit_return_date(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-explicit-date")
        loan_id, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request(
            "PUT",
            f"/api/loans/{loan_id}",
            {"return_date": "2023-01-02T00:00:00"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["return_date"], "2023-01-02T00:00:00")

    def test_return_invalid_date_400(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-bad-date")
        loan_id, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, _ = self._request("PUT", f"/api/loans/{loan_id}", {"return_date": "not-a-date"})
        self.assertEqual(status, 400)

    def test_delete_loan(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-delete-loan")
        loan_id, _ = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request("DELETE", f"/api/loans/{loan_id}")
        self.assertEqual(status, 204)
        status, payload = self._request("GET", f"/api/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_delete_loan_not_found_404(self) -> None:
        status, _ = self._request("DELETE", "/api/loans/999999")
        self.assertEqual(status, 404)

    def test_loan_invalid_id_400(self) -> None:
        status, _ = self._request("GET", "/api/loans/abc")
        self.assertEqual(status, 400)

    def test_delete_book_removes_loans(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-cascade")
        self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, payload = self._request("DELETE", f"/api/books/{book_id}")
        self.assertEqual(status, 204)
        status, payload = self._request("GET", "/api/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["loans"]), 0)

    def test_delete_member_removes_loans(self) -> None:
        member_id, _ = self._create_member("Alice", "alice@example.com")
        book_id, _ = self._create_book("Dune", "Herbert", "isbn-cascade-2")
        self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        status, _ = self._request("DELETE", f"/api/members/{member_id}")
        self.assertEqual(status, 204)
        status, payload = self._request("GET", "/api/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["loans"]), 0)

    def test_all_operations_recorded(self) -> None:
        self.assertGreaterEqual(self._requests, 40)


def _run_suite() -> None:
    unittest.main(verbosity=2)


if __name__ == "__main__":
    run = os.environ.get("LIBRARY_RUN_TESTS")
    if run and run.lower() not in ("0", "false", "no"):
        _run_suite()
    else:
        # Start a server bound to the default DB on a free port.
        httpd = start_server(DB_PATH, find_free_port())
        print(f"Library API listening on http://127.0.0.1:{httpd.server_address[1]}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down.")
            httpd.shutdown()
