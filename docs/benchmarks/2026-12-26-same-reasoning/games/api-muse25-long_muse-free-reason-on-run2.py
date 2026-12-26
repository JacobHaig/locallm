```python
import json
import math
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
DEFAULT_PER_PAGE: int = 20
MAX_PER_PAGE: int = 100

_db: Optional[sqlite3.Connection] = None
_db_lock: threading.RLock = threading.RLock()
_EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def init_db(db_path: str = ":memory:") -> sqlite3.Connection:
    global _db
    with _db_lock:
        if _db is not None:
            try:
                _db.close()
            except Exception:
                pass
        _db = sqlite3.connect(db_path, check_same_thread=False)
        _db.row_factory = sqlite3.Row
        _db.execute("PRAGMA foreign_keys = ON")
        _db.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                published_year INTEGER,
                copies INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT
            );
            """
        )
        _db.commit()
        return _db


def reset_db() -> None:
    with _db_lock:
        if _db is None:
            init_db()
        assert _db is not None
        _db.execute("DELETE FROM loans")
        _db.execute("DELETE FROM books")
        _db.execute("DELETE FROM members")
        _db.execute("DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')")
        _db.commit()


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clean_string(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    stripped: str = value.strip()
    return stripped if stripped else None


def _parse_date_value(value: str) -> Optional[date]:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _is_valid_email(value: str) -> bool:
    return bool(_EMAIL_RE.match(value))


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _serialize_book(row: sqlite3.Row) -> Dict[str, Any]:
    open_count: int = 0
    if _db is not None:
        fetched: Optional[sqlite3.Row] = _db.execute(
            "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (row["id"],),
        ).fetchone()
        if fetched is not None:
            open_count = int(fetched["c"])
    copies: int = int(row["copies"]) if row["copies"] is not None else 1
    return {
        "id": int(row["id"]),
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
        "copies": copies,
        "available_copies": max(0, copies - open_count),
    }


def _serialize_member(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
    }


def _serialize_loan(row: sqlite3.Row) -> Dict[str, Any]:
    returned_at: Optional[str] = row["returned_at"]
    return {
        "id": int(row["id"]),
        "book_id": int(row["book_id"]),
        "member_id": int(row["member_id"]),
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": returned_at,
        "status": "returned" if returned_at is not None else "open",
    }


class LibraryRequestHandler(BaseHTTPRequestHandler):
    protocol_version: str = "HTTP/1.1"
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def _handle(self, method: str) -> None:
        try:
            parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
            segments: List[str] = [seg for seg in parsed.path.split("/") if seg]
            query: Dict[str, List[str]] = urllib.parse.parse_qs(parsed.query)
            if not segments:
                if method == "GET":
                    self._send_json(200, {"message": "Library API", "status": "ok"})
                else:
                    self._send_error(405, "Method not allowed", "method_not_allowed")
                return
            if segments[0] == "health":
                if len(segments) == 1 and method == "GET":
                    self._send_json(200, {"status": "ok"})
                elif len(segments) == 1:
                    self._send_error(405, "Method not allowed", "method_not_allowed")
                else:
                    self._send_error(404, "Route not found", "not_found")
                return
            if segments[0] == "books":
                self._handle_books(method, segments, query)
            elif segments[0] == "members":
                self._handle_members(method, segments, query)
            elif segments[0] == "loans":
                self._handle_loans(method, segments, query)
            else:
                self._send_error(404, "Route not found", "not_found")
        except Exception as exc:
            try:
                self._send_error(500, f"Internal server error: {exc}", "internal_error")
            except Exception:
                pass

    def _send_json(self, status: int, payload: Any) -> None:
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

    def _send_error(self, status: int, message: str, error: str = "error") -> None:
        self._send_json(status, {"error": error, "message": message})

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        length_header: Optional[str] = self.headers.get("Content-Length")
        if not length_header:
            self._send_error(400, "Request body is required", "bad_request")
            return None
        try:
            length: int = int(length_header)
        except ValueError:
            self._send_error(400, "Invalid Content-Length", "bad_request")
            return None
        if length <= 0:
            self._send_error(400, "Request body is required", "bad_request")
            return None
        raw: bytes = self.rfile.read(length)
        if not raw:
            self._send_error(400, "Request body is required", "bad_request")
            return None
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_error(400, "Invalid JSON", "bad_request")
            return None
        if not isinstance(data, dict):
            self._send_error(400, "JSON body must be an object", "bad_request")
            return None
        return data

    @staticmethod
    def _query_value(query: Dict[str, List[str]], *names: str) -> Optional[str]:
        for name in names:
            values: Optional[List[str]] = query.get(name)
            if values:
                return values[0]
        return None

    def _parse_pagination(self, query: Dict[str, List[str]]) -> Optional[Tuple[int, int]]:
        page_raw: str = self._query_value(query, "page") or "1"
        per_page_raw: str = self._query_value(query, "per_page", "limit") or str(DEFAULT_PER_PAGE)
        try:
            page: int = int(page_raw)
            per_page: int = int(per_page_raw)
        except ValueError:
            self._send_error(400, "page and per_page must be integers", "bad_request")
            return None
        if page < 1:
            self._send_error(400, "page must be >= 1", "bad_request")
            return None
        if per_page < 1 or per_page > MAX_PER_PAGE:
            self._send_error(400, f"per_page must be between 1 and {MAX_PER_PAGE}", "bad_request")
            return None
        return (page, per_page)

    def _parse_id(self, segment: str) -> Optional[int]:
        try:
            value: int = int(segment)
        except ValueError:
            self._send_error(400, "Invalid id", "bad_request")
            return None
        if value <= 0:
            self._send_error(400, "Invalid id", "bad_request")
            return None
        return value

    def _handle_books(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        elif len(segments) == 2:
            book_id: Optional[int] = self._parse_id(segments[1])
            if book_id is None:
                return
            if method == "GET":
                self._get_book(book_id)
            elif method in ("PUT", "PATCH"):
                self._update_book(book_id, method == "PATCH")
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        else:
            self._send_error(404, "Route not found", "not_found")

    def _handle_members(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        elif len(segments) == 2:
            member_id: Optional[int] = self._parse_id(segments[1])
            if member_id is None:
                return
            if method == "GET":
                self._get_member(member_id)
            elif method in ("PUT", "PATCH"):
                self._update_member(member_id, method == "PATCH")
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        else:
            self._send_error(404, "Route not found", "not_found")

    def _handle_loans(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        elif len(segments) == 2:
            loan_id: Optional[int] = self._parse_id(segments[1])
            if loan_id is None:
                return
            if method == "GET":
                self._get_loan(loan_id)
            elif method in ("PUT", "PATCH"):
                self._update_loan(loan_id, method == "PATCH")
            elif method == "DELETE":
                self._delete_loan(loan_id)
            else:
                self._send_error(405, "Method not allowed", "method_not_allowed")
        elif len(segments) == 3:
            loan_id = self._parse_id(segments[1])
            if loan_id is None:
                return
            if segments[2] == "return":
                if method == "POST":
                    self._return_loan(loan_id)
                else:
                    self._send_error(405, "Method not allowed", "method_not_allowed")
            else:
                self._send_error(404, "Route not found", "not_found")
        else:
            self._send_error(404, "Route not found", "not_found")

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        parsed_pagination: Optional[Tuple[int, int]] = self._parse_pagination(query)
        if parsed_pagination is None:
            return
        page: int
        per_page: int
        page, per_page = parsed_pagination
        search: Optional[str] = self._query_value(query, "search", "q", "query")
        offset: int = (page - 1) * per_page
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            if search:
                pattern: str = f"%{_escape_like(search)}%"
                total_row: Optional[sqlite3.Row] = _db.execute(
                    "SELECT COUNT(*) AS c FROM books WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\'",
                    (pattern, pattern),
                ).fetchone()
                rows: List[sqlite3.Row] = _db.execute(
                    "SELECT * FROM books WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\' ORDER BY id ASC LIMIT ? OFFSET ?",
                    (pattern, pattern, per_page, offset),
                ).fetchall()
            else:
                total_row = _db.execute("SELECT COUNT(*) AS c FROM books").fetchone()
                rows = _db.execute(
                    "SELECT * FROM books ORDER BY id ASC LIMIT ? OFFSET ?", (per_page, offset)
                ).fetchall()
            total: int = int(total_row["c"]) if total_row is not None else 0
            data: List[Dict[str, Any]] = [_serialize_book(row) for row in rows]
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _create_book(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        title: Optional[str] = _clean_string(data.get("title")) if "title" in data else None
        if not title:
            self._send_error(400, "title is required and must be a non-empty string", "bad_request")
            return
        author: Optional[str] = _clean_string(data.get("author")) if "author" in data else None
        if not author:
            self._send_error(400, "author is required and must be a non-empty string", "bad_request")
            return
        isbn: Optional[str] = None
        if "isbn" in data and data["isbn"] is not None:
            isbn_clean: Optional[str] = _clean_string(data["isbn"])
            if not isbn_clean:
                self._send_error(400, "isbn must be a non-empty string", "bad_request")
                return
            isbn = isbn_clean
        published_year: Optional[int] = None
        if "published_year" in data and data["published_year"] is not None:
            if not _is_int(data["published_year"]):
                self._send_error(400, "published_year must be an integer", "bad_request")
                return
            year: int = int(data["published_year"])
            if year < 1450 or year > datetime.now().year + 1:
                self._send_error(400, "published_year is out of range", "bad_request")
                return
            published_year = year
        copies: int = 1
        if "copies" in data:
            if not _is_int(data["copies"]) or int(data["copies"]) < 1:
                self._send_error(400, "copies must be an integer >= 1", "bad_request")
                return
            copies = int(data["copies"])
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            if isbn is not None:
                existing: Optional[sqlite3.Row] = _db.execute("SELECT id FROM books WHERE isbn = ?", (isbn,)).fetchone()
                if existing is not None:
                    self._send_error(409, "A book with this isbn already exists", "conflict")
                    return
            cursor: sqlite3.Cursor = _db.execute(
                "INSERT INTO books (title, author, isbn, published_year, copies) VALUES (?, ?, ?, ?, ?)",
                (title, author, isbn, published_year, copies),
            )
            _db.commit()
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create book", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_book(row)
        self._send_json(201, payload)

    def _get_book(self, book_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found", "not_found")
                return
            payload: Dict[str, Any] = _serialize_book(row)
        self._send_json(200, payload)

    def _update_book(self, book_id: int, is_patch: bool) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not is_patch and ("title" not in data or "author" not in data):
            self._send_error(400, "title and author are required", "bad_request")
            return
        if is_patch and not any(key in data for key in ("title", "author", "isbn", "published_year", "copies")):
            self._send_error(400, "At least one field must be provided", "bad_request")
            return
        updates: Dict[str, Any] = {}
        if "title" in data:
            value: Optional[str] = _clean_string(data["title"])
            if not value:
                self._send_error(400, "title must be a non-empty string", "bad_request")
                return
            updates["title"] = value
        if "author" in data:
            value_a: Optional[str] = _clean_string(data["author"])
            if not value_a:
                self._send_error(400, "author must be a non-empty string", "bad_request")
                return
            updates["author"] = value_a
        if "isbn" in data:
            if data["isbn"] is None:
                updates["isbn"] = None
            else:
                value_i: Optional[str] = _clean_string(data["isbn"])
                if not value_i:
                    self._send_error(400, "isbn must be a non-empty string", "bad_request")
                    return
                updates["isbn"] = value_i
        if "published_year" in data:
            if data["published_year"] is None:
                updates["published_year"] = None
            elif not _is_int(data["published_year"]):
                self._send_error(400, "published_year must be an integer", "bad_request")
                return
            else:
                year_u: int = int(data["published_year"])
                if year_u < 1450 or year_u > datetime.now().year + 1:
                    self._send_error(400, "published_year is out of range", "bad_request")
                    return
                updates["published_year"] = year_u
        if "copies" in data:
            if not _is_int(data["copies"]) or int(data["copies"]) < 1:
                self._send_error(400, "copies must be an integer >= 1", "bad_request")
                return
            updates["copies"] = int(data["copies"])
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found", "not_found")
                return
            if updates.get("isbn") is not None:
                existing = _db.execute("SELECT id FROM books WHERE isbn = ? AND id != ?", (updates["isbn"], book_id)).fetchone()
                if existing is not None:
                    self._send_error(409, "A book with this isbn already exists", "conflict")
                    return
            if not is_patch:
                updates.setdefault("isbn", None)
                updates.setdefault("published_year", None)
                updates.setdefault("copies", 1)
            set_clause: str = ", ".join(f"{key} = ?" for key in updates)
            _db.execute(f"UPDATE books SET {set_clause} WHERE id = ?", (*updates.values(), book_id))
            _db.commit()
            updated: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if updated is None:
                self._send_error(500, "Failed to update book", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_book(updated)
        self._send_json(200, payload)

    def _delete_book(self, book_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found", "not_found")
                return
            open_row: Optional[sqlite3.Row] = _db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            if open_row is not None and int(open_row["c"]) > 0:
                self._send_error(409, "Book has open loans and cannot be deleted", "conflict")
                return
            _db.execute("DELETE FROM books WHERE id = ?", (book_id,))
            _db.commit()
        self._send_no_content()

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        parsed_pagination: Optional[Tuple[int, int]] = self._parse_pagination(query)
        if parsed_pagination is None:
            return
        page: int
        per_page: int
        page, per_page = parsed_pagination
        search: Optional[str] = self._query_value(query, "search", "q", "query")
        offset: int = (page - 1) * per_page
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            if search:
                pattern: str = f"%{_escape_like(search)}%"
                total_row: Optional[sqlite3.Row] = _db.execute(
                    "SELECT COUNT(*) AS c FROM members WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\'",
                    (pattern, pattern),
                ).fetchone()
                rows: List[sqlite3.Row] = _db.execute(
                    "SELECT * FROM members WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\' ORDER BY id ASC LIMIT ? OFFSET ?",
                    (pattern, pattern, per_page, offset),
                ).fetchall()
            else:
                total_row = _db.execute("SELECT COUNT(*) AS c FROM members").fetchone()
                rows = _db.execute("SELECT * FROM members ORDER BY id ASC LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
            total: int = int(total_row["c"]) if total_row is not None else 0
            data: List[Dict[str, Any]] = [_serialize_member(row) for row in rows]
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _create_member(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        name: Optional[str] = _clean_string(data.get("name")) if "name" in data else None
        if not name:
            self._send_error(400, "name is required and must be a non-empty string", "bad_request")
            return
        email: Optional[str] = _clean_string(data.get("email")) if "email" in data else None
        if not email or not _is_valid_email(email):
            self._send_error(400, "email is required and must be a valid email address", "bad_request")
            return
        phone: Optional[str] = None
        if "phone" in data and data["phone"] is not None:
            phone_clean: Optional[str] = _clean_string(data["phone"])
            if not phone_clean:
                self._send_error(400, "phone must be a non-empty string", "bad_request")
                return
            phone = phone_clean
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            existing: Optional[sqlite3.Row] = _db.execute("SELECT id FROM members WHERE email = ?", (email,)).fetchone()
            if existing is not None:
                self._send_error(409, "A member with this email already exists", "conflict")
                return
            cursor: sqlite3.Cursor = _db.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)", (name, email, phone)
            )
            _db.commit()
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create member", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_member(row)
        self._send_json(201, payload)

    def _get_member(self, member_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found", "not_found")
                return
            payload: Dict[str, Any] = _serialize_member(row)
        self._send_json(200, payload)

    def _update_member(self, member_id: int, is_patch: bool) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if not is_patch and ("name" not in data or "email" not in data):
            self._send_error(400, "name and email are required", "bad_request")
            return
        if is_patch and not any(key in data for key in ("name", "email", "phone")):
            self._send_error(400, "At least one field must be provided", "bad_request")
            return
        updates: Dict[str, Any] = {}
        if "name" in data:
            value: Optional[str] = _clean_string(data["name"])
            if not value:
                self._send_error(400, "name must be a non-empty string", "bad_request")
                return
            updates["name"] = value
        if "email" in data:
            value_e: Optional[str] = _clean_string(data["email"])
            if not value_e or not _is_valid_email(value_e):
                self._send_error(400, "email must be a valid email address", "bad_request")
                return
            updates["email"] = value_e
        if "phone" in data:
            if data["phone"] is None:
                updates["phone"] = None
            else:
                value_p: Optional[str] = _clean_string(data["phone"])
                if not value_p:
                    self._send_error(400, "phone must be a non-empty string", "bad_request")
                    return
                updates["phone"] = value_p
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found", "not_found")
                return
            if "email" in updates:
                existing = _db.execute("SELECT id FROM members WHERE email = ? AND id != ?", (updates["email"], member_id)).fetchone()
                if existing is not None:
                    self._send_error(409, "A member with this email already exists", "conflict")
                    return
            if not is_patch:
                updates.setdefault("phone", None)
            set_clause: str = ", ".join(f"{key} = ?" for key in updates)
            _db.execute(f"UPDATE members SET {set_clause} WHERE id = ?", (*updates.values(), member_id))
            _db.commit()
            updated: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if updated is None:
                self._send_error(500, "Failed to update member", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_member(updated)
        self._send_json(200, payload)

    def _delete_member(self, member_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found", "not_found")
                return
            open_row: Optional[sqlite3.Row] = _db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
            ).fetchone()
            if open_row is not None and int(open_row["c"]) > 0:
                self._send_error(409, "Member has open loans and cannot be deleted", "conflict")
                return
            _db.execute("DELETE FROM members WHERE id = ?", (member_id,))
            _db.commit()
        self._send_no_content()

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        parsed_pagination: Optional[Tuple[int, int]] = self._parse_pagination(query)
        if parsed_pagination is None:
            return
        page: int
        per_page: int
        page, per_page = parsed_pagination
        clauses: List[str] = []
        params: List[Any] = []
        member_raw: Optional[str] = self._query_value(query, "member_id")
        if member_raw is not None:
            try:
                member_value: int = int(member_raw)
            except ValueError:
                self._send_error(400, "member_id must be an integer", "bad_request")
                return
            if member_value <= 0:
                self._send_error(400, "member_id must be positive", "bad_request")
                return
            clauses.append("member_id = ?")
            params.append(member_value)
        book_raw: Optional[str] = self._query_value(query, "book_id")
        if book_raw is not None:
            try:
                book_value: int = int(book_raw)
            except ValueError:
                self._send_error(400, "book_id must be an integer", "bad_request")
                return
            if book_value <= 0:
                self._send_error(400, "book_id must be positive", "bad_request")
                return
            clauses.append("book_id = ?")
            params.append(book_value)
        status_raw: Optional[str] = self._query_value(query, "status")
        if status_raw is not None:
            if status_raw not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'", "bad_request")
                return
            clauses.append("returned_at IS NULL" if status_raw == "open" else "returned_at IS NOT NULL")
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        offset: int = (page - 1) * per_page
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            total_row: Optional[sqlite3.Row] = _db.execute(f"SELECT COUNT(*) AS c FROM loans{where_sql}", params).fetchone()
            rows: List[sqlite3.Row] = _db.execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?", (*params, per_page, offset)
            ).fetchall()
            total: int = int(total_row["c"]) if total_row is not None else 0
            data: List[Dict[str, Any]] = [_serialize_loan(row) for row in rows]
        total_pages: int = math.ceil(total / per_page) if total > 0 else 0
        self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})

    def _create_loan(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if "book_id" not in data or "member_id" not in data:
            self._send_error(400, "book_id and member_id are required", "bad_request")
            return
        if not _is_int(data["book_id"]):
            self._send_error(400, "book_id must be an integer", "bad_request")
            return
        if not _is_int(data["member_id"]):
            self._send_error(400, "member_id must be an integer", "bad_request")
            return
        book_id: int = int(data["book_id"])
        member_id: int = int(data["member_id"])
        if book_id <= 0 or member_id <= 0:
            self._send_error(400, "book_id and member_id must be positive", "bad_request")
            return
        if "due_date" in data and "loan_days" in data:
            self._send_error(400, "Provide either due_date or loan_days, not both", "bad_request")
            return
        today: date = date.today()
        borrowed_at: str = today.isoformat()
        due_date_iso: str
        if "due_date" in data:
            if not isinstance(data["due_date"], str):
                self._send_error(400, "due_date must be a string in YYYY-MM-DD format", "bad_request")
                return
            parsed_due: Optional[date] = _parse_date_value(data["due_date"])
            if parsed_due is None:
                self._send_error(400, "due_date must be in YYYY-MM-DD format", "bad_request")
                return
            if parsed_due <= today:
                self._send_error(400, "due_date must be in the future", "bad_request")
                return
            due_date_iso = parsed_due.isoformat()
        elif "loan_days" in data:
            if not _is_int(data["loan_days"]) or int(data["loan_days"]) < 1 or int(data["loan_days"]) > 90:
                self._send_error(400, "loan_days must be an integer between 1 and 90", "bad_request")
                return
            due_date_iso = (today + timedelta(days=int(data["loan_days"]))).isoformat()
        else:
            due_date_iso = (today + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            book_row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book_row is None:
                self._send_error(404, "Book not found", "not_found")
                return
            member_row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member_row is None:
                self._send_error(404, "Member not found", "not_found")
                return
            open_member: Optional[sqlite3.Row] = _db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
            ).fetchone()
            if open_member is not None and int(open_member["c"]) >= MAX_OPEN_LOANS:
                self._send_error(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans", "conflict")
                return
            open_book: Optional[sqlite3.Row] = _db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            open_book_count: int = int(open_book["c"]) if open_book is not None else 0
            copies: int = int(book_row["copies"]) if book_row["copies"] is not None else 1
            if open_book_count >= copies:
                self._send_error(409, "Book is not available", "conflict")
                return
            duplicate: Optional[sqlite3.Row] = _db.execute(
                "SELECT id FROM loans WHERE book_id = ? AND member_id = ? AND returned_at IS NULL",
                (book_id, member_id),
            ).fetchone()
            if duplicate is not None:
                self._send_error(409, "Member has already borrowed this book", "conflict")
                return
            cursor: sqlite3.Cursor = _db.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)",
                (book_id, member_id, borrowed_at, due_date_iso),
            )
            _db.commit()
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create loan", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_loan(row)
        self._send_json(201, payload)

    def _get_loan(self, loan_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found", "not_found")
                return
            payload: Dict[str, Any] = _serialize_loan(row)
        self._send_json(200, payload)

    def _update_loan(self, loan_id: int, is_patch: bool) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        if "due_date" not in data:
            self._send_error(400, "due_date is required", "bad_request")
            return
        if not isinstance(data["due_date"], str):
            self._send_error(400, "due_date must be a string in YYYY-MM-DD format", "bad_request")
            return
        parsed_due: Optional[date] = _parse_date_value(data["due_date"])
        if parsed_due is None:
            self._send_error(400, "due_date must be in YYYY-MM-DD format", "bad_request")
            return
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found", "not_found")
                return
            if row["returned_at"] is not None:
                self._send_error(409, "Loan has already been returned", "conflict")
                return
            borrowed: Optional[date] = _parse_date_value(row["borrowed_at"])
            if borrowed is not None and parsed_due <= borrowed:
                self._send_error(400, "due_date must be after borrowed_at", "bad_request")
                return
            if parsed_due < date.today():
                self._send_error(400, "due_date must not be in the past", "bad_request")
                return
            _db.execute("UPDATE loans SET due_date = ? WHERE id = ?", (parsed_due.isoformat(), loan_id))
            _db.commit()
            updated: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if updated is None:
                self._send_error(500, "Failed to update loan", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_loan(updated)
        self._send_json(200, payload)

    def _delete_loan(self, loan_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found", "not_found")
                return
            _db.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            _db.commit()
        self._send_no_content()

    def _return_loan(self, loan_id: int) -> None:
        with _db_lock:
            if _db is None:
                self._send_error(500, "Database not initialized", "internal_error")
                return
            row: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found", "not_found")
                return
            if row["returned_at"] is not None:
                self._send_error(409, "Loan has already been returned", "conflict")
                return
            _db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (date.today().isoformat(), loan_id))
            _db.commit()
            updated: Optional[sqlite3.Row] = _db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if updated is None:
                self._send_error(500, "Failed to return loan", "internal_error")
                return
            payload: Dict[str, Any] = _serialize_loan(updated)
        self._send_json(200, payload)


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db()
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryRequestHandler)
    server.daemon_threads = True
    return server


class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        reset_db()

    def _request(self, method: str, path: str, body: Any = None, raw_body: Optional[str] = None) -> Tuple[int, Any]:
        url: str = self.base_url + path
        headers: Dict[str, str] = {}
        data: Optional[bytes] = None
        if raw_body is not None:
            data = raw_body.encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request: urllib.request.Request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request) as response:
                raw: bytes = response.read()
                if not raw:
                    return response.status, None
                try:
                    return response.status, json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    return response.status, raw.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            raw = error.read()
            if not raw:
                return error.code, None
            try:
                return error.code, json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return error.code, raw.decode("utf-8", errors="replace")

    def _create_book(self, title: str = "The Hobbit", author: str = "J.R.R. Tolkien", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"title": title, "author": author, "isbn": uuid.uuid4().hex, **kwargs}
        status: int
        body: Any
        status, body = self._request("POST", "/books", payload)
        self.assertEqual(status, 201, body)
        self.assertIsInstance(body, dict)
        return body

    def _create_member(self, name: str = "Alice", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"name": name, "email": f"{uuid.uuid4().hex}@example.com", **kwargs}
        status: int
        body: Any
        status, body = self._request("POST", "/members", payload)
        self.assertEqual(status, 201, body)
        self.assertIsInstance(body, dict)
        return body

    def _borrow(self, book_id: int, member_id: int, **kwargs: Any) -> Dict[str, Any]:
        status: int
        body: Any
        status, body = self._request("POST", "/loans", {"book_id": book_id, "member_id": member_id, **kwargs})
        self.assertEqual(status, 201, body)
        self.assertIsInstance(body, dict)
        return body

    def test_health_and_root(self) -> None:
        status, body = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        status, body = self._request("GET", "/")
        self.assertEqual(status, 200)

    def test_create_book(self) -> None:
        status, body = self._request("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "978", "published_year": 1965, "copies": 2})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertEqual(body["copies"], 2)
        self.assertEqual(body["available_copies"], 2)

    def test_create_book_missing_title(self) -> None:
        status, body = self._request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_json(self) -> None:
        status, body = self._request("POST", "/books", raw_body="{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_types(self) -> None:
        status, body = self._request("POST", "/books", {"title": 123, "author": "A"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", {"title": "T", "author": "A", "published_year": 1200})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", {"title": "T", "author": "A", "copies": 0})
        self.assertEqual(status, 400)

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="DUPLICATE-1")
        status, body = self._request("POST", "/books", {"title": "Other", "author": "A", "isbn": "DUPLICATE-1"})
        self.assertEqual(status, 409)

    def test_get_book(self) -> None:
        book = self._create_book()
        status, body = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])
        status, body = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, body = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_pagination(self) -> None:
        self._create_book(title="Book 1", author="Author 1")
        self._create_book(title="Book 2", author="Author 2")
        self._create_book(title="Book 3", author="Author 3")
        status, body = self._request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200)
