```python
#!/usr/bin/env python3
"""A complete library REST API in a single file, using only the standard library.

Resources
---------
books    : id, title, author, isbn, year
members  : id, name, email
loans    : id, book_id, member_id, borrowed_at, due_date, returned_at

Endpoints
---------
GET    /health
GET    /books?page=&per_page=&q=&available=
POST   /books
GET    /books/{id}
PUT    /books/{id}          (full replacement)
PATCH  /books/{id}          (partial update)
DELETE /books/{id}
GET    /members?page=&per_page=&q=
POST   /members
GET    /members/{id}
PUT    /members/{id}
PATCH  /members/{id}
DELETE /members/{id}
GET    /members/{id}/loans?page=&per_page=&status=&overdue=
GET    /loans?page=&per_page=&member_id=&book_id=&status=&overdue=
POST   /loans               (borrow)
GET    /loans/{id}
PATCH  /loans/{id}          (extend the due date)
POST   /loans/{id}/return   (return)
DELETE /loans/{id}

Rules
-----
* a member may have at most ``MAX_OPEN_LOANS`` (3) open loans
* a book may only be on one open loan
* loans default to a due date 14 days in the future

Run
---
python library_api.py serve [--host HOST] [--port PORT] [--db PATH]
python library_api.py test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Match, Optional, Pattern, Set, Tuple
from urllib.parse import parse_qs, urlparse

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

MAX_OPEN_LOANS = 3
DEFAULT_LOAN_DAYS = 14
MAX_DUE_DATE_DAYS = 365

MAX_TITLE_LENGTH = 200
MAX_AUTHOR_LENGTH = 200
MAX_ISBN_LENGTH = 32
MAX_NAME_LENGTH = 200
MAX_EMAIL_LENGTH = 254

DEFAULT_PER_PAGE = 20
MAX_PER_PAGE = 100
MAX_PAGE = 100_000

DATE_FORMAT = "%Y-%m-%d"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

HandlerResult = Tuple[int, Optional[Dict[str, Any]]]

_UNSET = object()

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    title  TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn   TEXT UNIQUE,
    year   INTEGER
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_books_title_author ON books (title, author);

CREATE TABLE IF NOT EXISTS members (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES books (id) ON DELETE CASCADE,
    member_id   INTEGER NOT NULL REFERENCES members (id) ON DELETE CASCADE,
    borrowed_at TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    returned_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_loans_book   ON loans (book_id);
CREATE INDEX IF NOT EXISTS idx_loans_member ON loans (member_id);
"""


# --------------------------------------------------------------------------- #
# Errors and helpers
# --------------------------------------------------------------------------- #


class ApiError(Exception):
    """An error that is turned into a JSON body and an HTTP status code."""

    def __init__(self, status: int, message: str, field: Optional[str] = None) -> None:
        super().__init__(message)
        self.status = int(status)
        self.message = message
        self.field = field

    def as_payload(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"error": self.message, "status": self.status}
        if self.field is not None:
            payload["field"] = self.field
        return payload


def _today() -> date:
    return date.today()


def _iso_now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _parse_iso_date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string in YYYY-MM-DD format", field)
    try:
        return datetime.strptime(value.strip(), DATE_FORMAT).date()
    except ValueError:
        raise ApiError(400, f"'{field}' must be a date in YYYY-MM-DD format", field) from None


def _due_date_from(data: Dict[str, Any], field: str = "due_date") -> date:
    if field not in data or data[field] is None:
        raise ApiError(
            400, f"'{field}' is required and must be a date in YYYY-MM-DD format", field
        )
    return _parse_iso_date(data[field], field)


def _reject_unknown_fields(data: Dict[str, Any], allowed: Set[str]) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ApiError(400, f"unknown field(s): {', '.join(unknown)}", unknown[0])


def _require_text(data: Dict[str, Any], field: str, max_length: int) -> str:
    if field not in data:
        raise ApiError(400, f"'{field}' is required", field)
    value = data[field]
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string", field)
    cleaned = value.strip()
    if not cleaned:
        raise ApiError(400, f"'{field}' must not be empty", field)
    if len(cleaned) > max_length:
        raise ApiError(400, f"'{field}' must be at most {max_length} characters", field)
    return cleaned


def _optional_text(data: Dict[str, Any], field: str, max_length: int) -> Optional[str]:
    value = data[field]
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string or null", field)
    cleaned = value.strip()
    if len(cleaned) > max_length:
        raise ApiError(400, f"'{field}' must be at most {max_length} characters", field)
    return cleaned or None


def _require_int(
    data: Dict[str, Any],
    field: str,
    minimum: Optional[int] = None,
    maximum: Optional[int] = None,
) -> int:
    if field not in data:
        raise ApiError(400, f"'{field}' is required", field)
    value = data[field]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' must be an integer", field)
    if minimum is not None and value < minimum:
        raise ApiError(400, f"'{field}' must be >= {minimum}", field)
    if maximum is not None and value > maximum:
        raise ApiError(400, f"'{field}' must be <= {maximum}", field)
    return value


def _check_query_keys(query: Dict[str, List[str]], allowed: Set[str]) -> None:
    unknown = sorted(set(query) - allowed)
    if unknown:
        raise ApiError(400, f"unknown query parameter(s): {', '.join(unknown)}", unknown[0])


def _query_text(query: Dict[str, List[str]], name: str) -> Optional[str]:
    values = query.get(name)
    if not values:
        return None
    text = values[0].strip()
    return text or None


def _query_bool(query: Dict[str, List[str]], name: str) -> Optional[bool]:
    values = query.get(name)
    if not values:
        return None
    raw = values[0].strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    raise ApiError(400, f"'{name}' must be a boolean (true/false)", name)


def _query_int(
    query: Dict[str, List[str]],
    name: str,
    default: Optional[int],
    minimum: Optional[int] = None,
    maximum: Optional[int] = None,
) -> Optional[int]:
    values = query.get(name)
    if not values or values[0].strip() == "":
        return default
    raw = values[0].strip()
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, f"'{name}' must be an integer", name) from None
    if minimum is not None and value < minimum:
        raise ApiError(400, f"'{name}' must be >= {minimum}", name)
    if maximum is not None and value > maximum:
        raise ApiError(400, f"'{name}' must be <= {maximum}", name)
    return value


def _paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    page = _query_int(query, "page", 1, minimum=1, maximum=MAX_PAGE)
    per_page = _query_int(query, "per_page", DEFAULT_PER_PAGE, minimum=1, maximum=MAX_PER_PAGE)
    return int(page), int(per_page)  # type: ignore[arg-type]


def _paged(items: List[Dict[str, Any]], page: int, per_page: int, total: int) -> Dict[str, Any]:
    return {
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": (total + per_page - 1) // per_page,
    }


def _integrity_error(exc: sqlite3.IntegrityError) -> ApiError:
    text = str(exc)
    if "isbn" in text:
        return ApiError(409, "a book with this isbn already exists", "isbn")
    if "email" in text:
        return ApiError(409, "a member with this email already exists", "email")
    return ApiError(409, "this book already exists (same title and author)")


# --------------------------------------------------------------------------- #
# Validation of request bodies
# --------------------------------------------------------------------------- #

BOOK_FIELDS = {"title", "author", "isbn", "year"}
MEMBER_FIELDS = {"name", "email"}
LOAN_CREATE_FIELDS = {"book_id", "member_id", "due_date"}
LOAN_UPDATE_FIELDS = {"due_date"}


def _validate_book(data: Dict[str, Any], partial: bool) -> Dict[str, Any]:
    _reject_unknown_fields(data, BOOK_FIELDS)
    if partial and not data:
        raise ApiError(400, "request body must contain at least one updatable field", "body")
    payload: Dict[str, Any] = {}
    if "title" in data or not partial:
        payload["title"] = _require_text(data, "title", MAX_TITLE_LENGTH)
    if "author" in data or not partial:
        payload["author"] = _require_text(data, "author", MAX_AUTHOR_LENGTH)
    if "isbn" in data:
        payload["isbn"] = _optional_text(data, "isbn", MAX_ISBN_LENGTH)
    elif not partial:
        payload["isbn"] = None
    if "year" in data:
        payload["year"] = _require_int(data, "year", minimum=0, maximum=9999)
    elif not partial:
        payload["year"] = None
    return payload


def _validate_member(data: Dict[str, Any], partial: bool) -> Dict[str, Any]:
    _reject_unknown_fields(data, MEMBER_FIELDS)
    if partial and not data:
        raise ApiError(400, "request body must contain at least one updatable field", "body")
    payload: Dict[str, Any] = {}
    if "name" in data or not partial:
        payload["name"] = _require_text(data, "name", MAX_NAME_LENGTH)
    if "email" in data or not partial:
        email = _require_text(data, "email", MAX_EMAIL_LENGTH)
        if not EMAIL_RE.match(email):
            raise ApiError(400, "'email' must be a valid email address", "email")
        payload["email"] = email
    return payload


# --------------------------------------------------------------------------- #
# Database
# --------------------------------------------------------------------------- #


class Database:
    """Tiny SQLite wrapper used by the HTTP handler."""

    def __init__(self, path: str) -> None:
        self.path = path

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def init_schema(self) -> None:
        connection = self.connect()
        try:
            connection.executescript(SCHEMA)
            connection.commit()
        finally:
            connection.close()

    def reset(self) -> None:
        connection = self.connect()
        try:
            connection.execute("DELETE FROM loans")
            connection.execute("DELETE FROM books")
            connection.execute("DELETE FROM members")
            connection.commit()
        finally:
            connection.close()


BOOK_SELECT = (
    "SELECT b.id, b.title, b.author, b.isbn, b.year, l.id AS open_loan_id "
    "FROM books b LEFT JOIN loans l ON l.book_id = b.id AND l.returned_at IS NULL"
)

MEMBER_SELECT = (
    "SELECT m.id, m.name, m.email, "
    "(SELECT COUNT(*) FROM loans l WHERE l.member_id = m.id AND l.returned_at IS NULL) "
    "AS open_loans FROM members m"
)

LOAN_SELECT = (
    "SELECT l.id, l.book_id, l.member_id, l.borrowed_at, l.due_date, l.returned_at, "
    "b.title AS book_title, b.author AS book_author, "
    "m.name AS member_name, m.email AS member_email "
    "FROM loans l JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id"
)


def book_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "year": row["year"],
        "available": row["open_loan_id"] is None,
        "open_loan_id": row["open_loan_id"],
    }


def member_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "open_loans": row["open_loans"],
    }


def loan_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    is_open = row["returned_at"] is None
    due = date.fromisoformat(row["due_date"])
    today = _today()
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "book_title": row["book_title"],
        "book_author": row["book_author"],
        "member_id": row["member_id"],
        "member_name": row["member_name"],
        "member_email": row["member_email"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "is_open": is_open,
        "overdue": bool(is_open and due < today),
        "days_until_due": (due - today).days,
    }


def _fetch_book(connection: sqlite3.Connection, pk: int) -> Optional[Dict[str, Any]]:
    row = connection.execute(f"{BOOK_SELECT} WHERE b.id = ?", (pk,)).fetchone()
    return book_to_dict(row) if row is not None else None


def _fetch_member(connection: sqlite3.Connection, pk: int) -> Optional[Dict[str, Any]]:
    row = connection.execute(f"{MEMBER_SELECT} WHERE m.id = ?", (pk,)).fetchone()
    return member_to_dict(row) if row is not None else None


def _fetch_loan(connection: sqlite3.Connection, pk: int) -> Optional[Dict[str, Any]]:
    row = connection.execute(f"{LOAN_SELECT} WHERE l.id = ?", (pk,)).fetchone()
    return loan_to_dict(row) if row is not None else None


# --------------------------------------------------------------------------- #
# Routing
# --------------------------------------------------------------------------- #

ROUTES: List[Tuple[str, Pattern[str], str]] = [
    ("GET", re.compile(r"^/health$"), "_health"),
    ("GET", re.compile(r"^/books$"), "_list_books"),
    ("POST", re.compile(r"^/books$"), "_create_book"),
    ("GET", re.compile(r"^/books/(?P<pk>\d+)$"), "_get_book"),
    ("PUT", re.compile(r"^/books/(?P<pk>\d+)$"), "_update_book"),
    ("PATCH", re.compile(r"^/books/(?P<pk>\d+)$"), "_update_book"),
    ("DELETE", re.compile(r"^/books/(?P<pk>\d+)$"), "_delete_book"),
    ("GET", re.compile(r"^/members$"), "_list_members"),
    ("POST", re.compile(r"^/members$"), "_create_member"),
    ("GET", re.compile(r"^/members/(?P<pk>\d+)$"), "_get_member"),
    ("PUT", re.compile(r"^/members/(?P<pk>\d+)$"), "_update_member"),
    ("PATCH", re.compile(r"^/members/(?P<pk>\d+)$"), "_update_member"),
    ("DELETE", re.compile(r"^/members/(?P<pk>\d+)$"), "_delete_member"),
    ("GET", re.compile(r"^/members/(?P<pk>\d+)/loans$"), "_list_member_loans"),
    ("GET", re.compile(r"^/loans$"), "_list_loans"),
    ("POST", re.compile(r"^/loans$"), "_create_loan"),
    ("GET", re.compile(r"^/loans/(?P<pk>\d+)$"), "_get_loan"),
    ("PATCH", re.compile(r"^/loans/(?P<pk>\d+)$"), "_update_loan"),
    ("POST", re.compile(r"^/loans/(?P<pk>\d+)/return$"), "_return_loan"),
    ("DELETE", re.compile(r"^/loans/(?P<pk>\d+)$"), "_delete_loan"),
]


# --------------------------------------------------------------------------- #
# HTTP handler
# --------------------------------------------------------------------------- #


class LibraryHandler(BaseHTTPRequestHandler):
    """Standard library HTTP handler implementing the library REST API."""

    db_path: str = ":memory:"
    server_version = "LibraryAPI/1.0"
    sys_version = ""

    # ---- verbs ---------------------------------------------------------- #

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Silence the default request logging (keeps test output clean)."""
        return

    # ---- plumbing ------------------------------------------------------- #

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if len(path) > 1:
            path = path.rstrip("/") or "/"
        query = parse_qs(parsed.query, keep_blank_values=True)

        allowed: List[str] = []
        for route_method, pattern, handler_name in ROUTES:
            match = pattern.match(path)
            if match is None:
                continue
            allowed.append(route_method)
            if route_method != method:
                continue
            try:
                status, payload = self._invoke(handler_name, match, query)
            except ApiError as exc:
                status, payload = exc.status, exc.as_payload()
            except sqlite3.Error as exc:  # pragma: no cover - defensive
                self._respond(500, {"error": f"database error: {exc}"})
                return
            self._respond(status, payload)
            return

        if allowed:
            self._respond(
                HTTPStatus.METHOD_NOT_ALLOWED,
                {"error": f"{method} is not allowed for {path}", "status": 405},
                {"Allow": ", ".join(sorted(set(allowed)))},
            )
        else:
            self._respond(
                HTTPStatus.NOT_FOUND,
                {"error": f"no route for {method} {path}", "status": 404},
            )

    def _invoke(
        self,
        handler_name: str,
        match: Match[str],
        query: Dict[str, List[str]],
    ) -> HandlerResult:
        handler = getattr(self, handler_name)
        connection = Database(self.db_path).connect()
        try:
            result = handler(connection, match, query)
            connection.commit()
            return result
        except ApiError:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _respond(
        self,
        status: int,
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        body = b""
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise ApiError(400, "request body is required and must be a JSON object", "body")
        try:
            length = int(raw_length)
        except ValueError:
            raise ApiError(400, "invalid Content-Length header", "body") from None
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw.strip():
            raise ApiError(400, "request body must be a JSON object", "body")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "request body must be valid JSON", "body") from None
        if not isinstance(data, dict):
            raise ApiError(400, "request body must be a JSON object", "body")
        return data

    def _path_id(self, match: Match[str]) -> int:
        return int(match.group("pk"))

    # ---- endpoints ------------------------------------------------------ #

    def _health(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        return 200, {
            "status": "ok",
            "max_open_loans": MAX_OPEN_LOANS,
            "default_loan_days": DEFAULT_LOAN_DAYS,
            "server_time": _iso_now(),
        }

    # books

    def _list_books(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, {"page", "per_page", "q", "available"})
        page, per_page = _paging(query)
        search = _query_text(query, "q")
        available = _query_bool(query, "available")

        clauses: List[str] = []
        params: List[Any] = []
        if search:
            like = f"%{search}%"
            clauses.append("(b.title LIKE ? COLLATE NOCASE OR b.author LIKE ? COLLATE NOCASE)")
            params.extend([like, like])
        if available is not None:
            clauses.append("l.id IS NULL" if available else "l.id IS NOT NULL")
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        join = " LEFT JOIN loans l ON l.book_id = b.id AND l.returned_at IS NULL"

        total = connection.execute(
            f"SELECT COUNT(*) AS total FROM books b{join}{where}", params
        ).fetchone()["total"]
        rows = connection.execute(
            f"{BOOK_SELECT}{where} ORDER BY b.id LIMIT ? OFFSET ?",
            [*params, per_page, (page - 1) * per_page],
        ).fetchall()
        return 200, _paged([book_to_dict(row) for row in rows], page, per_page, total)

    def _create_book(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        payload = _validate_book(self._read_json(), partial=False)
        try:
            cursor = connection.execute(
                "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
                (payload["title"], payload["author"], payload["isbn"], payload["year"]),
            )
        except sqlite3.IntegrityError as exc:
            raise _integrity_error(exc) from exc
        book = _fetch_book(connection, int(cursor.lastrowid))
        assert book is not None
        return 201, book

    def _get_book(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        book = _fetch_book(connection, self._path_id(match))
        if book is None:
            raise ApiError(404, f"book {self._path_id(match)} not found")
        return 200, book

    def _update_book(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        pk = self._path_id(match)
        partial = self.command == "PATCH"
        payload = _validate_book(self._read_json(), partial=partial)
        if _fetch_book(connection, pk) is None:
            raise ApiError(404, f"book {pk} not found")
        if payload:
            assignments = ", ".join(f"{key} = ?" for key in payload)
            try:
                connection.execute(
                    f"UPDATE books SET {assignments} WHERE id = ?", [*payload.values(), pk]
                )
            except sqlite3.IntegrityError as exc:
                raise _integrity_error(exc) from exc
        book = _fetch_book(connection, pk)
        assert book is not None
        return 200, book

    def _delete_book(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        pk = self._path_id(match)
        exists = connection.execute("SELECT id FROM books WHERE id = ?", (pk,)).fetchone()
        if exists is None:
            raise ApiError(404, f"book {pk} not found")
        open_loans = connection.execute(
            "SELECT COUNT(*) AS total FROM loans WHERE book_id = ? AND returned_at IS NULL", (pk,)
        ).fetchone()["total"]
        if open_loans:
            raise ApiError(409, f"book {pk} cannot be deleted while it is on loan")
        connection.execute("DELETE FROM books WHERE id = ?", (pk,))
        return 204, None

    # members

    def _list_members(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, {"page", "per_page", "q"})
        page, per_page = _paging(query)
        search = _query_text(query, "q")
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            like = f"%{search}%"
            clauses.append("(m.name LIKE ? COLLATE NOCASE OR m.email LIKE ? COLLATE NOCASE)")
            params.extend([like, like])
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        total = connection.execute(
            f"SELECT COUNT(*) AS total FROM members m{where}", params
        ).fetchone()["total"]
        rows = connection.execute(
            f"{MEMBER_SELECT}{where} ORDER BY m.id LIMIT ? OFFSET ?",
            [*params, per_page, (page - 1) * per_page],
        ).fetchall()
        return 200, _paged([member_to_dict(row) for row in rows], page, per_page, total)

    def _create_member(self, connection: sqlite3.Connection, match: Match[str], query: Dict[str, List[str]]) -> HandlerResult:
        _check_query_keys(query, set())
        payload = _validate_member(self._read_json(), partial=False)
        try:
            cursor = connection.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                (payload["name"], payload["email"]),
            )
        except sqlite3.IntegrityError as exc:
            raise ApiError(409, "a member