```python
#!/usr/bin/env python3
"""A small REST API for a library.

Standard library only (http.server + sqlite3). Run directly to start the
server (default port 8080) or run the tests with: python library_api.py
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib import parse as urlparse
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MAX_PER_PAGE = 100
DEFAULT_PER_PAGE = 10
DEFAULT_LOAN_DAYS = 14
MAX_LOANS_PER_MEMBER = 3

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT,
    year INTEGER
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    due_date TEXT NOT NULL,
    returned_at TEXT,
    created_at TEXT NOT NULL
);
"""


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------- helpers

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def default_due_date() -> str:
    return (datetime.now(timezone.utc).date() + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()


def valid_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def parse_id(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, "invalid id")
    if value < 1:
        raise ApiError(400, "invalid id")
    return value


def required_str(data: Dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' is required and must be a non-empty string")
    return value.strip()


def optional_str(data: Dict[str, Any], field: str) -> Optional[str]:
    value = data.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string")
    value = value.strip()
    return value or None


def required_int(data: Dict[str, Any], field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' is required and must be an integer")
    if value < 1:
        raise ApiError(400, f"'{field}' must be a positive integer")
    return value


def optional_int(data: Dict[str, Any], field: str, minimum: int = 0, maximum: int = 2100) -> Optional[int]:
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' must be an integer")
    if value < minimum or value > maximum:
        raise ApiError(400, f"'{field}' must be between {minimum} and {maximum}")
    return value


def int_query(query: Dict[str, List[str]], name: str, default: int, minimum: int = 1, maximum: Optional[int] = None) -> int:
    raw = query.get(name, [None])[0]
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, f"'{name}' must be an integer")
    if value < minimum:
        raise ApiError(400, f"'{name}' must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ApiError(400, f"'{name}' must be <= {maximum}")
    return value


def check_unknown(data: Dict[str, Any], allowed: set) -> None:
    unknown = set(data) - allowed
    if unknown:
        raise ApiError(400, f"unknown field(s): {', '.join(sorted(unknown))}")


# ---------------------------------------------------------------- database

class LibraryDB:
    def __init__(self, path: str):
        self.path = path
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def one(self, sql: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(sql, params).fetchone()

    def all(self, sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(sql, params).fetchall()

    def execute(self, sql: str, params: Tuple = ()) -> int:
        with self.connect() as conn:
            cur = conn.execute(sql, params)
            return cur.lastrowid or 0


# ---------------------------------------------------------------- server

class LibraryRequestHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # keep test output clean
        pass

    def _db(self) -> LibraryDB:
        return self.server.db  # type: ignore[attr-defined]

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> Dict[str, Any]:
        length_header = self.headers.get("Content-Length")
        if not length_header:
            return {}
        try:
            length = int(length_header)
        except ValueError:
            raise ApiError(400, "invalid Content-Length")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError(400, "JSON body must be an object")
        return data

    def _route(self) -> Tuple[List[str], Dict[str, List[str]]]:
        parts = [p for p in urlparse.urlsplit(self.path).path.split("/") if p]
        query = urlparse.parse_qs(urlparse.urlsplit(self.path).query)
        return parts, query

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        try:
            parts, query = self._route()
            if parts == ["health"] and method == "GET":
                return self._send_json(200, {"status": "ok"})
            if not parts:
                raise ApiError(404, "not found")
            resource, rest = parts[0], parts[1:]
            if resource == "books":
                return self._handle_books(method, rest, query)
            if resource == "members":
                return self._handle_members(method, rest, query)
            if resource == "loans":
                return self._handle_loans(method, rest, query)
            raise ApiError(404, "not found")
        except ApiError as e:
            self._send_json(e.status, {"error": e.message})
        except Exception:
            self._send_json(500, {"error": "internal server error"})

    # ------------------------------------------------------- books

    def _handle_books(self, method: str, rest: List[str], query: Dict[str, List[str]]) -> None:
        if not rest:
            if method == "GET":
                return self._list_books(query)
            if method == "POST":
                return self._create_book()
            raise ApiError(405, "method not allowed")
        if len(rest) == 1:
            book_id = parse_id(rest[0])
            if method == "GET":
                return self._get_book(book_id)
            if method == "PUT":
                return self._update_book(book_id)
            if method == "DELETE":
                return self._delete_book(book_id)
            raise ApiError(405, "method not allowed")
        raise ApiError(404, "not found")

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page = int_query(query, "page", 1, 1)
        per_page = int_query(query, "per_page", DEFAULT_PER_PAGE, 1, MAX_PER_PAGE)
        q = (query.get("q", [""])[0] or "").strip()
        clauses: List[str] = []
        params: List[Any] = []
        if q:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            like = f"%{q}%"
            params.extend([like, like])
        where = " AND ".join(clauses) if clauses else "1=1"
        db = self._db()
        total = db.one(f"SELECT COUNT(*) AS c FROM books WHERE {where}", tuple(params))["c"]
        offset = (page - 1) * per_page
        rows = db.all(
            f"SELECT id, title, author, isbn, year FROM books WHERE {where} ORDER BY id LIMIT ? OFFSET ?",
            (*params, per_page, offset),
        )
        total_pages = (total + per_page - 1) // per_page if total else 0
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_book(self) -> None:
        data = self._read_json()
        check_unknown(data, {"title", "author", "isbn", "year"})
        title = required_str(data, "title")
        author = required_str(data, "author")
        isbn = optional_str(data, "isbn")
        year = optional_int(data, "year", 0, 2100)
        db = self._db()
        new_id = db.execute(
            "INSERT INTO books(title, author, isbn, year) VALUES (?, ?, ?, ?)",
            (title, author, isbn, year),
        )
        row = db.one("SELECT id, title, author, isbn, year FROM books WHERE id = ?", (new_id,))
        self._send_json(201, dict(row))

    def _get_book(self, book_id: int) -> None:
        row = self._db().one("SELECT id, title, author, isbn, year FROM books WHERE id = ?", (book_id,))
        if not row:
            raise ApiError(404, "book not found")
        self._send_json(200, dict(row))

    def _update_book(self, book_id: int) -> None:
        db = self._db()
        row = db.one("SELECT id FROM books WHERE id = ?", (book_id,))
        if not row:
            raise ApiError(404, "book not found")
        data = self._read_json()
        check_unknown(data, {"title", "author", "isbn", "year"})
        fields: Dict[str, Any] = {}
        if "title" in data:
            fields["title"] = required_str(data, "title")
        if "author" in data:
            fields["author"] = required_str(data, "author")
        if "isbn" in data:
            fields["isbn"] = optional_str(data, "isbn")
        if "year" in data:
            fields["year"] = optional_int(data, "year", 0, 2100)
        if not fields:
            raise ApiError(400, "no updatable fields provided")
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        db.execute(f"UPDATE books SET {set_clause} WHERE id = ?", (*fields.values(), book_id))
        row = db.one("SELECT id, title, author, isbn, year FROM books WHERE id = ?", (book_id,))
        self._send_json(200, dict(row))

    def _delete_book(self, book_id: int) -> None:
        db = self._db()
        row = db.one("SELECT id FROM books WHERE id = ?", (book_id,))
        if not row:
            raise ApiError(404, "book not found")
        loans = db.one("SELECT COUNT(*) AS c FROM loans WHERE book_id = ?", (book_id,))["c"]
        if loans:
            raise ApiError(409, "book has loans and cannot be deleted")
        db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self._send_no_content()

    # ------------------------------------------------------- members

    def _handle_members(self, method: str, rest: List[str], query: Dict[str, List[str]]) -> None:
        if not rest:
            if method == "GET":
                return self._list_members(query)
            if method == "POST":
                return self._create_member()
            raise ApiError(405, "method not allowed")
        if len(rest) == 1:
            member_id = parse_id(rest[0])
            if method == "GET":
                return self._get_member(member_id)
            if method == "PUT":
                return self._update_member(member_id)
            if method == "DELETE":
                return self._delete_member(member_id)
            raise ApiError(405, "method not allowed")
        raise ApiError(404, "not found")

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        page = int_query(query, "page", 1, 1)
        per_page = int_query(query, "per_page", DEFAULT_PER_PAGE, 1, MAX_PER_PAGE)
        db = self._db()
        total = db.one("SELECT COUNT(*) AS c FROM members")["c"]
        offset = (page - 1) * per_page
        rows = db.all(
            "SELECT id, name, email, created_at FROM members ORDER BY id LIMIT ? OFFSET ?",
            (per_page, offset),
        )
        total_pages = (total + per_page - 1) // per_page if total else 0
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_member(self) -> None:
        data = self._read_json()
        check_unknown(data, {"name", "email"})
        name = required_str(data, "name")
        email = optional_str(data, "email")
        if email is not None and "@" not in email:
            raise ApiError(400, "'email' is invalid")
        db = self._db()
        new_id = db.execute(
            "INSERT INTO members(name, email, created_at) VALUES (?, ?, ?)",
            (name, email, utc_now_iso()),
        )
        row = db.one("SELECT id, name, email, created_at FROM members WHERE id = ?", (new_id,))
        self._send_json(201, dict(row))

    def _get_member(self, member_id: int) -> None:
        row = self._db().one("SELECT id, name, email, created_at FROM members WHERE id = ?", (member_id,))
        if not row:
            raise ApiError(404, "member not found")
        self._send_json(200, dict(row))

    def _update_member(self, member_id: int) -> None:
        db = self._db()
        row = db.one("SELECT id FROM members WHERE id = ?", (member_id,))
        if not row:
            raise ApiError(404, "member not found")
        data = self._read_json()
        check_unknown(data, {"name", "email"})
        fields: Dict[str, Any] = {}
        if "name" in data:
            fields["name"] = required_str(data, "name")
        if "email" in data:
            email = optional_str(data, "email")
            if email is not None and "@" not in email:
                raise ApiError(400, "'email' is invalid")
            fields["email"] = email
        if not fields:
            raise ApiError(400, "no updatable fields provided")
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        db.execute(f"UPDATE members SET {set_clause} WHERE id = ?", (*fields.values(), member_id))
        row = db.one("SELECT id, name, email, created_at FROM members WHERE id = ?", (member_id,))
        self._send_json(200, dict(row))

    def _delete_member(self, member_id: int) -> None:
        db = self._db()
        row = db.one("SELECT id FROM members WHERE id = ?", (member_id,))
        if not row:
            raise ApiError(404, "member not found")
        loans = db.one("SELECT COUNT(*) AS c FROM loans WHERE member_id = ?", (member_id,))["c"]
        if loans:
            raise ApiError(409, "member has loans and cannot be deleted")
        db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self._send_no_content()

    # ------------------------------------------------------- loans

    def _handle_loans(self, method: str, rest: List[str], query: Dict[str, List[str]]) -> None:
        if not rest:
            if method == "GET":
                return self._list_loans(query)
            if method == "POST":
                return self._create_loan()
            raise ApiError(405, "method not allowed")
        if len(rest) == 1:
            loan_id = parse_id(rest[0])
            if method == "GET":
                return self._get_loan(loan_id)
            if method == "PUT":
                return self._update_loan(loan_id)
            if method == "DELETE":
                return self._delete_loan(loan_id)
            raise ApiError(405, "method not allowed")
        if len(rest) == 2 and rest[1] == "return":
            if method == "POST":
                return self._return_loan(parse_id(rest[0]))
            raise ApiError(405, "method not allowed")
        raise ApiError(404, "not found")

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        page = int_query(query, "page", 1, 1)
        per_page = int_query(query, "per_page", DEFAULT_PER_PAGE, 1, MAX_PER_PAGE)
        clauses: List[str] = []
        params: List[Any] = []
        for key in ("member_id", "book_id"):
            raw = query.get(key, [None])[0]
            if raw is None:
                continue
            try:
                value = int(raw)
            except ValueError:
                raise ApiError(400, f"'{key}' must be an integer")
            clauses.append(f"{key} = ?")
            params.append(value)
        status = query.get("status", [None])[0]
        if status is not None:
            if status == "open":
                clauses.append("returned_at IS NULL")
            elif status == "returned":
                clauses.append("returned_at IS NOT NULL")
            else:
                raise ApiError(400, "'status' must be 'open' or 'returned'")
        where = " AND ".join(clauses) if clauses else "1=1"
        db = self._db()
        total = db.one(f"SELECT COUNT(*) AS c FROM loans WHERE {where}", tuple(params))["c"]
        offset = (page - 1) * per_page
        rows = db.all(
            f"SELECT id, book_id, member_id, due_date, returned_at, created_at FROM loans WHERE {where} ORDER BY id LIMIT ? OFFSET ?",
            (*params, per_page, offset),
        )
        total_pages = (total + per_page - 1) // per_page if total else 0
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_loan(self) -> None:
        data = self._read_json()
        check_unknown(data, {"member_id", "book_id", "due_date"})
        member_id = required_int(data, "member_id")
        book_id = required_int(data, "book_id")
        due_raw = data.get("due_date")
        if due_raw is None:
            due_date = default_due_date()
        elif isinstance(due_raw, str) and valid_date(due_raw):
            due_date = due_raw
        else:
            raise ApiError(400, "'due_date' must be a YYYY-MM-DD date")
        if due_date < today_iso():
            raise ApiError(400, "'due_date' must not be in the past")
        db = self._db()
        if not db.one("SELECT id FROM members WHERE id = ?", (member_id,)):
            raise ApiError(404, "member not found")
        if not db.one("SELECT id FROM books WHERE id = ?", (book_id,)):
            raise ApiError(404, "book not found")
        open_count = db.one(
            "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
            (member_id,),
        )["c"]
        if open_count >= MAX_LOANS_PER_MEMBER:
            raise ApiError(409, f"member has reached the maximum of {MAX_LOANS_PER_MEMBER} open loans")
        existing = db.one(
            "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (book_id,),
        )
        if existing:
            raise ApiError(409, "book is already on loan")
        new_id = db.execute(
            "INSERT INTO loans(book_id, member_id, due_date, returned_at, created_at) VALUES (?, ?, ?,