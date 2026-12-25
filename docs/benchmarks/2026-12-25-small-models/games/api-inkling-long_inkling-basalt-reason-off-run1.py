```python
#!/usr/bin/env python3
"""Library REST API (standard library only).

Endpoints:
  Books:   GET/POST /books, GET/PUT/DELETE /books/{id}
  Members: GET/POST /members, GET/PUT/DELETE /members/{id}
  Loans:   GET /loans, POST /loans/borrow, GET /loans/{id},
           POST /loans/{id}/return, DELETE /loans/{id}

Run:  python library_api.py --db library.db --port 8000
Test: python library_api.py
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator, Optional
from urllib.parse import parse_qs, urlparse

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    year INTEGER,
    available INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    loan_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'returned'))
);
"""

MAX_OPEN_LOANS = 3
DEFAULT_LOAN_DAYS = 14


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        conn = self.connect()
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn


def _parse_id(raw: str, what: str) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ApiError(400, f"invalid {what} id")
    if value < 1:
        raise ApiError(400, f"invalid {what} id")
    return value


def _require_str(data: dict, field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' is required and must be a non-empty string")
    value = value.strip()
    if len(value) > 200:
        raise ApiError(400, f"'{field}' is too long (max 200 characters)")
    return value


def _require_int(data: dict, field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' is required and must be an integer")
    if value < 1:
        raise ApiError(400, f"'{field}' must be a positive integer")
    return value


def _optional_int(data: dict, field: str, lo: int, hi: int) -> Optional[int]:
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' must be an integer")
    if value < lo or value > hi:
        raise ApiError(400, f"'{field}' must be between {lo} and {hi}")
    return value


def _validate_date(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string in YYYY-MM-DD format")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ApiError(400, f"'{field}' must be a string in YYYY-MM-DD format")
    return value


def _valid_email(email: str) -> bool:
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def _paging(query: dict) -> tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["10"])[0])
    except (ValueError, IndexError):
        raise ApiError(400, "'page' and 'per_page' must be integers")
    if page < 1:
        raise ApiError(400, "'page' must be >= 1")
    if per_page < 1 or per_page > 100:
        raise ApiError(400, "'per_page' must be between 1 and 100")
    return page, per_page


def _like_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _list_response(items: list, total: int, page: int, per_page: int) -> dict:
    return {
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": math.ceil(total / per_page) if total else 0,
    }


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    # -- plumbing ------------------------------------------------------
    @property
    def db(self) -> Database:
        return self.server.db  # type: ignore[attr-defined]

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = self.db.connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_empty(self, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise ApiError(400, "invalid Content-Length")
        if length <= 0:
            raise ApiError(400, "request body must be a JSON object")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError(400, "request body must be a JSON object")
        return data

    def _handle(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            segments = [s for s in parsed.path.split("/") if s]
            query = parse_qs(parsed.query, keep_blank_values=True)
            self._route(method, segments, query)
        except ApiError as e:
            self._send_json(e.status, {"error": e.message})
        except Exception:
            self._send_json(500, {"error": "internal server error"})

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    # -- routing --------------------------------------------------------
    def _route(self, method: str, segments: list, query: dict) -> None:
        if not segments:
            raise ApiError(404, "not found")
        resource, rest = segments[0], segments[1:]
        if resource == "books":
            self._books(method, rest, query)
        elif resource == "members":
            self._members(method, rest, query)
        elif resource == "loans":
            self._loans(method, rest, query)
        else:
            raise ApiError(404, "not found")

    def _books(self, method: str, rest: list, query: dict) -> None:
        if not rest:
            if method == "GET":
                self._send_json(200, self._list_books(query))
            elif method == "POST":
                self._send_json(201, self._create_book(self._read_json()))
            else:
                raise ApiError(405, "method not allowed")
            return
        if len(rest) == 1:
            book_id = _parse_id(rest[0], "book")
            if method == "GET":
                self._send_json(200, self._get_book(book_id))
            elif method == "PUT":
                self._send_json(200, self._update_book(book_id, self._read_json()))
            elif method == "DELETE":
                self._delete_book(book_id)
                self._send_empty(204)
            else:
                raise ApiError(405, "method not allowed")
            return
        raise ApiError(404, "not found")

    def _members(self, method: str, rest: list, query: dict) -> None:
        if not rest:
            if method == "GET":
                self._send_json(200, self._list_members(query))
            elif method == "POST":
                self._send_json(201, self._create_member(self._read_json()))
            else:
                raise ApiError(405, "method not allowed")
            return
        if len(rest) == 1:
            member_id = _parse_id(rest[0], "member")
            if method == "GET":
                self._send_json(200, self._get_member(member_id))
            elif method == "PUT":
                self._send_json(200, self._update_member(member_id, self._read_json()))
            elif method == "DELETE":
                self._delete_member(member_id)
                self._send_empty(204)
            else:
                raise ApiError(405, "method not allowed")
            return
        raise ApiError(404, "not found")

    def _loans(self, method: str, rest: list, query: dict) -> None:
        if not rest:
            if method == "GET":
                self._send_json(200, self._list_loans(query))
            else:
                raise ApiError(405, "method not allowed")
            return
        if rest[0] == "borrow":
            if method == "POST" and len(rest) == 1:
                self._send_json(201, self._borrow(self._read_json()))
            else:
                raise ApiError(405, "method not allowed")
            return
        if len(rest) == 2 and rest[1] == "return":
            loan_id = _parse_id(rest[0], "loan")
            if method == "POST":
                self._send_json(200, self._return_loan(loan_id))
            else:
                raise ApiError(405, "method not allowed")
            return
        if len(rest) == 1:
            loan_id = _parse_id(rest[0], "loan")
            if method == "GET":
                self._send_json(200, self._get_loan(loan_id))
            elif method == "DELETE":
                self._delete_loan(loan_id)
                self._send_empty(204)
            else:
                raise ApiError(405, "method not allowed")
            return
        raise ApiError(404, "not found")

    # -- books ----------------------------------------------------------
    def _list_books(self, query: dict) -> dict:
        page, per_page = _paging(query)
        q = (query.get("q", [""])[0] or "").strip()
        where, params = "", []
        if q:
            where = "WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\'"
            params = [f"%{_like_escape(q)}%", f"%{_like_escape(q)}%"]
        with self._conn() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS c FROM books {where}", params).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        return _list_response([dict(r) for r in rows], total, page, per_page)

    def _get_book(self, book_id: int) -> dict:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            raise ApiError(404, "book not found")
        return dict(row)

    def _create_book(self, data: dict) -> dict:
        title = _require_str(data, "title")
        author = _require_str(data, "author")
        isbn = data.get("isbn")
        if isbn is not None:
            if not isinstance(isbn, str) or not isbn.strip():
                raise ApiError(400, "'isbn'