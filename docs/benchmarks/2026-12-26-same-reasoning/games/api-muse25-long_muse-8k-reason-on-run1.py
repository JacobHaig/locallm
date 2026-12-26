from __future__ import annotations

import http.client
import json
import re
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS: int = 3
LOAN_DAYS: int = 14
DEFAULT_PER_PAGE: int = 20
MAX_PER_PAGE: int = 100
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_int_value(value: Any) -> bool:
    """Return True if value is an int but not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_valid_email(value: str) -> bool:
    """Return True if value looks like an email address."""
    return bool(EMAIL_RE.match(value))


def parse_iso_date(value: str) -> date:
    """Parse an ISO YYYY-MM-DD date, raising ValueError on failure."""
    return date.fromisoformat(value)


def escape_like(term: str) -> str:
    """Escape LIKE wildcards for safe substring search."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def book_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert a books row to a JSON-ready dict."""
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
    }


def member_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert a members row to a JSON-ready dict."""
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
    }


def loan_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert a loans row to a JSON-ready dict."""
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_date": row["borrowed_date"],
        "due_date": row["due_date"],
        "returned_date": row["returned_date"],
        "status": row["status"],
    }


class Database:
    """SQLite database wrapper using a single locked connection."""

    def __init__(self, path: str = ":memory:") -> None:
        self.path: str = path
        self.lock: threading.RLock = threading.RLock()
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()

    def _init_schema(self) -> None:
        with self.lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT UNIQUE,
                    published_year INTEGER
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    phone TEXT
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL REFERENCES books(id),
                    member_id INTEGER NOT NULL REFERENCES members(id),
                    borrowed_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_date TEXT,
                    status TEXT NOT NULL CHECK(status IN ('open', 'returned'))
                )
                """
            )
            self.conn.commit()

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    def clear_all(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM loans")
            self.conn.execute("DELETE FROM books")
            self.conn.execute("DELETE FROM members")
            self.conn.execute(
                "DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')"
            )
            self.conn.commit()


class LibraryHTTPRequestHandler(BaseHTTPRequestHandler):
    """REST request handler for the library API."""

    server_version: str = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        return None

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_HEAD(self) -> None:
        self._handle("HEAD")

    def _get_db(self) -> Database:
        db: Database = getattr(self.server, "db")  # type: ignore[attr-defined]
        return db

    def _send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def _send_error(self, status: int, message: str, details: Optional[Any] = None) -> None:
        payload: Dict[str, Any] = {"error": message}
        if details is not None:
            payload["details"] = details
        self._send_json(status, payload)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _parse_query(self, raw_query: str) -> Dict[str, str]:
        parsed: Dict[str, List[str]] = parse_qs(raw_query)
        return {key: values[0] for key, values in parsed.items() if values}

    def _read_body_bytes(self) -> bytes:
        length_header: Optional[str] = self.headers.get("Content-Length")
        if not length_header:
            return b""
        try:
            length: int = int(length_header)
        except ValueError:
            return b""
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _read_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[int, str]]]:
        raw: bytes = self._read_body_bytes()
        if not raw:
            return None, (400, "Request body is required")
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None, (400, "Invalid JSON")
        if not isinstance(data, dict):
            return None, (400, "JSON body must be an object")
        return data, None

    def _read_optional_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[int, str]]]:
        raw: bytes = self._read_body_bytes()
        if not raw:
            return None, None
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None, (400, "Invalid JSON")
        if not isinstance(data, dict):
            return None, (400, "JSON body must be an object")
        return data, None

    def _parse_pagination(self, query: Dict[str, str]) -> Tuple[int, int, int]:
        page: int = 1
        per_page: int = DEFAULT_PER_PAGE
        offset_param: Optional[int] = None
        if "page" in query:
            try:
                page = int(query["page"])
            except ValueError:
                raise ValueError("page must be an integer")
        if "per_page" in query:
            try:
                per_page = int(query["per_page"])
            except ValueError:
                raise ValueError("per_page must be an integer")
        if "limit" in query:
            try:
                per_page = int(query["limit"])
            except ValueError:
                raise ValueError("limit must be an integer")
        if "offset" in query:
            try:
                offset_param = int(query["offset"])
            except ValueError:
                raise ValueError("offset must be an integer")
        if page < 1:
            raise ValueError("page must be >= 1")
        if per_page < 1 or per_page > MAX_PER_PAGE:
            raise ValueError(f"per_page must be between 1 and {MAX_PER_PAGE}")
        if offset_param is not None and offset_param < 0:
            raise ValueError("offset must be >= 0")
        if offset_param is not None:
            offset: int = offset_param
            page = (offset // per_page) + 1
        else:
            offset = (page - 1) * per_page
        return page, per_page, offset

    def _paged_response(
        self, page: int, per_page: int, offset: int, total: int, items: List[Dict[str, Any]]
    ) -> None:
        total_pages: int = (total + per_page - 1) // per_page if per_page else 0
        self._send_json(
            200,
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": total_pages,
                "offset": offset,
            },
        )

    def _handle(self, method: str) -> None:
        try:
            parsed: Any = urlparse(self.path)
            path: str = parsed.path
            if len(path) > 1:
                path = path.rstrip("/")
            query: Dict[str, str] = self._parse_query(parsed.query)
            segments: List[str] = [seg for seg in path.split("/") if seg]

            if not segments:
                if method == "GET":
                    self._send_json(200, {"status": "ok", "service": "library-api"})
                else:
                    self._send_error(405, "Method not allowed")
                return

            if segments[0] == "books":
                self._handle_books(method, segments, query)
            elif segments[0] == "members":
                self._handle_members(method, segments, query)
            elif segments[0] == "loans":
                self._handle_loans(method, segments, query)
            else:
                self._send_error(404, "Resource not found")
        except Exception as exc:  # pragma: no cover - defensive catch-all
            try:
                self._send_error(500, f"Internal server error: {exc}")
            except Exception:
                pass

    def _handle_books(self, method: str, segments: List[str], query: Dict[str, str]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error(405, "Method not allowed")
        elif len(segments) == 2:
            if method == "GET":
                self._get_book(segments[1])
            elif method == "PUT":
                self._update_book(segments[1])
            elif method == "DELETE":
                self._delete_book(segments[1])
            else:
                self._send_error(405, "Method not allowed")
        else:
            self._send_error(404, "Resource not found")

    def _handle_members(self, method: str, segments: List[str], query: Dict[str, str]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error(405, "Method not allowed")
        elif len(segments) == 2:
            if method == "GET":
                self._get_member(segments[1])
            elif method == "PUT":
                self._update_member(segments[1])
            elif method == "DELETE":
                self._delete_member(segments[1])
            else:
                self._send_error(405, "Method not allowed")
        else:
            self._send_error(404, "Resource not found")

    def _handle_loans(self, method: str, segments: List[str], query: Dict[str, str]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error(405, "Method not allowed")
        elif len(segments) == 2:
            if method == "GET":
                self._get_loan(segments[1])
            elif method == "PUT":
                self._update_loan(segments[1])
            elif method == "DELETE":
                self._delete_loan(segments[1])
            else:
                self._send_error(405, "Method not allowed")
        elif len(segments) == 3 and segments[2] == "return":
            if method == "POST":
                self._return_loan(segments[1])
            else:
                self._send_error(405, "Method not allowed")
        else:
            self._send_error(404, "Resource not found")

    def _list_books(self, query: Dict[str, str]) -> None:
        try:
            page, per_page, offset = self._parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conditions: List[str] = []
        params: List[Any] = []
        q: Optional[str] = query.get("q")
        if q:
            conditions.append("(title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')")
            params.extend([f"%{escape_like(q)}%", f"%{escape_like(q)}%"])
        if query.get("title"):
            conditions.append("title LIKE ? ESCAPE '\\'")
            params.append(f"%{escape_like(query['title'])}%")
        if query.get("author"):
            conditions.append("author LIKE ? ESCAPE '\\'")
            params.append(f"%{escape_like(query['author'])}%")
        where: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        db: Database = self._get_db()
        with db.lock:
            total_row: sqlite3.Row = db.conn.execute(
                f"SELECT COUNT(*) AS c FROM books{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM books{where} ORDER BY id LIMIT ? OFFSET ?",
                tuple(params + [per_page, offset]),
            ).fetchall()
        self._paged_response(page, per_page, offset, total, [book_to_dict(r) for r in rows])

    def _create_book(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        title: Any = data.get("title")
        if not isinstance(title, str) or not title.strip():
            self._send_error(400, "title is required and must be a non-empty string")
            return
        author: Any = data.get("author")
        if not isinstance(author, str) or not author.strip():
            self._send_error(400, "author is required and must be a non-empty string")
            return
        isbn: Any = data.get("isbn")
        if isbn is not None and (not isinstance(isbn, str) or not isbn.strip()):
            self._send_error(400, "isbn must be a non-empty string")
            return
        published_year: Any = data.get("published_year")
        if published_year is not None and (
            not is_int_value(published_year) or not (1000 <= published_year <= 2100)
        ):
            self._send_error(400, "published_year must be an integer between 1000 and 2100")
            return
        db: Database = self._get_db()
        with db.lock:
            if isbn:
                existing: Optional[sqlite3.Row] = db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ?", (isbn.strip(),)
                ).fetchone()
                if existing is not None:
                    self._send_error(409, "A book with this isbn already exists")
                    return
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                (title.strip(), author.strip(), isbn.strip() if isbn else None, published_year),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to create book")
            return
        self._send_json(201, book_to_dict(row))

    def _get_book(self, raw_id: str) -> None:
        try:
            book_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Book not found")
            return
        db: Database = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, book_to_dict(row))

    def _update_book(self, raw_id: str) -> None:
        try:
            book_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Book not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        if not any(key in data for key in ("title", "author", "isbn", "published_year")):
            self._send_error(400, "At least one field (title, author, isbn, published_year) is required")
            return
        if "title" in data and (not isinstance(data["title"], str) or not data["title"].strip()):
            self._send_error(400, "title must be a non-empty string")
            return
        if "author" in data and (not isinstance(data["author"], str) or not data["author"].strip()):
            self._send_error(400, "author must be a non-empty string")
            return
        if "isbn" in data and data["isbn"] is not None and (
            not isinstance(data["isbn"], str) or not data["isbn"].strip()
        ):
            self._send_error(400, "isbn must be a non-empty string")
            return
        if "published_year" in data and data["published_year"] is not None and (
            not is_int_value(data["published_year"])
            or not (1000 <= data["published_year"] <= 2100)
        ):
            self._send_error(400, "published_year must be an integer between 1000 and 2100")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            if "isbn" in data and data["isbn"]:
                dup: Optional[sqlite3.Row] = db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (data["isbn"].strip(), book_id)
                ).fetchone()
                if dup is not None:
                    self._send_error(409, "A book with this isbn already exists")
                    return
            updates: Dict[str, Any] = {}
            if "title" in data:
                updates["title"] = data["title"].strip()
            if "author" in data:
                updates["author"] = data["author"].strip()
            if "isbn" in data:
                updates["isbn"] = data["isbn"].strip() if data["isbn"] else None
            if "published_year" in data:
                updates["published_year"] = data["published_year"]
            set_clause: str = ", ".join(f"{key} = ?" for key in updates)
            db.conn.execute(
                f"UPDATE books SET {set_clause} WHERE id = ?",
                tuple(list(updates.values()) + [book_id]),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to update book")
            return
        self._send_json(200, book_to_dict(row))

    def _delete_book(self, raw_id: str) -> None:
        try:
            book_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Book not found")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            open_count_row: sqlite3.Row = db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'",
                (book_id,),
            ).fetchone()
            if int(open_count_row["c"]) > 0:
                self._send_error(409, "Cannot delete a book with open loans")
                return
            db.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            db.conn.commit()
        self._send_no_content()

    def _list_members(self, query: Dict[str, str]) -> None:
        try:
            page, per_page, offset = self._parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conditions: List[str] = []
        params: List[Any] = []
        q: Optional[str] = query.get("q")
        if q:
            conditions.append("(name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\')")
            params.extend([f"%{escape_like(q)}%", f"%{escape_like(q)}%"])
        if query.get("name"):
            conditions.append("name LIKE ? ESCAPE '\\'")
            params.append(f"%{escape_like(query['name'])}%")
        if query.get("email"):
            conditions.append("email LIKE ? ESCAPE '\\'")
            params.append(f"%{escape_like(query['email'])}%")
        where: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        db: Database = self._get_db()
        with db.lock:
            total_row: sqlite3.Row = db.conn.execute(
                f"SELECT COUNT(*) AS c FROM members{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM members{where} ORDER BY id LIMIT ? OFFSET ?",
                tuple(params + [per_page, offset]),
            ).fetchall()
        self._paged_response(page, per_page, offset, total, [member_to_dict(r) for r in rows])

    def _create_member(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        name: Any = data.get("name")
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, "name is required and must be a non-empty string")
            return
        email: Any = data.get("email")
        if not isinstance(email, str) or not email.strip() or not is_valid_email(email.strip()):
            self._send_error(400, "email is required and must be a valid email address")
            return
        phone: Any = data.get("phone")
        if phone is not None and (not isinstance(phone, str) or not phone.strip()):
            self._send_error(400, "phone must be a non-empty string")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE email = ?", (email.strip(),)
            ).fetchone()
            if existing is not None:
                self._send_error(409, "A member with this email already exists")
                return
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (name.strip(), email.strip(), phone.strip() if phone else None),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to create member")
            return
        self._send_json(201, member_to_dict(row))

    def _get_member(self, raw_id: str) -> None:
        try:
            member_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Member not found")
            return
        db: Database = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, member_to_dict(row))

    def _update_member(self, raw_id: str) -> None:
        try:
            member_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Member not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        if not any(key in data for key in ("name", "email", "phone")):
            self._send_error(400, "At least one field (name, email, phone) is required")
            return
        if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
            self._send_error(400, "name must be a non-empty string")
            return
        if "email" in data and (
            not isinstance(data["email"], str)
            or not data["email"].strip()
            or not is_valid_email(data["email"].strip())
        ):
            self._send_error(400, "email must be a valid email address")
            return
        if "phone" in data and data["phone"] is not None and (
            not isinstance(data["phone"], str) or not data["phone"].strip()
        ):
            self._send_error(400, "phone must be a non-empty string")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            if "email" in data:
                dup: Optional[sqlite3.Row] = db.conn.execute(
                    "SELECT id FROM members WHERE email = ? AND id != ?",
                    (data["email"].strip(), member_id),
                ).fetchone()
                if dup is not None:
                    self._send_error(409, "A member with this email already exists")
                    return
            updates: Dict[str, Any] = {}
            if "name" in data:
                updates["name"] = data["name"].strip()
            if "email" in data:
                updates["email"] = data["email"].strip()
            if "phone" in data:
                updates["phone"] = data["phone"].strip() if data["phone"] else None
            set_clause: str = ", ".join(f"{key} = ?" for key in updates)
            db.conn.execute(
                f"UPDATE members SET {set_clause} WHERE id = ?",
                tuple(list(updates.values()) + [member_id]),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to update member")
            return
        self._send_json(200, member_to_dict(row))

    def _delete_member(self, raw_id: str) -> None:
        try:
            member_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Member not found")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            open_count_row: sqlite3.Row = db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,),
            ).fetchone()
            if int(open_count_row["c"]) > 0:
                self._send_error(409, "Cannot delete a member with open loans")
                return
            db.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            db.conn.commit()
        self._send_no_content()

    def _list_loans(self, query: Dict[str, str]) -> None:
        try:
            page, per_page, offset = self._parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conditions: List[str] = []
        params: List[Any] = []
        if query.get("member_id"):
            try:
                member_id: int = int(query["member_id"])
            except ValueError:
                self._send_error(400, "member_id must be an integer")
                return
            if member_id < 1:
                self._send_error(400, "member_id must be >= 1")
                return
            conditions.append("member_id = ?")
            params.append(member_id)
        if query.get("book_id"):
            try:
                book_id: int = int(query["book_id"])
            except ValueError:
                self._send_error(400, "book_id must be an integer")
                return
            if book_id < 1:
                self._send_error(400, "book_id must be >= 1")
                return
            conditions.append("book_id = ?")
            params.append(book_id)
        if query.get("status"):
            if query["status"] not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
            conditions.append("status = ?")
            params.append(query["status"])
        where: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        db: Database = self._get_db()
        with db.lock:
            total_row: sqlite3.Row = db.conn.execute(
                f"SELECT COUNT(*) AS c FROM loans{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id LIMIT ? OFFSET ?",
                tuple(params + [per_page, offset]),
            ).fetchall()
        self._paged_response(page, per_page, offset, total, [loan_to_dict(r) for r in rows])

    def _create_loan(self) -> None:
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        book_id: Any = data.get("book_id")
        if not is_int_value(book_id) or book_id < 1:
            self._send_error(400, "book_id is required and must be a positive integer")
            return
        member_id: Any = data.get("member_id")
        if not is_int_value(member_id) or member_id < 1:
            self._send_error(400, "member_id is required and must be a positive integer")
            return
        borrowed_date: date = date.today()
        if "borrowed_date" in data and data["borrowed_date"] is not None:
            if not isinstance(data["borrowed_date"], str):
                self._send_error(400, "borrowed_date must be a YYYY-MM-DD date string")
                return
            try:
                borrowed_date = parse_iso_date(data["borrowed_date"])
            except ValueError:
                self._send_error(400, "borrowed_date must be a valid YYYY-MM-DD date")
                return
        due_date: date = borrowed_date + timedelta(days=LOAN_DAYS)
        if "due_date" in data and data["due_date"] is not None:
            if not isinstance(data["due_date"], str):
                self._send_error(400, "due_date must be a YYYY-MM-DD date string")
                return
            try:
                due_date = parse_iso_date(data["due_date"])
            except ValueError:
                self._send_error(400, "due_date must be a valid YYYY-MM-DD date")
                return
            if due_date <= borrowed_date:
                self._send_error(400, "due_date must be after borrowed_date")
                return
        db: Database = self._get_db()
        with db.lock:
            if db.conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                self._send_error(404, "Book not found")
                return
            if db.conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                self._send_error(404, "Member not found")
                return
            open_row: sqlite3.Row = db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,),
            ).fetchone()
            if int(open_row["c"]) >= MAX_OPEN_LOANS:
                self._send_error(
                    409, f"Member already has {MAX_OPEN_LOANS} open loans (limit reached)"
                )
                return
            dup: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND member_id = ? AND status = 'open'",
                (book_id, member_id),
            ).fetchone()
            if dup is not None:
                self._send_error(409, "Member already has this book on loan")
                return
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_date, due_date, returned_date, status) "
                "VALUES (?, ?, ?, ?, NULL, 'open')",
                (book_id, member_id, borrowed_date.isoformat(), due_date.isoformat()),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to create loan")
            return
        self._send_json(201, loan_to_dict(row))

    def _get_loan(self, raw_id: str) -> None:
        try:
            loan_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Loan not found")
            return
        db: Database = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, loan_to_dict(row))

    def _update_loan(self, raw_id: str) -> None:
        try:
            loan_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Loan not found")
            return
        data, err = self._read_json_body()
        if err is not None or data is None:
            self._send_error(err[0], err[1]) if err else self._send_error(400, "Invalid request")
            return
        if "due_date" not in data:
            self._send_error(400, "due_date is required to update a loan")
            return
        if not isinstance(data["due_date"], str):
            self._send_error(400, "due_date must be a YYYY-MM-DD date string")
            return
        try:
            new_due: date = parse_iso_date(data["due_date"])
        except ValueError:
            self._send_error(400, "due_date must be a valid YYYY-MM-DD date")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            if existing["status"] == "returned":
                self._send_error(409, "Cannot update a returned loan")
                return
            try:
                borrowed: date = parse_iso_date(existing["borrowed_date"])
            except ValueError:  # pragma: no cover
                borrowed = date.today()
            if new_due <= borrowed:
                self._send_error(400, "due_date must be after borrowed_date")
                return
            db.conn.execute(
                "UPDATE loans SET due_date = ? WHERE id = ?", (new_due.isoformat(), loan_id)
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to update loan")
            return
        self._send_json(200, loan_to_dict(row))

    def _delete_loan(self, raw_id: str) -> None:
        try:
            loan_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Loan not found")
            return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            db.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            db.conn.commit()
        self._send_no_content()

    def _return_loan(self, raw_id: str) -> None:
        try:
            loan_id: int = int(raw_id)
        except ValueError:
            self._send_error(404, "Loan not found")
            return
        data, err = self._read_optional_json_body()
        if err is not None:
            self._send_error(err[0], err[1])
            return
        returned_date: date = date.today()
        if data and "returned_date" in data and data["returned_date"] is not None:
            if not isinstance(data["returned_date"], str):
                self._send_error(400, "returned_date must be a YYYY-MM-DD date string")
                return
            try:
                returned_date = parse_iso_date(data["returned_date"])
            except ValueError:
                self._send_error(400, "returned_date must be a valid YYYY-MM-DD date")
                return
        db: Database = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            if existing["status"] == "returned":
                self._send_error(409, "Loan has already been returned")
                return
            db.conn.execute(
                "UPDATE loans SET status = 'returned', returned_date = ? WHERE id = ?",
                (returned_date.isoformat(), loan_id),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if row is None:  # pragma: no cover
            self._send_error(500, "Failed to return loan")
            return
        self._send_json(200, loan_to_dict(row))


def create_server(db: Database, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer bound to db, on a free port if port is 0."""
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryHTTPRequestHandler)
    server.db = db  # type: ignore[attr-defined]
    return server


