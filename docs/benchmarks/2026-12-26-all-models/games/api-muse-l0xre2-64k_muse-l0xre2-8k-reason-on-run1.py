from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


MAX_LOANS_PER_MEMBER: int = 3
LOAN_PERIOD_DAYS: int = 14
DEFAULT_PAGE: int = 1
DEFAULT_PER_PAGE: int = 20
MAX_PER_PAGE: int = 100

_db_path: str = "library.db"
_db_lock: threading.Lock = threading.Lock()


def set_db_path(path: str) -> None:
    global _db_path
    _db_path = path


def get_connection() -> sqlite3.Connection:
    conn: sqlite3.Connection = sqlite3.connect(_db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(path, timeout=10.0)
    try:
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT NOT NULL UNIQUE,
                published_year INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                status TEXT NOT NULL DEFAULT 'borrowed' CHECK (status IN ('borrowed', 'returned')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_email(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()) is not None


def _is_valid_isbn(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    cleaned: str = value.strip().replace("-", "").replace(" ", "")
    return cleaned.isdigit() and len(cleaned) in (10, 13)


def _parse_iso_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


class LibraryHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            return None, "Request body is required"
        try:
            length: int = int(length_header)
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return None, "Request body is required"
        raw: bytes = self.rfile.read(length)
        if not raw:
            return None, "Request body is required"
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def _read_json_optional(self) -> tuple[dict[str, Any], str | None]:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            return {}, None
        try:
            length: int = int(length_header)
        except ValueError:
            return {}, "Invalid Content-Length"
        if length <= 0:
            return {}, None
        raw: bytes = self.rfile.read(length)
        if not raw:
            return {}, None
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}, "Invalid JSON"
        if not isinstance(data, dict):
            return {}, "JSON body must be an object"
        return data, None

    def _get_pagination(self, query: dict[str, list[str]]) -> tuple[int, int, str | None]:
        page_str: str = query.get("page", ["1"])[0]
        per_page_str: str = query.get("per_page", [str(DEFAULT_PER_PAGE)])[0]
        try:
            page: int = int(page_str)
            per_page: int = int(per_page_str)
        except ValueError:
            return DEFAULT_PAGE, DEFAULT_PER_PAGE, "Invalid pagination parameters"
        if page < 1 or per_page < 1 or per_page > MAX_PER_PAGE:
            return DEFAULT_PAGE, DEFAULT_PER_PAGE, "Invalid pagination parameters"
        return page, per_page, None

    def _get_search_term(self, query: dict[str, list[str]]) -> tuple[str | None, str | None]:
        values: list[str] | None = query.get("q", query.get("search"))
        if values is None:
            return None, None
        term: str = values[0].strip()
        if term == "":
            return None, "Search term must not be empty"
        return term, None

    def _parse_id(self, raw_id: str) -> int | None:
        try:
            value: int = int(raw_id)
        except ValueError:
            return None
        return value if value > 0 else None

    def _list_books(self, query: dict[str, list[str]]) -> None:
        page, per_page, err = self._get_pagination(query)
        if err is not None:
            self._send_error_json(400, err)
            return
        term, err = self._get_search_term(query)
        if err is not None:
            self._send_error_json(400, err)
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                if term is not None:
                    count_row: sqlite3.Row = conn.execute(
                        "SELECT COUNT(*) AS c FROM books WHERE title LIKE ? OR author LIKE ?",
                        (f"%{term}%", f"%{term}%"),
                    ).fetchone()
                    rows: list[sqlite3.Row] = conn.execute(
                        "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id ASC LIMIT ? OFFSET ?",
                        (f"%{term}%", f"%{term}%", per_page, (page - 1) * per_page),
                    ).fetchall()
                else:
                    count_row = conn.execute("SELECT COUNT(*) AS c FROM books").fetchone()
                    rows = conn.execute(
                        "SELECT * FROM books ORDER BY id ASC LIMIT ? OFFSET ?",
                        (per_page, (page - 1) * per_page),
                    ).fetchall()
            finally:
                conn.close()
        total: int = int(count_row["c"])
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": [dict(r) for r in rows], "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _get_book(self, raw_id: str) -> None:
        book_id: int | None = self._parse_id(raw_id)
        if book_id is None:
            self._send_error_json(404, "Book not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Book not found")
        else:
            self._send_json(200, dict(row))

    def _create_book(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        title: Any = data.get("title")
        author: Any = data.get("author")
        isbn: Any = data.get("isbn")
        published_year: Any = data.get("published_year")
        if not _is_non_empty_string(title):
            self._send_error_json(400, "title is required and must be a non-empty string")
            return
        if not _is_non_empty_string(author):
            self._send_error_json(400, "author is required and must be a non-empty string")
            return
        if not _is_valid_isbn(isbn):
            self._send_error_json(400, "isbn is required and must be a valid 10 or 13 digit ISBN")
            return
        if published_year is not None and (not _is_int(published_year) or not (1450 <= published_year <= 2100)):
            self._send_error_json(400, "published_year must be an integer between 1450 and 2100")
            return
        now: str = _now_iso()
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE isbn = ?", (str(isbn).strip(),)).fetchone()
                if existing is not None:
                    self._send_error_json(409, "A book with this isbn already exists")
                    return
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO books (title, author, isbn, published_year, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (title.strip(), author.strip(), str(isbn).strip(), published_year, now, now),
                )
                conn.commit()
                book_id: int = int(cursor.lastrowid)
                row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(500, "Failed to create book")
        else:
            self._send_json(201, dict(row))

    def _update_book(self, raw_id: str) -> None:
        book_id: int | None = self._parse_id(raw_id)
        if book_id is None:
            self._send_error_json(404, "Book not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        title: Any = data.get("title")
        author: Any = data.get("author")
        isbn: Any = data.get("isbn")
        published_year: Any = data.get("published_year")
        if not _is_non_empty_string(title):
            self._send_error_json(400, "title is required and must be a non-empty string")
            return
        if not _is_non_empty_string(author):
            self._send_error_json(400, "author is required and must be a non-empty string")
            return
        if not _is_valid_isbn(isbn):
            self._send_error_json(400, "isbn is required and must be a valid 10 or 13 digit ISBN")
            return
        if published_year is not None and (not _is_int(published_year) or not (1450 <= published_year <= 2100)):
            self._send_error_json(400, "published_year must be an integer between 1450 and 2100")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Book not found")
                    return
                duplicate: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE isbn = ? AND id != ?", (str(isbn).strip(), book_id)).fetchone()
                if duplicate is not None:
                    self._send_error_json(409, "A book with this isbn already exists")
                    return
                conn.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ?, updated_at = ? WHERE id = ?",
                    (title.strip(), author.strip(), str(isbn).strip(), published_year, _now_iso(), book_id),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Book not found")
        else:
            self._send_json(200, dict(row))

    def _delete_book(self, raw_id: str) -> None:
        book_id: int | None = self._parse_id(raw_id)
        if book_id is None:
            self._send_error_json(404, "Book not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Book not found")
                    return
                open_count: sqlite3.Row = conn.execute("SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'borrowed'", (book_id,)).fetchone()
                if int(open_count["c"]) > 0:
                    self._send_error_json(409, "Book has open loans and cannot be deleted")
                    return
                conn.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
            finally:
                conn.close()
        self._send_no_content()

    def _list_members(self, query: dict[str, list[str]]) -> None:
        page, per_page, err = self._get_pagination(query)
        if err is not None:
            self._send_error_json(400, err)
            return
        term, err = self._get_search_term(query)
        if err is not None:
            self._send_error_json(400, err)
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                if term is not None:
                    count_row: sqlite3.Row = conn.execute(
                        "SELECT COUNT(*) AS c FROM members WHERE name LIKE ? OR email LIKE ?",
                        (f"%{term}%", f"%{term}%"),
                    ).fetchone()
                    rows: list[sqlite3.Row] = conn.execute(
                        "SELECT * FROM members WHERE name LIKE ? OR email LIKE ? ORDER BY id ASC LIMIT ? OFFSET ?",
                        (f"%{term}%", f"%{term}%", per_page, (page - 1) * per_page),
                    ).fetchall()
                else:
                    count_row = conn.execute("SELECT COUNT(*) AS c FROM members").fetchone()
                    rows = conn.execute(
                        "SELECT * FROM members ORDER BY id ASC LIMIT ? OFFSET ?",
                        (per_page, (page - 1) * per_page),
                    ).fetchall()
            finally:
                conn.close()
        total: int = int(count_row["c"])
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": [dict(r) for r in rows], "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _get_member(self, raw_id: str) -> None:
        member_id: int | None = self._parse_id(raw_id)
        if member_id is None:
            self._send_error_json(404, "Member not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Member not found")
        else:
            self._send_json(200, dict(row))

    def _create_member(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        name: Any = data.get("name")
        email: Any = data.get("email")
        if not _is_non_empty_string(name):
            self._send_error_json(400, "name is required and must be a non-empty string")
            return
        if not _is_valid_email(email):
            self._send_error_json(400, "email is required and must be a valid email address")
            return
        now: str = _now_iso()
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE email = ?", (str(email).strip(),)).fetchone()
                if existing is not None:
                    self._send_error_json(409, "A member with this email already exists")
                    return
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members (name, email, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (name.strip(), str(email).strip(), now, now),
                )
                conn.commit()
                member_id: int = int(cursor.lastrowid)
                row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(500, "Failed to create member")
        else:
            self._send_json(201, dict(row))

    def _update_member(self, raw_id: str) -> None:
        member_id: int | None = self._parse_id(raw_id)
        if member_id is None:
            self._send_error_json(404, "Member not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        name: Any = data.get("name")
        email: Any = data.get("email")
        if not _is_non_empty_string(name):
            self._send_error_json(400, "name is required and must be a non-empty string")
            return
        if not _is_valid_email(email):
            self._send_error_json(400, "email is required and must be a valid email address")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Member not found")
                    return
                duplicate: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE email = ? AND id != ?", (str(email).strip(), member_id)).fetchone()
                if duplicate is not None:
                    self._send_error_json(409, "A member with this email already exists")
                    return
                conn.execute(
                    "UPDATE members SET name = ?, email = ?, updated_at = ? WHERE id = ?",
                    (name.strip(), str(email).strip(), _now_iso(), member_id),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Member not found")
        else:
            self._send_json(200, dict(row))

    def _delete_member(self, raw_id: str) -> None:
        member_id: int | None = self._parse_id(raw_id)
        if member_id is None:
            self._send_error_json(404, "Member not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Member not found")
                    return
                open_count: sqlite3.Row = conn.execute("SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed'", (member_id,)).fetchone()
                if int(open_count["c"]) > 0:
                    self._send_error_json(409, "Member has open loans and cannot be deleted")
                    return
                conn.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
                conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
                conn.commit()
            finally:
                conn.close()
        self._send_no_content()

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        page, per_page, err = self._get_pagination(query)
        if err is not None:
            self._send_error_json(400, err)
            return
        book_filter: int | None = None
        member_filter: int | None = None
        status_filter: str | None = None
        if "book_id" in query:
            try:
                book_filter = int(query["book_id"][0])
            except ValueError:
                self._send_error_json(400, "book_id must be an integer")
                return
            if book_filter < 1:
                self._send_error_json(400, "book_id must be a positive integer")
                return
        if "member_id" in query:
            try:
                member_filter = int(query["member_id"][0])
            except ValueError:
                self._send_error_json(400, "member_id must be an integer")
                return
            if member_filter < 1:
                self._send_error_json(400, "member_id must be a positive integer")
                return
        if "status" in query:
            status_filter = query["status"][0]
            if status_filter not in ("borrowed", "returned"):
                self._send_error_json(400, "status must be 'borrowed' or 'returned'")
                return
        conditions: list[str] = []
        params: list[Any] = []
        if book_filter is not None:
            conditions.append("book_id = ?")
            params.append(book_filter)
        if member_filter is not None:
            conditions.append("member_id = ?")
            params.append(member_filter)
        if status_filter is not None:
            conditions.append("status = ?")
            params.append(status_filter)
        where_clause: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                count_row: sqlite3.Row = conn.execute(f"SELECT COUNT(*) AS c FROM loans{where_clause}", tuple(params)).fetchone()
                rows: list[sqlite3.Row] = conn.execute(
                    f"SELECT * FROM loans{where_clause} ORDER BY id ASC LIMIT ? OFFSET ?",
                    tuple(params) + (per_page, (page - 1) * per_page),
                ).fetchall()
            finally:
                conn.close()
        total: int = int(count_row["c"])
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": [dict(r) for r in rows], "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _get_loan(self, raw_id: str) -> None:
        loan_id: int | None = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error_json(404, "Loan not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Loan not found")
        else:
            self._send_json(200, dict(row))

    def _create_loan(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        book_id: Any = data.get("book_id")
        member_id: Any = data.get("member_id")
        if not _is_int(book_id):
            self._send_error_json(400, "book_id is required and must be an integer")
            return
        if not _is_int(member_id):
            self._send_error_json(400, "member_id is required and must be an integer")
            return
        borrowed_raw: Any = data.get("borrowed_at")
        due_raw: Any = data.get("due_date")
        borrowed_date: date | None = date.today() if borrowed_raw is None else _parse_iso_date(borrowed_raw)
        if borrowed_date is None:
            self._send_error_json(400, "borrowed_at must be a valid date in YYYY-MM-DD format")
            return
        if due_raw is None:
            due_date: date = borrowed_date + timedelta(days=LOAN_PERIOD_DAYS)
        else:
            parsed_due: date | None = _parse_iso_date(due_raw)
            if parsed_due is None:
                self._send_error_json(400, "due_date must be a valid date in YYYY-MM-DD format")
                return
            if parsed_due <= borrowed_date:
                self._send_error_json(400, "due_date must be after borrowed_at")
                return
            due_date = parsed_due
        now: str = _now_iso()
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                book: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
                if book is None:
                    self._send_error_json(404, "Book not found")
                    return
                member: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
                if member is None:
                    self._send_error_json(404, "Member not found")
                    return
                open_count: sqlite3.Row = conn.execute("SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed'", (member_id,)).fetchone()
                if int(open_count["c"]) >= MAX_LOANS_PER_MEMBER:
                    self._send_error_json(409, "Member has reached the maximum of three open loans")
                    return
                duplicate: sqlite3.Row | None = conn.execute("SELECT id FROM loans WHERE book_id = ? AND member_id = ? AND status = 'borrowed'", (book_id, member_id)).fetchone()
                if duplicate is not None:
                    self._send_error_json(409, "Member already has an open loan for this book")
                    return
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (book_id, member_id, borrowed_date.isoformat(), due_date.isoformat(), None, "borrowed", now, now),
                )
                conn.commit()
                loan_id: int = int(cursor.lastrowid)
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(500, "Failed to create loan")
        else:
            self._send_json(201, dict(row))

    def _update_loan(self, raw_id: str) -> None:
        loan_id: int | None = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error_json(404, "Loan not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error_json(400, err or "Invalid request body")
            return
        due_raw: Any = data.get("due_date")
        due_date: date | None = _parse_iso_date(due_raw)
        if due_date is None:
            self._send_error_json(400, "due_date is required and must be a valid date in YYYY-MM-DD format")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Loan not found")
                    return
                if existing["status"] != "borrowed":
                    self._send_error_json(409, "Loan is already returned")
                    return
                borrowed_date: date | None = _parse_iso_date(existing["borrowed_at"])
                if borrowed_date is not None and due_date < borrowed_date:
                    self._send_error_json(400, "due_date must not be before borrowed_at")
                    return
                conn.execute("UPDATE loans SET due_date = ?, updated_at = ? WHERE id = ?", (due_date.isoformat(), _now_iso(), loan_id))
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Loan not found")
        else:
            self._send_json(200, dict(row))

    def _delete_loan(self, raw_id: str) -> None:
        loan_id: int | None = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error_json(404, "Loan not found")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Loan not found")
                    return
                conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
                conn.commit()
            finally:
                conn.close()
        self._send_no_content()

    def _return_loan(self, raw_id: str) -> None:
        loan_id: int | None = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error_json(404, "Loan not found")
            return
        data, err = self._read_json_optional()
        if err is not None:
            self._send_error_json(400, err)
            return
        returned_raw: Any = data.get("returned_at")
        returned_date: date | None = date.today() if returned_raw is None else _parse_iso_date(returned_raw)
        if returned_date is None:
            self._send_error_json(400, "returned_at must be a valid date in YYYY-MM-DD format")
            return
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                existing: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if existing is None:
                    self._send_error_json(404, "Loan not found")
                    return
                if existing["status"] != "borrowed":
                    self._send_error_json(409, "Loan is already returned")
                    return
                borrowed_date: date | None = _parse_iso_date(existing["borrowed_at"])
                if borrowed_date is not None and returned_date < borrowed_date:
                    self._send_error_json(400, "returned_at must not be before borrowed_at")
                    return
                conn.execute(
                    "UPDATE loans SET status = 'returned', returned_at = ?, updated_at = ? WHERE id = ?",
                    (returned_date.isoformat(), _now_iso(), loan_id),
                )
                conn.commit()
                row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        if row is None:
            self._send_error_json(404, "Loan not found")
        else:
            self._send_json(200, dict(row))

    def _route_parts(self) -> tuple[list[str], dict[str, list[str]]]:
        parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed.path if parsed.path else "/"
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        query: dict[str, list[str]] = urllib.parse.parse_qs(parsed.query)
        parts: list[str] = [] if path == "/" else [p for p in path.strip("/").split("/") if p]
        return parts, query

    def do_GET(self) -> None:
        try:
            parts, query = self._route_parts()
            if parts == ["books"]:
                self._list_books(query)
            elif len(parts) == 2 and parts[0] == "books":
                self._get_book(parts[1])
            elif parts == ["members"]:
                self._list_members(query)
            elif len(parts) == 2 and parts[0] == "members":
                self._get_member(parts[1])
            elif parts == ["loans"]:
                self._list_loans(query)
            elif len(parts) == 2 and parts[0] == "loans":
                self._get_loan(parts[1])
            elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                self._send_error_json(405, "Method not allowed")
            elif len(parts) == 2 and parts[0] in ("books", "members", "loans"):
                self._send_error_json(405, "Method not allowed")
            else:
                self._send_error_json(404, "Not found")
        except Exception:
            try:
                self._send_error_json(500, "Internal server error")
            except Exception:
                pass

    def do_POST(self) -> None:
        try:
            parts, _ = self._route_parts()
            if parts == ["books"]:
                self._create_book()
            elif parts == ["members"]:
                self._create_member()
            elif parts == ["loans"]:
                self._create_loan()
            elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                self._return_loan(parts[1])
            elif len(parts) == 2 and parts[0] in ("books", "members", "loans"):
                self._send_error_json(405, "Method not allowed")
            else:
                self._send_error_json(404, "Not found")
        except Exception:
            try:
                self._send_error_json(500, "Internal server error")
            except Exception:
                pass

    def do_PUT(self) -> None:
        try:
            parts, _ = self._route_parts()
            if len(parts) == 2 and parts[0] == "books":
                self._update_book(parts[1])
            elif len(parts) == 2 and parts[0] == "members":
                self._update_member(parts[1])
            elif len(parts) == 2 and parts[0] == "loans":
                self._update_loan(parts[1])
            else:
                self._send_error_json(404, "Not found")
        except Exception:
            try:
                self._send_error_json(500, "Internal server error")
            except Exception:
                pass

    def do_DELETE(self) -> None:
        try:
            parts, _ = self._route_parts()
            if len(parts) == 2 and parts[0] == "books":
                self._delete_book(parts[1])
            elif len(parts) == 2 and parts[0] == "members":
                self._delete_member(parts[1])
            elif len(parts) == 2 and parts[0] == "loans":
                self._delete_loan(parts[1])
            elif parts in (["books"], ["members"], ["loans"]):
                self._send_error_json(405, "Method not allowed")
            else:
                self._send_error_json(404, "Not found")
        except Exception:
            try:
                self._send_error_json(500, "Internal server error")
            except Exception:
                pass

    def do_PATCH(self) -> None:
        self._send_error_json(405, "Method not allowed")


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    set_db_path(db_path)
    init_db(db_path)
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryHandler)
    server.daemon_threads = True
    return server


def main() -> None:
    server: ThreadingHTTPServer = create_server("library.db", "127.0.0.1", 8000)
    print("Library API listening on http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
        server.server_close()


class LibraryApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str
    db_path: str

    @classmethod
    def setUpClass(cls) -> None:
        fd: int
        path: str
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cls.db_path = path
        cls.server = create_server(cls.db_path, "127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        port: int = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)

    def setUp(self) -> None:
        with _db_lock:
            conn: sqlite3.Connection = get_connection()
            try:
                conn.execute("DELETE FROM loans")
                conn.execute("DELETE FROM books")
                conn.execute("DELETE FROM members")
                conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')")
                conn.commit()
            finally:
                conn.close()

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any, str]:
        url: str = self.base_url + path
        data: bytes | None = None
        headers: dict[str, str] = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw: str = resp.read().decode("utf-8")
                parsed: Any = None
                if raw:
                    try:
                        parsed = json.loads(raw)
                    except json.JSONDecodeError:
                        parsed = None
                return resp.status, parsed, raw
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            parsed = None
            if raw:
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = None
            return exc.code, parsed, raw

    def _raw_request(self, method: str, path: str, raw_body: bytes) -> tuple[int, Any, str]:
        url: str = self.base_url + path
        req: urllib.request.Request = urllib.request.Request(
            url, data=raw_body, headers={"Content-Type": "application/json"}, method=method
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw: str = resp.read().decode("utf-8")
                parsed: Any = None
                if raw:
                    try:
                        parsed = json.loads(raw)
                    except json.JSONDecodeError:
                        parsed = None
                return resp.status, parsed, raw
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            parsed: Any = None
            if raw:
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = None
            return exc.code, parsed, raw

    def _unique_isbn(self) -> str:
        return "978" + f"{uuid.uuid4().int % 10000000000:010d}"

    def _create_book(self, title: str = "The Hobbit", author: str = "J.R.R. Tolkien", isbn: str | None = None, published_year: int | None = 1937) -> dict[str, Any]:
        if isbn is None:
            isbn = self._unique_isbn()
        status, body, raw = self._request("POST", "/books", {"title": title, "author": author, "isbn": isbn, "published_year": published_year})
        self.assertEqual(status, 201, raw)
        self.assertIsInstance(body, dict)
        return body

    def _create_member(self, name: str = "Alice Smith", email: str | None = None) -> dict[str, Any]:
        if email is None:
            email = f"user{uuid.uuid4().hex[:8]}@example.com"
        status, body, raw = self._request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201, raw)
        self.assertIsInstance(body, dict)
        return body

    def _borrow(self, book_id: int, member_id: int, **extra: Any) -> tuple[int, Any, str]:
        payload: dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(extra)
        return self._request("POST", "/loans", payload)

    def test_create_and_get_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        self.assertEqual(book["title"], "The Hobbit")
        status, body, raw = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["id"], book["id"])
        self.assertEqual(body["author"], "J.R.R. Tolkien")

    def test_create_book_validation(self) -> None:
        status, body, raw = self._request("POST", "/books", {"author": "X", "isbn": self._unique_isbn()})
        self.assertEqual(status, 400, raw)
        self.assertIn("error", body)
        status, body, raw = self._request("POST", "/books", {"title": "  ", "author": "X", "isbn": self._unique_isbn()})
        self.assertEqual(status, 400, raw)
        status, body, raw = self._request("POST", "/books", {"title": "T", "author": "A", "isbn": "bad"})
        self.assertEqual(status, 400, raw)
        status, body, raw = self._request("POST", "/books", {"title": "T", "author": "A", "isbn": self._unique_isbn(), "published_year": "1937"})
        self.assertEqual(status, 400, raw)
        status, body, raw = self._request("POST", "/books", {"title": "T", "author": "A", "isbn": self._unique_isbn(), "published_year": 9999})
        self.assertEqual(status, 400, raw)
        status, _, raw = self._raw_request("POST", "/books", b"{invalid json")
        self.assertEqual(status, 400, raw)

    def test_create_book_duplicate_isbn(self) -> None:
        isbn: str = self._unique_isbn()
        self._create_book(isbn=isbn)
        status, body, raw = self._request("POST", "/books", {"title": "Other", "author": "A", "isbn": isbn})
        self.assertEqual(status, 409, raw)
        self.assertIn("error", body)

    def test_list_books_pagination(self) -> None:
        for i in range(5):
            self._create_book(title=f"Book {i}", author=f"Author {i}")
        status, body, raw = self._request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200, raw)
        self.assertEqual(len(body["data"]), 2)
        self.assertEqual(body["total"], 5)
        self.assertEqual(body["total_pages"], 3)
        self.assertEqual(body["page"], 1)
        status, body, raw = self._request("GET", "/books?page=3&per_page=2")
        self.assertEqual(status, 200, raw)
        self.assertEqual(len(body["data"]), 1)

    def test_search_books_title_and_author(self) -> None:
        self._create_book(title="The Hobbit", author="J.R.R. Tolkien")
        self._create_book(title="Dune", author="Frank Herbert")
        status, body, raw = self._request("GET", "/books?q=Tolkien")
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["data"][0]["title"], "The Hobbit")
        status, body, raw = self._request("GET", "/books?q=Dune")
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["data"][0]["author"], "Frank Herbert")
        status, body, raw = self._request("GET", "/books?q=NoSuchTerm")
        self.assertEqual(body["total"], 0)

    def test_update_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, body, raw = self._request("PUT", f"/books/{book['id']}", {"title": "The Hobbit II", "author": "J.R.R. Tolkien", "isbn": book["isbn"], "published_year": 1938})
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["title"], "The Hobbit II")
        self.assertEqual(body["published_year"], 1938)

    def test_update_book_not_found_and_validation(self) -> None:
        status, body, raw = self._request("PUT", "/books/999999", {"title": "T", "author": "A", "isbn": self._unique_isbn()})
        self.assertEqual(status, 404, raw)
        book: dict[str, Any] = self._create_book()
        status, _, raw = self._request("PUT", f"/books/{book['id']}", {"title": "", "author": "A", "isbn": book["isbn"]})
        self.assertEqual(status, 400, raw)

    def test_delete_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, body, raw = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204, raw)
        status, _, raw = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404, raw)
        status, _, raw = self._request("DELETE", "/books/999999")
        self.assertEqual(status, 404, raw)

    def test_delete_book_with_open_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        status, body, raw = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409, raw)

    def test_create_and_get_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["name"], "Alice Smith")

    def test_create_member_validation(self) -> None:
        status, body, raw = self._request("POST", "/members", {"name": "Bob", "email": "not-an-email"})
        self.assertEqual(status, 400, raw)
        self.assertIn("error", body)
        status, _, raw = self._request("POST", "/members", {"email": "a@example.com"})
        self.assertEqual(status, 400, raw)
        status, _, raw = self._request("POST", "/members", {"name": " ", "email": "a@example.com"})
        self.assertEqual(status, 400, raw)

    def test_create_member_duplicate_email(self) -> None:
        email: str = f"dup{uuid.uuid4().hex[:8]}@example.com"
        self._create_member(email=email)
        status, _, raw = self._request("POST", "/members", {"name": "Other", "email": email})
        self.assertEqual(status, 409, raw)

    def test_list_members_pagination_and_search(self) -> None:
        for i in range(3):
            self._create_member(name=f"Member {i}")
        status, body, raw = self._request("GET", "/members?page=1&per_page=2")
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["total"], 3)
        self.assertEqual(body["total_pages"], 2)
        status, body, raw = self._request("GET", "/members?q=Member%201")
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["data"][0]["name"], "Member 1")

    def test_update_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        new_email: str = f"new{uuid.uuid4().hex[:8]}@example.com"
        status, body, raw = self._request("PUT", f"/members/{member['id']}", {"name": "Alice Updated", "email": new_email})
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["name"], "Alice Updated")
        status, _, raw = self._request("PUT", "/members/999999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404, raw)

    def test_delete_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, _, raw = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204, raw)
        status, _, raw = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404, raw)

    def test_delete_member_with_open_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        status, _, raw = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409, raw)

    def test_borrow_loan_success_default_due_date(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        self.assertEqual(body["status"], "borrowed")
        self.assertEqual(body["book_id"], book["id"])
        self.assertEqual(body["member_id"], member["id"])
        self.assertIsNotNone(body["due_date"])
        expected: date = _parse_iso_date(body["borrowed_at"]) + timedelta(days=LOAN_PERIOD_DAYS)
        self.assertEqual(body["due_date"], expected.isoformat())

    def test_borrow_with_custom_due_date(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"], borrowed_at="2024-01-01", due_date="2024-02-01")
        self.assertEqual(status, 201, raw)
        self.assertEqual(body["borrowed_at"], "2024-01-01")
        self.assertEqual(body["due_date"], "2024-02-01")

    def test_borrow_validation(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _, raw = self._borrow(999999, member["id"])
        self.assertEqual(status, 404, raw)
        status, _, raw = self._borrow(book["id"], 999999)
        self.assertEqual(status, 404, raw)
        status, _, raw = self._request("POST", "/loans", {"book_id": "1", "member_id": member["id"]})
        self.assertEqual(status, 400, raw)
        status, _, raw = self._borrow(book["id"], member["id"], due_date="bad-date")
        self.assertEqual(status, 400, raw)
        status, _, raw = self._borrow(book["id"], member["id"], borrowed_at="2024-01-10", due_date="2024-01-01")
        self.assertEqual(status, 400, raw)

    def test_borrow_limit_three_open_loans(self) -> None:
        member: dict[str, Any] = self._create_member()
        books: list[dict[str, Any]] = [self._create_book(title=f"Limit {i}") for i in range(4)]
        for b in books[:3]:
            status, _, raw = self._borrow(b["id"], member["id"])
            self.assertEqual(status, 201, raw)
        status, body, raw = self._borrow(books[3]["id"], member["id"])
        self.assertEqual(status, 409, raw)
        self.assertIn("error", body)

    def test_borrow_duplicate_open_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        status, _, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 409, raw)

    def test_return_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        loan_id: int = body["id"]
        status, body, raw = self._request("POST", f"/loans/{loan_id}/return", {"returned_at": "2024-01-15"})
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["status"], "returned")
        self.assertEqual(body["returned_at"], "2024-01-15")
        status, body, raw = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(body["status"], "returned")

    def test_return_already_returned_and_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        loan_id: int = body["id"]
        status, _, raw = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200, raw)
        status, _, raw = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409, raw)
        status, _, raw = self._request("POST", "/loans/999999/return")
        self.assertEqual(status, 404, raw)

    def test_get_and_list_loans(self) -> None:
        b1: dict[str, Any] = self._create_book(title="Loan Book 1")
        b2: dict[str, Any] = self._create_book(title="Loan Book 2")
        m1: dict[str, Any] = self._create_member(name="Loan Member 1")
        m2: dict[str, Any] = self._create_member(name="Loan Member 2")
        status, body, raw = self._borrow(b1["id"], m1["id"])
        self.assertEqual(status, 201, raw)
        loan1: int = body["id"]
        status, _, raw = self._borrow(b2["id"], m2["id"])
        self.assertEqual(status, 201, raw)
        status, body, raw = self._request("GET", f"/loans/{loan1}")
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["id"], loan1)
        status, body, raw = self._request("GET", f"/loans?member_id={m1['id']}")
        self.assertEqual(body["total"], 1)
        status, body, raw = self._request("GET", f"/loans?book_id={b2['id']}")
        self.assertEqual(body["total"], 1)
        status, body, raw = self._request("GET", "/loans?status=borrowed")
        self.assertEqual(body["total"], 2)
        status, body, raw = self._request("GET", "/loans?page=1&per_page=1")
        self.assertEqual(len(body["data"]), 1)
        self.assertEqual(body["total_pages"], 2)
        status, _, raw = self._request("GET", "/loans/999999")
        self.assertEqual(status, 404, raw)

    def test_update_loan_due_date(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"], borrowed_at="2024-01-01", due_date="2024-01-15")
        self.assertEqual(status, 201, raw)
        loan_id: int = body["id"]
        status, body, raw = self._request("PUT", f"/loans/{loan_id}", {"due_date": "2024-02-01"})
        self.assertEqual(status, 200, raw)
        self.assertEqual(body["due_date"], "2024-02-01")
        status, _, raw = self._request("PUT", f"/loans/{loan_id}", {"due_date": "bad"})
        self.assertEqual(status, 400, raw)
        status, _, raw = self._request("PUT", "/loans/999999", {"due_date": "2024-02-01"})
        self.assertEqual(status, 404, raw)

    def test_delete_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, body, raw = self._borrow(book["id"], member["id"])
        self.assertEqual(status, 201, raw)
        loan_id: int = body["id"]
        status, _, raw = self._request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 204, raw)
        status, _, raw = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 404, raw)
        status, _, raw = self._request("DELETE", "/loans/999999")
        self.assertEqual(status, 404, raw)

    def test_invalid_pagination(self) -> None:
        status, _, raw = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400, raw)
        status, _, raw = self._request("GET", "/books?per_page=101")
        self.assertEqual(status, 400, raw)
        status, _, raw = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400, raw)

    def test_method_not_allowed_and_not_found(self) -> None:
        status, _, raw = self._request("POST", "/books/1")
        self.assertEqual(status, 405, raw)
        status, _, raw = self._request("DELETE", "/books")
        self.assertEqual(status, 405, raw)
        status, _, raw = self._request("PATCH", "/books/1")
        self.assertEqual(status, 405, raw)
        status, _, raw = self._request("GET", "/unknown")
        self.assertEqual(status, 404, raw)
        status, body, raw = self._request("GET", "/unknown")
        self.assertIn("error", body)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        unittest.main(argv=[sys.argv[0]])
    else:
        main()
