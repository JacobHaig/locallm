```python
#!/usr/bin/env python3
"""A complete REST API for a library, built only on the standard library.

Endpoints
---------
Books:   GET/POST /books, GET/PUT/DELETE /books/{id}
Members: GET/POST /members, GET/PUT/DELETE /members/{id}
Loans:   GET/POST /loans, GET/PUT/DELETE /loans/{id}, POST /loans/{id}/return

All responses are JSON. Lists support ?page= and ?per_page= (max 100).
Books support a search with ?q= that matches title and author.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
import threading
import traceback
import unittest
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id INTEGER NOT NULL REFERENCES books(id),
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'returned'))
);
CREATE INDEX IF NOT EXISTS idx_loans_member_status ON loans(member_id, status);
CREATE INDEX IF NOT EXISTS idx_loans_book_status ON loans(book_id, status);
"""

MAX_OPEN_LOANS = 3


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _require_str(data: dict, field: str, max_len: int = 200) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"{field} is required and must be a non-empty string")
    value = value.strip()
    if len(value) > max_len:
        raise ApiError(400, f"{field} must be at most {max_len} characters")
    return value


def _require_int_id(data: dict, field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool):
        raise ApiError(400, f"{field} must be an integer")
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and re.fullmatch(r"\d+", value.strip()):
        parsed = int(value.strip())
    else:
        raise ApiError(400, f"{field} must be an integer")
    if parsed < 1:
        raise ApiError(400, f"{field} must be a positive integer")
    return parsed


def _parse_path_id(raw: str) -> int:
    try:
        parsed = int(raw)
    except ValueError:
        raise ApiError(400, "invalid id")
    if parsed < 1:
        raise ApiError(400, "invalid id")
    return parsed


def _optional_int(qs: dict, field: str) -> Optional[int]:
    raw = qs.get(field)
    if raw is None:
        return None
    try:
        parsed = int(raw[0])
    except ValueError:
        raise ApiError(400, f"{field} must be an integer")
    if parsed < 1:
        raise ApiError(400, f"{field} must be a positive integer")
    return parsed


def _validate_email(value: Any) -> str:
    if not isinstance(value, str):
        raise ApiError(400, "email must be a string")
    value = value.strip()
    if not value:
        raise ApiError(400, "email must not be empty")
    if len(value) > 320:
        raise ApiError(400, "email must be at most 320 characters")
    if not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", value):
        raise ApiError(400, "email is not valid")
    return value


def _validate_due_date(value: Any) -> str:
    if not isinstance(value, str):
        raise ApiError(400, "due_date must be a string in YYYY-MM-DD format")
    try:
        due = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(400, "due_date must be in YYYY-MM-DD format")
    if due < date.today():
        raise ApiError(400, "due_date cannot be in the past")
    return value


def _book_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "created_at": row["created_at"],
    }


def _member_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


def _loan_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "member_id": row["member_id"],
        "book_id": row["book_id"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "status": row["status"],
    }


ROUTES = [
    ("GET", re.compile(r"^/books/?$"), "handle_books_list"),
    ("POST", re.compile(r"^/books/?$"), "handle_books_create"),
    ("GET", re.compile(r"^/books/(?P<id>[^/]+)/?$"), "handle_book_get"),
    ("PUT", re.compile(r"^/books/(?P<id>[^/]+)/?$"), "handle_book_update"),
    ("DELETE", re.compile(r"^/books/(?P<id>[^/]+)/?$"), "handle_book_delete"),
    ("GET", re.compile(r"^/members/?$"), "handle_members_list"),
    ("POST", re.compile(r"^/members/?$"), "handle_members_create"),
    ("GET", re.compile(r"^/members/(?P<id>[^/]+)/?$"), "handle_member_get"),
    ("PUT", re.compile(r"^/members/(?P<id>[^/]+)/?$"), "handle_member_update"),
    ("DELETE", re.compile(r"^/members/(?P<id>[^/]+)/?$"), "handle_member_delete"),
    ("GET", re.compile(r"^/loans/?$"), "handle_loans_list"),
    ("POST", re.compile(r"^/loans/?$"), "handle_loan_create"),
    ("GET", re.compile(r"^/loans/(?P<id>[^/]+)/?$"), "handle_loan_get"),
    ("PUT", re.compile(r"^/loans/(?P<id>[^/]+)/?$"), "handle_loan_update"),
    ("DELETE", re.compile(r"^/loans/(?P<id>[^/]+)/?$"), "handle_loan_delete"),
    ("POST", re.compile(r"^/loans/(?P<id>[^/]+)/return/?$"), "handle_loan_return"),
]


class LibraryHTTPServer(ThreadingHTTPServer):
    def __init__(self, server_address, handler_class, db_path: str) -> None:
        self.db_path = db_path
        super().__init__(server_address, handler_class)
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()


class LibraryRequestHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    # -- plumbing --

    def _dispatch(self, method: str) -> None:
        try:
            path = urlsplit(self.path).path
            for route_method, pattern, handler in ROUTES:
                match = pattern.match(path)
                if route_method == method and match:
                    getattr(self, handler)(match)
                    return
            for _, pattern, _ in ROUTES:
                if pattern.match(path):
                    self._send_json(405, {"error": "method not allowed"})
                    return
            self._send_json(404, {"error": "not found"})
        except ApiError as exc:
            self._send_json(exc.status, {"error": exc.message})
        except Exception:
            traceback.print_exc()
            self._send_json(500, {"error": "internal server error"})

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.server.db_path)  # type: ignore[attr-defined]
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _query_params(self) -> dict:
        return parse_qs(urlsplit(self.path).query)

    def _read_json(self) -> dict:
        raw_length = self.headers.get("Content-Length")
        if not raw_length:
            raise ApiError(400, "Request body must be JSON")
        try:
            length = int(raw_length)
        except ValueError:
            raise ApiError(400, "Invalid Content-Length header")
        if length <= 0:
            raise ApiError(400, "Request body must be JSON")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "Invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError(400, "Request body must be a JSON object")
        return data

    def _pagination(self, qs: dict) -> tuple:
        raw_page = qs.get("page", ["1"])[0]
        raw_per_page = qs.get("per_page", ["20"])[0]
        try:
            page = int(raw_page)
            per_page = int(raw_per_page)
        except ValueError:
            raise ApiError(400, "page and per_page must be integers")
        if page < 1:
            raise ApiError(400, "page must be >= 1")
        if per_page < 1 or per_page > 100:
            raise ApiError(400, "per_page must be between 1 and 100")
        return page, per_page

   