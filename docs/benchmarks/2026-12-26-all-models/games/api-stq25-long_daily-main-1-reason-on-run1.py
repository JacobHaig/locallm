"""Complete REST API for a library using only the Python standard library.

Run with: python library_api.py            -> starts server on port 8000
Run with: python library_api.py --test     -> runs the unittest suite
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sqlite3
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

import unittest

# --------------------------------------------------------------------------
# Configuration / constants
# --------------------------------------------------------------------------

MAX_LOANS_PER_MEMBER: int = 3
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
ISBN_RE = re.compile(r"^[0-9\-]{10,17}$")


class ApiError(Exception):
    """Raised for client errors; results in a JSON error answer."""

    def __init__(self, status: int, message: str, field: Optional[str] = None) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message
        self.field: Optional[str] = field


def _today() -> dt.date:
    return dt.date.today()


def _parse_date(value: str) -> dt.date:
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Invalid date, use ISO format YYYY-MM-DD.", "due_date")


# --------------------------------------------------------------------------
# Database layer
# --------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER NOT NULL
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
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT
);
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_SCHEMA)
    return conn


# --------------------------------------------------------------------------
# Validation helpers
# --------------------------------------------------------------------------


def require_fields(data: Dict[str, Any], fields: List[str]) -> None:
    for f in fields:
        if f not in data or data[f] is None:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"Missing required field: {f}", f)


def validate_book(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object.")
    out: Dict[str, Any] = {}
    if partial:
        if not data:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Empty update payload.")
        fields = list(data.keys())
    else:
        fields = ["isbn", "title", "author", "year"]
        require_fields(data, fields)

    if "isbn" in fields:
        isbn = data["isbn"]
        if not isinstance(isbn, str) or not ISBN_RE.match(isbn):
            raise ApiError(HTTPStatus.BAD_REQUEST, "isbn must be 10-17 digits or dashes.", "isbn")
        out["isbn"] = isbn
    if "title" in fields:
        title = data["title"]
        if not isinstance(title, str) or not title.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "title must be a non-empty string.", "title")
        out["title"] = title.strip()
    if "author" in fields:
        author = data["author"]
        if not isinstance(author, str) or not author.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "author must be a non-empty string.", "author")
        out["author"] = author.strip()
    if "year" in fields:
        year = data["year"]
        if isinstance(year, bool) or not isinstance(year, int) or not (1000 <= year <= _today().year + 1):
            raise ApiError(HTTPStatus.BAD_REQUEST, "year must be an integer between 1000 and next year.", "year")
        out["year"] = year
    return out


def validate_member(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object.")
    out: Dict[str, Any] = {}
    if partial:
        if not data:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Empty update payload.")
        fields = list(data.keys())
    else:
        fields = ["name", "email"]
        require_fields(data, fields)

    if "name" in fields:
        name = data["name"]
        if not isinstance(name, str) or not name.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "name must be a non-empty string.", "name")
        out["name"] = name.strip()
    if "email" in fields:
        email = data["email"]
        if not isinstance(email, str) or "@" not in email:
            raise ApiError(HTTPStatus.BAD_REQUEST, "email must be a valid address.", "email")
        out["email"] = email.strip().lower()
    unknown = set(data) - {"name", "email"}
    if unknown:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"Unknown fields: {', '.join(sorted(unknown))}")
    return out


def validate_page(query: Dict[str, List[str]]) -> Tuple[int, int]:
    """Return (offset, limit) from query string."""
    try:
        page = int(query.get("page", ["1"])[0])
        limit = int(query.get("limit", [str(DEFAULT_PAGE_SIZE)])[0])
    except ValueError:
        raise ApiError(HTTPStatus.BAD_REQUEST, "page and limit must be integers.")
    if page < 1:
        raise ApiError(HTTPStatus.BAD_REQUEST, "page must be >= 1.", "page")
    if limit < 1 or limit > MAX_PAGE_SIZE:
        raise ApiError(HTTPStatus.BAD_REQUEST,
                       f"limit must be between 1 and {MAX_PAGE_SIZE}.", "limit")
    return (page - 1) * limit, limit


def validate_search(query: Dict[str, List[str]]) -> Optional[str]:
    q = query.get("q", [None])[0]
    if q is None:
        return None
    if not q.strip():
        raise ApiError(HTTPStatus.BAD_REQUEST, "q must be a non-empty string.", "q")
    return q.strip()


# --------------------------------------------------------------------------
# HTTP handler
# --------------------------------------------------------------------------


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    db: sqlite3.Connection = None  # type: ignore[assignment]
    db_lock: threading.Lock = None  # type: ignore[assignment]

    # -- low level helpers -------------------------------------------------

    def log_message(self, fmt: str, *args: Any) -> None:  # silence default logging
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str, field: Optional[str] = None) -> None:
        payload: Dict[str, Any] = {"error": {"message": message, "status": status}}
        if field:
            payload["error"]["field"] = field
        self._send_json(status, payload)

    def _read_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Request body is required.")
        try:
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be valid JSON.")
        if not isinstance(data, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object.")
        return data

    def _query(self) -> Tuple[str, Dict[str, List[str]]]:
        parsed = urlparse(self.path)
        return parsed.path, parse_qs(parsed.query)

    # -- dispatch -----------------------------------------------------------

    def _dispatch(self, method: str) -> None:
        path, query = self._query()
        parts = [p for p in path.split("/") if p]
        # parts like: ['books', '1'] or ['books'] or ['members', '1', 'loans'] ...
        if not parts:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown resource.")
        resource = parts[0]
        if resource == "books":
            self._books_route(method, parts[1:], query)
        elif resource == "members":
            self._members_route(method, parts[1:], query)
        elif resource == "loans":
            self._loans_route(method, parts[1:], query)
        else:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown resource.")

    def _handle(self, method: str) -> None:
        try:
            self._dispatch(method)
        except ApiError as exc:
            self._error(exc.status, exc.message, exc.field)
        except sqlite3.IntegrityError as exc:
            msg = "duplicate" if "UNIQUE" in str(exc) else "constraint violation"
            self._error(HTTPStatus.CONFLICT, f"Database {msg}: {exc}")
        except Exception as exc:  # pragma: no cover - safety net
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal error: {exc}")

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    # -- routes -------------------------------------------------------------

    def _books_route(self, method: str, tail: List[str], query: Dict[str, List[str]]) -> None:
        if not tail:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Use GET or POST on /books.")
            return
        book_id = self._int_id(tail[0])
        if len(tail) == 1:
            if method == "GET":
                self._get_book(book_id)
            elif method in ("PUT", "PATCH"):
                self._update_book(book_id)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Unsupported method on /books/<id>.")
        elif len(tail) == 2 and tail[1] == "loans" and method == "GET":
            self._get_book(book_id)
            self._list_loans({"book_id": [str(book_id)]})
        else:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown sub-resource of /books.")

    def _members_route(self, method: str, tail: List[str], query: Dict[str, List[str]]) -> None:
        if not tail:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Use GET or POST on /members.")
            return
        member_id = self._int_id(tail[0])
        if len(tail) == 1:
            if method == "GET":
                self._get_member(member_id)
            elif method in ("PUT", "PATCH"):
                self._update_member(member_id)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Unsupported method on /members/<id>.")
        elif len(tail) == 2 and tail[1] == "loans" and method == "GET":
            self._get_member(member_id)
            self._list_loans({"member_id": [str(member_id)]})
        else:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown sub-resource of /members.")

    def _loans_route(self, method: str, tail: List[str], query: Dict[str, List[str]]) -> None:
        if not tail:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Use GET or POST on /loans.")
            return
        loan_id = self._int_id(tail[0])
        if len(tail) == 1:
            if method == "GET":
                self._get_loan(loan_id)
            elif method == "DELETE":
                self._return_loan(loan_id)
            else:
                raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Unsupported method on /loans/<id>.")
        elif len(tail) == 2 and tail[1] == "return" and method == "POST":
            self._return_loan(loan_id)
        else:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown sub-resource of /loans.")

    # -- misc helpers -------------------------------------------------------

    @staticmethod
    def _int_id(raw: str) -> int:
        try:
            value = int(raw)
        except ValueError:
            raise ApiError(HTTPStatus.NOT_FOUND, "Invalid id.")
        if value < 1:
            raise ApiError(HTTPStatus.NOT_FOUND, "Invalid id.")
        return value

    # -- books ---------------------------------------------------------------

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        offset, limit = validate_page(query)
        q = validate_search(query)
        where = ""
        args: List[Any] = []
        if q:
            where = "WHERE title LIKE ? OR author LIKE ?"
            args = [f"%{q}%", f"%{q}%"]
        with self.db_lock, self.db:
            total = self.db.execute(f"SELECT COUNT(*) FROM books {where}", args).fetchone()[0]
            rows = self.db.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                args + [limit, offset],
            ).fetchall()
        self._send_json(HTTPStatus.OK, {
            "items": [dict(r) for r in rows],
            "total": total,
            "page": offset // limit + 1,
            "limit": limit,
        })

    def _get_book(self, book_id: int) -> None:
        row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            raise ApiError(HTTPStatus.NOT_FOUND, "Book not found.", "book_id")
        self._send_json(HTTPStatus.OK, dict(row))

    def _create_book(self) -> None:
        data = validate_book(self._read_body())
        with self.db_lock, self.db:
            cur = self.db.execute(
                "INSERT INTO books (isbn, title, author, year) VALUES (?, ?, ?, ?)",
                (data["isbn"], data["title"], data["author"], data["year"]),
            )
            book_id = cur.lastrowid
            row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(HTTPStatus.CREATED, dict(row))

    def _update_book(self, book_id: int) -> None:
        partial = self.command == "PATCH"
        if partial:
            existing = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Book not found.", "book_id")
            merged = dict(existing)
            merged.update(self._read_body())
            data = validate_book(merged, partial=True)
        else:
            data = validate_book(self._read_body())
        sets = ", ".join(f"{k} = ?" for k in data)
        with self.db_lock, self.db:
            cur = self.db.execute(
                f"UPDATE books SET {sets} WHERE id = ?", list(data.values()) + [book_id]
            )
            if cur.rowcount == 0:
                raise ApiError(HTTPStatus.NOT_FOUND, "Book not found.", "book_id")
            row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(HTTPStatus.OK, dict(row))

    def _delete_book(self, book_id: int) -> None:
        with self.db_lock, self.db:
            open_loans = self.db.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if open_loans:
                raise ApiError(HTTPStatus.CONFLICT, "Book has open loans; cannot delete.")
            cur = self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
            if cur.rowcount == 0:
                raise ApiError(HTTPStatus.NOT_FOUND, "Book not found.", "book_id")
        self._send_json(HTTPStatus.NO_CONTENT, None)

    # -- members -------------------------------------------------------------

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        offset, limit = validate_page(query)
        with self.db_lock, self.db:
            total = self.db.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            rows = self.db.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
            ).fetchall()
        self._send_json(HTTPStatus.OK, {
            "items": [dict(r) for r in rows],
            "total": total,
            "page": offset // limit + 1,
            "limit": limit,
        })

    def _get_member(self, member_id: int) -> None:
        row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            raise ApiError(HTTPStatus.NOT_FOUND, "Member not found.", "member_id")
        member = dict(row)
        with self.db_lock, self.db:
            open_count = self.db.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
        member["open_loans"] = open_count
        member["max_open_loans"] = MAX_LOANS_PER_MEMBER
        self._send_json(HTTPStatus.OK, member)

    def _create_member(self) -> None:
        data = validate_member(self._read_body())
        with self.db_lock, self.db:
            cur = self.db.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                (data["name"], data["email"]),
            )
            member_id = cur.lastrowid
            row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(HTTPStatus.CREATED, dict(row))

    def _update_member(self, member_id: int) -> None:
        partial = self.command == "PATCH"
        if partial:
            existing = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Member not found.", "member_id")
            merged = dict(existing)
            merged.update(self._read_body())
            data = validate_member(merged, partial=True)
        else:
            data = validate_member(self._read_body())
        sets = ", ".join(f"{k} = ?" for k in data)
        with self.db_lock, self.db:
            cur = self.db.execute(
                f"UPDATE members SET {sets} WHERE id = ?", list(data.values()) + [member_id]
            )
            if cur.rowcount == 0:
                raise ApiError(HTTPStatus.NOT_FOUND, "Member not found.", "member_id")
            row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(HTTPStatus.OK, dict(row))

    def _delete_member(self, member_id: int) -> None:
        with self.db_lock, self.db:
            open_loans = self.db.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_loans:
                raise ApiError(HTTPStatus.CONFLICT, "Member has open loans; cannot delete.")
            cur = self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
            if cur.rowcount == 0:
                raise ApiError(HTTPStatus.NOT_FOUND, "Member not found.", "member_id")
        self._send_json(HTTPStatus.NO_CONTENT, None)

    # -- loans ---------------------------------------------------------------

    def _loan_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["overdue"] = bool(
            d["returned_at"] is None and _parse_date(d["due_date"]) < _today()
        )
        return d

    def _list_loans(self, filters: Dict[str, List[str]]) -> None:
        offset, limit = validate_page(filters)
        where_parts: List[str] = []
        args: List[Any] = []
        if "member_id" in filters:
            where_parts.append("l.member_id = ?")
            args.append(int(filters["member_id"][0]))
        if "book_id" in filters:
            where_parts.append("l.book_id = ?")
            args.append(int(filters["book_id"][0]))
        status = filters.get("status", [None])[0]
        if status == "open":
            where_parts.append("l.returned_at IS NULL")
        elif status == "returned":
            where_parts.append("l.returned_at IS NOT NULL")
        elif status is not None:
            raise ApiError(HTTPStatus.BAD_REQUEST, "status must be 'open' or 'returned'.", "status")
        where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        with self.db_lock, self.db:
            count_sql = (
                f"SELECT COUNT(*) FROM loans l JOIN books b ON b.id = l.book_id "
                f"JOIN members m ON m.id = l.member_id {where}"
            )
            total = self.db.execute(count_sql, args).fetchone()[0]
            rows = self.db.execute(
                f"SELECT l.*, b.title AS book_title, b.author AS book_author, "
                f"m.name AS member_name FROM loans l "
                f"JOIN books b ON b.id = l.book_id "
                f"JOIN members m ON m.id = l.member_id "
                f"{where} ORDER BY l.id DESC LIMIT ? OFFSET ?",
                args + [limit, offset],
            ).fetchall()
        self._send_json(HTTPStatus.OK, {
            "items": [self._loan_to_dict(dict(r)) for r in rows],
            "total": total,
            "page": offset // limit + 1,
            "limit": limit,
        })

    def _get_loan(self, loan_id: int) -> None:
        row = self.db.execute(
            "SELECT l.*, b.title AS book_title, b.author AS book_author, "
            "m.name AS member_name FROM loans l "
            "JOIN books b ON b.id = l.book_id "
            "JOIN members m ON m.id = l.member_id WHERE l.id = ?",
            (loan_id,),
        ).fetchone()
        if row is None:
            raise ApiError(HTTPStatus.NOT_FOUND, "Loan not found.", "loan_id")
        self._send_json(HTTPStatus.OK, self._loan_to_dict(dict(row)))

    def _create_loan(self) -> None:
        data = self._read_body()
        require_fields(data, ["book_id", "member_id"])
        try:
            book_id = int(data["book_id"])
            member_id = int(data["member_id"])
        except (TypeError, ValueError):
            raise ApiError(HTTPStatus.BAD_REQUEST, "book_id and member_id must be integers.")
        due = data.get("due_date")
        due_date = _parse_date(due) if due is not None else _today() + dt.timedelta(days=14)
        if due_date < _today():
            raise ApiError(HTTPStatus.BAD_REQUEST, "due_date must not be in the past.", "due_date")
        with self.db_lock, self.db:
            book = self.db.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Book not found.", "book_id")
            member = self.db.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Member not found.", "member_id")
            open_count = self.db.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_count >= MAX_LOANS_PER_MEMBER:
                raise ApiError(
                    HTTPStatus.CONFLICT,
                    f"Member already has {MAX_LOANS_PER_MEMBER} open loans.",
                    "member_id",
                )
            already_out = self.db.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if already_out:
                raise ApiError(HTTPStatus.CONFLICT, "Book is already on loan.", "book_id")
            cur = self.db.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date) "
                "VALUES (?, ?, ?, ?)",
                (book_id, member_id, _today().isoformat(), due_date.isoformat()),
            )
            loan_id = cur.lastrowid
            row = self.db.execute(
                "SELECT l.*, b.title AS book_title, b.author AS book_author, "
                "m.name AS member_name FROM loans l "
                "JOIN books b ON b.id = l.book_id "
                "JOIN members m ON m.id = l.member_id WHERE l.id = ?",
                (loan_id,),
            ).fetchone()
        self._send_json(HTTPStatus.CREATED, self._loan_to_dict(dict(row)))

    def _return_loan(self, loan_id: int) -> None:
        with self.db_lock, self.db:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Loan not found.", "loan_id")
            if row["returned_at"] is not None:
                raise ApiError(HTTPStatus.CONFLICT, "Loan already returned.")
            now = _today().isoformat()
            self.db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (now, loan_id))
            full = self.db.execute(
                "SELECT l.*, b.title AS book_title, b.author AS book_author, "
                "m.name AS member_name FROM loans l "
                "JOIN books b ON b.id = l.book_id "
                "JOIN members m ON m.id = l.member_id WHERE l.id = ?",
                (loan_id,),
            ).fetchone()
        self._send_json(HTTPStatus.OK, self._loan_to_dict(dict(full)))


# --------------------------------------------------------------------------
# Server factory
# --------------------------------------------------------------------------


def make_server(db_path: str = ":memory:") -> Tuple[ThreadingHTTPServer, sqlite3.Connection]:
    db = connect(db_path)
    lock = threading.Lock()
    handler = type("ConfiguredHandler", (LibraryHandler,), {"db": db, "db_lock": lock})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    return server, db


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------

import urllib.error  # noqa: E402
import urllib.request  # noqa: E402


class LibraryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server, cls.db = make_server(":memory:")
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.db.close()

    def setUp(self) -> None:
        with self.db:
            self.db.executescript(
                "DELETE FROM loans; DELETE FROM members; DELETE FROM books;"
            )

    # -- helpers -----------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Any]:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(self.base + path, data=body, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                return resp.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as err:
            raw = err.read()
            return err.code, json.loads(raw) if raw else None

    def make_book(self, isbn: str = "978-3-16-000000-0") -> int:
        status, body = self.request("POST", "/books", {
            "isbn": isbn, "title": "Test Book", "author": "A. Tester", "year": 2020,
        })
        self.assertEqual(status, 201)
        return body["id"]

    def make_member(self, email: str = "reader@example.com") -> int:
        status, body = self.request("POST", "/members", {"name": "R Reader", "email": email})
        self.assertEqual(status, 201)
        return body["id"]

    # -- books --------------------------------------------------------------

    def test_books_crud_and_paging(self) -> None:
        for i in range(25):
            status, _ = self.request("POST", "/books", {
                "isbn": f"111111111111{i:02d}", "title": f"Book {i}",
                "author": "Author", "year": 2000 + i % 20,
            })
            self.assertEqual(status, 201)

        status, body = self.request("GET", "/books?page=2&limit=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 10)
        self.assertEqual(body["total"], 25)
        self.assertEqual(body["page"], 2)

        book_id = self.make_book()
        status, body = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Test Book")

        status, body = self.request("PUT", f"/books/{book_id}", {
            "isbn": "978-3-16-000000-1", "title": "Updated", "author": "New", "year": 2021,
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Updated")

        status, body = self.request("PATCH", f"/books/{book_id}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Patched")
        self.assertEqual(body["author"], "A. Tester")

        status, body = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        self.assertIsNone(body)
        status, body = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_books_search(self) -> None:
        self.request("POST", "/books", {
            "isbn": "111", "title": "Python Basics", "author": "Guido", "year": 2010,
        })
        self.request("POST", "/books", {
            "isbn": "222", "title": "Java Basics", "author": "James", "year": 2011,
        })
        self.request("POST", "/books", {
            "isbn": "333", "title": "Deep Learning", "author": "Guido van R.", "year": 2015,
        })
        status, body = self.request("GET", "/books?q=python")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        status, body = self.request("GET", "/books?q=guido")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)
        status, body = self.request("GET", "/books?q=%20")
        self.assertEqual(status, 400)

    def test_books_validation(self) -> None:
        status, body = self.request("POST", "/books", {"title": "x", "author": "y"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, _ = self.request("POST", "/books", {
            "isbn": "bad!!", "title": "x", "author": "y", "year": 2000,
        })
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {
            "isbn": "1234567890", "title": "x", "author": "y", "year": "old",
        })
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {
            "isbn": "1234567890", "title": "x", "author": "y", "year": 2000,
        })
        self.assertEqual(status, 201)
        status, _ = self.request("POST", "/books", {
            "isbn": "1234567890", "title": "x", "author": "y", "year": 2000,
        })
        self.assertEqual(status, 409)

    def test_bad_page_params(self) -> None:
        status, body = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?limit=1000")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?page=abc")
        self.assertEqual(status, 400)

    def test_missing_book_and_bad_id(self) -> None:
        status, body = self.request("GET", "/books/999")
        self.assertEqual(status, 404)
        status, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", "/books/999", {"isbn": "1", "title": "a", "author": "b", "year": 2000})
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", "/books/999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        status, _ = self.request("POST", "/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 409)

    # -- members ------------------------------------------------------------

    def test_members_crud(self) -> None:
        status, body = self.request("POST", "/members", {"name": "Ann", "email": "Ann@X.Com"})
        self.assertEqual(status, 201)
        self.assertEqual(body["email"], "ann@x.com")
        member_id = body["id"]

        status, body = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Ann")

        status, body = self.request("PUT", f"/members/{member_id}", {"name": "Anna", "email": "anna@x.com"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Anna")

        status, body = self.request("PATCH", f"/members/{member_id}", {"name": "Dr. Anna"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Dr. Anna")
        self.assertEqual(body["email"], "anna@x.com")

        status, _ = self.request("POST", "/members", {"name": "Dup", "email": "anna@x.com"})
        self.assertEqual(status, 409)
        status, body = self.request("POST", "/members", {"name": "Bad", "email": "not-an-email"})
        self.assertEqual(status, 400)

        status, _ = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_members_list_paging(self) -> None:
        for i in range(5):
            self.request("POST", "/members", {"name": f"M{i}", "email": f"m{i}@x.com"})
        status, body = self.request("GET", "/members?page=2&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 5)
        self.assertEqual(len(body["items"]), 2)

    def test_delete_member_with_open_loan(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        self.request("POST", "/loans", {"book_id": book_id, "member_id": member_id})
        status, _ = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 409)

    # -- loans ---------------------------------------------------------------

    def _borrow(self, book_id: int, member_id: int, due: Optional[str] = None) -> Tuple[int, Any]:
        payload: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        if due:
            payload["due_date"] = due
        return self.request("POST", "/loans", payload)

    def test_loan_borrow_and_return(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        status, loan = self._borrow(book_id, member_id, due="2099-01-01")
        self.assertEqual(status, 201)
        loan_id = loan["id"]
        self.assertEqual(loan["due_date"], "2099-01-01")
        self.assertFalse(loan["overdue"])

        status, loan = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(loan["book_title"], "Test Book")

        status, loans = self.request("GET", "/loans?status=open")
        self.assertEqual(status, 200)
        self.assertEqual(loans["total"], 1)

        status, loan = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(loan["returned_at"])

        status, _ = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)
        status, _ = self.request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 200)

        # book can be borrowed again after return
        status, _ = self._borrow(book_id, member_id)
        self.assertEqual(status, 201)

    def test_loan_limit_three(self) -> None:
        member_id = self.make_member()
        for i in range(3):
            book_id = self.make_book(isbn=f"{i:015d}")
            status, _ = self._borrow(book_id, member_id)
            self.assertEqual(status, 201)
        book4 = self.make_book(isbn="999999999999999")
        status, body = self._borrow(book4, member_id)
        self.assertEqual(status, 409)
        self.assertIn("3", body["error"]["message"])

    def test_loan_double_borrow_same_book(self) -> None:
        book_id = self.make_book()
        m1, m2 = self.make_member("a@x.com"), self.make_member("b@x.com")
        self.assertEqual(self._borrow(book_id, m1)[0], 201)
        status, _ = self._borrow(book_id, m2)
        self.assertEqual(status, 409)

    def test_loan_validation(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        status, _ = self.request("POST", "/loans", {"book_id": book_id})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/loans", {"book_id": "abc", "member_id": member_id})
        self.assertEqual(status, 400)
        status, _ = self._borrow(999, member_id)
        self.assertEqual(status, 404)
        status, _ = self._borrow(book_id, 999)
        self.assertEqual(status, 404)
        status, _ = self._borrow(book_id, member_id, due="2000-01-01")
        self.assertEqual(status, 400)
        status, _ = self._borrow(book_id, member_id, due="tomorrow")
        self.assertEqual(status, 400)

    def test_loan_default_due_date_and_overdue(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        status, loan = self._borrow(book_id, member_id)
        self.assertEqual(status, 201)
        self.assertEqual(loan["due_date"], (_today() + dt.timedelta(days=14)).isoformat())

        # backdate the loan to make it overdue
        with self.db:
            self.db.execute(
                "UPDATE loans SET due_date = ? WHERE id = ?",
                ((_today() - dt.timedelta(days=1)).isoformat(), loan["id"]),
            )
        status, loan = self.request("GET", f"/loans/{loan_id:=loan['id']}") if False else self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(loan["overdue"])

    def test_member_loans_subresource(self) -> None:
        book_id = self.make_book()
        member_id = self.make_member()
        self._borrow(book_id, member_id)
        status, body = self.request("GET", f"/members/{member_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        status, body = self.request("GET", f"/books/{book_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)

    def test_member_open_loans_count(self) -> None:
        member_id = self.make_member()
        status, body = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["open_loans"], 0)

    def test_unknown_routes_and_methods(self) -> None:
        status, _ = self.request("GET", "/nowhere")
        self.assertEqual(status, 404)
        status, _ = self.request("GET", "/books/1/loans/extra")
        self.assertEqual(status, 404)

    def test_invalid_json_body(self) -> None:
        req = urllib.request.Request(self.base + "/books", data=b"{not json", method="POST")
        req.add_header("Content-Type", "application/json")
        try:
            urllib.request.urlopen(req)
            self.fail("expected HTTPError")
        except urllib.error.HTTPError as err:
            self.assertEqual(err.code, 400)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Library REST API")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="library.db")
    parser.add_argument("--test", action="store_true", help="Run the unittest suite")
    args = parser.parse_args(argv)

    if args.test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(LibraryApiTests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1

    server, db = make_server(args.db)
    server.server_address = ("127.0.0.1", args.port)
    # Rebind with the requested port.
    server.server_close()
    db.close()
    db = connect(args.db)
    lock = threading.Lock()
    handler = type("ConfiguredHandler", (LibraryHandler,), {"db": db, "db_lock": lock})
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Library API listening on http://127.0.0.1:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
