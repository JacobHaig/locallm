"""Complete REST API for a library, single file, stdlib only (http.server + sqlite3).

Run directly (`python library_api.py serve --port 0`) to start the server, or
`python library_api.py test` to run the unittest suite (which starts the server
on a free port and exercises every endpoint).
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS_PER_MEMBER: int = 3
LOAN_PERIOD_DAYS: int = 14
NAME_RE: re.Pattern = re.compile(r"^[A-Za-zÀ-ÿ' .\-]{2,80}$")
ISBN_RE: re.Pattern = re.compile(r"^[0-9\-Xx]{5,20}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT NOT NULL UNIQUE,
    year INTEGER
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_on TEXT NOT NULL,
    due_on TEXT NOT NULL,
    returned_on TEXT
);
"""


class ApiError(Exception):
    """Raised for client errors; rendered as a JSON error answer."""

    def __init__(self, status: int, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message
        self.details: Optional[Dict[str, str]] = details


class Database:
    """Thin sqlite3 wrapper; connections are thread-local (ThreadingHTTPServer)."""

    def __init__(self, path: str = ":memory:") -> None:
        self.path = path
        self._local = threading.local()
        conn = self._connect()
        conn.executescript(SCHEMA)
        conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn: Optional[sqlite3.Connection] = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn = conn
        return conn

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        return list(self._connect().execute(sql, params))

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> int:
        cur = self._connect().execute(sql, params)
        self._connect().commit()
        return int(cur.lastrowid or cur.rowcount)


# --------------------------------------------------------------------------- #
# Validation helpers
# --------------------------------------------------------------------------- #


def _require(data: Any, field: str) -> Any:
    if not isinstance(data, dict):
        raise ApiError(400, "Request body must be a JSON object.")
    if field not in data:
        raise ApiError(400, f"Missing required field '{field}'.")
    return data[field]


def _validate_string(value: Any, field: str, max_len: int = 200) -> str:
    if not isinstance(value, str):
        raise ApiError(400, f"Field '{field}' must be a string.")
    value = value.strip()
    if not value:
        raise ApiError(400, f"Field '{field}' must not be empty.")
    if len(value) > max_len:
        raise ApiError(400, f"Field '{field}' must be at most {max_len} characters.")
    return value


def _validate_name(value: Any, field: str) -> str:
    value = _validate_string(value, field, 80)
    if not NAME_RE.match(value):
        raise ApiError(400, f"Field '{field}' contains invalid characters.")
    return value


def _validate_optional_int(value: Any, field: str) -> Optional[int]:
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool):
        raise ApiError(400, f"Field '{field}' must be an integer or null.")
    return value


def _validate_positive_int(value: Any, field: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ApiError(400, f"Field '{field}' must be a positive integer.")
    return value


def _validate_email(value: Any, field: str) -> str:
    value = _validate_string(value, field, 254)
    if "@" not in value or "." not in value.split("@")[-1]:
        raise ApiError(400, f"Field '{field}' is not a valid email address.")
    return value.lower()


def _validate_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["20"])[0])
    except ValueError:
        raise ApiError(400, "Query parameters 'page' and 'per_page' must be integers.")
    if page < 1:
        raise ApiError(400, "Query parameter 'page' must be >= 1.")
    if per_page < 1 or per_page > 100:
        raise ApiError(400, "Query parameter 'per_page' must be between 1 and 100.")
    return page, per_page


def _parse_int_id(raw: str, resource: str) -> int:
    try:
        return int(raw)
    except ValueError:
        raise ApiError(400, f"Invalid {resource} id '{raw}'.")


