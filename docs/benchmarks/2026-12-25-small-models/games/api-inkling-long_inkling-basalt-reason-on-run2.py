```python
#!/usr/bin/env python3
"""A complete REST API for a small library, using only the Python standard library."""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import Request, urlopen

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT,
    year INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id INTEGER NOT NULL REFERENCES books(id),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'returned')),
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_loans_member_status ON loans(member_id, status);
CREATE INDEX IF NOT EXISTS idx_loans_book_status ON loans(book_id, status);
"""


class ApiError(Exception):
    def __init__(self, status: int, message: str, allow: Optional[str] = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.allow = allow


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def default_due_date() -> str:
    return (datetime.now(timezone.utc).date() + timedelta(days=14)).isoformat()


def as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise ApiError(400, f"{field} must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        return int(value)
    raise ApiError(400, f"{field} must be an integer")


def parse_id(value: Any, field: str) -> int:
    v = as_int(value, field)
    if v < 1:
        raise ApiError(400, f"{field} must be a positive integer")
    return v


def parse_id_from_str(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise ApiError(400, "id must be an integer")
    v = int(value)
    if v < 1:
        raise ApiError(400, "id must be a positive integer")
    return v


def require_str(value: Any, field: str, max_len: int = 200) -> str:
    if not isinstance(value, str):
        raise ApiError(400, f"{field} must be a string")
    v = value.strip()
    if not v:
        raise ApiError(400, f"{field} is required")
    if len(v) > max_len:
        raise ApiError(400, f"{field} must be at most {max_len} characters")
    return v


def optional_str(value: Any, field: str, max_len: int = 200) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"{field} must be a string")
    v = value.strip()
    if not v:
        return None
    if len(v) > max_len:
        raise ApiError(400, f"{field} must be at most {max_len} characters")
    return v


def parse_email(value: Any) -> Optional[str]:
    v = optional_str(value, "email", 254)
    if v is None:
        return None
    if not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", v):
        raise ApiError(400, "email must be a valid email address")
    return v


def parse_year(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ApiError(400, "year must be an integer")
    if isinstance(value, int):
        v = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]{4}", value):
        v = int(value)
    else:
        raise ApiError(400, "year must be an integer")
    if v < 1000 or v > 2100:
        raise ApiError(400, "year must be between 1000 and 2100")
    return v


def parse_date(value: Any, field: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"{field} must be a string in YYYY-MM-DD format")
    v = value.strip()
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v):
        raise ApiError(400, f"{field} must be in YYYY-MM-DD format")
    try:
        parsed = datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(400, f"{field} must be a valid date in YYYY-MM-DD format")
    return parsed.isoformat()


def parse_due_date(value: Any, required: bool = False, default: Optional[str] = None) -> str:
    v = parse_date(value, "due_date")
    if v is None:
        if required:
            raise ApiError(400, "due_date is required")
        if default is not None:
            return default
        raise ApiError(400, "due_date is required")
    if v < today_iso():
        raise ApiError(400, "due_date must not be in the past")
    return v


def parse_int_param(value: Any, field: str, default: Optional[int] = None, minimum: Optional[int] = None, maximum: Optional[int] = None) -> int:
    if value is None:
        if default is None:
            raise ApiError(400, f"{field} is required")
        return default
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+", value):
        raise ApiError(400, f"{field} must be an integer")
    v = int(value)
    if minimum is not None and v < minimum:
        raise ApiError(400, f"{field} must be at least {minimum}")
    if maximum is not None and v > maximum:
        raise ApiError(400, f"{field} must be at most {maximum}")
    return v


def pagination(query: Dict[str, str]) -> Tuple[int, int, int]:
    page = parse_int_param(query.get("page"), "page", default=1, minimum=1)
    page_size = parse_int_param(query.get("page_size"), "page_size", default=10, minimum=1, maximum=100)
    return page, page_size, (page - 1) * page_size


def like_pattern(q: str) -> str:
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + escaped + "%"


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_book(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "year": row["year"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def row_to_member(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def row_to_loan(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "member_id": row["member_id"],
        "book_id": row["book_id"],
        "status": row["status"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_response(items: List[Dict[str, Any]], total: int, page: int, page_size: int) -> Dict[str, Any]:
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": (total + page_size - 1) // page_size if page_size else 0,
    }


def make_handler(db_path: str) -> type:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "LibraryAPI/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            self.handle()

        def do_POST(self) -> None:
            self.handle()

        def do_PUT(self) -> None:
            self.handle()

        def do_DELETE(self) -> None:
            self.handle()

        def handle(self) -> None:
            try:
                parsed = urlsplit(self.path)
                segments = [seg for seg in parsed.path.split("/") if seg]
                query = dict(parse_qsl(parsed.query, keep_blank_values=True))
                method = self.command

                if method == "GET" and segments == ["books"]:
                    self.list_books(query)
                elif method == "POST" and segments == ["books"]:
                    self.create_book()
                elif len(segments) == 2 and segments[0] == "books":
                    book_id = parse_id_from_str(segments[1])
                    if method == "GET":
                        self.get_book(book_id)
                    elif method == "PUT":
                        self.update_book(book_id)
                    elif method == "DELETE":
                        self.delete_book(book_id)
                    else:
                        raise ApiError(405, "Method not allowed", allow="GET, PUT, DELETE")
                elif method == "GET" and segments == ["members"]:
                    self.list_members(query)
                elif method == "POST" and segments == ["members"]:
                    self.create_member()
                elif len(segments) == 2 and segments[0] == "members":
                    member_id = parse_id_from_str(segments[1])
                    if method == "GET":
                        self.get_member(member_id)
                    elif method == "PUT":
                        self.update_member(member_id)
                    elif method == "DELETE":
                        self.delete_member(member_id)
                    else:
                        raise ApiError(405, "Method not allowed", allow="GET, PUT, DELETE")
                elif method == "GET" and segments == ["loans"]:
                    self.list_loans(query)
                elif method == "POST" and segments == ["loans", "borrow"]:
                    self.borrow_loan()
                elif len(segments) == 2 and segments[0] == "loans":
                    loan_id = parse_id_from_str(segments[1])
                    if method == "GET":
                        self.get_loan(loan_id)
                    elif method == "PUT":
                        self.update_loan(loan_id)
                    elif method == "DELETE":
                        self.delete_loan(loan_id)
                    else:
                        raise ApiError(405, "Method not allowed", allow="GET, PUT, DELETE")
                elif len(segments) == 3 and segments[0] == "loans" and segments[2] == "return":
                    loan_id = parse_id_from_str(segments[1])
                    if method == "POST":
                        self.return_loan(loan_id)
                    else:
                        raise ApiError(405, "Method not allowed", allow="POST")
                else:
                    known, allowed = self.known_path(segments)
                    if known:
                        raise ApiError(405, "Method not allowed", allow=", ".join(allowed))
                    raise ApiError(404, "Not found")
            except ApiError as e:
                self.send_json(e.status, {"error": e.message}, allow=e.allow)
            except Exception:
                self.send_json(500, {"error": "Internal server error"})

        def known_path(self, segments: List[str]) -> Tuple[bool, List[str]]:
            if segments == ["books"] or segments == ["members"]:
                return True, ["GET", "POST"]
            if len(segments) == 2 and segments[0] in ("books", "members"):
                return True, ["GET", "PUT", "DELETE"]
            if segments == ["loans"]:
                return True, ["GET"]
            if segments == ["loans", "borrow"]:
                return True, ["POST"]
            if len(segments) == 2 and segments[0] == "loans":
                return True, ["GET", "PUT", "DELETE"]
            if len(segments) == 3 and segments[0] == "loans" and segments[2] == "return":
                return True, ["POST"]
            return False, []

        def send_json(self, status: int, payload: Dict[str, Any], allow: Optional[str] = None) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            if allow:
                self.send_header("Allow", allow)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def send_empty(self, status: int) -> None:
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def read_body(self) -> Dict[str, Any]:
            length = self.headers.get("Content-Length")
            if length is None:
                return {}
            try:
                n = int(length)
            except ValueError:
                raise ApiError(400, "Content-Length must be an integer")
            if n < 0:
                raise ApiError(400, "Content-Length must not be negative")
            if n > 1_000_000:
                raise ApiError(400, "Request body too large")
            if n == 0:
                return {}
            raw = self.rfile.read(n)
            try:
                obj = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ApiError(400, "Request body must be valid JSON")
            if not isinstance(obj, dict):
                raise ApiError(400, "Request body must be a JSON object")
            return obj

        def list_books(self, query: Dict[str, str]) -> None:
            raw_q = query.get("q")
            q = raw_q.strip() if isinstance(raw_q, str) else None
            if q == "":
                q = None
            page, page_size, offset = pagination(query)
            conn = connect(db_path)
            try:
                where = ""
                params: List[Any] = []
                if q:
                    where = " WHERE (title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')"
                    pattern = like_pattern(q)
                    params = [pattern, pattern]
                total = conn.execute(f"SELECT COUNT(*) AS c FROM books{where}", params).fetchone()["c"]
                rows = conn.execute(f"SELECT * FROM books{where} ORDER BY id DESC LIMIT ? OFFSET ?", params + [page_size, offset]).fetchall()
                self.send_json(200, list_response([row_to_book(r) for r in rows], total, page, page_size))
            finally:
                conn.close()

        def create_book(self) -> None:
            body = self.read_body()
            title = require_str(body.get("title"), "title")
            author = require_str(body.get("author"), "author")
            isbn = optional_str(body.get("isbn"), "isbn", 64)
            year = parse_year(body.get("year"))
            now = utc_now_iso()
            conn = connect(db_path)
            try:
                cur = conn.execute(
                    "INSERT INTO books (title, author, isbn, year, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (title, author, isbn, year, now, now),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_book(row))
            finally:
                conn.close()

        def get_book(self, book_id: int) -> None:
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Book not found")
                self.send_json(200, row_to_book(row))
            finally:
                conn.close()

        def update_book(self, book_id: int) -> None:
            body = self.read_body()
            if not body:
                raise ApiError(400, "Request body is required")
            title = require_str(body.get("title"), "title")
            author = require_str(body.get("author"), "author")
            isbn = optional_str(body.get("isbn"), "isbn", 64)
            year = parse_year(body.get("year"))
            now = utc_now_iso()
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Book not found")
                conn.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ?, year = ?, updated_at = ? WHERE id = ?",
                    (title, author, isbn, year, now, book_id),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                self.send_json(200, row_to_book(row))
            finally:
                conn.close()

        def delete_book(self, book_id: int) -> None:
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Book not found")
                loan_count = conn.execute("SELECT COUNT(*) AS c FROM loans WHERE book_id = ?", (book_id,)).fetchone()["c"]
                if loan_count > 0:
                    raise ApiError(409, "Book cannot be deleted while it has loan records")
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
                self.send_empty(204)
            finally:
                conn.close()

        def list_members(self, query: Dict[str, str]) -> None:
            page, page_size, offset = pagination(query)
            conn = connect(db_path)
            try:
                total = conn.execute("SELECT COUNT(*) AS c FROM members").fetchone()["c"]
                rows = conn.execute("SELECT * FROM members ORDER BY id DESC LIMIT ? OFFSET ?", (page_size, offset)).fetchall()
                self.send_json(200, list_response([row_to_member(r) for r in rows], total, page, page_size))
            finally:
                conn.close()

        def create_member(self) -> None:
            body = self.read_body()
            name = require_str(body.get("name"), "name")
            email = parse_email(body.get("email"))
            now = utc_now_iso()
            conn = connect(db_path)
            try:
                cur = conn.execute(
                    "INSERT INTO members (name, email, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (name, email, now, now),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_member(row))
            finally:
                conn.close()

        def get_member(self, member_id: int) -> None:
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Member not found")
                self.send_json(200, row_to_member(row))
            finally:
                conn.close()

        def update_member(self, member_id: int) -> None:
            body = self.read_body()
            if not body:
                raise ApiError(400, "Request body is required")
            name = require_str(body.get("name"), "name")
            email = parse_email(body.get("email"))
            now = utc_now_iso()
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Member not found")
                conn.execute(
                    "UPDATE members SET name = ?, email = ?, updated_at = ? WHERE id = ?",
                    (name, email, now, member_id),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                self.send_json(200, row_to_member(row))
            finally:
                conn.close()

        def delete_member(self, member_id: int) -> None:
            conn = connect(db_path)
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                if row is None:
                    raise ApiError(404, "Member not found")
                loan_count = conn.execute("SELECT COUNT(*) AS c FROM loans WHERE member_id = ?", (member_id,)).fetchone()["c"]
                if loan_count > 0:
                    raise ApiError(409, "Member cannot be deleted while they have loan records")
                conn.execute("