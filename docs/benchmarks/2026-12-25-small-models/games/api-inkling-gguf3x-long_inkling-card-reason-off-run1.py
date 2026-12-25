```python
#!/usr/bin/env python3
"""Library REST API — stdlib only (http.server + sqlite3).

Run the server:   python library_api.py --serve
Run the tests:     python library_api.py
"""
from __future__ import annotations

import json
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import urlparse, parse_qs

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL DEFAULT (datetime('now')),
    due_date TEXT NOT NULL,
    returned_at TEXT,
    status TEXT NOT NULL DEFAULT 'open'
);
"""


class BadRequest(Exception):
    """Raised for client input errors (HTTP 400)."""


def init_db(path: str) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def _require_str(data: dict, field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise BadRequest(f"Field '{field}' is required and must be a non-empty string")
    return value.strip()


def _int_param(query: dict, name: str, default: int, minimum: int, maximum: Optional[int] = None) -> int:
    raw = query.get(name, [None])[0]
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise BadRequest(f"Invalid '{name}': must be an integer")
    if value < minimum:
        raise BadRequest(f"Invalid '{name}': must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise BadRequest(f"Invalid '{name}': must be <= {maximum}")
    return value


def _page_payload(items: list, total: int, page: int, page_size: int) -> dict:
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 0,
    }


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    # ---------- plumbing ----------
    def _db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.server.db_path)  # type: ignore[attr-defined]
        conn.row_factory = sqlite3.Row
        return conn

    def _send_json(self, status: int, payload: Optional[dict] = None) -> None:
        if status == 204:
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise BadRequest("Request body must be valid JSON")
        if not isinstance(data, dict):
            raise BadRequest("Request body must be a JSON object")
        return data

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        try:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            query = parse_qs(parsed.query)
            parts = [p for p in path.split("/") if p]
            if parts == ["health"]:
                self._send_json(200, {"status": "ok"})
            elif parts and parts[0] == "books":
                self._books(parts[1:], query)
            elif parts and parts[0] == "members":
                self._members(parts[1:], query)
            elif parts and parts[0] == "loans":
                self._loans(parts[1:], query)
            else:
                self._error(404, "Not found")
        except BadRequest as e:
            self._error(400, str(e))
        except Exception:
            self._error(500, "Internal server error")

    # ---------- books ----------
    def _books(self, parts: list, query: dict) -> None:
        method = self.command
        if not parts:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._error(405, "Method not allowed")
            return
        if len(parts) == 1:
            try:
                book_id = int(parts[0])
            except ValueError:
                self._error(400, "Invalid book id")
                return
            if method == "GET":
                self._get_book(book_id)
            elif method == "PUT":
                self._update_book(book_id)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._error(405, "Method not allowed")
            return
        self._error(404, "Not found")

    def _list_books(self, query: dict) -> None:
        page = _int_param(query, "page", 1, 1)
        page_size = _int_param(query, "page_size", 10, 1, 100)
        q = (query.get("q", [""])[0] or "").strip()
        where = ""
        params: list = []
        if q:
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = [f"%{q}%", f"%{q}%"]
        conn = self._db()
        try:
            total = conn.execute(f"SELECT COUNT(*) AS c FROM books {where}", params).fetchone()["c"]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [page_size, offset],
            ).fetchall()
            self._send_json(200, _page_payload([dict(r) for r in rows], total, page, page_size))
        finally:
            conn.close()

    def _create_book(self) -> None:
        data = self._read_json()
        title = _require_str(data, "title")
        author = _require_str(data, "author")
        conn = self._db()
        try:
            cur = conn.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
            self._send_json(201, dict(row))
        finally:
            conn.close()

    def _get_book(self, book_id: int) -> None:
        conn = self._db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return
            self._send_json(200, dict(row))
        finally:
            conn.close()

    def _update_book(self, book_id: int) -> None:
        data = self._read_json()
        if "title" not in data and "author" not in data:
            raise BadRequest("At least one of 'title' or 'author' must be provided")
        conn = self._db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return
            title = data.get("title", row["title"])
            author = data.get("author", row["author"])
            if not isinstance(title, str) or not title.strip():
                raise BadRequest("Field 'title' must be a non-empty string")