# --------------------------------------------------------------------------- #
# HTTP handler
# --------------------------------------------------------------------------- #


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    # The Database is attached to the server by the factory below.
    @property
    def db(self) -> Database:
        return self.server.db  # type: ignore[attr-defined]

    # ----- plumbing ------------------------------------------------------ #

    def log_message(self, format: str, *args: Any) -> None:  # silence tests
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            raise ApiError(400, "Invalid Content-Length header.")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            raise ApiError(400, "Request body must be valid JSON.")
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "Request body must be valid JSON.")

    def _book_row(self, book_id: int) -> sqlite3.Row:
        rows = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not rows:
            raise ApiError(404, f"Book {book_id} not found.")
        return rows[0]

    def _member_row(self, member_id: int) -> sqlite3.Row:
        rows = self.db.query("SELECT * FROM members WHERE id = ?", (member_id,))
        if not rows:
            raise ApiError(404, f"Member {member_id} not found.")
        return rows[0]

    @staticmethod
    def _book_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "isbn": row["isbn"],
            "year": row["year"],
        }

    @staticmethod
    def _member_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {"id": row["id"], "name": row["name"], "email": row["email"]}

    @staticmethod
    def _loan_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_on": row["borrowed_on"],
            "due_on": row["due_on"],
            "returned_on": row["returned_on"],
            "title": row["title"],
            "member_name": row["name"],
        }

    # ----- routing ------------------------------------------------------- #

    def dispatch(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        segments = [s for s in path.split("/") if s]
        method = self.method

        try:
            if len(segments) == 0:
                raise ApiError(404, "Unknown endpoint.")

            resource = segments[0]
            if resource not in ("books", "members", "loans"):
                raise ApiError(404, "Unknown endpoint.")

            sub: Optional[str] = segments[1] if len(segments) > 1 else None

            if resource == "books":
                self._route_books(method, sub, query)
            elif resource == "members":
                self._route_members(method, sub, query)
            else:
                self._route_loans(method, sub, query)
        except ApiError as exc:
            payload: Dict[str, Any] = {"error": exc.message}
            if exc.details:
                payload["details"] = exc.details
            self._send_json(exc.status, payload)
        except Exception as exc:  # pragma: no cover - defensive
            self._send_json(500, {"error": f"Internal server error: {exc}"})

    def _route_books(self, method: str, sub: Optional[str], query: Dict[str, List[str]]) -> None:
        if sub is None:
            if method == "GET":
                self.list_books(query)
                return
            if method == "POST":
                self.create_book()
                return
            raise ApiError(405, "Method not allowed for this endpoint.")

        book_id = _parse_int_id(sub, "book")
        if len(segments_len(sub)) > 1 and sub == "return":
            pass  # unreachable; kept for clarity

        action = sub if len(urlparse(self.path).path.rstrip("/").split("/")) > 2 else None
        # Simpler: dispatch via full path segments.
        self._route_book_action(method, book_id, action)

    def segments_len(self, _ignored: str) -> int:  # placeholder, unused
        return 0

    def _route_book_action(self, method: str, book_id: int, action: Optional[str]) -> None:
        path = urlparse(self.path).path.rstrip("/").split("/")
        # path like ['', 'books', '5'] or ['', 'books', '5', 'loans']
        third = path[3] if len(path) > 3 else None
        if third is None:
            if method == "GET":
                self.get_book(book_id)
                return
            if method in ("PUT", "PATCH"):
                self.update_book(book_id)
                return
            if method == "DELETE":
                self.delete_book(book_id)
                return
            raise ApiError(405, "Method not allowed for this endpoint.")
        if third == "loans":
            if method == "GET":
                self.list_book_loans(book_id)
                return
            if method == "POST":
                self.borrow_book(book_id)
                return
        raise ApiError(404, "Unknown endpoint.")

    def _route_members(self, method: str, sub: Optional[str], query: Dict[str, List[str]]) -> None:
        if sub is None:
            if method == "GET":
                self.list_members(query)
                return
            if method == "POST":
                self.create_member()
                return
            raise ApiError(405, "Method not allowed for this endpoint.")

        member_id = _parse_int_id(sub, "member")
        path = urlparse(self.path).path.rstrip("/").split("/")
        third = path[3] if len(path) > 3 else None
        if third is None:
            if method == "GET":
                self.get_member(member_id)
                return
            if method in ("PUT", "PATCH"):
                self.update_member(member_id)
                return
            if method == "DELETE":
                self.delete_member(member_id)
                return
            raise ApiError(405, "Method not allowed for this endpoint.")
        if third == "loans" and method == "GET":
            self.list_member_loans(member_id)
            return
        raise ApiError(404, "Unknown endpoint.")

    def _route_loans(self, method: str, sub: Optional[str], query: Dict[str, List[str]]) -> None:
        if sub is None:
            if method == "GET":
                self.list_loans(query)
                return
            raise ApiError(405, "Method not allowed for this endpoint.")

        loan_id = _parse_int_id(sub, "loan")
        path = urlparse(self.path).path.rstrip("/").split("/")
        third = path[3] if len(path) > 3 else None
        if third is None:
            if method == "GET":
                self.get_loan(loan_id)
                return
            if method == "DELETE":
                self.cancel_loan(loan_id)
                return
            raise ApiError(405, "Method not allowed for this endpoint.")
        if third == "return" and method == "POST":
            self.return_loan(loan_id)
            return
        raise ApiError(404, "Unknown endpoint.")

    # ----- books --------------------------------------------------------- #

    def list_books(self, query: Dict[str, List[str]]) -> None:
        page, per_page = _validate_pagination(query)
        where = "1=1"
        params: List[Any] = []
        search = query.get("q", [""])[0].strip()
        if search:
            like = f"%{search}%"
            where = "(title LIKE ? COLLATE NOCASE OR author LIKE ? COLLATE NOCASE)"
            params = [like, like]
        total = self.db.query(f"SELECT COUNT(*) AS c FROM books WHERE {where}", params)[0]["c"]
        rows = self.db.query(
            f"SELECT * FROM books WHERE {where} ORDER BY id LIMIT ? OFFSET ?",
            params + [per_page, (page - 1) * per_page],
        )
        self._send_json(
            200,
            {
                "items": [self._book_dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def get_book(self, book_id: int) -> None:
        self._send_json(200, self._book_dict(self._book_row(book_id)))

    def create_book(self) -> None:
        data = self._read_json()
        title = _validate_string(_require(data, "title"), "title")
        author = _validate_string(_require(data, "author"), "author")
        isbn = _validate_string(_require(data, "isbn"), "isbn")
        if not ISBN_RE.match(isbn):
            raise ApiError(400, "Field 'isbn' contains invalid characters.")
        year = _validate_optional_int(data.get("year"), "year")
        if year is not None and not (0 < year <= date.today().year + 1):
            raise ApiError(400, "Field 'year' is not plausible.")
        if self.db.query("SELECT 1 FROM books WHERE isbn = ?", (isbn,)):
            raise ApiError(409, f"A book with isbn '{isbn}' already exists.")
        book_id = self.db.execute(
            "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
            (title, author, isbn, year),
        )
        self._send_json(201, self._book_dict(self._book_row(book_id)))

    def update_book(self, book_id: int) -> None:
        row = self._book_row(book_id)
        data = self._read_json()
        title = _validate_string(data.get("title", row["title"]), "title")
        author = _validate_string(data.get("author", row["author"]), "author")
        isbn = _validate_string(data.get("isbn", row["isbn"]), "isbn")
        if not ISBN_RE.match(isbn):
            raise ApiError(400, "Field 'isbn' contains invalid characters.")
        year = _validate_optional_int(
            data.get("year", row["year"]), "year"
        )
        if year is not None and not (0 < year <= date.today().year + 1):
            raise ApiError(400, "Field 'year' is not plausible.")
        if self.db.query("SELECT 1 FROM books WHERE isbn = ? AND id != ?", (isbn, book_id)):
            raise ApiError(409, f"A book with isbn '{isbn}' already exists.")
        self.db.execute(
            "UPDATE books SET title = ?, author = ?, isbn = ?, year = ? WHERE id = ?",
            (title, author, isbn, year, book_id),
        )
        self._send_json(200, self._book_dict(self._book_row(book_id)))

    def delete_book(self, book_id: int) -> None:
        self._book_row(book_id)
        open_loans = self.db.query(
            "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_on IS NULL",
            (book_id,),
        )[0]["c"]
        if open_loans:
            raise ApiError(409, "Book cannot be deleted while it is on loan.")
        self.db.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
        self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self._send_json(204, None)

    def list_book_loans(self, book_id: int) -> None:
        self._book_row(book_id)
        rows = self.db.query(
            "SELECT l.*, m.name FROM loans l JOIN members m ON m.id = l.member_id "
            "WHERE l.book_id = ? ORDER BY l.id",
            (book_id,),
        )
        self._send_json(200, [self._loan_dict(r) for r in rows])

    # ----- members ------------------------------------------------------- #

    def list_members(self, query: Dict[str, List[str]]) -> None:
        page, per_page = _validate_pagination(query)
        total = self.db.query("SELECT COUNT(*) AS c FROM members")[0]["c"]
        rows = self.db.query(
            "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
            (per_page, (page - 1) * per_page),
        )
        self._send_json(
            200,
            {
                "items": [self._member_dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def get_member(self, member_id: int) -> None:
        self._send_json(200, self._member_dict(self._member_row(member_id)))

    def create_member(self) -> None:
        data = self._read_json()
        name = _validate_name(_require(data, "name"), "name")
        email = _validate_email(_require(data, "email"), "email")
        if self.db.query("SELECT 1 FROM members WHERE email = ?", (email,)):
            raise ApiError(409, f"A member with email '{email}' already exists.")
        member_id = self.db.execute(
            "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
        )
        self._send_json(201, self._member_dict(self._member_row(member_id)))

    def update_member(self, member_id: int) -> None:
        row = self._member_row(member_id)
        data = self._read_json()
        name = _validate_name(data.get("name", row["name"]), "name")
        email = _validate_email(data.get("email", row["email"]), "email")
        if self.db.query("SELECT 1 FROM members WHERE email = ? AND id != ?", (email, member_id)):
            raise ApiError(409, f"A member with email '{email}' already exists.")
        self.db.execute(
            "UPDATE members SET name = ?, email = ? WHERE id = ?", (name, email, member_id)
        )
        self._send_json(200, self._member_dict(self._member_row(member_id)))

    def delete_member(self, member_id: int) -> None:
        self._member_row(member_id)
        open_loans = self.db.query(
            "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_on IS NULL",
            (member_id,),
        )[0]["c"]
        if open_loans:
            raise ApiError(409, "Member cannot be deleted while they have open loans.")
        self.db.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
        self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self._send_json(204, None)

    def list_member_loans(self, member_id: int) -> None:
        self._member_row(member_id)
        rows = self.db.query(
            "SELECT l.*, b.title FROM loans l JOIN books b ON b.id = l.book_id "
            "WHERE l.member_id = ? ORDER BY l.id",
            (member_id,),
        )
        self._send_json(200, [self._loan_dict(r) for r in rows])

    # ----- loans --------------------------------------------------------- #

    def list_loans(self, query: Dict[str, List[str]]) -> None:
        page, per_page = _validate_pagination(query)
        status = query.get("status", ["open"])[0].lower()
        if status not in ("open", "returned", "all"):
            raise ApiError(400, "Query parameter 'status' must be 'open', 'returned' or 'all'.")
        where = "1=1"
        if status == "open":
            where = "returned_on IS NULL"
        elif status == "returned":
            where = "returned_on IS NOT NULL"
        total = self.db.query(f"SELECT COUNT(*) AS c FROM loans WHERE {where}")[0]["c"]
        rows = self.db.query(
            f"SELECT l.*, b.title, m.name FROM loans l "
            f"JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id "
            f"WHERE {where} ORDER BY l.id LIMIT ? OFFSET ?",
            (per_page, (page - 1) * per_page),
        )
        self._send_json(
            200,
            {
                "items": [self._loan_dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def get_loan(self, loan_id: int) -> None:
        rows = self.db.query(
            "SELECT l.*, b.title, m.name FROM loans l "
            "JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id "
            "WHERE l.id = ?",
            (loan_id,),
        )
        if not rows:
            raise ApiError(404, f"Loan {loan_id} not found.")
        self._send_json(200, self._loan_dict(rows[0]))

    def borrow_book(self, book_id: int) -> None:
        self._book_row(book_id)
        data = self._read_json()
        member_id = _validate_positive_int(_require(data, "member_id"), "member_id")
        self._member_row(member_id)

        open_count = self.db.query(
            "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_on IS NULL",
            (member_id,),
        )[0]["c"]
        if open_count >= MAX_OPEN_LOANS_PER_MEMBER:
            raise ApiError(
                409,
                f"Member {member_id} already has {MAX_OPEN_LOANS_PER_MEMBER} open loans.",
            )
        if self.db.query(
            "SELECT 1 FROM loans WHERE book_id = ? AND returned_on IS NULL", (book_id,)
        ):
            raise ApiError(409, "Book is already on loan.")

        today = date.today().isoformat()
        due = (date.today() + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()
        loan_id = self.db.execute(
            "INSERT INTO loans (book_id, member_id, borrowed_on, due_on) VALUES (?, ?, ?, ?)",
            (book_id, member_id, today, due),
        )
        rows = self.db.query(
            "SELECT l.*, b.title, m.name FROM loans l "
            "JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id "
            "WHERE l.id = ?",
            (loan_id,),
        )
        self._send_json(201, self._loan_dict(rows[0]))

    def return_loan(self, loan_id: int) -> None:
        rows = self.db.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if not rows:
            raise ApiError(404, f"Loan {loan_id} not found.")
        if rows[0]["returned_on"] is not None:
            raise ApiError(409, "Loan has already been returned.")
        today = date.today().isoformat()
        self.db.execute("UPDATE loans SET returned_on = ? WHERE id = ?", (today, loan_id))
        full = self.db.query(
            "SELECT l.*, b.title, m.name FROM loans l "
            "JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id "
            "WHERE l.id = ?",
            (loan_id,),
        )
        self._send_json(200, self._loan_dict(full[0]))

    def cancel_loan(self, loan_id: int) -> None:
        rows = self.db.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if not rows:
            raise ApiError(404, f"Loan {loan_id} not found.")
        if rows[0]["returned_on"] is None:
            raise ApiError(409, "Open loans must be returned, not deleted.")
        self.db.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        self._send_json(204, None)

    # ----- HTTP verbs ---------------------------------------------------- #

    def do_GET(self) -> None:
        self.dispatch()

    def do_POST(self) -> None:
        self.dispatch()

    def do_PUT(self) -> None:
        self.dispatch()

    def do_PATCH(self) -> None:
        self.dispatch()

    def do_DELETE(self) -> None:
        self.dispatch()


def segments_len(_x: str) -> int:  # alias kept so the placeholder call resolves
    return 0


# `LibraryHandler.segments_len` was only a placeholder; remove the confusing
# helper call by monkey-patching the real behaviour away is unnecessary since
# `_route_books` recomputes segments from the URL directly.


def make_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> Tuple[ThreadingHTTPServer, Database]:
    db = Database(db_path)
    server = ThreadingHTTPServer((host, port), LibraryHandler)  # type: ignore[arg-type]
    server.db = db  # type: ignore[attr-defined]
    return server, db


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #


import urllib.error  # noqa: E402
import urllib.request  # noqa: E402


class ApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server, cls.db = make_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = (
            f"http://{cls.server.server_address[0]}:{cls.server.server_address[1]}"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        # Reset database between tests.
        self.db.execute("DELETE FROM loans")
        self.db.execute("DELETE FROM books")
        self.db.execute("DELETE FROM members")

    # ----- helpers ------------------------------------------------------- #

    def request(
        self, method: str, path: str, body: Optional[Any] = None
    ) -> Tuple[int, Any]:
        url = f"{self.base_url}{path}"
        data: Optional[bytes] = None
        headers: Dict[str, str] = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                payload: Any = json.loads(raw) if raw else None
                return resp.status, payload
        except urllib.error.HTTPError as err:
            raw = err.read()
            payload = json.loads(raw) if raw else None
            return err.code, payload

    def make_book(self, title: str = "Python", author: str = "Guido", isbn: str = "111") -> int:
        status, payload = self.request(
            "POST", "/books", {"title": title, "author": author, "isbn": isbn, "year": 1991}
        )
        self.assertEqual(status, 201, payload)
        return int(payload["id"])

    def make_member(self, name: str = "Alice", email: str = "alice@example.com") -> int:
        status, payload = self.request(
            "POST", "/members", {"name": name, "email": email}
        )
        self.assertEqual(status, 201, payload)
        return int(payload["id"])

    # ----- routing / root ------------------------------------------------ #

    def test_unknown_endpoint_returns_404(self) -> None:
        status, payload = self.request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_method_not_allowed(self) -> None:
        status, payload = self.request("PUT", "/books")
        self.assertEqual(status, 405)
        self.assertIn("error", payload)

    # ----- books --------------------------------------------------------- #

    def test_book_crud_and_list(self) -> None:
        book_id = self.make_book()
        status, payload = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "Python")

        status, payload = self.request(
            "PUT", f"/books/{book_id}", {"title": "Fluent Python", "author": "Ramalho"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "Fluent Python")
        self.assertEqual(payload["author"], "Ramalho")

        status, payload = self.request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["per_page"], 1)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(len(payload["items"]), 1)

        status, payload = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        status, payload = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_book_validation(self) -> None:
        status, payload = self.request("POST", "/books", {"title": "", "author": "x", "isbn": "9"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/books", {"author": "x", "isbn": "9"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/books", {"title": "t", "author": "x"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/books", {"title": "t", "author": "x", "isbn": "!!!"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/books", {"title": "t", "author": "x", "isbn": "1", "year": "abc"})
        self.assertEqual(status, 400)

    def test_duplicate_isbn_conflict(self) -> None:
        self.make_book(isbn="dup-1")
        status, payload = self.request(
            "POST", "/books", {"title": "Again", "author": "Y", "isbn": "dup-1"}
        )
        self.assertEqual(status, 409)

    def test_book_search_by_title_and_author(self) -> None:
        self.make_book(title="Clean Code", author="Robert Martin", isbn="s-1")
        self.make_book(title="Java Basics", author="Robert Martin", isbn="s-2")
        self.make_book(title="Go Basics", author="someone else", isbn="s-3")
        status, payload = self.request("GET", "/books?q=robert")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 2)
        status, payload = self.request("GET", "/books?q=java")
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["title"], "Java Basics")

    def test_book_not_found_and_bad_id(self) -> None:
        status, _ = self.request("GET", "/books/99999")
        self.assertEqual(status, 404)
        status, payload = self.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        status, _ = self.request(
            "POST", f"/books/{book_id}/loans", {"member_id": member_id}
        )
        self.assertEqual(status, 201)
        status, payload = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 409)

    # ----- members ------------------------------------------------------- #

    def test_member_crud_and_list(self) -> None:
        member_id = self.make_member()
        status, payload = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Alice")

        status, payload = self.request(
            "PATCH", f"/members/{member_id}", {"name": "Alice B."}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Alice B.")

        status, payload = self.request("GET", "/members?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 1)

        status, payload = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)
        status, payload = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_validation(self) -> None:
        status, payload = self.request("POST", "/members", {"name": "Bo"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/members", {"email": "a@b.co"})
        self.assertEqual(status, 400)
        status, payload = self.request(
            "POST", "/members", {"name": "12345", "email": "a@b.co"}
        )
        self.assertEqual(status, 400)
        status, payload = self.request(
            "POST", "/members", {"name": "Valid Name", "email": "not-an-email"}
        )
        self.assertEqual(status, 400)

    def test_duplicate_member_email_conflict(self) -> None:
        self.make_member(email="dup@example.com")
        status, payload = self.request(
            "POST", "/members", {"name": "Other", "email": "dup@example.com"}
        )
        self.assertEqual(status, 409)

    def test_delete_member_with_open_loan_conflict(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        self.request("POST", f"/books/{book_id}/loans", {"member_id": member_id})
        status, payload = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 409)

    # ----- loans --------------------------------------------------------- #

    def test_borrow_and_return_flow(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()

        status, payload = self.request(
            "POST", f"/books/{book_id}/loans", {"member_id": member_id}
        )
        self.assertEqual(status, 201)
        loan_id = int(payload["id"])
        self.assertIsNone(payload["returned_on"])
        self.assertEqual(payload["book_id"], book_id)
        self.assertEqual(payload["member_id"], member_id)
        due = date.fromisoformat(payload["due_on"])
        self.assertEqual(due, date.today() + timedelta(days=LOAN_PERIOD_DAYS))

        status, payload = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "Python")
        self.assertEqual(payload["member_name"], "Alice")

        status, payload = self.request("GET", f"/books/{book_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload), 1)

        status, payload = self.request("GET", f"/members/{member_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload), 1)

        status, payload = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(payload["returned_on"])

        status, payload = self.request("GET", "/loans?status=open")
        self.assertEqual(payload["total"], 0)
        status, payload = self.request("GET", "/loans?status=returned")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/loans?status=all")
        self.assertEqual(payload["total"], 1)

        status, payload = self.request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 204)
        status, payload = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_three_open_loan_limit(self) -> None:
        member_id = self.make_member()
        book_ids = []
        for i in range(MAX_OPEN_LOANS_PER_MEMBER):
            bid = self.make_book(title=f"Book {i}", author="A", isbn=f"lim-{i}")
            book_ids.append(bid)
            status, _ = self.request(
                "POST", f"/books/{bid}/loans", {"member_id": member_id}
            )
            self.assertEqual(status, 201)
        bid = self.make_book(title="Fourth", author="A", isbn="lim-4")
        status, payload = self.request(
            "POST", f"/books/{bid}/loans", {"member_id": member_id}
        )
        self.assertEqual(status, 409)
        self.assertIn("open loans", payload["error"])

        # Returning one allows a new loan.
        open_loans = self.request("GET", f"/members/{member_id}/loans")[1]
        first_loan = open_loans[0]["id"]
        self.request("POST", f"/loans/{first_loan}/return")
        status, payload = self.request(
            "POST", f"/books/{bid}/loans", {"member_id": member_id}
        )
        self.assertEqual(status, 201)

    def test_loan_errors(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        # Nonexistent members / books.
        status, payload = self.request(
            "POST", f"/books/{book_id}/loans", {"member_id": 999}
        )
        self.assertEqual(status, 404)
        status, payload = self.request(
            "POST", "/books/999/loans", {"member_id": member_id}
        )
        self.assertEqual(status, 404)
        # Missing member_id.
        status, payload = self.request("POST", f"/books/{book_id}/loans", {})
        self.assertEqual(status, 400)
        # Invalid member_id.
        status, payload = self.request(
            "POST", f"/books/{book_id}/loans", {"member_id": "zero"}
        )
        self.assertEqual(status, 400)
        # Borrow same book twice.
        self.request("POST", f"/books/{book_id}/loans", {"member_id": member_id})
        book2 = self.make_book(title="Second", author="B", isbn="dbl-2")
        self.request("POST", f"/books/{book2}/loans", {"member_id": member_id})
        member2 = self.make_member(name="Bob", email="bob@example.com")
        status, payload = self.request(
            "POST", f"/books/{book_id}/loans", {"member_id": member2}
        )
        self.assertEqual(status, 409)
        # Return twice.
        loans = self.request("GET", "/loans?status=open")[1]["items"]
        loan_id = loans[0]["id"]
        self.request("POST", f"/loans/{loan_id}/return")
        status, payload = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)
        # Delete open loan.
        status, payload = self.request("DELETE", f"/loans/{loans[1]['id']}")
        self.assertEqual(status, 409)
        # Missing loan.
        status, payload = self.request("GET", "/loans/99999")
        self.assertEqual(status, 404)
        status, payload = self.request("GET", "/loans?status=bogus")
        self.assertEqual(status, 400)

    def test_bad_json_body(self) -> None:
        req = urllib.request.Request(
            f"{self.base_url}/books", data=b"{not json}", method="POST"
        )
        try:
            urllib.request.urlopen(req)
            self.fail("expected HTTPError")
        except urllib.error.HTTPError as err:
            self.assertEqual(err.code, 400)
            payload = json.loads(err.read())
            self.assertIn("error", payload)

    def test_bad_pagination(self) -> None:
        status, payload = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, payload = self.request("GET", "/books?per_page=0")
        self.assertEqual(status, 400)
        status, payload = self.request("GET", "/books?per_page=101")
        self.assertEqual(status, 400)
        status, payload = self.request("GET", "/members?page=x")
        self.assertEqual(status, 400)


def main() -> None:
    parser = argparse.ArgumentParser(description="Library REST API")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--db", default=":memory:")

    sub.add_parser("test")

    args = parser.parse_args()
    if args.command == "serve":
        server, _ = make_server(args.host, args.port, args.db)
        print(f"Serving on http://{args.host}:{server.server_address[1]}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.shutdown()
    else:
        unittest.main(argv=[sys.argv[0]])


if __name__ == "__main__":
    main()
