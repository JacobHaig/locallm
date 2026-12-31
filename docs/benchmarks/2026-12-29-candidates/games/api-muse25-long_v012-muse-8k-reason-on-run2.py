from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import traceback
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
DEFAULT_PER_PAGE: int = 10
MAX_PER_PAGE: int = 100
_EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_int_value(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _connect(db_path: str) -> sqlite3.Connection:
    conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    conn: sqlite3.Connection = _connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                published_year INTEGER
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT,
                address TEXT
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_loans_book ON loans(book_id);
            CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _book_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
    }


def _member_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "address": row["address"],
    }


def _loan_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "status": "returned" if row["returned_at"] else "open",
    }


def _parse_date_value(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text: str = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def validate_book_payload(data: dict[str, Any], *, partial: bool = False) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if "title" in data:
        value: Any = data["title"]
        if not isinstance(value, str) or not value.strip():
            return {}, "title must be a non-empty string"
        if len(value.strip()) > 200:
            return {}, "title must be at most 200 characters"
        clean["title"] = value.strip()
    elif not partial:
        return {}, "title is required"
    if "author" in data:
        value = data["author"]
        if not isinstance(value, str) or not value.strip():
            return {}, "author must be a non-empty string"
        if len(value.strip()) > 200:
            return {}, "author must be at most 200 characters"
        clean["author"] = value.strip()
    elif not partial:
        return {}, "author is required"
    if "isbn" in data:
        value = data["isbn"]
        if value is None:
            clean["isbn"] = None
        elif not isinstance(value, str) or not value.strip():
            return {}, "isbn must be a non-empty string"
        elif len(value.strip()) > 20:
            return {}, "isbn must be at most 20 characters"
        else:
            clean["isbn"] = value.strip()
    if "published_year" in data:
        value = data["published_year"]
        if value is None:
            clean["published_year"] = None
        elif not _is_int_value(value):
            return {}, "published_year must be an integer"
        elif not (1000 <= int(value) <= datetime.now().year + 1):
            return {}, f"published_year must be between 1000 and {datetime.now().year + 1}"
        else:
            clean["published_year"] = int(value)
    if not partial:
        clean.setdefault("isbn", None)
        clean.setdefault("published_year", None)
    if partial and not clean:
        return {}, "No valid fields to update"
    return clean, None


def validate_member_payload(data: dict[str, Any], *, partial: bool = False) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if "name" in data:
        value: Any = data["name"]
        if not isinstance(value, str) or not value.strip():
            return {}, "name must be a non-empty string"
        if len(value.strip()) > 200:
            return {}, "name must be at most 200 characters"
        clean["name"] = value.strip()
    elif not partial:
        return {}, "name is required"
    if "email" in data:
        value = data["email"]
        if not isinstance(value, str) or not value.strip():
            return {}, "email must be a non-empty string"
        if not _EMAIL_RE.match(value.strip()):
            return {}, "email must be a valid email address"
        clean["email"] = value.strip()
    elif not partial:
        return {}, "email is required"
    if "phone" in data:
        value = data["phone"]
        if value is None:
            clean["phone"] = None
        elif not isinstance(value, str) or not value.strip():
            return {}, "phone must be a non-empty string"
        elif len(value.strip()) > 30:
            return {}, "phone must be at most 30 characters"
        else:
            clean["phone"] = value.strip()
    if "address" in data:
        value = data["address"]
        if value is None:
            clean["address"] = None
        elif not isinstance(value, str) or not value.strip():
            return {}, "address must be a non-empty string"
        elif len(value.strip()) > 255:
            return {}, "address must be at most 255 characters"
        else:
            clean["address"] = value.strip()
    if not partial:
        clean.setdefault("phone", None)
        clean.setdefault("address", None)
    if partial and not clean:
        return {}, "No valid fields to update"
    return clean, None


def validate_loan_create_payload(data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if "book_id" not in data:
        return {}, "book_id is required"
    if not _is_int_value(data["book_id"]) or int(data["book_id"]) <= 0:
        return {}, "book_id must be a positive integer"
    clean["book_id"] = int(data["book_id"])
    if "member_id" not in data:
        return {}, "member_id is required"
    if not _is_int_value(data["member_id"]) or int(data["member_id"]) <= 0:
        return {}, "member_id must be a positive integer"
    clean["member_id"] = int(data["member_id"])
    if "due_date" in data and data["due_date"] is not None:
        if not isinstance(data["due_date"], str) or not data["due_date"].strip():
            return {}, "due_date must be a non-empty date string"
        clean["due_date"] = data["due_date"].strip()
    return clean, None


def validate_loan_update_payload(data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if "book_id" in data:
        if not _is_int_value(data["book_id"]) or int(data["book_id"]) <= 0:
            return {}, "book_id must be a positive integer"
        clean["book_id"] = int(data["book_id"])
    if "member_id" in data:
        if not _is_int_value(data["member_id"]) or int(data["member_id"]) <= 0:
            return {}, "member_id must be a positive integer"
        clean["member_id"] = int(data["member_id"])
    if "due_date" in data:
        if not isinstance(data["due_date"], str) or not data["due_date"].strip():
            return {}, "due_date must be a non-empty date string"
        clean["due_date"] = data["due_date"].strip()
    if not clean:
        return {}, "No valid fields to update"
    return clean, None


def create_handler(db_path: str) -> type[BaseHTTPRequestHandler]:
    class LibraryHandler(BaseHTTPRequestHandler):
        server_version: str = "LibraryAPI/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
            return None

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

        def do_HEAD(self) -> None:
            self._dispatch("HEAD")

        def do_OPTIONS(self) -> None:
            self._dispatch("OPTIONS")

        def _dispatch(self, method: str) -> None:
            try:
                self._handle(method)
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception:
                traceback.print_exc()
                try:
                    self._send_error(500, "Internal server error")
                except Exception:
                    pass

        def _send_json(self, status: int, payload: Any) -> None:
            body: bytes = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _send_error(self, status: int, message: str) -> None:
            self._send_json(status, {"error": message})

        def _send_no_content(self) -> None:
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _read_body_bytes(self) -> bytes:
            length: int = int(self.headers.get("Content-Length") or 0)
            if length <= 0:
                return b""
            return self.rfile.read(length)

        def _read_json(self) -> tuple[dict[str, Any] | None, str | None]:
            raw: bytes = self._read_body_bytes()
            if not raw:
                return None, "Request body is required"
            try:
                parsed: Any = json.loads(raw.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return None, "Invalid JSON body"
            if not isinstance(parsed, dict):
                return None, "JSON body must be an object"
            return parsed, None

        def _read_json_optional(self) -> dict[str, Any]:
            raw: bytes = self._read_body_bytes()
            if not raw:
                return {}
            try:
                parsed: Any = json.loads(raw.decode("utf-8"))
            except Exception:
                return {}
            return parsed if isinstance(parsed, dict) else {}

        @staticmethod
        def _query_value(query: dict[str, list[str]], key: str) -> str | None:
            values: list[str] | None = query.get(key)
            if not values or not values[0]:
                return None
            return values[0]

        def _parse_pagination(self, query: dict[str, list[str]]) -> tuple[int, int, str | None]:
            page_raw: str | None = self._query_value(query, "page") or "1"
            per_raw: str | None = (
                self._query_value(query, "per_page")
                or self._query_value(query, "page_size")
                or self._query_value(query, "limit")
                or str(DEFAULT_PER_PAGE)
            )
            try:
                page: int = int(page_raw)
            except (TypeError, ValueError):
                return 1, DEFAULT_PER_PAGE, "page must be an integer"
            try:
                per_page: int = int(per_raw)
            except (TypeError, ValueError):
                return 1, DEFAULT_PER_PAGE, "per_page must be an integer"
            if page < 1:
                return 1, DEFAULT_PER_PAGE, "page must be at least 1"
            if per_page < 1 or per_page > MAX_PER_PAGE:
                return 1, DEFAULT_PER_PAGE, f"per_page must be between 1 and {MAX_PER_PAGE}"
            return page, per_page, None

        @staticmethod
        def _parse_id(raw: str) -> tuple[int | None, str | None]:
            try:
                value: int = int(raw)
            except (TypeError, ValueError):
                return None, "Invalid id"
            if value <= 0:
                return None, "Invalid id"
            return value, None

        def _handle(self, method: str) -> None:
            parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
            path: str = parsed.path
            if len(path) > 1 and path.endswith("/"):
                path = path.rstrip("/")
            segments: list[str] = [part for part in path.split("/") if part]
            if segments and segments[0] == "api":
                segments = segments[1:]
            query: dict[str, list[str]] = urllib.parse.parse_qs(parsed.query)

            if not segments:
                if method == "GET":
                    self._send_json(200, {"status": "ok", "service": "library-api"})
                else:
                    self._send_error(405, "Method not allowed")
                return
            if segments[0] == "health":
                if method == "GET":
                    self._send_json(200, {"status": "ok", "service": "library-api"})
                else:
                    self._send_error(405, "Method not allowed")
                return
            if segments[0] == "books":
                self._handle_books(method, segments, query)
                return
            if segments[0] == "members":
                self._handle_members(method, segments, query)
                return
            if segments[0] == "loans":
                self._handle_loans(method, segments, query)
                return
            self._send_error(404, "Route not found")

        def _handle_books(self, method: str, segments: list[str], query: dict[str, list[str]]) -> None:
            if len(segments) == 1:
                if method == "GET":
                    self._list_books(query)
                elif method == "POST":
                    self._create_book()
                else:
                    self._send_error(405, "Method not allowed")
                return
            if len(segments) == 3 and segments[2] == "borrow" and method == "POST":
                book_id, err = self._parse_id(segments[1])
                if err or book_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                data, body_err = self._read_json()
                if body_err or data is None:
                    self._send_error(400, body_err or "Invalid JSON body")
                    return
                if "member_id" not in data or not _is_int_value(data["member_id"]) or int(data["member_id"]) <= 0:
                    self._send_error(400, "member_id must be a positive integer")
                    return
                due_date: Any = data.get("due_date")
                if due_date is not None and (not isinstance(due_date, str) or not due_date.strip()):
                    self._send_error(400, "due_date must be a non-empty date string")
                    return
                self._borrow(book_id, int(data["member_id"]), due_date)
                return
            if len(segments) == 3 and segments[2] == "loans" and method == "GET":
                book_id, err = self._parse_id(segments[1])
                if err or book_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                conn: sqlite3.Connection = _connect(db_path)
                try:
                    if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                        self._send_error(404, "Book not found")
                        return
                finally:
                    conn.close()
                self._list_loans(query, forced_book_id=book_id)
                return
            if len(segments) == 2:
                if method not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._send_error(405, "Method not allowed")
                    return
                book_id, err = self._parse_id(segments[1])
                if err or book_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                if method == "GET":
                    self._get_book(book_id)
                elif method in ("PUT", "PATCH"):
                    self._update_book(book_id, partial=(method == "PATCH"))
                else:
                    self._delete_book(book_id)
                return
            self._send_error(404, "Route not found")

        def _handle_members(self, method: str, segments: list[str], query: dict[str, list[str]]) -> None:
            if len(segments) == 1:
                if method == "GET":
                    self._list_members(query)
                elif method == "POST":
                    self._create_member()
                else:
                    self._send_error(405, "Method not allowed")
                return
            if len(segments) == 3 and segments[2] == "borrow" and method == "POST":
                member_id, err = self._parse_id(segments[1])
                if err or member_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                data, body_err = self._read_json()
                if body_err or data is None:
                    self._send_error(400, body_err or "Invalid JSON body")
                    return
                if "book_id" not in data or not _is_int_value(data["book_id"]) or int(data["book_id"]) <= 0:
                    self._send_error(400, "book_id must be a positive integer")
                    return
                due_date: Any = data.get("due_date")
                if due_date is not None and (not isinstance(due_date, str) or not due_date.strip()):
                    self._send_error(400, "due_date must be a non-empty date string")
                    return
                self._borrow(int(data["book_id"]), member_id, due_date)
                return
            if len(segments) == 3 and segments[2] == "loans" and method == "GET":
                member_id, err = self._parse_id(segments[1])
                if err or member_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                conn: sqlite3.Connection = _connect(db_path)
                try:
                    if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                        self._send_error(404, "Member not found")
                        return
                finally:
                    conn.close()
                self._list_loans(query, forced_member_id=member_id)
                return
            if len(segments) == 2:
                if method not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._send_error(405, "Method not allowed")
                    return
                member_id, err = self._parse_id(segments[1])
                if err or member_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                if method == "GET":
                    self._get_member(member_id)
                elif method in ("PUT", "PATCH"):
                    self._update_member(member_id, partial=(method == "PATCH"))
                else:
                    self._delete_member(member_id)
                return
            self._send_error(404, "Route not found")

        def _handle_loans(self, method: str, segments: list[str], query: dict[str, list[str]]) -> None:
            if len(segments) == 1:
                if method == "GET":
                    self._list_loans(query)
                elif method == "POST":
                    self._create_loan()
                else:
                    self._send_error(405, "Method not allowed")
                return
            if len(segments) == 2 and segments[1] == "borrow":
                if method != "POST":
                    self._send_error(405, "Method not allowed")
                    return
                self._create_loan()
                return
            if len(segments) == 3 and segments[2] == "return":
                if method != "POST":
                    self._send_error(405, "Method not allowed")
                    return
                loan_id, err = self._parse_id(segments[1])
                if err or loan_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                self._read_json_optional()
                self._return_loan(loan_id)
                return
            if len(segments) == 2:
                if method not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._send_error(405, "Method not allowed")
                    return
                loan_id, err = self._parse_id(segments[1])
                if err or loan_id is None:
                    self._send_error(400, err or "Invalid id")
                    return
                if method == "GET":
                    self._get_loan(loan_id)
                elif method in ("PUT", "PATCH"):
                    self._update_loan(loan_id)
                else:
                    self._delete_loan(loan_id)
                return
            self._send_error(404, "Route not found")

        def _list_books(self, query: dict[str, list[str]]) -> None:
            page, per_page, err = self._parse_pagination(query)
            if err:
                self._send_error(400, err)
                return
            search: str | None = self._query_value(query, "search") or self._query_value(query, "q")
            title_filter: str | None = self._query_value(query, "title")
            author_filter: str | None = self._query_value(query, "author")
            clauses: list[str] = []
            params: list[Any] = []
            if search:
                clauses.append("(title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')")
                params.extend([f"%{_escape_like(search)}%", f"%{_escape_like(search)}%"])
            if title_filter:
                clauses.append("title LIKE ? ESCAPE '\\'")
                params.append(f"%{_escape_like(title_filter)}%")
            if author_filter:
                clauses.append("author LIKE ? ESCAPE '\\'")
                params.append(f"%{_escape_like(author_filter)}%")
            where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
            conn: sqlite3.Connection = _connect(db_path)
            try:
                total: int = conn.execute(f"SELECT COUNT(*) AS c FROM books{where}", params).fetchone()["c"]
                rows: list[sqlite3.Row] = conn.execute(
                    f"SELECT * FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                    params + [per_page, (page - 1) * per_page],
                ).fetchall()
            finally:
                conn.close()
            total_pages: int = (total + per_page - 1) // per_page if total else 0
            self._send_json(
                200,
                {
                    "data": [_book_to_dict(row) for row in rows],
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": total_pages,
                },
            )

        def _create_book(self) -> None:
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_book_payload(data)
            if err:
                self._send_error(400, err)
                return
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if clean.get("isbn") is not None and conn.execute(
                    "SELECT id FROM books WHERE isbn = ?", (clean["isbn"],)
                ).fetchone() is not None:
                    self._send_error(409, "A book with this ISBN already exists")
                    return
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                    (clean["title"], clean["author"], clean.get("isbn"), clean.get("published_year")),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this ISBN already exists")
                return
            finally:
                conn.close()
            if row is None:
                self._send_error(500, "Internal server error")
                return
            self._send_json(201, _book_to_dict(row))

        def _get_book(self, book_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(200, _book_to_dict(row))

        def _update_book(self, book_id: int, *, partial: bool) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                    self._send_error(404, "Book not found")
                    return
            finally:
                conn.close()
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_book_payload(data, partial=partial)
            if err:
                self._send_error(400, err)
                return
            conn = _connect(db_path)
            try:
                if clean.get("isbn") is not None and conn.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (clean["isbn"], book_id)
                ).fetchone() is not None:
                    self._send_error(409, "A book with this ISBN already exists")
                    return
                if partial:
                    set_clause: str = ", ".join(f"{key} = ?" for key in clean)
                    conn.execute(f"UPDATE books SET {set_clause} WHERE id = ?", [*clean.values(), book_id])
                else:
                    conn.execute(
                        "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ? WHERE id = ?",
                        (clean["title"], clean["author"], clean.get("isbn"), clean.get("published_year"), book_id),
                    )
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this ISBN already exists")
                return
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(200, _book_to_dict(row))

        def _delete_book(self, book_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                    self._send_error(404, "Book not found")
                    return
                open_count: int = conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
                ).fetchone()["c"]
                if open_count > 0:
                    self._send_error(409, "Cannot delete a book with open loans")
                    return
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
            finally:
                conn.close()
            self._send_no_content()

        def _list_members(self, query: dict[str, list[str]]) -> None:
            page, per_page, err = self._parse_pagination(query)
            if err:
                self._send_error(400, err)
                return
            search: str | None = self._query_value(query, "search") or self._query_value(query, "q")
            name_filter: str | None = self._query_value(query, "name")
            email_filter: str | None = self._query_value(query, "email")
            clauses: list[str] = []
            params: list[Any] = []
            if search:
                clauses.append("(name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\')")
                params.extend([f"%{_escape_like(search)}%", f"%{_escape_like(search)}%"])
            if name_filter:
                clauses.append("name LIKE ? ESCAPE '\\'")
                params.append(f"%{_escape_like(name_filter)}%")
            if email_filter:
                clauses.append("email LIKE ? ESCAPE '\\'")
                params.append(f"%{_escape_like(email_filter)}%")
            where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
            conn: sqlite3.Connection = _connect(db_path)
            try:
                total: int = conn.execute(f"SELECT COUNT(*) AS c FROM members{where}", params).fetchone()["c"]
                rows: list[sqlite3.Row] = conn.execute(
                    f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                    params + [per_page, (page - 1) * per_page],
                ).fetchall()
            finally:
                conn.close()
            total_pages: int = (total + per_page - 1) // per_page if total else 0
            self._send_json(
                200,
                {
                    "data": [_member_to_dict(row) for row in rows],
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": total_pages,
                },
            )

        def _create_member(self) -> None:
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_member_payload(data)
            if err:
                self._send_error(400, err)
                return
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM members WHERE email = ?", (clean["email"],)).fetchone() is not None:
                    self._send_error(409, "A member with this email already exists")
                    return
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members (name, email, phone, address) VALUES (?, ?, ?, ?)",
                    (clean["name"], clean["email"], clean.get("phone"), clean.get("address")),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            finally:
                conn.close()
            if row is None:
                self._send_error(500, "Internal server error")
                return
            self._send_json(201, _member_to_dict(row))

        def _get_member(self, member_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, _member_to_dict(row))

        def _update_member(self, member_id: int, *, partial: bool) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                    self._send_error(404, "Member not found")
                    return
            finally:
                conn.close()
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_member_payload(data, partial=partial)
            if err:
                self._send_error(400, err)
                return
            conn = _connect(db_path)
            try:
                if "email" in clean and conn.execute(
                    "SELECT id FROM members WHERE email = ? AND id != ?", (clean["email"], member_id)
                ).fetchone() is not None:
                    self._send_error(409, "A member with this email already exists")
                    return
                if partial:
                    set_clause: str = ", ".join(f"{key} = ?" for key in clean)
                    conn.execute(f"UPDATE members SET {set_clause} WHERE id = ?", [*clean.values(), member_id])
                else:
                    conn.execute(
                        "UPDATE members SET name = ?, email = ?, phone = ?, address = ? WHERE id = ?",
                        (clean["name"], clean["email"], clean.get("phone"), clean.get("address"), member_id),
                    )
                conn.commit()
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, _member_to_dict(row))

        def _delete_member(self, member_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                    self._send_error(404, "Member not found")
                    return
                open_count: int = conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
                ).fetchone()["c"]
                if open_count > 0:
                    self._send_error(409, "Cannot delete a member with open loans")
                    return
                conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
                conn.commit()
            finally:
                conn.close()
            self._send_no_content()

        def _list_loans(
            self,
            query: dict[str, list[str]],
            forced_book_id: int | None = None,
            forced_member_id: int | None = None,
        ) -> None:
            page, per_page, err = self._parse_pagination(query)
            if err:
                self._send_error(400, err)
                return
            book_filter: int | None = forced_book_id
            member_filter: int | None = forced_member_id
            status_filter: str | None = self._query_value(query, "status")
            if book_filter is None and self._query_value(query, "book_id") is not None:
                try:
                    book_filter = int(self._query_value(query, "book_id"))
                except ValueError:
                    self._send_error(400, "book_id must be an integer")
                    return
                if book_filter <= 0:
                    self._send_error(400, "book_id must be a positive integer")
                    return
            if member_filter is None and self._query_value(query, "member_id") is not None:
                try:
                    member_filter = int(self._query_value(query, "member_id"))
                except ValueError:
                    self._send_error(400, "member_id must be an integer")
                    return
                if member_filter <= 0:
                    self._send_error(400, "member_id must be a positive integer")
                    return
            if status_filter is not None and status_filter not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
            clauses: list[str] = []
            params: list[Any] = []
            if book_filter is not None:
                clauses.append("book_id = ?")
                params.append(book_filter)
            if member_filter is not None:
                clauses.append("member_id = ?")
                params.append(member_filter)
            if status_filter == "open":
                clauses.append("returned_at IS NULL")
            elif status_filter == "returned":
                clauses.append("returned_at IS NOT NULL")
            where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
            conn: sqlite3.Connection = _connect(db_path)
            try:
                total: int = conn.execute(f"SELECT COUNT(*) AS c FROM loans{where}", params).fetchone()["c"]
                rows: list[sqlite3.Row] = conn.execute(
                    f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                    params + [per_page, (page - 1) * per_page],
                ).fetchall()
            finally:
                conn.close()
            total_pages: int = (total + per_page - 1) // per_page if total else 0
            self._send_json(
                200,
                {
                    "data": [_loan_to_dict(row) for row in rows],
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": total_pages,
                },
            )

        def _create_loan(self) -> None:
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_loan_create_payload(data)
            if err:
                self._send_error(400, err)
                return
            self._borrow(clean["book_id"], clean["member_id"], clean.get("due_date"))

        def _borrow(self, book_id: int, member_id: int, due_date_input: Any) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                    self._send_error(404, "Book not found")
                    return
                if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                    self._send_error(404, "Member not found")
                    return
                if conn.execute(
                    "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
                ).fetchone() is not None:
                    self._send_error(409, "Book is already borrowed")
                    return
                open_count: int = conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
                ).fetchone()["c"]
                if open_count >= MAX_OPEN_LOANS:
                    self._send_error(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans")
                    return
                if due_date_input is not None:
                    parsed_due: date | None = _parse_date_value(due_date_input)
                    if parsed_due is None:
                        self._send_error(400, "due_date must be a valid date")
                        return
                    if parsed_due <= date.today():
                        self._send_error(400, "due_date must be in the future")
                        return
                    due_date_str: str = parsed_due.isoformat()
                else:
                    due_date_str = (date.today() + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
                borrowed_at: str = datetime.now(timezone.utc).isoformat()
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)",
                    (book_id, member_id, borrowed_at, due_date_str),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(500, "Internal server error")
                return
            self._send_json(201, _loan_to_dict(row))

        def _get_loan(self, loan_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, _loan_to_dict(row))

        def _update_loan(self, loan_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            data, body_err = self._read_json()
            if body_err or data is None:
                self._send_error(400, body_err or "Invalid JSON body")
                return
            clean, err = validate_loan_update_payload(data)
            if err:
                self._send_error(400, err)
                return
            if existing["returned_at"] is not None:
                self._send_error(409, "Cannot update a returned loan")
                return
            conn = _connect(db_path)
            try:
                new_book_id: int = clean.get("book_id", existing["book_id"])
                new_member_id: int = clean.get("member_id", existing["member_id"])
                if conn.execute("SELECT id FROM books WHERE id = ?", (new_book_id,)).fetchone() is None:
                    self._send_error(404, "Book not found")
                    return
                if conn.execute("SELECT id FROM members WHERE id = ?", (new_member_id,)).fetchone() is None:
                    self._send_error(404, "Member not found")
                    return
                if new_book_id != existing["book_id"] and conn.execute(
                    "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL AND id != ?",
                    (new_book_id, loan_id),
                ).fetchone() is not None:
                    self._send_error(409, "Book is already borrowed")
                    return
                if new_member_id != existing["member_id"]:
                    open_count: int = conn.execute(
                        "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL AND id != ?",
                        (new_member_id, loan_id),
                    ).fetchone()["c"]
                    if open_count >= MAX_OPEN_LOANS:
                        self._send_error(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans")
                        return
                if "due_date" in clean:
                    parsed_due: date | None = _parse_date_value(clean["due_date"])
                    if parsed_due is None:
                        self._send_error(400, "due_date must be a valid date")
                        return
                    if parsed_due <= date.today():
                        self._send_error(400, "due_date must be in the future")
                        return
                    clean["due_date"] = parsed_due.isoformat()
                set_clause: str = ", ".join(f"{key} = ?" for key in clean)
                conn.execute(f"UPDATE loans SET {set_clause} WHERE id = ?", [*clean.values(), loan_id])
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, _loan_to_dict(row))

        def _delete_loan(self, loan_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                if conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone() is None:
                    self._send_error(404, "Loan not found")
                    return
                conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
                conn.commit()
            finally:
                conn.close()
            self._send_no_content()

        def _return_loan(self, loan_id: int) -> None:
            conn: sqlite3.Connection = _connect(db_path)
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if existing is None:
                    self._send_error(404, "Loan not found")
                    return
                if existing["returned_at"] is not None:
                    self._send_error(409, "Loan already returned")
                    return
                conn.execute(
                    "UPDATE loans SET returned_at = ? WHERE id = ?",
                    (datetime.now(timezone.utc).isoformat(), loan_id),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, _loan_to_dict(row))

    return LibraryHandler


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db(db_path)
    handler: type[BaseHTTPRequestHandler] = create_handler(db_path)
    return ThreadingHTTPServer((host, port), handler)


class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str
    tmp_dir: str
    db_path: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.mkdtemp()
        cls.db_path = os.path.join(cls.tmp_dir, "test.db")
        cls.server = create_server(cls.db_path, host="127.0.0.1", port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        shutil.rmtree(cls.tmp_dir, ignore_errors=True)

    def setUp(self) -> None:
        conn: sqlite3.Connection = _connect(self.db_path)
        try:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            conn.execute("DELETE FROM sqlite_sequence")
            conn.commit()
        finally:
            conn.close()

    def request(
        self, method: str, path: str, body: Any = None, raw: bytes | None = None
    ) -> tuple[int, Any, bytes]:
        url: str = self.base_url + path
        data: bytes | None = None
        if raw is not None:
            data = raw
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
        req: urllib.request.Request = urllib.request.Request(
            url, data=data, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw_body: bytes = resp.read()
                return resp.status, json.loads(raw_body.decode("utf-8")) if raw_body else None, raw_body
        except urllib.error.HTTPError as exc:
            raw_body = exc.read()
            try:
                parsed: Any = json.loads(raw_body.decode("utf-8")) if raw_body else None
            except json.JSONDecodeError:
                parsed = None
            return exc.code, parsed, raw_body

    def create_book(self, **overrides: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": "The Great Gatsby", "author": "F. Scott Fitzgerald"}
        payload.update(overrides)
        status, body, _ = self.request("POST", "/api/books", payload)
        self.assertEqual(status, 201, body)
        return body

    def create_member(self, **overrides: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"name": "Alice Smith", "email": "alice@example.com"}
        payload.update(overrides)
        status, body, _ = self.request("POST", "/api/members", payload)
        self.assertEqual(status, 201, body)
        return body

    def borrow(self, book_id: int, member_id: int, **kwargs: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(kwargs)
        status, body, _ = self.request("POST", "/api/loans", payload)
        self.assertEqual(status, 201, body)
        return body

    def test_health_and_root(self) -> None:
        status, body, _ = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        status, body, _ = self.request("GET", "/api/health")
        self.assertEqual(status, 200)

    def test_create_book(self) -> None:
        status, body, _ = self.request(
            "POST", "/api/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "published_year": 1965}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertEqual(body["isbn"], "9780441172719")
        self.assertIn("id", body)

    def test_create_book_validation(self) -> None:
        status, body, _ = self.request("POST", "/api/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, body, _ = self.request("POST", "/api/books", {"title": "", "author": "Someone"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/books", {"title": "T", "author": "A", "published_year": "1965"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/books", {"title": "T", "author": "A", "published_year": 999})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/books", {"title": 123, "author": "A"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/books", raw=b"{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_duplicate_isbn(self) -> None:
        self.create_book(isbn="1111111111")
        status, body, _ = self.request("POST", "/api/books", {"title": "Other", "author": "Other", "isbn": "1111111111"})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_get_book(self) -> None:
        book: dict[str, Any] = self.create_book()
        status, body, _ = self.request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])
        status, body, _ = self.request("GET", "/api/books/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, body, _ = self.request("GET", "/api/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_paging_and_search(self) -> None:
        self.create_book(title="Dune", author="Frank Herbert")
        self.create_book(title="Dune Messiah", author="Frank Herbert")
        self.create_book(title="Foundation", author="Isaac Asimov")
        status, body, _ = self.request("GET", "/api/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(body["total_pages"], 2)
        self.assertEqual(len(body["data"]), 2)
        status, body, _ = self.request("GET", "/api/books?page=2&per_page=2")
        self.assertEqual(len(body["data"]), 1)
        status, body, _ = self.request("GET", "/api/books?search=dune")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)
        status, body, _ = self.request("GET", "/api/books?search=Asimov")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/books?title=Foundation")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/books?author=Frank%20Herbert")
        self.assertEqual(body["total"], 2)
        status, body, _ = self.request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)
        status, body, _ = self.request("GET", "/api/books?per_page=0")
        self.assertEqual(status, 400)
        status, body, _ = self.request("GET", "/api/books?per_page=101")
        self.assertEqual(status, 400)

    def test_update_book_put_and_patch(self) -> None:
        book: dict[str, Any] = self.create_book()
        status, body, _ = self.request(
            "PUT", f"/api/books/{book['id']}", {"title": "New Title", "author": "New Author", "published_year": 2020}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "New Title")
        status, body, _ = self.request("PATCH", f"/api/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Patched")
        self.assertEqual(body["author"], "New Author")
        status, body, _ = self.request("PUT", f"/api/books/{book['id']}", {"title": "Only"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("PATCH", f"/api/books/{book['id']}", {})
        self.assertEqual(status, 400)
        status, body, _ = self.request("PUT", "/api/books/99999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)

    def test_delete_book(self) -> None:
        book: dict[str, Any] = self.create_book()
        status, body, _ = self.request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 204)
        self.assertIsNone(body)
        status, _, _ = self.request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 404)
        status, body, _ = self.request("DELETE", "/api/books/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        self.borrow(book["id"], member["id"])
        status, body, _ = self.request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 409)

    def test_create_member_and_validation(self) -> None:
        status, body, _ = self.request(
            "POST", "/api/members", {"name": "Bob", "email": "bob@example.com", "phone": "123456"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Bob")
        status, body, _ = self.request("POST", "/api/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/members", {"name": "X", "email": "not-an-email"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/members", {"name": "", "email": "x@example.com"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/members", raw=b"not json")
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self.create_member()
        status, body, _ = self.request("POST", "/api/members", {"name": "Other", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_get_member(self) -> None:
        member: dict[str, Any] = self.create_member()
        status, body, _ = self.request("GET", f"/api/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "alice@example.com")
        status, _, _ = self.request("GET", "/api/members/99999")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/api/members/xyz")
        self.assertEqual(status, 400)

    def test_list_members_paging_and_search(self) -> None:
        self.create_member(name="Alice", email="alice@example.com")
        self.create_member(name="Bob", email="bob@example.com")
        self.create_member(name="Carol", email="carol@example.com")
        status, body, _ = self.request("GET", "/api/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["data"]), 2)
        status, body, _ = self.request("GET", "/api/members?search=alice")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/members?name=Bob")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/members?email=bob%40example.com")
        self.assertEqual(body["total"], 1)

    def test_update_member(self) -> None:
        member: dict[str, Any] = self.create_member()
        status, body, _ = self.request(
            "PUT", f"/api/members/{member['id']}", {"name": "Alice Updated", "email": "alice2@example.com"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice Updated")
        status, body, _ = self.request("PATCH", f"/api/members/{member['id']}", {"phone": "999"})
        self.assertEqual(status, 200)
        self.assertEqual(body["phone"], "999")
        status, _, _ = self.request("PUT", f"/api/members/{member['id']}", {"name": "X"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", "/api/members/99999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)

    def test_delete_member(self) -> None:
        member: dict[str, Any] = self.create_member()
        status, _, _ = self.request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", f"/api/members/{member['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/api/members/99999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan_conflict(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        self.borrow(book["id"], member["id"])
        status, _, _ = self.request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_borrow_default_and_explicit_due_date(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        loan: dict[str, Any] = self.borrow(book["id"], member["id"])
        self.assertEqual(loan["status"], "open")
        self.assertIsNone(loan["returned_at"])
        expected: str = (date.today() + timedelta(days=14)).isoformat()
        self.assertEqual(loan["due_date"], expected)
        book2: dict[str, Any] = self.create_book(title="Second", author="Author")
        loan2: dict[str, Any] = self.borrow(book2["id"], member["id"], due_date="2099-12-31")
        self.assertEqual(loan2["due_date"], "2099-12-31")

    def test_borrow_validation(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        status, body, _ = self.request("POST", "/api/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/api/loans", {"book_id": "1", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/api/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _, _ = self.request("POST", "/api/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)
        status, _, _ = self.request(
            "POST", "/api/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"}
        )
        self.assertEqual(status, 400)
        status, _, _ = self.request(
            "POST", "/api/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "2000-01-01"}
        )
        self.assertEqual(status, 400)

    def test_borrow_already_borrowed_and_limit(self) -> None:
        books: list[dict[str, Any]] = [self.create_book(title=f"Book {i}", author="A") for i in range(4)]
        member: dict[str, Any] = self.create_member()
        self.borrow(books[0]["id"], member["id"])
        status, _, _ = self.request("POST", "/api/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.borrow(books[1]["id"], member["id"])
        self.borrow(books[2]["id"], member["id"])
        status, body, _ = self.request("POST", "/api/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_borrow_alias_endpoints(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        status, body, _ = self.request("POST", "/api/loans/borrow", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        book2: dict[str, Any] = self.create_book(title="B2", author="A")
        status, body, _ = self.request("POST", f"/api/books/{book2['id']}/borrow", {"member_id": member["id"]})
        self.assertEqual(status, 201)
        book3: dict[str, Any] = self.create_book(title="B3", author="A")
        status, body, _ = self.request("POST", f"/api/members/{member['id']}/borrow", {"book_id": book3["id"]})
        self.assertEqual(status, 201)

    def test_get_and_list_loans(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        loan: dict[str, Any] = self.borrow(book["id"], member["id"])
        status, body, _ = self.request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], loan["id"])
        status, _, _ = self.request("GET", "/api/loans/99999")
        self.assertEqual(status, 404)
        status, body, _ = self.request("GET", "/api/loans")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", f"/api/loans?member_id={member['id']}")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", f"/api/loans?book_id={book['id']}")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/loans?status=open")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/api/loans?status=returned")
        self.assertEqual(body["total"], 0)
        status, _, _ = self.request("GET", "/api/loans?status=bad")
        self.assertEqual(status, 400)
        status, body, _ = self.request("GET", f"/api/members/{member['id']}/loans")
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", f"/api/books/{book['id']}/loans")
        self.assertEqual(body["total"], 1)

    def test_return_loan(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        loan: dict[str, Any] = self.borrow(book["id"], member["id"])
        status, body, _ = self.request("POST", f"/api/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "returned")
        self.assertIsNotNone(body["returned_at"])
        status, _, _ = self.request("POST", f"/api/loans/{loan['id']}/return", {})
        self.assertEqual(status, 409)
        status, _, _ = self.request("POST", "/api/loans/99999/return", {})
        self.assertEqual(status, 404)
        loan2: dict[str, Any] = self.borrow(book["id"], member["id"])
        self.assertEqual(loan2["status"], "open")

    def test_update_loan(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        loan: dict[str, Any] = self.borrow(book["id"], member["id"])
        status, body, _ = self.request("PATCH", f"/api/loans/{loan['id']}", {"due_date": "2099-01-01"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_date"], "2099-01-01")
        status, _, _ = self.request("PATCH", f"/api/loans/{loan['id']}", {"due_date": "2000-01-01"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PATCH", "/api/loans/99999", {"due_date": "2099-01-01"})
        self.assertEqual(status, 404)

    def test_delete_loan(self) -> None:
        book: dict[str, Any] = self.create_book()
        member: dict[str, Any] = self.create_member()
        loan: dict[str, Any] = self.borrow(book["id"], member["id"])
        status, _, _ = self.request("DELETE", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/api/loans/99999")
        self.assertEqual(status, 404)

    def test_unknown_route_and_method_not_allowed(self) -> None:
        status, body, _ = self.request("GET", "/api/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        book: dict[str, Any] = self.create_book()
        status, _, _ = self.request("POST", f"/api/books/{book['id']}", {"title": "T", "author": "A"})
        self.assertEqual(status, 405)
        status, _, _ = self.request("DELETE", "/api/books")
        self.assertEqual(status, 405)
        status, _, _ = self.request("POST", "/api/books", raw=b"")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
