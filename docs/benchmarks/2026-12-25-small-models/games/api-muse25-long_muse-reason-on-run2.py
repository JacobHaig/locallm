```python
from __future__ import annotations

import http.client
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

MAX_OPEN_LOANS: int = 3
LOAN_PERIOD_DAYS: int = 14
DEFAULT_PAGE: int = 1
DEFAULT_LIMIT: int = 20
MAX_LIMIT: int = 100

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9\s\-()]+$")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _parse_date_value(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text: str = value.strip()
    try:
        if "T" in text or " " in text:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
        return date.fromisoformat(text)
    except ValueError:
        return None


def validate_book_payload(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], dict[str, str]]:
    cleaned: dict[str, Any] = {}
    errors: dict[str, str] = {}
    if not partial or "title" in data:
        title: Any = data.get("title")
        if title is None:
            errors["title"] = "title is required"
        elif not isinstance(title, str) or not title.strip():
            errors["title"] = "title must be a non-empty string"
        else:
            cleaned["title"] = title.strip()
    if not partial or "author" in data:
        author: Any = data.get("author")
        if author is None:
            errors["author"] = "author is required"
        elif not isinstance(author, str) or not author.strip():
            errors["author"] = "author must be a non-empty string"
        else:
            cleaned["author"] = author.strip()
    if "isbn" in data:
        isbn: Any = data["isbn"]
        if isbn is None:
            cleaned["isbn"] = None
        elif not isinstance(isbn, str) or not isbn.strip():
            errors["isbn"] = "isbn must be a non-empty string"
        else:
            digits: str = re.sub(r"[^0-9]", "", isbn)
            if len(digits) not in (10, 13) or not digits.isdigit():
                errors["isbn"] = "isbn must be a valid ISBN-10 or ISBN-13"
            else:
                cleaned["isbn"] = isbn.strip()
    if "published_year" in data:
        year: Any = data["published_year"]
        if year is None:
            cleaned["published_year"] = None
        elif not _is_int(year):
            errors["published_year"] = "published_year must be an integer"
        elif year < 1450 or year > 2100:
            errors["published_year"] = "published_year must be between 1450 and 2100"
        else:
            cleaned["published_year"] = year
    if "copies" in data:
        copies: Any = data["copies"]
        if not _is_int(copies) or copies < 0:
            errors["copies"] = "copies must be a non-negative integer"
        else:
            cleaned["copies"] = copies
    if "description" in data:
        description: Any = data["description"]
        if description is None:
            cleaned["description"] = None
        elif not isinstance(description, str):
            errors["description"] = "description must be a string"
        else:
            cleaned["description"] = description.strip()
    if "genre" in data:
        genre: Any = data["genre"]
        if genre is None:
            cleaned["genre"] = None
        elif not isinstance(genre, str):
            errors["genre"] = "genre must be a string"
        else:
            cleaned["genre"] = genre.strip()
    return cleaned, errors


def validate_member_payload(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], dict[str, str]]:
    cleaned: dict[str, Any] = {}
    errors: dict[str, str] = {}
    if not partial or "name" in data:
        name: Any = data.get("name")
        if name is None:
            errors["name"] = "name is required"
        elif not isinstance(name, str) or not name.strip():
            errors["name"] = "name must be a non-empty string"
        else:
            cleaned["name"] = name.strip()
    if not partial or "email" in data:
        email: Any = data.get("email")
        if email is None:
            errors["email"] = "email is required"
        elif not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
            errors["email"] = "email must be a valid email address"
        else:
            cleaned["email"] = email.strip()
    if "phone" in data:
        phone: Any = data["phone"]
        if phone is None:
            cleaned["phone"] = None
        elif not isinstance(phone, str) or not PHONE_RE.match(phone.strip()) or len(phone.strip()) < 7 or len(phone.strip()) > 20:
            errors["phone"] = "phone must be a valid phone number"
        else:
            cleaned["phone"] = phone.strip()
    if "address" in data:
        address: Any = data["address"]
        if address is None:
            cleaned["address"] = None
        elif not isinstance(address, str):
            errors["address"] = "address must be a string"
        else:
            cleaned["address"] = address.strip()
    return cleaned, errors


def validate_loan_payload(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], dict[str, str]]:
    cleaned: dict[str, Any] = {}
    errors: dict[str, str] = {}
    if not partial or "book_id" in data:
        book_id: Any = data.get("book_id")
        if book_id is None:
            errors["book_id"] = "book_id is required"
        elif not _is_int(book_id) or book_id <= 0:
            errors["book_id"] = "book_id must be a positive integer"
        else:
            cleaned["book_id"] = book_id
    if not partial or "member_id" in data:
        member_id: Any = data.get("member_id")
        if member_id is None:
            errors["member_id"] = "member_id is required"
        elif not _is_int(member_id) or member_id <= 0:
            errors["member_id"] = "member_id must be a positive integer"
        else:
            cleaned["member_id"] = member_id
    if "borrowed_at" in data:
        borrowed_at: Any = data["borrowed_at"]
        if borrowed_at is None:
            pass
        elif not isinstance(borrowed_at, str) or _parse_date_value(borrowed_at) is None:
            errors["borrowed_at"] = "borrowed_at must be a valid date"
        else:
            cleaned["borrowed_at"] = borrowed_at.strip()
    if "due_date" in data:
        due_date: Any = data["due_date"]
        if due_date is None:
            pass
        elif not isinstance(due_date, str) or _parse_date_value(due_date) is None:
            errors["due_date"] = "due_date must be a valid date"
        else:
            cleaned["due_date"] = due_date.strip()
    if "borrowed_at" in cleaned and "due_date" in cleaned:
        borrowed_date: date | None = _parse_date_value(cleaned["borrowed_at"])
        due: date | None = _parse_date_value(cleaned["due_date"])
        if borrowed_date is not None and due is not None and due <= borrowed_date:
            errors["due_date"] = "due_date must be after borrowed_at"
    elif "due_date" in cleaned and "borrowed_at" not in cleaned and not partial:
        due2: date | None = _parse_date_value(cleaned["due_date"])
        if due2 is not None and due2 <= _today():
            errors["due_date"] = "due_date must be in the future"
    return cleaned, errors


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE,
            published_year INTEGER,
            copies INTEGER NOT NULL DEFAULT 1,
            description TEXT,
            genre TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            address TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            member_id INTEGER NOT NULL REFERENCES members(id),
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            status TEXT NOT NULL DEFAULT 'borrowed',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_loans_book ON loans(book_id);
        CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
        CREATE INDEX IF NOT EXISTS idx_loans_status ON loans(status);
        """
    )
    conn.commit()


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> ThreadingHTTPServer:
    conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    init_db(conn)
    lock: threading.RLock = threading.RLock()

    class LibraryRequestHandler(BaseHTTPRequestHandler):
        server_version: str = "LibraryAPI/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # type: ignore[override]
            return None

        def do_GET(self) -> None:
            self._dispatch()

        def do_POST(self) -> None:
            self._dispatch()

        def do_PUT(self) -> None:
            self._dispatch()

        def do_PATCH(self) -> None:
            self._dispatch()

        def do_DELETE(self) -> None:
            self._dispatch()

        def do_HEAD(self) -> None:
            self._dispatch()

        def do_OPTIONS(self) -> None:
            self._dispatch()

        def _send_json(self, status: int, payload: Any) -> None:
            body: bytes = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except BrokenPipeError:
                    pass

        def _send_error(self, status: int, message: str, errors: dict[str, str] | None = None) -> None:
            payload: dict[str, Any] = {"error": message}
            if errors:
                payload["errors"] = errors
            self._send_json(status, payload)

        def _send_no_content(self) -> None:
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _method_not_allowed(self, allowed: list[str]) -> None:
            payload: dict[str, Any] = {"error": "Method not allowed"}
            body: bytes = json.dumps(payload).encode("utf-8")
            self.send_response(405)
            self.send_header("Allow", ", ".join(allowed))
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except BrokenPipeError:
                    pass

        def _read_json_body(self) -> dict[str, Any] | None:
            length_header: str | None = self.headers.get("Content-Length")
            if length_header is None:
                self._send_error(400, "Missing request body")
                return None
            try:
                length: int = int(length_header)
            except ValueError:
                self._send_error(400, "Invalid Content-Length")
                return None
            if length <= 0:
                self._send_error(400, "Missing request body")
                return None
            content_type: str = self.headers.get("Content-Type", "")
            if content_type and not content_type.lower().startswith("application/json"):
                self._send_error(415, "Content-Type must be application/json")
                return None
            raw: bytes = self.rfile.read(length)
            if not raw:
                self._send_error(400, "Missing request body")
                return None
            try:
                data: Any = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_error(400, "Invalid JSON")
                return None
            if not isinstance(data, dict):
                self._send_error(400, "JSON body must be an object")
                return None
            return data

        def _read_optional_json_body(self) -> dict[str, Any] | None:
            length_header: str | None = self.headers.get("Content-Length")
            if length_header is None:
                return {}
            try:
                length: int = int(length_header)
            except ValueError:
                self._send_error(400, "Invalid Content-Length")
                return None
            if length <= 0:
                return {}
            content_type: str = self.headers.get("Content-Type", "")
            if content_type and not content_type.lower().startswith("application/json"):
                self._send_error(415, "Content-Type must be application/json")
                return None
            raw: bytes = self.rfile.read(length)
            if not raw:
                return {}
            try:
                data: Any = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_error(400, "Invalid JSON")
                return None
            if not isinstance(data, dict):
                self._send_error(400, "JSON body must be an object")
                return None
            return data

        def _parse_pagination(self, query: dict[str, list[str]]) -> tuple[int, int] | None:
            page_raw: str = query.get("page", [str(DEFAULT_PAGE)])[0]
            limit_raw: str = query.get("per_page", query.get("limit", [str(DEFAULT_LIMIT)]))[0]
            try:
                page: int = int(page_raw)
            except ValueError:
                self._send_error(400, "Invalid page parameter")
                return None
            if page < 1:
                self._send_error(400, "page must be at least 1")
                return None
            try:
                per_page: int = int(limit_raw)
            except ValueError:
                self._send_error(400, "Invalid limit parameter")
                return None
            if per_page < 1 or per_page > MAX_LIMIT:
                self._send_error(400, "limit must be between 1 and 100")
                return None
            return page, per_page

        def _parse_id(self, raw: str) -> int | None:
            try:
                value: int = int(raw)
            except ValueError:
                self._send_error(400, "Invalid id: must be an integer")
                return None
            if value <= 0:
                self._send_error(400, "Invalid id: must be a positive integer")
                return None
            return value

        def _dispatch(self) -> None:
            try:
                parsed = urlparse(self.path)
                parts: list[str] = [unquote(p) for p in parsed.path.split("/") if p]
                query: dict[str, list[str]] = parse_qs(parsed.query, keep_blank_values=True)
                if not parts:
                    if self.command == "GET":
                        self._send_json(200, {"status": "ok", "service": "library-api"})
                    else:
                        self._method_not_allowed(["GET"])
                    return
                first: str = parts[0]
                if first == "books":
                    self._handle_books(parts, query)
                elif first == "members":
                    self._handle_members(parts, query)
                elif first == "loans":
                    self._handle_loans(parts, query)
                else:
                    self._send_error(404, "Route not found")
            except Exception:
                try:
                    self._send_error(500, "Internal server error")
                except Exception:
                    pass

        def _handle_books(self, parts: list[str], query: dict[str, list[str]]) -> None:
            if len(parts) == 1:
                if self.command == "GET":
                    self._list_books(query)
                elif self.command == "POST":
                    self._create_book()
                else:
                    self._method_not_allowed(["GET", "POST"])
            elif len(parts) == 2:
                if self.command not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
                    return
                book_id: int | None = self._parse_id(parts[1])
                if book_id is None:
                    return
                if self.command == "GET":
                    self._get_book(book_id)
                elif self.command == "PUT":
                    self._update_book(book_id, partial=False)
                elif self.command == "PATCH":
                    self._update_book(book_id, partial=True)
                elif self.command == "DELETE":
                    self._delete_book(book_id)
            else:
                self._send_error(404, "Route not found")

        def _handle_members(self, parts: list[str], query: dict[str, list[str]]) -> None:
            if len(parts) == 1:
                if self.command == "GET":
                    self._list_members(query)
                elif self.command == "POST":
                    self._create_member()
                else:
                    self._method_not_allowed(["GET", "POST"])
            elif len(parts) == 2:
                if self.command not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
                    return
                member_id: int | None = self._parse_id(parts[1])
                if member_id is None:
                    return
                if self.command == "GET":
                    self._get_member(member_id)
                elif self.command == "PUT":
                    self._update_member(member_id, partial=False)
                elif self.command == "PATCH":
                    self._update_member(member_id, partial=True)
                elif self.command == "DELETE":
                    self._delete_member(member_id)
            else:
                self._send_error(404, "Route not found")

        def _handle_loans(self, parts: list[str], query: dict[str, list[str]]) -> None:
            if len(parts) == 1:
                if self.command == "GET":
                    self._list_loans(query)
                elif self.command == "POST":
                    self._create_loan()
                else:
                    self._method_not_allowed(["GET", "POST"])
            elif len(parts) == 2:
                if self.command not in ("GET", "PUT", "PATCH", "DELETE"):
                    self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
                    return
                loan_id: int | None = self._parse_id(parts[1])
                if loan_id is None:
                    return
                if self.command == "GET":
                    self._get_loan(loan_id)
                elif self.command == "PUT":
                    self._update_loan(loan_id, partial=False)
                elif self.command == "PATCH":
                    self._update_loan(loan_id, partial=True)
                elif self.command == "DELETE":
                    self._delete_loan(loan_id)
            elif len(parts) == 3 and parts[2] == "return":
                if self.command != "POST":
                    self._method_not_allowed(["POST"])
                    return
                loan_id2: int | None = self._parse_id(parts[1])
                if loan_id2 is None:
                    return
                self._return_loan(loan_id2)
            else:
                self._send_error(404, "Route not found")

        def _list_books(self, query: dict[str, list[str]]) -> None:
            pagination: tuple[int, int] | None = self._parse_pagination(query)
            if pagination is None:
                return
            page, per_page = pagination
            search: str = (query.get("search", query.get("q", [None]))[0] or "").strip()
            clauses: list[str] = []
            params: list[Any] = []
            if search:
                clauses.append("(title LIKE ? OR author LIKE ?)")
                params.extend([f"%{search}%", f"%{search}%"])
            if query.get("author", [None])[0]:
                clauses.append("author = ?")
                params.append(query["author"][0])
            if query.get("title", [None])[0]:
                clauses.append("title = ?")
                params.append(query["title"][0])
            where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
            with lock:
                total_row = conn.execute(f"SELECT COUNT(*) AS total FROM books{where_sql}", params).fetchone()
                total: int = int(total_row["total"]) if total_row is not None else 0
                offset: int = (page - 1) * per_page
                rows = conn.execute(
                    f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                    (*params, per_page, offset),
                ).fetchall()
                data: list[dict[str, Any]] = [dict(r) for r in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(
                200,
                {"data": data, "page": page, "per_page": per_page, "limit": per_page, "total": total, "total_pages": total_pages},
            )

        def _create_book(self) -> None:
            data: dict[str, Any] | None = self._read_json_body()
            if data is None:
                return
            cleaned, errors = validate_book_payload(data, partial=False)
            if errors:
                self._send_error(400, "Invalid book data", errors)
                return
            now: str = _now_iso()
            with lock:
                try:
                    cursor = conn.execute(
                        "INSERT INTO books (title, author, isbn, published_year, copies, description, genre, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            cleaned["title"],
                            cleaned["author"],
                            cleaned.get("isbn"),
                            cleaned.get("published_year"),
                            cleaned.get("copies", 1),
                            cleaned.get("description"),
                            cleaned.get("genre"),
                            now,
                            now,
                        ),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    conn.rollback()
                    self._send_error(409, "Book with this ISBN already exists")
                    return
                row = conn.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create book")
                return
            self._send_json(201, dict(row))

        def _get_book(self, book_id: int) -> None:
            with lock:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(200, dict(row))

        def _update_book(self, book_id: int, partial: bool) -> None:
            with lock:
                existing = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            data: dict[str, Any] | None = self._read_json_body()
            if data is None:
                return
            if partial and not any(field in data for field in ("title", "author", "isbn", "published_year", "copies", "description", "genre")):
                self._send_error(400, "At least one field must be provided")
                return
            cleaned, errors = validate_book_payload(data, partial=partial)
            if errors:
                self._send_error(400, "Invalid book data", errors)
                return
            if "isbn" in cleaned and cleaned["isbn"] is not None:
                with lock:
                    dup = conn.execute("SELECT id FROM books WHERE isbn = ? AND id != ?", (cleaned["isbn"], book_id)).fetchone()
                if dup is not None:
                    self._send_error(409, "Book with this ISBN already exists")
                    return
            if not cleaned:
                self._send_error(400, "No valid fields to update")
                return
            set_clause: str = ", ".join(f"{key} = ?" for key in cleaned)
            params: list[Any] = list(cleaned.values()) + [_now_iso(), book_id]
            with lock:
                try:
                    conn.execute(f"UPDATE books SET {set_clause}, updated_at = ? WHERE id = ?", tuple(params))
                    conn.commit()
                except sqlite3.IntegrityError:
                    conn.rollback()
                    self._send_error(409, "Book with this ISBN already exists")
                    return
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to update book")
                return
            self._send_json(200, dict(row))

        def _delete_book(self, book_id: int) -> None:
            with lock:
                existing = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if existing is None:
                    self._send_error(404, "Book not found")
                    return
                open_count = conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
                ).fetchone()["c"]
                if int(open_count) > 0:
                    self._send_error(409, "Cannot delete a book with open loans")
                    return
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
            self._send_no_content()

        def _list_members(self, query: dict[str, list[str]]) -> None:
            pagination: tuple[int, int] | None = self._parse_pagination(query)
            if pagination is None:
                return
            page, per_page = pagination
            search: str = (query.get("search", query.get("q", [None]))[0] or "").strip()
            clauses: list[str] = []
            params: list[Any] = []
            if search:
                clauses.append("(name LIKE ? OR email LIKE ?)")
                params.extend([f"%{search}%", f"%{search}%"])
            if query.get("email", [None])[0]:
                clauses.append("email = ?")
                params.append(query["email"][0])
            if query.get("name", [None])[0]:
                clauses.append("name = ?")
                params.append(query["name"][0])
            where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
            with lock:
                total_row = conn.execute(f"SELECT COUNT(*) AS total FROM members{where_sql}", params).fetchone()
                total: int = int(total_row["total"]) if total_row is not None else 0
                offset: int = (page - 1) * per_page
                rows = conn.execute(
                    f"SELECT * FROM members{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                    (*params, per_page, offset),
                ).fetchall()
                data: list[dict[str, Any]] = [dict(r) for r in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(
                200,
                {"data": data, "page": page, "per_page": per_page, "limit": per_page, "total": total, "total_pages": total_pages},
            )

        def _create_member(self) -> None:
            data: dict[str, Any] | None = self._read_json_body()
            if data is None:
                return
            cleaned, errors = validate_member_payload(data, partial=False)
            if errors:
                self._send_error(400, "Invalid member data", errors)
                return
            now: str = _now_iso()
            with lock:
                try:
                    cursor = conn.execute(
                        "INSERT INTO members (name, email, phone, address, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (cleaned["name"], cleaned["email"], cleaned.get("phone"), cleaned.get("address"), now, now),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    conn.rollback()
                    self._send_error(409, "Member with this email already exists")
                    return
                row = conn.execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create member")
                return
            self._send_json(201, dict(row))

        def _get_member(self, member_id: int) -> None:
            with lock:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, dict(row))

        def _update_member(self, member_id: int, partial: bool) -> None:
            with lock:
                existing = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            data: dict[str, Any] | None = self._read_json_body()
            if data is None:
                return
            if partial and not any(field in data for field in ("name", "email", "phone", "address")):
                self._send_error(400, "At least one field must be provided")
                return
            cleaned, errors = validate_member_payload(data, partial=partial)
            if errors:
                self._send_error(400, "Invalid member data", errors)
                return
            if "email" in cleaned and cleaned["email"] is not None:
                with lock:
                    dup = conn.execute("SELECT id FROM members WHERE email = ? AND id != ?", (cleaned["email"], member_id)).fetchone()
                if dup is not None:
                    self._send_error(409, "Member with this email already exists")
                    return
            if not cleaned:
                self._send_error(400, "No valid fields to update")
                return
            set_clause: str = ", ".join(f"{key} = ?" for key in cleaned)
            params: list[Any] = list(cleaned.values()) + [_now_iso(), member_id]
            with lock:
                try:
                    conn.execute(f"UPDATE members SET {set_clause}, updated_at = ? WHERE id = ?", tuple(params))
                   