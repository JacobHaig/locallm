```python
#!/usr/bin/env python3
"""A small REST API for a library, written with the Python standard library only.

Resources
---------
books    : id, title, author, isbn, year
members  : id, name, email
loans    : id, book_id, member_id, borrowed_on, due_on, returned_on

Endpoints
---------
GET    /health
GET    /books?page=&per_page=&q=&title=&author=      (list + paging + search)
POST   /books
GET    /books/<id>
PUT    /books/<id>          (full update)
PATCH  /books/<id>          (partial update)
DELETE /books/<id>
GET    /members?page=&per_page=&q=                   (list + paging + search)
POST   /members
GET    /members/<id>
PUT    /members/<id>
PATCH  /members/<id>
DELETE /members/<id>
GET    /loans?page=&per_page=&member_id=&book_id=&status=
POST   /loans                                       (borrow, 3 open loans per member)
GET    /loans/<id>
PATCH  /loans/<id>                                  (extend due date)
DELETE /loans/<id>
POST   /loans/<id>/return                           (return a book)

Errors are always JSON: ``{"error": "<message>"}`` plus the matching HTTP status.

Run the server:      python library_api.py [port] [database-file]
Run the tests:       python library_api.py --test
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from datetime import date, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import parse_qs, urlparse

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

DEFAULT_LOAN_DAYS: int = 14
MAX_OPEN_LOANS_PER_MEMBER: int = 3
DEFAULT_PER_PAGE: int = 20
MAX_PER_PAGE: int = 100
MAX_PAGE: int = 1_000_000
MAX_BODY_BYTES: int = 64 * 1024
MAX_ID: int = 10 ** 9

BOOK_FIELDS: Tuple[str, ...] = ("title", "author", "isbn", "year")
MEMBER_FIELDS: Tuple[str, ...] = ("name", "email")
LOAN_FIELDS: Tuple[str, ...] = ("book_id", "member_id")
LOAN_UPDATE_FIELDS: Tuple[str, ...] = ("days",)

ISBN_RE = re.compile(r"^[0-9Xx-]{5,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
INT_RE = re.compile(r"^\d{1,9}$")

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS books (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    title  TEXT    NOT NULL,
    author TEXT    NOT NULL,
    isbn   TEXT    UNIQUE,
    year   INTEGER
);
CREATE INDEX IF NOT EXISTS idx_books_title  ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);

CREATE TABLE IF NOT EXISTS members (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_members_name ON members(name);

CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES books(id)   ON DELETE CASCADE,
    member_id   INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    borrowed_on TEXT NOT NULL,
    due_on      TEXT NOT NULL,
    returned_on TEXT
);
CREATE INDEX IF NOT EXISTS idx_loans_book    ON loans(book_id);
CREATE INDEX IF NOT EXISTS idx_loans_member  ON loans(member_id);
"""

BOOK_COLUMNS: str = (
    "b.id, b.title, b.author, b.isbn, b.year, "
    "(SELECT COUNT(*) FROM loans l WHERE l.book_id = b.id AND l.returned_on IS NULL) AS open_loans"
)
MEMBER_COLUMNS: str = (
    "m.id, m.name, m.email, "
    "(SELECT COUNT(*) FROM loans l WHERE l.member_id = m.id AND l.returned_on IS NULL) AS open_loans"
)
LOAN_COLUMNS: str = (
    "l.id, l.book_id, l.member_id, l.borrowed_on, l.due_on, l.returned_on, "
    "b.title AS book_title, b.author AS book_author, m.name AS member_name"
)

# Serialises borrow/return so the "max. three open loans" rule cannot be raced.
WRITE_LOCK: threading.RLock = threading.RLock()

Route = Tuple[str, "re.Pattern[str]", str]

ROUTES: List[Route] = [
    ("GET", re.compile(r"^/health$"), "health"),
    ("GET", re.compile(r"^/books$"), "list_books"),
    ("POST", re.compile(r"^/books$"), "create_book"),
    ("GET", re.compile(r"^/books/(\d+)$"), "get_book"),
    ("PUT", re.compile(r"^/books/(\d+)$"), "update_book"),
    ("PATCH", re.compile(r"^/books/(\d+)$"), "update_book"),
    ("DELETE", re.compile(r"^/books/(\d+)$"), "delete_book"),
    ("GET", re.compile(r"^/members$"), "list_members"),
    ("POST", re.compile(r"^/members$"), "create_member"),
    ("GET", re.compile(r"^/members/(\d+)$"), "get_member"),
    ("PUT", re.compile(r"^/members/(\d+)$"), "update_member"),
    ("PATCH", re.compile(r"^/members/(\d+)$"), "update_member"),
    ("DELETE", re.compile(r"^/members/(\d+)$"), "delete_member"),
    ("GET", re.compile(r"^/loans$"), "list_loans"),
    ("POST", re.compile(r"^/loans$"), "create_loan"),
    ("GET", re.compile(r"^/loans/(\d+)$"), "get_loan"),
    ("PATCH", re.compile(r"^/loans/(\d+)$"), "update_loan"),
    ("DELETE", re.compile(r"^/loans/(\d+)$"), "delete_loan"),
    ("POST", re.compile(r"^/loans/(\d+)/return$"), "return_loan"),
]


# --------------------------------------------------------------------------- #
# Errors and small helpers
# --------------------------------------------------------------------------- #


class ApiError(Exception):
    """Exception that is translated into a JSON error response."""

    def __init__(self, status: int, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status: int = int(status)
        self.payload: Dict[str, Any] = {"error": message}
        self.payload.update(extra)


def init_db(path: str) -> None:
    """Create the schema in the SQLite database file ``path``."""
    with closing(sqlite3.connect(path)) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def like_pattern(term: str) -> str:
    """Build a LIKE pattern, escaping %, _ and the escape character."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + escaped + "%"


def _first(params: Dict[str, List[str]], name: str) -> Optional[str]:
    values = params.get(name)
    if not values:
        return None
    value = values[0].strip()
    return value or None


def _query_str(params: Dict[str, List[str]], name: str, default: str, max_length: int = 200) -> str:
    raw = _first(params, name)
    if raw is None:
        return default
    if len(raw) > max_length:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{name}' must be at most {max_length} characters")
    return raw


def _query_int(
    params: Dict[str, List[str]], name: str, default: int, minimum: int, maximum: int
) -> int:
    raw = _first(params, name)
    if raw is None:
        return default
    if not INT_RE.match(raw):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{name}' must be a positive integer")
    value = int(raw)
    if not minimum <= value <= maximum:
        raise ApiError(
            HTTPStatus.BAD_REQUEST, f"'{name}' must be between {minimum} and {maximum}"
        )
    return value


def _check_unknown(data: Dict[str, Any], allowed: Sequence[str]) -> None:
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "unknown field(s): " + ", ".join(unknown) + f" (allowed: {', '.join(allowed)})",
        )


def _text_field(
    data: Dict[str, Any], field: str, *, required: bool = False, max_length: int = 200
) -> Optional[str]:
    if field not in data or data[field] is None:
        if required:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' is required")
        return None
    value = data[field]
    if not isinstance(value, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be a string")
    value = value.strip()
    if not value:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must not be empty")
    if len(value) > max_length:
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be at most {max_length} characters")
    return value


def _int_field(
    data: Dict[str, Any], field: str, *, required: bool, minimum: int, maximum: int
) -> Optional[int]:
    value = data.get(field)
    if value is None:
        if required:
            raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' is required")
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be an integer")
    if not minimum <= value <= maximum:
        raise ApiError(
            HTTPStatus.BAD_REQUEST, f"'{field}' must be between {minimum} and {maximum}"
        )
    return value


def _isbn_field(data: Dict[str, Any], *, required: bool = False) -> Optional[str]:
    value = _text_field(data, "isbn", required=required, max_length=20)
    if value is not None and not ISBN_RE.match(value):
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "'isbn' must contain 5 to 20 digits, hyphens or the letter X",
        )
    return value


def _email_field(data: Dict[str, Any], *, required: bool = False) -> Optional[str]:
    value = _text_field(data, "email", required=required, max_length=254)
    if value is None:
        return None
    if not EMAIL_RE.match(value):
        raise ApiError(HTTPStatus.BAD_REQUEST, "'email' is not a valid email address")
    return value.lower()


def _book_dict(row: sqlite3.Row) -> Dict[str, Any]:
    open_loans = int(row["open_loans"])
    return {
        "id": int(row["id"]),
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "year": row["year"],
        "open_loans": open_loans,
        "available": open_loans == 0,
    }


def _member_dict(row: sqlite3.Row) -> Dict[str, Any]:
    open_loans = int(row["open_loans"])
    return {
        "id": int(row["id"]),
        "name": row["name"],
        "email": row["email"],
        "open_loans": open_loans,
        "loan_limit": MAX_OPEN_LOANS_PER_MEMBER,
    }


def _loan_dict(row: sqlite3.Row) -> Dict[str, Any]:
    today: str = date.today().isoformat()
    overdue: bool = row["returned_on"] is None and str(row["due_on"]) < today
    return {
        "id": int(row["id"]),
        "book_id": int(row["book_id"]),
        "member_id": int(row["member_id"]),
        "book_title": row["book_title"],
        "book_author": row["book_author"],
        "member_name": row["member_name"],
        "borrowed_on": row["borrowed_on"],
        "due_on": row["due_on"],
        "returned_on": row["returned_on"],
        "open": row["returned_on"] is None,
        "overdue": overdue,
    }


def _fetch_loan(conn: sqlite3.Connection, loan_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(
        f"SELECT {LOAN_COLUMNS} FROM loans l "
        "JOIN books b ON b.id = l.book_id "
        "JOIN members m ON m.id = l.member_id "
        "WHERE l.id = ?",
        (loan_id,),
    ).fetchone()


def _fetch_book(conn: sqlite3.Connection, book_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(f"SELECT {BOOK_COLUMNS} FROM books b WHERE b.id = ?", (book_id,)).fetchone()


def _fetch_member(conn: sqlite3.Connection, member_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(
        f"SELECT {MEMBER_COLUMNS} FROM members m WHERE m.id = ?", (member_id,)
    ).fetchone()


def _list_payload(
    items: List[Dict[str, Any]], total: int, page: int, per_page: int
) -> Dict[str, Any]:
    pages: int = (total + per_page - 1) // per_page if per_page else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": pages,
    }


# --------------------------------------------------------------------------- #
# Request handler
# --------------------------------------------------------------------------- #


class LibraryRequestHandler(BaseHTTPRequestHandler):
    """Routes HTTP requests to the library resources."""

    protocol_version: str = "HTTP/1.1"
    server_version: str = "LibraryAPI/1.0"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._request_body: bytes = b""
        super().__init__(*args, **kwargs)

    # -- plumbing --------------------------------------------------------- #

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        """Keep the test output clean."""
        return

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        try:
            self._request_body = self._read_raw_body()
            self._route()
        except ApiError as exc:
            self._send(exc.status, exc.payload)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Exception as exc:  # pragma: no cover - safety net
            self.close_connection = True
            self._send(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": f"internal server error: {exc.__class__.__name__}: {exc}"},
            )

    @property
    def db_path(self) -> str:
        return self.server.db_path  # type: ignore[attr-defined]

    @property
    def loan_days(self) -> int:
        return self.server.loan_days  # type: ignore[attr-defined]

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _send(self, status: int, payload: Optional[Dict[str, Any]] = None) -> None:
        body: bytes = (
            b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        )
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _read_raw_body(self) -> bytes:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return b""
        try:
            length = int(raw_length)
        except ValueError:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid Content-Length header") from None
        if length < 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid Content-Length header")
        if length > MAX_BODY_BYTES:
            self.close_connection = True
            raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request body too large")
        return self.rfile.read(length) if length else b""

    def _json_body(self) -> Dict[str, Any]:
        content_type = self.headers.get("Content-Type")
        if content_type is not None:
            mimetype = content_type.split(";")[0].strip().lower()
            if mimetype != "application/json":
                raise ApiError(
                    HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                    "Content-Type must be application/json",
                )
        if not self._request_body.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "a JSON request body is required")
        try:
            data = json.loads(self._request_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(HTTPStatus.BAD_REQUEST, "request body is not valid JSON") from None
        if not isinstance(data, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "request body must be a JSON object")
        return data

    def _paging(self, params: Dict[str, List[str]]) -> Tuple[int, int, int]:
        page = _query_int(params, "page", 1, 1, MAX_PAGE)
        per_page = _query_int(params, "per_page", DEFAULT_PER_PAGE, 1, MAX_PER_PAGE)
        return page, per_page, (page - 1) * per_page

    def _route(self) -> None:
        path = urlparse(self.path).path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/") or "/"
        allowed: List[str] = []
        matched = False
        for method, pattern, handler_name in ROUTES:
            match = pattern.match(path)
            if match is None:
                continue
            matched = True
            allowed.append(method)
            if method != self.command:
                continue
            handler = getattr(self, handler_name)
            handler(*match.groups())
            return
        if matched:
            raise ApiError(
                HTTPStatus.METHOD_NOT_ALLOWED,
                f"{self.command} is not allowed for {path}",
                allowed=sorted(set(allowed)),
            )
        raise ApiError(HTTPStatus.NOT_FOUND, f"no route for {path}")

    # -- books ------------------------------------------------------------ #

    def _book_filter(self, params: Dict[str, List[str]]) -> Tuple[str, List[Any]]:
        clauses: List[str] = []
        args: List[Any] = []
        query = _query_str(params, "q", "")
        title = _query_str(params, "title", "")
        author = _query_str(params, "author", "")
        if title:
            clauses.append("b.title LIKE ? ESCAPE '\\'")
            args.append(like_pattern(title))
        if author:
            clauses.append("b.author LIKE ? ESCAPE '\\'")
            args.append(like_pattern(author))
        if query:
            pattern = like_pattern(query)
            clauses.append("(b.title LIKE ? ESCAPE '\\' OR b.author LIKE ? ESCAPE '\\')")
            args.extend([pattern, pattern])
        if not clauses:
            return "", []
        return " WHERE " + " AND ".join(clauses), args

    def health(self) -> None:
        self._send(HTTPStatus.OK, {"status": "ok", "date": date.today().isoformat()})

    def list_books(self) -> None:
        params = parse_qs(urlparse(self.path).query)
        page, per_page, offset = self._paging(params)
        clause, args = self._book_filter(params)
        with closing(self._connect()) as conn:
            total: int = int(
                conn.execute(f"SELECT COUNT(*) FROM books b{clause}", args).fetchone()[0]
            )
            rows = conn.execute(
                f"SELECT {BOOK_COLUMNS} FROM books b{clause} ORDER BY b.id LIMIT ? OFFSET ?",
                [*args, per_page, offset],
            ).fetchall()
        self._send(HTTPStatus.OK, _list_payload([_book_dict(r) for r in rows], total, page, per_page))

    def _book_payload(self, data: Dict[str, Any], *, partial: bool) -> Dict[str, Any]:
        _check_unknown(data, BOOK_FIELDS)
        title = _text_field(data, "title", required=not partial)
        author = _text_field(data, "author", required=not partial)
        isbn = _isbn_field(data)
        year = _int_field(data, "year", required=False, minimum=1400, maximum=date.today().year + 1)
        if partial:
            updates: Dict[str, Any] = {
                name: value
                for name, value in (("title", title), ("author", author), ("isbn", isbn), ("year", year))
                if name in data
            }
            if not updates:
                raise ApiError(HTTPStatus.BAD_REQUEST, "no fields to update")
        else:
            updates = {"title": title, "author": author, "isbn": isbn, "year": year}
        return updates

    def create_book(self) -> None:
        payload = self._json_body()
        title = _text_field(payload, "title", required=True)
        author = _text_field(payload, "author", required=True)
        isbn = _isbn_field(payload)
        year = _int_field(payload, "year", required=False, minimum=1400, maximum=date.today().year + 1)
        _check_unknown(payload, BOOK_FIELDS)
        with WRITE_LOCK, closing(self._connect()) as conn:
            try:
                cursor = conn.execute(
                    "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
                    (title, author, isbn, year),
                )
            except sqlite3.IntegrityError:
                raise ApiError(HTTPStatus.CONFLICT, f"a book with isbn '{isbn}' already exists") from None
            conn.commit()
            row = _fetch_book(conn, int(cursor.lastrowid))
        assert row is not None
        self._send(HTTPStatus.CREATED, _book_dict(row))

    def get_book(self, book_id: str) -> None:
        with closing(self._connect()) as conn:
            row = _fetch_book(conn, int(book_id))
        if row is None:
            raise ApiError(HTTPStatus.NOT_FOUND, f"book {book_id} not found")
        self._send(HTTPStatus.OK, _book_dict(row))

    def update_book(self, book_id: str) -> None:
        payload = self._json_body()
        updates = self._book_payload(payload, partial=self.command == "PATCH")
        with WRITE_LOCK, closing(self._connect()) as conn:
            if conn.execute("SELECT id FROM books WHERE id = ?", (int(book_id),)).fetchone() is None:
                raise ApiError(HTTPStatus.NOT_FOUND, f"book {book_id} not found")
            assignments = ", ".join(f"{column} = ?" for column in updates)
            try:
                conn.execute(
                    f"UPDATE books SET {assignments} WHERE id = ?", [*updates.values(), int(book_id)]
                )
            except sqlite3.IntegrityError:
                raise ApiError(HTTPStatus.CONFLICT, "isbn is already used by another book") from None
            conn.commit()
            row = _fetch_book(conn, int(book_id))
        assert row is not None
        self._send(HTTPStatus.OK, _book_dict(row))

    def delete_book(self, book_id: str) -> None:
        with WRITE_LOCK, closing(self._connect()) as conn:
            open_loans: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_on IS NULL",
                (int(book_id),),
            ).fetchone()[0]
            if open_loans:
                raise ApiError(HTTPStatus.CONFLICT, f"book {book_id} is still on loan")
            cursor = conn.execute("DELETE FROM books WHERE id = ?", (int(book_id),))
            conn.commit()
            if cursor.rowcount == 0:
                raise ApiError(HTTPStatus.NOT_FOUND, f"book {book_id} not found")
        self._send(HTTPStatus.NO_CONTENT)

    # -- members ---------------------------------------------------------- #

    def _member_filter(self, params: Dict[str, List[str]]) -> Tuple[str, List[Any]]:
        clauses: List[str] = []
        args: List[Any] = []
        query = _query_str(params, "q", "")
        name = _query_str(params, "name", "")
        if name:
            clauses.append("m.name LIKE ? ESCAPE '\\'")
            args.append(like_pattern(name))
        if query:
            pattern = like_pattern(query)
            clauses.append("(m.name LIKE ? ESCAPE '\\' OR m.email LIKE ? ESCAPE '\\')")
            args.extend([pattern, pattern])
        if not clauses:
            return "", []
        return " WHERE " + " AND ".join(clauses), args

    def list_members(self) -> None:
        params = parse_qs(urlparse(self.path).query)
        page, per_page, offset = self._paging(params)
        clause, args = self._member_filter(params)
        with closing(self._connect()) as conn:
            total: int = int(
                conn.execute(f"SELECT COUNT(*) FROM members m{clause}", args).fetchone()[0]
            )
            rows = conn.execute(
                f"SELECT {MEMBER_COLUMNS} FROM members m{clause} ORDER BY m.id LIMIT ? OFFSET ?",
                [*args, per_page, offset],
            ).fetchall()
        self._send(
            HTTPStatus.OK, _list_payload([_member_dict(r) for r in rows], total, page, per_page)
        )

    def _member_payload(self, data: Dict[str, Any], *, partial: bool) -> Dict[str, Any]:
        _check_unknown(data, MEMBER_FIELDS)
        name = _text_field(data, "name", required=not partial, max_length=120)
        email = _email_field(data, required=not partial)
        if partial:
            updates = {
                key: value
                for key, value in (("name", name), ("email", email))
                if key in data
            }
            if not updates:
                raise ApiError(HTTPStatus.BAD_REQUEST, "no fields to update")
        else:
            updates = {"name": name, "email": email}
        return updates

    def create_member(self) -> None:
        payload = self._json_body()
        values = self._member_payload(payload, partial=False)
        with WRITE_LOCK, closing(self._connect()) as conn:
            try:
                cursor = conn.execute(
                    "INSERT INTO members (name, email) VALUES (?, ?)",
                    (values["name"], values["email"]),
                )
            except sqlite3.IntegrityError:
                raise ApiError(HTTPStatus.CONFLICT, f"member with email '{values['email']}' exists") from None
            conn.commit()
            row = _fetch_member(conn, int(cursor.lastrowid))
        assert row is not None
        self._send(HTTPStatus.CREATED, _member_dict(row))

    def get_member(self, member_id: str) -> None:
        with closing(self._connect()) as conn:
            row = _fetch_member(conn, int(member_id))
        if row is None:
            raise ApiError(HTTPStatus.NOT_FOUND, f"member {member_id} not found")
        self._send(HTTPStatus.OK, _member_dict(row))

    def update_member(self, member_id: str) -> None:
        payload = self._json_body()
        updates = self._member_payload(payload, partial=self.command == "PATCH")
        with WRITE_LOCK, closing(self._connect()) as conn:
            if conn.execute("SELECT id FROM members WHERE id = ?", (int(member_id),)).fetchone() is None:
                raise ApiError(HTTPStatus.NOT_FOUND, f"member {member_id} not found")
            assignments = ", ".join(f"{column} = ?" for column in updates)
            try:
                conn.execute(
                    f"UPDATE members SET {assignments} WHERE id = ?",
                    [*updates.values(), int(member_id)],
                )
            except sqlite3.IntegrityError:
                raise ApiError(HTTPStatus.CONFLICT, "email is already used by another member") from None
            conn.commit()
            row = _fetch_member(conn, int(member_id))
        assert row is not None
        self._send(HTTPStatus.OK, _member_dict(row))

    def delete_member(self, member_id: str) -> None:
        with WRITE_LOCK, closing(self._connect()) as conn:
            open_loans: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_on IS NULL",
                (int(member_id),),
            ).fetchone()[0]
            if open_loans:
                raise ApiError(HTTPStatus.CONFLICT, f"member {member_id} still has open loans")
            cursor = conn.execute("DELETE FROM members WHERE id = ?", (int(member_id),))
