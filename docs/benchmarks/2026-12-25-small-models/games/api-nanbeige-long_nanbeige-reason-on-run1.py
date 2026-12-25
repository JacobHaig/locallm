```python
import argparse
import json
import os
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

LIBRARY_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------------------
# SQLite schema and helpers
# ---------------------------------------------------------------------------

def _initialize_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            membership_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            is_available INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'RETURNED')),
            FOREIGN KEY (member_id) REFERENCES members(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        );
        """
    )


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(LIBRARY_DB, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    _initialize_schema(conn)
    return conn


def reset_db() -> None:
    conn = sqlite3.connect(LIBRARY_DB, timeout=5)
    try:
        conn.executescript(
            """
            DROP TABLE IF EXISTS loans;
            DROP TABLE IF EXISTS members;
            DROP TABLE IF EXISTS books;
            """
        )
        _initialize_schema(conn)
    finally:
        conn.close()


def _safe_int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ApiError(400, "Invalid integer id")


def _safe_page(values: List[str]) -> int:
    if not values:
        return 1
    try:
        page = int(values[0])
    except (TypeError, ValueError):
        raise ApiError(400, "page must be an integer")
    if page < 1:
        raise ApiError(400, "page must be >= 1")
    return page


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        raise ApiError(400, "due_date must be a valid date string")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, "due_date must be a valid ISO date YYYY-MM-DD")


def _read_json_body(handler: BaseHTTPRequestHandler) -> Optional[Dict[str, Any]]:
    length = int(handler.headers.get("Content-Length", "0") or 0)
    if length <= 0:
        return None
    raw = handler.rfile.read(length)
    try:
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data
    except Exception as exc:  # noqa: BLE001 - handled by caller as a 400 response
        raise ApiError(400, f"Invalid JSON payload: {exc}")


# ---------------------------------------------------------------------------
# REST API Handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _require_api_prefix(self) -> None:
        if not self.path.startswith("/api/"):
            self._send_json(404, {"error": "Not Found"})
            return

    def _path_after_api(self) -> str:
        if not self.path.startswith("/api/"):
            return ""
        return self.path.split("/api/", 1)[1].strip("/")

    # -----------------------------------------------------------------------
    # Books endpoints
    # -----------------------------------------------------------------------
    def _handle_books_list(self) -> None:
        query = parse_qs(urlsplit(self.path).query)
        page = _safe_page(query.get("page", ["1"]))
        per_page = _safe_page(query.get("per_page", ["10"]))
        if per_page > 100:
            raise ApiError(400, "per_page must be between 1 and 100")

        title = query.get("title", [""])[0]
        author = query.get("author", [""])[0]

        conn = _get_connection()
        try:
            total = conn.execute("SELECT COUNT(*) AS total FROM books").fetchone()[0]
            start = (page - 1) * per_page

            filters: List[str] = []
            params: List[Any] = []
            if title:
                filters.append("lower(title) LIKE ?")
                params.append(f"%{title}%")
            if author:
                filters.append("lower(author) LIKE ?")
                params.append(f"%{author}%")

            sql = "SELECT * FROM books ORDER BY id"
            if filters:
                sql += " WHERE " + " AND ".join(filters)
            sql += f" LIMIT ? OFFSET ?"
            rows = [dict(row) for row in conn.execute(sql, params + [per_page, start])]

            return {
                "data": rows,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": max(1, (total + per_page - 1) // per_page),
                },
            }
        finally:
            conn.close()

    def _handle_book_get(self) -> None:
        parts = self._path_after_api().strip("/").split("/")
        if len(parts) < 2:
            raise ApiError(400, "Invalid book id")
        book_id = _safe_int(parts[1])
        conn = _get_connection()
        try:
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                raise ApiError(404, "Book not found")
            return dict(row)
        finally:
            conn.close()

    def _handle_books_create(self) -> None:
        body = _read_json_body(self)
        title = body.get("title") if body else None
        author = body.get("author") if body else None
        if not isinstance(title, str) or not title.strip():
            raise ApiError(400, "title is required and must be a non-empty string")
        if not isinstance(author, str) or not author.strip():
            raise ApiError(400, "author is required and must be a non-empty string")

        conn = _get_connection()
        try:
            row = conn.execute(
                "INSERT INTO books (title, author, is_available) VALUES (?, ?, ?)",
                (title.strip(), author.strip(), 1),
            ).fetchone()
            return dict(row)
        finally:
            conn.close()

    def _handle_book_update(self) -> None:
        body = _read_json_body(self)
        parts = self._path_after_api().strip("/").split("/")
        if len(parts) < 2:
            raise ApiError(400, "Invalid book id")
        book_id = _safe_int(parts[1])
        conn = _get_connection()
        try:
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                raise ApiError(404, "Book not found")

            updates: Dict[str, Any] = {}
            if "title" in body:
                title = body["title"]
                if not isinstance(title, str) or not title.strip():
                    raise ApiError(400, "title must be a non-empty string")
                updates["title"] = title.strip()
            if "author" in body:
                author = body["author"]
                if not isinstance(author, str) or not author.strip():
                    raise ApiError(400, "author must be a non-empty string")
                updates["author"] = author.strip()
            if "is_available" in body:
                value = body["is_available"]
                if value not in (0, 1) and not isinstance(value, bool):
                    raise ApiError(400, "is_available must be 0 or 1")
                updates["is_available"] = 1 if value else 0

            if not updates:
                raise ApiError(400, "At least one update field is required")

            conn.execute(
                "UPDATE books SET " + ", ".join(updates.keys()) + " WHERE id=?",
                tuple(updates.values()) + (book_id,),
            )
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:  # pragma: no cover - defensive
                raise ApiError(404, "Book not found")
            return dict(row)
        finally:
            conn.close()

    def _handle_book_delete(self) -> None:
        parts = self._path_after_api().strip("/").split("/")
        if len(parts) < 2:
            raise ApiError(400, "Invalid book id")
        book_id = _safe_int(parts[1])
        conn = _get_connection()
        try:
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            if conn.execute("SELECT COUNT(*) FROM books WHERE id=?", (book_id,)).fetchone()[0] == 0:
                raise ApiError(404, "Book not found")
            return {"message": "Book deleted"}
        finally:
            conn.close()

    # -----------------------------------------------------------------------
    # Members endpoints
    # -----------------------------------------------------------------------
    def _handle_members_list(self) -> None:
        query = parse_qs(urlsplit(self.path).query)
        page = _safe_page(query.get("page", ["1"]))
        per_page = _safe_page(query.get("per_page", ["10"]))
        if per_page > 100:
            raise ApiError(400, "per_page must be between 1 and 100")

        conn = _get_connection()
        try:
            total = conn.execute("SELECT COUNT(*) AS total FROM members").fetchone()[0]
            start = (page - 1) * per_page
            rows = [dict(row) for row in conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
                (per_page, start),
            )]
            return {
                "data": rows,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": max(1, (total + per_page - 1) // per_page),
                },
            }