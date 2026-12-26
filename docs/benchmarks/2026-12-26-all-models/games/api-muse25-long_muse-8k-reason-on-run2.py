from __future__ import annotations

import json
import re
import sqlite3
import sys
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional

DEFAULT_LOAN_DAYS: int = 14
MAX_OPEN_LOANS: int = 3
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
EMAIL_PATTERN: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

DB_LOCK: threading.RLock = threading.RLock()
DB_CONN: sqlite3.Connection = sqlite3.connect(":memory:", check_same_thread=False)
DB_CONN.row_factory = sqlite3.Row


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_email(value: Any) -> bool:
    return isinstance(value, str) and bool(EMAIL_PATTERN.match(value.strip()))


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _row_to_book(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
        "quantity": row["quantity"],
    }


def _row_to_member(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "address": row["address"],
    }


def _row_to_loan(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "status": row["status"],
    }


def init_db() -> None:
    with DB_LOCK:
        DB_CONN.execute("PRAGMA foreign_keys = ON")
        DB_CONN.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                published_year INTEGER,
                quantity INTEGER NOT NULL DEFAULT 1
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
                returned_at TEXT,
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open', 'returned'))
            );
            """
        )
        DB_CONN.commit()


def reset_db() -> None:
    with DB_LOCK:
        DB_CONN.execute("DELETE FROM loans")
        DB_CONN.execute("DELETE FROM books")
        DB_CONN.execute("DELETE FROM members")
        try:
            DB_CONN.execute("DELETE FROM sqlite_sequence")
        except sqlite3.Error:
            pass
        DB_CONN.commit()


def _first_param(query: dict[str, list[str]], key: str) -> Optional[str]:
    values: list[str] = query.get(key, [])
    if not values:
        return None
    return values[0]


def _parse_pagination(query: dict[str, list[str]]) -> tuple[int, int]:
    page_raw: Optional[str] = _first_param(query, "page")
    limit_raw: Optional[str] = (
        _first_param(query, "limit")
        or _first_param(query, "per_page")
        or _first_param(query, "page_size")
        or _first_param(query, "size")
    )
    try:
        page: int = int(page_raw) if page_raw is not None else 1
    except ValueError as exc:
        raise ValueError("Invalid page: must be an integer") from exc
    try:
        limit: int = int(limit_raw) if limit_raw is not None else DEFAULT_PAGE_SIZE
    except ValueError as exc:
        raise ValueError("Invalid limit: must be an integer") from exc
    if page < 1:
        raise ValueError("Invalid page: must be >= 1")
    if limit < 1 or limit > MAX_PAGE_SIZE:
        raise ValueError(f"Invalid limit: must be between 1 and {MAX_PAGE_SIZE}")
    return page, limit


init_db()


class LibraryHandler(BaseHTTPRequestHandler):
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # type: ignore[override]
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _parts_and_query(self) -> tuple[list[str], dict[str, list[str]]]:
        parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        if parsed.path in ("", "/"):
            parts: list[str] = []
        else:
            parts = parsed.path.strip("/").split("/")
        query: dict[str, list[str]] = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        return parts, query

    def _read_json_body(self) -> Optional[dict[str, Any]]:
        try:
            length: int = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            self._send_error(400, "Request body is required")
            return None
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(data, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return data

    def _parse_id(self, segment: str) -> Optional[int]:
        try:
            return int(segment)
        except ValueError:
            return None

    def _pagination_or_error(self, query: dict[str, list[str]]) -> Optional[tuple[int, int]]:
        try:
            return _parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return None

    def _list_response(self, page: int, limit: int, total: int, rows: list[dict[str, Any]]) -> None:
        total_pages: int = (total + limit - 1) // limit if total > 0 else 0
        self._send_json(
            200,
            {
                "data": rows,
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
            },
        )

    # ---- Books ----
    def _list_books(self, query: dict[str, list[str]]) -> None:
        parsed_page: Optional[tuple[int, int]] = self._pagination_or_error(query)
        if parsed_page is None:
            return
        page, limit = parsed_page
        q_value: Optional[str] = _first_param(query, "q") or _first_param(query, "search")
        title_value: Optional[str] = _first_param(query, "title")
        author_value: Optional[str] = _first_param(query, "author")
        where_clauses: list[str] = []
        params: list[Any] = []
        if q_value:
            where_clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q_value}%", f"%{q_value}%"])
        if title_value:
            where_clauses.append("title LIKE ?")
            params.append(f"%{title_value}%")
        if author_value:
            where_clauses.append("author LIKE ?")
            params.append(f"%{author_value}%")
        where_sql: str = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute(f"SELECT COUNT(*) AS c FROM books{where_sql}", params)
            total: int = int(cursor.fetchone()["c"])
            offset: int = (page - 1) * limit
            cursor = DB_CONN.execute(
                f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            )
            rows: list[dict[str, Any]] = [_row_to_book(row) for row in cursor.fetchall()]
        self._list_response(page, limit, total, rows)

    def _get_book(self, book_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM books WHERE id = ?", (book_id,))
            row: Optional[sqlite3.Row] = cursor.fetchone()
        if row is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, _row_to_book(row))

    def _create_book(self) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not _is_non_empty_str(data.get("title")):
            self._send_error(400, "title is required and must be a non-empty string")
            return
        if not _is_non_empty_str(data.get("author")):
            self._send_error(400, "author is required and must be a non-empty string")
            return
        isbn: Optional[str] = None
        if "isbn" in data and data["isbn"] is not None:
            if not _is_non_empty_str(data["isbn"]):
                self._send_error(400, "isbn must be a non-empty string or null")
                return
            isbn = str(data["isbn"]).strip()
        published_year: Optional[int] = None
        if "published_year" in data and data["published_year"] is not None:
            if not _is_int(data["published_year"]) or not (0 <= data["published_year"] <= 9999):
                self._send_error(400, "published_year must be an integer between 0 and 9999")
                return
            published_year = int(data["published_year"])
        quantity: int = 1
        if "quantity" in data and data["quantity"] is not None:
            if not _is_int(data["quantity"]) or data["quantity"] < 1:
                self._send_error(400, "quantity must be an integer >= 1")
                return
            quantity = int(data["quantity"])
        with DB_LOCK:
            if isbn is not None:
                cursor: sqlite3.Cursor = DB_CONN.execute("SELECT id FROM books WHERE isbn = ?", (isbn,))
                if cursor.fetchone() is not None:
                    self._send_error(409, "A book with this isbn already exists")
                    return
            try:
                cursor = DB_CONN.execute(
                    "INSERT INTO books (title, author, isbn, published_year, quantity) VALUES (?, ?, ?, ?, ?)",
                    (str(data["title"]).strip(), str(data["author"]).strip(), isbn, published_year, quantity),
                )
                DB_CONN.commit()
                new_id: int = int(cursor.lastrowid)
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this isbn already exists")
                return
            cursor = DB_CONN.execute("SELECT * FROM books WHERE id = ?", (new_id,))
            row: sqlite3.Row = cursor.fetchone()
        self._send_json(201, _row_to_book(row))

    def _update_book(self, book_id: int) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not data:
            self._send_error(400, "At least one field must be provided")
            return
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM books WHERE id = ?", (book_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Book not found")
                return
            if "title" in data and not _is_non_empty_str(data["title"]):
                self._send_error(400, "title must be a non-empty string")
                return
            if "author" in data and not _is_non_empty_str(data["author"]):
                self._send_error(400, "author must be a non-empty string")
                return
            if "isbn" in data and data["isbn"] is not None and not _is_non_empty_str(data["isbn"]):
                self._send_error(400, "isbn must be a non-empty string or null")
                return
            if "published_year" in data and data["published_year"] is not None:
                if not _is_int(data["published_year"]) or not (0 <= data["published_year"] <= 9999):
                    self._send_error(400, "published_year must be an integer between 0 and 9999")
                    return
            if "quantity" in data and data["quantity"] is not None:
                if not _is_int(data["quantity"]) or data["quantity"] < 1:
                    self._send_error(400, "quantity must be an integer >= 1")
                    return
            if "isbn" in data and data["isbn"] is not None:
                cursor = DB_CONN.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (str(data["isbn"]).strip(), book_id)
                )
                if cursor.fetchone() is not None:
                    self._send_error(409, "A book with this isbn already exists")
                    return
            set_clauses: list[str] = []
            values: list[Any] = []
            if "title" in data:
                set_clauses.append("title = ?")
                values.append(str(data["title"]).strip())
            if "author" in data:
                set_clauses.append("author = ?")
                values.append(str(data["author"]).strip())
            if "isbn" in data:
                set_clauses.append("isbn = ?")
                values.append(None if data["isbn"] is None else str(data["isbn"]).strip())
            if "published_year" in data:
                set_clauses.append("published_year = ?")
                values.append(data["published_year"])
            if "quantity" in data:
                set_clauses.append("quantity = ?")
                values.append(data["quantity"])
            if not set_clauses:
                self._send_error(400, "At least one updatable field must be provided")
                return
            try:
                DB_CONN.execute(f"UPDATE books SET {', '.join(set_clauses)} WHERE id = ?", [*values, book_id])
                DB_CONN.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A book with this isbn already exists")
                return
            cursor = DB_CONN.execute("SELECT * FROM books WHERE id = ?", (book_id,))
            row: sqlite3.Row = cursor.fetchone()
        self._send_json(200, _row_to_book(row))

    def _delete_book(self, book_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT id FROM books WHERE id = ?", (book_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Book not found")
                return
            cursor = DB_CONN.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            )
            if int(cursor.fetchone()["c"]) > 0:
                self._send_error(409, "Book has open loans and cannot be deleted")
                return
            DB_CONN.execute("DELETE FROM books WHERE id = ?", (book_id,))
            DB_CONN.commit()
        self._send_no_content()

    # ---- Members ----
    def _list_members(self, query: dict[str, list[str]]) -> None:
        parsed_page: Optional[tuple[int, int]] = self._pagination_or_error(query)
        if parsed_page is None:
            return
        page, limit = parsed_page
        q_value: Optional[str] = _first_param(query, "q") or _first_param(query, "search")
        name_value: Optional[str] = _first_param(query, "name")
        email_value: Optional[str] = _first_param(query, "email")
        where_clauses: list[str] = []
        params: list[Any] = []
        if q_value:
            where_clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q_value}%", f"%{q_value}%"])
        if name_value:
            where_clauses.append("name LIKE ?")
            params.append(f"%{name_value}%")
        if email_value:
            where_clauses.append("email LIKE ?")
            params.append(f"%{email_value}%")
        where_sql: str = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute(f"SELECT COUNT(*) AS c FROM members{where_sql}", params)
            total: int = int(cursor.fetchone()["c"])
            offset: int = (page - 1) * limit
            cursor = DB_CONN.execute(
                f"SELECT * FROM members{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?", [*params, limit, offset]
            )
            rows: list[dict[str, Any]] = [_row_to_member(row) for row in cursor.fetchall()]
        self._list_response(page, limit, total, rows)

    def _get_member(self, member_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM members WHERE id = ?", (member_id,))
            row: Optional[sqlite3.Row] = cursor.fetchone()
        if row is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, _row_to_member(row))

    def _create_member(self) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not _is_non_empty_str(data.get("name")):
            self._send_error(400, "name is required and must be a non-empty string")
            return
        if not _valid_email(data.get("email")):
            self._send_error(400, "email is required and must be a valid email address")
            return
        phone: Optional[str] = None
        if "phone" in data and data["phone"] is not None:
            if not isinstance(data["phone"], str):
                self._send_error(400, "phone must be a string or null")
                return
            phone = data["phone"].strip()
        address: Optional[str] = None
        if "address" in data and data["address"] is not None:
            if not isinstance(data["address"], str):
                self._send_error(400, "address must be a string or null")
                return
            address = data["address"].strip()
        email: str = str(data["email"]).strip()
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute(
                "SELECT id FROM members WHERE lower(email) = lower(?)", (email,)
            )
            if cursor.fetchone() is not None:
                self._send_error(409, "A member with this email already exists")
                return
            try:
                cursor = DB_CONN.execute(
                    "INSERT INTO members (name, email, phone, address) VALUES (?, ?, ?, ?)",
                    (str(data["name"]).strip(), email, phone, address),
                )
                DB_CONN.commit()
                new_id: int = int(cursor.lastrowid)
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            cursor = DB_CONN.execute("SELECT * FROM members WHERE id = ?", (new_id,))
            row: sqlite3.Row = cursor.fetchone()
        self._send_json(201, _row_to_member(row))

    def _update_member(self, member_id: int) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not data:
            self._send_error(400, "At least one field must be provided")
            return
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM members WHERE id = ?", (member_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Member not found")
                return
            if "name" in data and not _is_non_empty_str(data["name"]):
                self._send_error(400, "name must be a non-empty string")
                return
            if "email" in data and not _valid_email(data["email"]):
                self._send_error(400, "email must be a valid email address")
                return
            if "phone" in data and data["phone"] is not None and not isinstance(data["phone"], str):
                self._send_error(400, "phone must be a string or null")
                return
            if "address" in data and data["address"] is not None and not isinstance(data["address"], str):
                self._send_error(400, "address must be a string or null")
                return
            if "email" in data:
                cursor = DB_CONN.execute(
                    "SELECT id FROM members WHERE lower(email) = lower(?) AND id != ?",
                    (str(data["email"]).strip(), member_id),
                )
                if cursor.fetchone() is not None:
                    self._send_error(409, "A member with this email already exists")
                    return
            set_clauses: list[str] = []
            values: list[Any] = []
            if "name" in data:
                set_clauses.append("name = ?")
                values.append(str(data["name"]).strip())
            if "email" in data:
                set_clauses.append("email = ?")
                values.append(str(data["email"]).strip())
            if "phone" in data:
                set_clauses.append("phone = ?")
                values.append(None if data["phone"] is None else data["phone"].strip())
            if "address" in data:
                set_clauses.append("address = ?")
                values.append(None if data["address"] is None else data["address"].strip())
            if not set_clauses:
                self._send_error(400, "At least one updatable field must be provided")
                return
            try:
                DB_CONN.execute(f"UPDATE members SET {', '.join(set_clauses)} WHERE id = ?", [*values, member_id])
                DB_CONN.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "A member with this email already exists")
                return
            cursor = DB_CONN.execute("SELECT * FROM members WHERE id = ?", (member_id,))
            row: sqlite3.Row = cursor.fetchone()
        self._send_json(200, _row_to_member(row))

    def _delete_member(self, member_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT id FROM members WHERE id = ?", (member_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Member not found")
                return
            cursor = DB_CONN.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            )
            if int(cursor.fetchone()["c"]) > 0:
                self._send_error(409, "Member has open loans and cannot be deleted")
                return
            DB_CONN.execute("DELETE FROM members WHERE id = ?", (member_id,))
            DB_CONN.commit()
        self._send_no_content()

    # ---- Loans ----
    def _list_loans(self, query: dict[str, list[str]]) -> None:
        parsed_page: Optional[tuple[int, int]] = self._pagination_or_error(query)
        if parsed_page is None:
            return
        page, limit = parsed_page
        where_clauses: list[str] = []
        params: list[Any] = []
        book_id_raw: Optional[str] = _first_param(query, "book_id")
        if book_id_raw is not None:
            try:
                params.append(int(book_id_raw))
            except ValueError:
                self._send_error(400, "Invalid book_id: must be an integer")
                return
            where_clauses.append("book_id = ?")
        member_id_raw: Optional[str] = _first_param(query, "member_id")
        if member_id_raw is not None:
            try:
                params.append(int(member_id_raw))
            except ValueError:
                self._send_error(400, "Invalid member_id: must be an integer")
                return
            where_clauses.append("member_id = ?")
        status_value: Optional[str] = _first_param(query, "status")
        if status_value is not None:
            if status_value not in ("open", "returned"):
                self._send_error(400, "Invalid status: must be 'open' or 'returned'")
                return
            where_clauses.append("status = ?")
            params.append(status_value)
        where_sql: str = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute(f"SELECT COUNT(*) AS c FROM loans{where_sql}", params)
            total: int = int(cursor.fetchone()["c"])
            offset: int = (page - 1) * limit
            cursor = DB_CONN.execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?", [*params, limit, offset]
            )
            rows: list[dict[str, Any]] = [_row_to_loan(row) for row in cursor.fetchall()]
        self._list_response(page, limit, total, rows)

    def _get_loan(self, loan_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (loan_id,))
            row: Optional[sqlite3.Row] = cursor.fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, _row_to_loan(row))

    def _borrow_loan(self) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if "book_id" not in data or not _is_int(data["book_id"]):
            self._send_error(400, "book_id is required and must be an integer")
            return
        if "member_id" not in data or not _is_int(data["member_id"]):
            self._send_error(400, "member_id is required and must be an integer")
            return
        book_id: int = int(data["book_id"])
        member_id: int = int(data["member_id"])
        today: date = date.today()
        due_date_str: Optional[str] = None
        if "due_date" in data and data["due_date"] is not None:
            parsed_due: Optional[date] = _parse_date(data["due_date"])
            if parsed_due is None:
                self._send_error(400, "due_date must be a valid date in YYYY-MM-DD format")
                return
            if parsed_due <= today:
                self._send_error(400, "due_date must be in the future")
                return
            due_date_str = parsed_due.isoformat()
        if "loan_days" in data and data["loan_days"] is not None:
            if not _is_int(data["loan_days"]) or not (1 <= data["loan_days"] <= 365):
                self._send_error(400, "loan_days must be an integer between 1 and 365")
                return
            if due_date_str is None:
                due_date_str = (today + timedelta(days=int(data["loan_days"]))).isoformat()
        if due_date_str is None:
            due_date_str = (today + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM books WHERE id = ?", (book_id,))
            book_row: Optional[sqlite3.Row] = cursor.fetchone()
            if book_row is None:
                self._send_error(404, "Book not found")
                return
            cursor = DB_CONN.execute("SELECT * FROM members WHERE id = ?", (member_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Member not found")
                return
            cursor = DB_CONN.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            )
            if int(cursor.fetchone()["c"]) >= MAX_OPEN_LOANS:
                self._send_error(409, "Member has reached the limit of 3 open loans")
                return
            cursor = DB_CONN.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            )
            open_book_loans: int = int(cursor.fetchone()["c"])
            quantity: int = int(book_row["quantity"])
            if open_book_loans >= quantity:
                self._send_error(409, "Book is not available")
                return
            cursor = DB_CONN.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status) VALUES (?, ?, ?, ?, ?, ?)",
                (book_id, member_id, today.isoformat(), due_date_str, None, "open"),
            )
            DB_CONN.commit()
            new_id: int = int(cursor.lastrowid)
            cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (new_id,))
            row: sqlite3.Row = cursor.fetchone()
        self._send_json(201, _row_to_loan(row))

    def _update_loan(self, loan_id: int) -> None:
        data: Optional[dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if "due_date" not in data:
            self._send_error(400, "due_date is required")
            return
        parsed_due: Optional[date] = _parse_date(data["due_date"])
        if parsed_due is None:
            self._send_error(400, "due_date must be a valid date in YYYY-MM-DD format")
            return
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (loan_id,))
            row: Optional[sqlite3.Row] = cursor.fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["status"] == "returned":
                self._send_error(409, "Cannot update a returned loan")
                return
            borrowed_at: Optional[date] = _parse_date(row["borrowed_at"])
            if borrowed_at is not None and parsed_due <= borrowed_at:
                self._send_error(400, "due_date must be after borrowed_at")
                return
            DB_CONN.execute("UPDATE loans SET due_date = ? WHERE id = ?", (parsed_due.isoformat(), loan_id))
            DB_CONN.commit()
            cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (loan_id,))
            updated: sqlite3.Row = cursor.fetchone()
        self._send_json(200, _row_to_loan(updated))

    def _delete_loan(self, loan_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT id FROM loans WHERE id = ?", (loan_id,))
            if cursor.fetchone() is None:
                self._send_error(404, "Loan not found")
                return
            DB_CONN.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            DB_CONN.commit()
        self._send_no_content()

    def _return_loan(self, loan_id: int) -> None:
        with DB_LOCK:
            cursor: sqlite3.Cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (loan_id,))
            row: Optional[sqlite3.Row] = cursor.fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["status"] == "returned":
                self._send_error(409, "Loan has already been returned")
                return
            DB_CONN.execute(
                "UPDATE loans SET status = 'returned', returned_at = ? WHERE id = ?",
                (date.today().isoformat(), loan_id),
            )
            DB_CONN.commit()
            cursor = DB_CONN.execute("SELECT * FROM loans WHERE id = ?", (loan_id,))
            updated: sqlite3.Row = cursor.fetchone()
        self._send_json(200, _row_to_loan(updated))

    # ---- HTTP verbs ----
    def do_GET(self) -> None:
        parts, query = self._parts_and_query()
        try:
            if parts == ["health"]:
                self._send_json(200, {"status": "ok"})
            elif parts == ["books"]:
                self._list_books(query)
            elif len(parts) == 2 and parts[0] == "books":
                book_id: Optional[int] = self._parse_id(parts[1])
                if book_id is None:
                    self._send_error(404, "Book not found")
                else:
                    self._get_book(book_id)
            elif parts == ["members"]:
                self._list_members(query)
            elif len(parts) == 2 and parts[0] == "members":
                member_id: Optional[int] = self._parse_id(parts[1])
                if member_id is None:
                    self._send_error(404, "Member not found")
                else:
                    self._get_member(member_id)
            elif parts == ["loans"]:
                self._list_loans(query)
            elif len(parts) == 2 and parts[0] == "loans":
                loan_id: Optional[int] = self._parse_id(parts[1])
                if loan_id is None:
                    self._send_error(404, "Loan not found")
                else:
                    self._get_loan(loan_id)
            else:
                self._send_error(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self._send_error(500, f"Internal server error: {exc}")

    def do_POST(self) -> None:
        parts, _query = self._parts_and_query()
        try:
            if parts == ["books"]:
                self._create_book()
            elif parts == ["members"]:
                self._create_member()
            elif parts == ["loans"] or parts == ["loans", "borrow"]:
                self._borrow_loan()
            elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                loan_id: Optional[int] = self._parse_id(parts[1])
                if loan_id is None:
                    self._send_error(404, "Loan not found")
                else:
                    self._return_loan(loan_id)
            elif len(parts) == 2 and parts[0] in ("books", "members", "loans"):
                self._send_error(405, "Method not allowed")
            else:
                self._send_error(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self._send_error(500, f"Internal server error: {exc}")

    def do_PUT(self) -> None:
        parts, _query = self._parts_and_query()
        try:
            if len(parts) == 2 and parts[0] == "books":
                book_id: Optional[int] = self._parse_id(parts[1])
                if book_id is None:
                    self._send_error(404, "Book not found")
                else:
                    self._update_book(book_id)
            elif len(parts) == 2 and parts[0] == "members":
                member_id: Optional[int] = self._parse_id(parts[1])
                if member_id is None:
                    self._send_error(404, "Member not found")
                else:
                    self._update_member(member_id)
            elif len(parts) == 2 and parts[0] == "loans":
                loan_id: Optional[int] = self._parse_id(parts[1])
                if loan_id is None:
                    self._send_error(404, "Loan not found")
                else:
                    self._update_loan(loan_id)
            elif parts and parts[0] in ("books", "members", "loans"):
                self._send_error(405, "Method not allowed")
            else:
                self._send_error(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self._send_error(500, f"Internal server error: {exc}")

    def do_DELETE(self) -> None:
        parts, _query = self._parts_and_query()
        try:
            if len(parts) == 2 and parts[0] == "books":
                book_id: Optional[int] = self._parse_id(parts[1])
                if book_id is None:
                    self._send_error(404, "Book not found")
                else:
                    self._delete_book(book_id)
            elif len(parts) == 2 and parts[0] == "members":
                member_id: Optional[int] = self._parse_id(parts[1])
                if member_id is None:
                    self._send_error(404, "Member not found")
                else:
                    self._delete_member(member_id)
            elif len(parts) == 2 and parts[0] == "loans":
                loan_id: Optional[int] = self._parse_id(parts[1])
                if loan_id is None:
                    self._send_error(404, "Loan not found")
                else:
                    self._delete_loan(loan_id)
            elif parts and parts[0] in ("books", "members", "loans"):
                self._send_error(405, "Method not allowed")
            else:
                self._send_error(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self._send_error(500, f"Internal server error: {exc}")

    def do_PATCH(self) -> None:
        self._send_error(405, "Method not allowed")


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer((host, port), LibraryHandler)


def main() -> None:
    server: ThreadingHTTPServer = create_server("127.0.0.1", 8000)
    print("Library API listening on http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        reset_db()

    def request(self, method: str, path: str, body: Optional[dict[str, Any]] = None) -> tuple[int, Any]:
        data: Optional[bytes] = None
        headers: dict[str, str] = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(
            self.base_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw: bytes = resp.read()
                if not raw:
                    return resp.status, None
                return resp.status, json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            if not raw:
                return exc.code, None
            try:
                return exc.code, json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return exc.code, None

    def request_raw(self, method: str, path: str, raw: bytes) -> tuple[int, Any]:
        req: urllib.request.Request = urllib.request.Request(
            self.base_url + path,
            data=raw,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw_resp: bytes = resp.read()
                return resp.status, (json.loads(raw_resp.decode("utf-8")) if raw_resp else None)
        except urllib.error.HTTPError as exc:
            raw_resp = exc.read()
            return exc.code, (json.loads(raw_resp.decode("utf-8")) if raw_resp else None)

    def create_book(self, title: str = "Python", author: str = "Guido", **kwargs: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "author": author}
        payload.update(kwargs)
        status, data = self.request("POST", "/books", payload)
        self.assertEqual(status, 201, data)
        return data

    def create_member(self, name: str = "Alice", **kwargs: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"name": name, "email": f"{uuid.uuid4().hex}@example.com"}
        payload.update(kwargs)
        status, data = self.request("POST", "/members", payload)
        self.assertEqual(status, 201, data)
        return data

    def borrow(self, book_id: int, member_id: int, **kwargs: Any) -> tuple[int, Any]:
        payload: dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(kwargs)
        return self.request("POST", "/loans", payload)

    def test_health(self) -> None:
        status, data = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(data, {"status": "ok"})

    def test_create_and_get_book(self) -> None:
        book = self.create_book(title="Clean Code", author="Robert Martin", isbn="111", published_year=2008)
        status, data = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Clean Code")
        self.assertEqual(data["author"], "Robert Martin")

    def test_create_book_validation(self) -> None:
        status, data = self.request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, _ = self.request("POST", "/books", {"title": "", "author": "Someone"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {"title": "T", "author": "A", "quantity": 0})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status, data = self.request_raw("POST", "/books", b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_duplicate_isbn(self) -> None:
        self.create_book(isbn="dup-1")
        status, _ = self.request("POST", "/books", {"title": "Other", "author": "X", "isbn": "dup-1"})
        self.assertEqual(status, 409)

    def test_get_book_not_found(self) -> None:
        status, _ = self.request("GET", "/books/99999")
        self.assertEqual(status, 404)

    def test_list_books_paging(self) -> None:
        for i in range(3):
            self.create_book(title=f"Book {i}", author=f"Author {i}")
        status, data = self.request("GET", "/books?page=1&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        status, data = self.request("GET", "/books?page=2&limit=2")
        self.assertEqual(len(data["data"]), 1)
        status, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?limit=abc")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?limit=0")
        self.assertEqual(status, 400)

    def test_list_books_search_title_and_author(self) -> None:
        self.create_book(title="Python Basics", author="Guido")
        self.create_book(title="Java Guide", author="James")
        status, data = self.request("GET", "/books?title=Python")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["title"], "Python Basics")
        status, data = self.request("GET", "/books?author=James")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/books?q=Python")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/books?q=James")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/books?search=Java")
        self.assertEqual(len(data["data"]), 1)

    def test_update_book(self) -> None:
        book = self.create_book()
        status, data = self.request("PUT", f"/books/{book['id']}", {"title": "Updated", "quantity": 3})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated")
        self.assertEqual(data["quantity"], 3)

    def test_update_book_not_found_and_validation(self) -> None:
        status, _ = self.request("PUT", "/books/99999", {"title": "X"})
        self.assertEqual(status, 404)
        book = self.create_book()
        status, _ = self.request("PUT", f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)
        status, _ = self.request("PUT", f"/books/{book['id']}", {})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book = self.create_book()
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.borrow(book["id"], member["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    def test_create_and_get_member(self) -> None:
        member = self.create_member(name="Bob")
        status, data = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Bob")

    def test_create_member_validation_and_duplicate(self) -> None:
        status, _ = self.request("POST", "/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/members", {"name": "A", "email": "invalid"})
        self.assertEqual(status, 400)
        member = self.create_member()
        status, _ = self.request("POST", "/members", {"name": "Other", "email": member["email"]})
        self.assertEqual(status, 409)
        status, _ = self.request_raw("POST", "/members", b"[]")
        self.assertEqual(status, 400)

    def test_get_member_not_found(self) -> None:
        status, _ = self.request("GET", "/members/99999")
        self.assertEqual(status, 404)

    def test_list_members_paging_and_search(self) -> None:
        self.create_member(name="Alice")
        self.create_member(name="Bob")
        status, data = self.request("GET", "/members?page=1&limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/members?q=Alice")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/members?name=Bob")
        self.assertEqual(len(data["data"]), 1)

    def test_update_member(self) -> None:
        member = self.create_member()
        status, data = self.request("PUT", f"/members/{member['id']}", {"name": "New Name"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "New Name")
        status, _ = self.request("PUT", "/members/99999", {"name": "X"})
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member = self.create_member()
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("DELETE", "/members/99999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        self.borrow(book["id"], member["id"])
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_borrow_success_default_due_date(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, data = self.borrow(book["id"], member["id"])
        self.assertEqual(status, 201, data)
        self.assertEqual(data["status"], "open")
        self.assertEqual(data["borrowed_at"], date.today().isoformat())
        self.assertEqual(data["due_date"], (date.today() + timedelta(days=14)).isoformat())
        self.assertIsNone(data["returned_at"])

    def test_borrow_via_borrow_endpoint_and_loan_days(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, data = self.request(
            "POST", "/loans/borrow", {"book_id": book["id"], "member_id": member["id"], "loan_days": 7}
        )
        self.assertEqual(status, 201, data)
        self.assertEqual(data["due_date"], (date.today() + timedelta(days=7)).isoformat())

    def test_borrow_validation(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.request("POST", "/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"}
        )
        self.assertEqual(status, 400)
        status, _ = self.request(
            "POST", "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_date": (date.today() - timedelta(days=1)).isoformat()},
        )
        self.assertEqual(status, 400)
        status, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_days": 0}
        )
        self.assertEqual(status, 400)

    def test_borrow_not_found(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.borrow(99999, member["id"])
        self.assertEqual(status, 404)
        status, _ = self.borrow(book["id"], 99999)
        self.assertEqual(status, 404)

    def test_borrow_limit_three(self) -> None:
        member = self.create_member()
        books = [self.create_book(title=f"B{i}", author=f"A{i}") for i in range(4)]
        for book in books[:3]:
            status, _ = self.borrow(book["id"], member["id"])
            self.assertEqual(status, 201)
        status, _ = self.borrow(books[3]["id"], member["id"])
        self.assertEqual(status, 409)

    def test_borrow_unavailable_book(self) -> None:
        book = self.create_book(quantity=1)
        m1 = self.create_member(name="One")
        m2 = self.create_member(name="Two")
        status, _ = self.borrow(book["id"], m1["id"])
        self.assertEqual(status, 201)
        status, _ = self.borrow(book["id"], m2["id"])
        self.assertEqual(status, 409)

    def test_return_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        _, loan = self.borrow(book["id"], member["id"])
        status, data = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200, data)
        self.assertEqual(data["status"], "returned")
        self.assertEqual(data["returned_at"], date.today().isoformat())

    def test_return_already_returned_and_not_found(self) -> None:
        book = self.create_book()
        member = self.create_member()
        _, loan = self.borrow(book["id"], member["id"])
        self.request("POST", f"/loans/{loan['id']}/return")
        status, _ = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/loans/99999/return")
        self.assertEqual(status, 404)

    def test_get_and_list_loans(self) -> None:
        book = self.create_book()
        member = self.create_member()
        _, loan = self.borrow(book["id"], member["id"])
        status, data = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan["id"])
        status, data = self.request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", f"/loans?book_id={book['id']}&status=open")
        self.assertEqual(len(data["data"]), 1)
        status, data = self.request("GET", "/loans?status=returned")
        self.assertEqual(len(data["data"]), 0)
        status, _ = self.request("GET", "/loans?status=bad")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/loans/99999")
        self.assertEqual(status, 404)
        status, data = self.request("GET", "/loans?page=1&limit=1")
        self.assertEqual(data["total"], 1)

    def test_update_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        _, loan = self.borrow(book["id"], member["id"])
        new_due = (date.today() + timedelta(days=30)).isoformat()
        status, data = self.request("PUT", f"/loans/{loan['id']}", {"due_date": new_due})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], new_due)
        status, _ = self.request("PUT", "/loans/99999", {"due_date": new_due})
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        self.request("POST", f"/loans/{loan['id']}/return")
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": new_due})
        self.assertEqual(status, 409)

    def test_delete_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        _, loan = self.borrow(book["id"], member["id"])
        status, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)

    def test_unknown_route_and_method_not_allowed(self) -> None:
        status, _ = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _ = self.request("PATCH", "/books/1")
        self.assertEqual(status, 405)
        status, _ = self.request("DELETE", "/books")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    if "--serve" in sys.argv:
        main()
    else:
        unittest.main(verbosity=2)