def main() -> None:
    """Run the library server on 127.0.0.1:8000 with a file database."""
    db: Database = Database("library.db")
    server: ThreadingHTTPServer = create_server(db, host="127.0.0.1", port=8000)
    print("Library API listening on http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
        db.close()


class LibraryApiTest(unittest.TestCase):
    """Integration tests starting the server on a free port."""

    server: ThreadingHTTPServer
    port: int
    db: Database
    _thread: threading.Thread

    @classmethod
    def setUpClass(cls) -> None:
        cls.db = Database(":memory:")
        cls.server = create_server(cls.db, host="127.0.0.1", port=0)
        cls.port: int = cls.server.server_address[1]
        cls._thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls._thread.join(timeout=5)
        cls.db.close()

    def setUp(self) -> None:
        self.db.clear_all()

    def _request(
        self,
        method: str,
        path: str,
        body: Any = None,
        raw_body: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Any]:
        conn: http.client.HTTPConnection = http.client.HTTPConnection(
            "127.0.0.1", self.port, timeout=5
        )
        try:
            hdrs: Dict[str, str] = {}
            if raw_body is not None:
                payload: Optional[str] = raw_body
                hdrs["Content-Type"] = "application/json"
            elif body is not None:
                payload = json.dumps(body)
                hdrs["Content-Type"] = "application/json"
            else:
                payload = None
            if headers:
                hdrs.update(headers)
            conn.request(method, path, body=payload, headers=hdrs)
            resp: http.client.HTTPResponse = conn.getresponse()
            status: int = resp.status
            text: str = resp.read().decode("utf-8")
            if not text:
                data: Any = None
            else:
                try:
                    data = json.loads(text)
                except ValueError:
                    data = text
            return status, data
        finally:
            conn.close()

    def _get(self, path: str) -> Tuple[int, Any]:
        return self._request("GET", path)

    def _post(self, path: str, body: Any = None, raw_body: Optional[str] = None) -> Tuple[int, Any]:
        return self._request("POST", path, body=body, raw_body=raw_body)

    def _put(self, path: str, body: Any = None, raw_body: Optional[str] = None) -> Tuple[int, Any]:
        return self._request("PUT", path, body=body, raw_body=raw_body)

    def _delete(self, path: str) -> Tuple[int, Any]:
        return self._request("DELETE", path)

    def _create_book(self, title: str = "Clean Code", author: str = "Robert C. Martin", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"title": title, "author": author}
        payload.update(kwargs)
        status, data = self._post("/books", payload)
        self.assertEqual(status, 201, data)
        return data

    def _create_member(self, name: str = "Alice Smith", email: str = "alice@example.com", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"name": name, "email": email}
        payload.update(kwargs)
        status, data = self._post("/members", payload)
        self.assertEqual(status, 201, data)
        return data

    def _borrow(self, book_id: int, member_id: int, **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(kwargs)
        status, data = self._post("/loans", payload)
        self.assertEqual(status, 201, data)
        return data

    def test_health(self) -> None:
        status, data = self._get("/")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_unknown_route(self) -> None:
        status, data = self._get("/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_method_not_allowed(self) -> None:
        status, data = self._request("PATCH", "/books/1", body={})
        self.assertEqual(status, 405)
        self.assertIn("error", data)

    def test_create_book_success(self) -> None:
        status, data = self._post(
            "/books",
            {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "published_year": 1965},
        )
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Dune")
        self.assertEqual(data["author"], "Frank Herbert")
        self.assertEqual(data["isbn"], "9780441172719")
        self.assertEqual(data["published_year"], 1965)
        self.assertIn("id", data)

    def test_create_book_missing_title(self) -> None:
        status, data = self._post("/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_empty_author(self) -> None:
        status, _ = self._post("/books", {"title": "X", "author": "   "})
        self.assertEqual(status, 400)

    def test_create_book_invalid_published_year(self) -> None:
        status, _ = self._post("/books", {"title": "X", "author": "Y", "published_year": "1965"})
        self.assertEqual(status, 400)
        status, _ = self._post("/books", {"title": "X", "author": "Y", "published_year": 999})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status, data = self._post("/books", raw_body="{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_non_object_json(self) -> None:
        status, _ = self._post("/books", raw_body='[1, 2, 3]')
        self.assertEqual(status, 400)

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="111")
        status, _ = self._post("/books", {"title": "Other", "author": "Other", "isbn": "111"})
        self.assertEqual(status, 409)

    def test_get_book_success_and_not_found(self) -> None:
        book = self._create_book()
        status, data = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], book["id"])
        status, data = self._get("/books/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)
        status, _ = self._get("/books/abc")
        self.assertEqual(status, 404)

    def test_list_books_empty_and_paging(self) -> None:
        status, data = self._get("/books")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["items"], [])
        for i in range(5):
            self._create_book(title=f"Book {i}", author=f"Author {i}")
        status, data = self._get("/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["total_pages"], 3)
        self.assertEqual(data["page"], 1)
        status, data = self._get("/books?page=3&per_page=2")
        self.assertEqual(len(data["items"]), 1)
        status, data = self._get("/books?limit=3")
        self.assertEqual(len(data["items"]), 3)

    def test_list_books_invalid_paging(self) -> None:
        status, _ = self._get("/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._get("/books?per_page=0")
        self.assertEqual(status, 400)
        status, _ = self._get("/books?per_page=101")
        self.assertEqual(status, 400)
        status, _ = self._get("/books?page=abc")
        self.assertEqual(status, 400)

    def test_list_books_search_title_author_and_q(self) -> None:
        self._create_book(title="Dune", author="Frank Herbert")
        self._create_book(title="The Hobbit", author="J.R.R. Tolkien")
        self._create_book(title="Dune Messiah", author="Frank Herbert")
        status, data = self._get("/books?title=Dune")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        status, data = self._get("/books?author=Tolkien")
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "The Hobbit")
        status, data = self._get("/books?q=Herbert")
        self.assertEqual(data["total"], 2)
        status, data = self._get("/books?q=Hobbit")
        self.assertEqual(data["total"], 1)
        status, data = self._get("/books?q=nonexistent")
        self.assertEqual(data["total"], 0)

    def test_update_book_success(self) -> None:
        book = self._create_book()
        status, data = self._put(f"/books/{book['id']}", {"title": "New Title", "published_year": 2020})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "New Title")
        self.assertEqual(data["published_year"], 2020)
        self.assertEqual(data["author"], book["author"])

    def test_update_book_not_found_and_validation(self) -> None:
        status, _ = self._put("/books/99999", {"title": "X"})
        self.assertEqual(status, 404)
        book = self._create_book()
        status, _ = self._put(f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)
        status, _ = self._put(f"/books/{book['id']}", {})
        self.assertEqual(status, 400)

    def test_update_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="222")
        second = self._create_book(title="Second", author="Second Author")
        status, _ = self._put(f"/books/{second['id']}", {"isbn": "222"})
        self.assertEqual(status, 409)

    def test_delete_book_success_and_not_found(self) -> None:
        book = self._create_book()
        status, _ = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self._delete("/books/99999")
        self.assertEqual(status, 404)

    def test_create_member_success(self) -> None:
        status, data = self._post("/members", {"name": "Bob", "email": "bob@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(data["name"], "Bob")
        self.assertEqual(data["email"], "bob@example.com")

    def test_create_member_validation(self) -> None:
        status, _ = self._post("/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, _ = self._post("/members", {"name": "Bob", "email": "invalid"})
        self.assertEqual(status, 400)
        status, data = self._post("/members", raw_body="not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_member_duplicate_email(self) -> None:
        self._create_member()
        status, _ = self._post("/members", {"name": "Other", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_get_member_and_not_found(self) -> None:
        member = self._create_member()
        status, data = self._get(f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], member["id"])
        status, _ = self._get("/members/99999")
        self.assertEqual(status, 404)

    def test_list_members_paging_and_search(self) -> None:
        self._create_member(name="Alice", email="alice@example.com")
        self._create_member(name="Bob", email="bob@example.com")
        self._create_member(name="Carol", email="carol@example.com")
        status, data = self._get("/members?page=1&per_page=2")
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["items"]), 2)
        status, data = self._get("/members?q=alice")
        self.assertEqual(data["total"], 1)
        status, data = self._get("/members?name=Bob")
        self.assertEqual(data["total"], 1)
        status, data = self._get("/members?email=carol@example.com")
        self.assertEqual(data["total"], 1)
        status, _ = self._get("/members?page=0")
        self.assertEqual(status, 400)

    def test_update_member_success_not_found_validation(self) -> None:
        member = self._create_member()
        status, data = self._put(f"/members/{member['id']}", {"name": "Alice Cooper"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alice Cooper")
        status, _ = self._put("/members/99999", {"name": "X"})
        self.assertEqual(status, 404)
        status, _ = self._put(f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_update_member_duplicate_email(self) -> None:
        self._create_member(email="a@example.com")
        second = self._create_member(name="Second", email="b@example.com")
        status, _ = self._put(f"/members/{second['id']}", {"email": "a@example.com"})
        self.assertEqual(status, 409)

    def test_delete_member_success_and_not_found(self) -> None:
        member = self._create_member()
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self._delete("/members/99999")
        self.assertEqual(status, 404)

    def test_borrow_success_default_due_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        self.assertEqual(loan["status"], "open")
        self.assertIsNone(loan["returned_date"])
        self.assertEqual(loan["book_id"], book["id"])
        self.assertEqual(loan["member_id"], member["id"])
        expected = (date.today() + timedelta(days=14)).isoformat()
        self.assertEqual(loan["due_date"], expected)

    def test_borrow_with_custom_dates(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"], borrowed_date="2024-01-01", due_date="2024-01-15")
        self.assertEqual(loan["borrowed_date"], "2024-01-01")
        self.assertEqual(loan["due_date"], "2024-01-15")

    def test_borrow_validation(self) -> None:
        status, _ = self._post("/loans", {"member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post("/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post("/loans", {"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post("/loans", {"book_id": 0, "member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post("/loans", raw_body="{bad")
        self.assertEqual(status, 400)

    def test_borrow_invalid_due_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        status, _ = self._post(
            "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"},
        )
        self.assertEqual(status, 400)
        status, _ = self._post(
            "/loans",
            {
                "book_id": book["id"],
                "member_id": member["id"],
                "borrowed_date": "2024-01-10",
                "due_date": "2024-01-10",
            },
        )
        self.assertEqual(status, 400)

    def test_borrow_nonexistent_book_or_member(self) -> None:
        book = self._create_book()
        member = self._create_member()
        status, _ = self._post("/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._post("/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)

    def test_borrow_limit_three(self) -> None:
        member = self._create_member()
        books = [self._create_book(title=f"B{i}", author=f"A{i}") for i in range(4)]
        for book in books[:3]:
            self._borrow(book["id"], member["id"])
        status, data = self._post("/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_duplicate_open_loan(self) -> None:
        book = self._create_book()
        member = self._create_member()
        self._borrow(book["id"], member["id"])
        status, _ = self._post("/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)

    def test_get_loan_and_not_found(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, data = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan["id"])
        status, _ = self._get("/loans/99999")
        self.assertEqual(status, 404)

    def test_list_loans_filters_and_paging(self) -> None:
        b1 = self._create_book(title="B1", author="A1")
        b2 = self._create_book(title="B2", author="A2")
        m1 = self._create_member(email="m1@example.com")
        m2 = self._create_member(name="Second", email="m2@example.com")
        self._borrow(b1["id"], m1["id"])
        self._borrow(b2["id"], m1["id"])
        self._borrow(b1["id"], m2["id"])
        status, data = self._get("/loans")
        self.assertEqual(data["total"], 3)
        status, data = self._get(f"/loans?member_id={m1['id']}")
        self.assertEqual(data["total"], 2)
        status, data = self._get(f"/loans?book_id={b1['id']}")
        self.assertEqual(data["total"], 2)
        status, data = self._get("/loans?status=open")
        self.assertEqual(data["total"], 3)
        status, data = self._get("/loans?status=returned")
        self.assertEqual(data["total"], 0)
        status, _ = self._get("/loans?status=bad")
        self.assertEqual(status, 400)
        status, _ = self._get("/loans?member_id=abc")
        self.assertEqual(status, 400)
        status, data = self._get("/loans?page=1&per_page=2")
        self.assertEqual(len(data["items"]), 2)

    def test_return_loan_success(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, data = self._post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "returned")
        self.assertIsNotNone(data["returned_date"])

    def test_return_loan_already_returned_and_not_found(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        self._post(f"/loans/{loan['id']}/return")
        status, _ = self._post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, _ = self._post("/loans/99999/return")
        self.assertEqual(status, 404)

    def test_return_loan_with_explicit_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"], borrowed_date="2024-01-01", due_date="2024-01-15")
        status, data = self._post(f"/loans/{loan['id']}/return", {"returned_date": "2024-01-10"})
        self.assertEqual(status, 200)
        self.assertEqual(data["returned_date"], "2024-01-10")

    def test_update_loan_due_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"], borrowed_date="2024-01-01", due_date="2024-01-15")
        status, data = self._put(f"/loans/{loan['id']}", {"due_date": "2024-02-01"})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], "2024-02-01")
        status, _ = self._put(f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        status, _ = self._put("/loans/99999", {"due_date": "2024-02-01"})
        self.assertEqual(status, 404)
        status, _ = self._put(f"/loans/{loan['id']}", {})
        self.assertEqual(status, 400)

    def test_update_returned_loan_conflict(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        self._post(f"/loans/{loan['id']}/return")
        status, _ = self._put(f"/loans/{loan['id']}", {"due_date": "2030-01-01"})
        self.assertEqual(status, 409)

    def test_delete_loan_success_and_not_found(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, _ = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self._delete("/loans/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, _ = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 409)
        self._post(f"/loans/{loan['id']}/return")
        status, _ = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 204)

    def test_delete_member_with_open_loan_conflict(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 409)
        self._post(f"/loans/{loan['id']}/return")
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 204)

    def test_reborrow_after_return(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        self._post(f"/loans/{loan['id']}/return")
        status, data = self._post("/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(data["status"], "open")


if __name__ == "__main__":
    unittest.main(verbosity=2)
