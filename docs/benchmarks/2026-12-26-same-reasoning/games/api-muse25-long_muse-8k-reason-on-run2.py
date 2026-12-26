import http.client
import http.server
import json
import re
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

LOAN_LIMIT: int = 3
LOAN_PERIOD_DAYS: int = 14
DEFAULT_PAGE_SIZE: int = 10
MAX_PAGE_SIZE: int = 100
EMAIL_PATTERN: Any = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_first_param(query: Dict[str, List[str]], name: str, default: Optional[str] = None) -> Optional[str]:
    values: List[str] = query.get(name, [])
    if not values:
        return default
    return values[0]


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    page_raw: Optional[str] = get_first_param(query, "page", "1")
    page_size_raw: Optional[str] = get_first_param(query, "page_size", None)
    if page_size_raw is None:
        page_size_raw = get_first_param(query, "limit", str(DEFAULT_PAGE_SIZE))
    try:
        page: int = int(page_raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError("Invalid 'page' parameter: must be an integer")
    try:
        page_size: int = int(page_size_raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError("Invalid 'page_size' parameter: must be an integer")
    if page < 1:
        raise ValueError("'page' must be greater than or equal to 1")
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise ValueError("'page_size' must be between 1 and %d" % MAX_PAGE_SIZE)
    return page, page_size


def is_valid_email(value: str) -> bool:
    return bool(EMAIL_PATTERN.match(value))


def parse_date_value(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def validate_book_payload(data: Dict[str, Any], partial: bool = False) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    cleaned: Dict[str, Any] = {}
    if not partial or "title" in data:
        if "title" not in data:
            return None, "Field 'title' is required"
        title: Any = data.get("title")
        if not isinstance(title, str) or not title.strip():
            return None, "Field 'title' must be a non-empty string"
        cleaned["title"] = title.strip()
    if not partial or "author" in data:
        if "author" not in data:
            return None, "Field 'author' is required"
        author: Any = data.get("author")
        if not isinstance(author, str) or not author.strip():
            return None, "Field 'author' must be a non-empty string"
        cleaned["author"] = author.strip()
    if "isbn" in data:
        isbn: Any = data.get("isbn")
        if isbn is not None:
            if not isinstance(isbn, str) or not isbn.strip():
                return None, "Field 'isbn' must be a non-empty string or null"
            cleaned["isbn"] = isbn.strip()
        else:
            cleaned["isbn"] = None
    if "published_year" in data:
        year: Any = data.get("published_year")
        if year is not None:
            if isinstance(year, bool) or not isinstance(year, int):
                return None, "Field 'published_year' must be an integer or null"
            if year < 0 or year > 2100:
                return None, "Field 'published_year' must be between 0 and 2100"
            cleaned["published_year"] = year
        else:
            cleaned["published_year"] = None
    if partial and not cleaned:
        return None, "At least one field must be provided"
    return cleaned, None


def validate_member_payload(data: Dict[str, Any], partial: bool = False) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    cleaned: Dict[str, Any] = {}
    if not partial or "name" in data:
        if "name" not in data:
            return None, "Field 'name' is required"
        name: Any = data.get("name")
        if not isinstance(name, str) or not name.strip():
            return None, "Field 'name' must be a non-empty string"
        cleaned["name"] = name.strip()
    if not partial or "email" in data:
        if "email" not in data:
            return None, "Field 'email' is required"
        email: Any = data.get("email")
        if not isinstance(email, str) or not email.strip():
            return None, "Field 'email' must be a non-empty string"
        if not is_valid_email(email.strip()):
            return None, "Field 'email' must be a valid email address"
        cleaned["email"] = email.strip()
    if "phone" in data:
        phone: Any = data.get("phone")
        if phone is not None:
            if not isinstance(phone, str) or not phone.strip():
                return None, "Field 'phone' must be a non-empty string or null"
            cleaned["phone"] = phone.strip()
        else:
            cleaned["phone"] = None
    if partial and not cleaned:
        return None, "At least one field must be provided"
    return cleaned, None


def validate_loan_payload(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    cleaned: Dict[str, Any] = {}
    for field in ("book_id", "member_id"):
        if field not in data:
            return None, "Field '%s' is required" % field
        value: Any = data.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            return None, "Field '%s' must be a positive integer" % field
        cleaned[field] = value
    today: date = date.today()
    borrowed: date = today
    if "borrowed_date" in data:
        parsed: Optional[date] = parse_date_value(data.get("borrowed_date"))
        if parsed is None:
            return None, "Field 'borrowed_date' must be a valid date in YYYY-MM-DD format"
        borrowed = parsed
        cleaned["borrowed_date"] = parsed.isoformat()
    if "due_date" in data:
        due_parsed: Optional[date] = parse_date_value(data.get("due_date"))
        if due_parsed is None:
            return None, "Field 'due_date' must be a valid date in YYYY-MM-DD format"
        if due_parsed < borrowed:
            return None, "Field 'due_date' must not be before 'borrowed_date'"
        cleaned["due_date"] = due_parsed.isoformat()
    else:
        cleaned["due_date"] = (borrowed + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()
    if "borrowed_date" not in cleaned:
        cleaned["borrowed_date"] = borrowed.isoformat()
    return cleaned, None


def book_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
    }


def member_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
    }


def loan_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_date": row["borrowed_date"],
        "due_date": row["due_date"],
        "returned_date": row["returned_date"],
        "status": row["status"],
    }


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON")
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
            phone TEXT
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            member_id INTEGER NOT NULL REFERENCES members(id),
            borrowed_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_date TEXT,
            status TEXT NOT NULL DEFAULT 'open'
        );
        """
    )
    conn.commit()


class LibraryRequestHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # type: ignore[override]
        return None

    def _db(self) -> sqlite3.Connection:
        return getattr(self.server, "db_conn")

    def _lock(self) -> threading.RLock:
        return getattr(self.server, "db_lock")

    def send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": {"code": status, "message": message}})

    def send_no_content(self, status: int = 204) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        length_header: Optional[str] = self.headers.get("Content-Length")
        if length_header is None:
            self.send_error_json(400, "Request body is required")
            return None
        try:
            length: int = int(length_header)
        except ValueError:
            self.send_error_json(400, "Invalid Content-Length")
            return None
        if length <= 0:
            self.send_error_json(400, "Request body is required")
            return None
        content_type: Optional[str] = self.headers.get("Content-Type")
        if content_type and not content_type.lower().startswith("application/json"):
            self.send_error_json(415, "Content-Type must be application/json")
            return None
        raw: bytes = self.rfile.read(length)
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_error_json(400, "Invalid JSON in request body")
            return None
        if not isinstance(parsed, dict):
            self.send_error_json(400, "Request body must be a JSON object")
            return None
        return parsed

    def _read_optional_json_body(self) -> Optional[Dict[str, Any]]:
        length_header: Optional[str] = self.headers.get("Content-Length")
        if length_header is None:
            return {}
        try:
            length: int = int(length_header)
        except ValueError:
            self.send_error_json(400, "Invalid Content-Length")
            return None
        if length <= 0:
            return {}
        content_type: Optional[str] = self.headers.get("Content-Type")
        if content_type and not content_type.lower().startswith("application/json"):
            self.send_error_json(415, "Content-Type must be application/json")
            return None
        raw: bytes = self.rfile.read(length)
        if not raw.strip():
            return {}
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_error_json(400, "Invalid JSON in request body")
            return None
        if not isinstance(parsed, dict):
            self.send_error_json(400, "Request body must be a JSON object")
            return None
        return parsed

    def _parse_id(self, raw_id: str) -> Optional[int]:
        if not raw_id.isdigit():
            self.send_error_json(400, "Invalid id: must be a positive integer")
            return None
        return int(raw_id)

    def do_GET(self) -> None:
        self._handle_request("GET")

    def do_POST(self) -> None:
        self._handle_request("POST")

    def do_PUT(self) -> None:
        self._handle_request("PUT")

    def do_PATCH(self) -> None:
        self._handle_request("PATCH")

    def do_DELETE(self) -> None:
        self._handle_request("DELETE")

    def _handle_request(self, method: str) -> None:
        try:
            parsed_url: Any = urlparse(self.path)
            path: str = parsed_url.path
            if len(path) > 1 and path.endswith("/"):
                path = path.rstrip("/")
            parts: List[str] = [p for p in path.split("/") if p]
            query: Dict[str, List[str]] = parse_qs(parsed_url.query)
            if not parts:
                if method == "GET":
                    self.send_json(200, {"message": "Library API", "resources": ["books", "members", "loans"]})
                else:
                    self.send_error_json(404, "Not found")
                return
            if parts[0] not in ("books", "members", "loans"):
                self.send_error_json(404, "Not found")
                return
            if len(parts) == 1:
                if method == "GET":
                    if parts[0] == "books":
                        self._list_books(query)
                    elif parts[0] == "members":
                        self._list_members(query)
                    else:
                        self._list_loans(query)
                elif method == "POST":
                    if parts[0] == "books":
                        self._create_book()
                    elif parts[0] == "members":
                        self._create_member()
                    else:
                        self._create_loan()
                else:
                    self.send_error_json(405, "Method not allowed")
                return
            if len(parts) == 2:
                if method == "GET":
                    if parts[0] == "books":
                        self._get_book(parts[1])
                    elif parts[0] == "members":
                        self._get_member(parts[1])
                    else:
                        self._get_loan(parts[1])
                elif method in ("PUT", "PATCH"):
                    if parts[0] == "books":
                        self._update_book(parts[1], method)
                    elif parts[0] == "members":
                        self._update_member(parts[1], method)
                    else:
                        self._update_loan(parts[1], method)
                elif method == "DELETE":
                    if parts[0] == "books":
                        self._delete_book(parts[1])
                    elif parts[0] == "members":
                        self._delete_member(parts[1])
                    else:
                        self._delete_loan(parts[1])
                else:
                    self.send_error_json(405, "Method not allowed")
                return
            if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                if method == "POST":
                    self._return_loan(parts[1])
                else:
                    self.send_error_json(405, "Method not allowed")
                return
            self.send_error_json(404, "Not found")
        except Exception as exc:  # pragma: no cover
            try:
                self.send_error_json(500, "Internal server error: %s" % str(exc))
            except Exception:
                pass

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        try:
            page: int
            page_size: int
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        search: Optional[str] = get_first_param(query, "search")
        if search is None:
            search = get_first_param(query, "q")
        with self._lock():
            conn: sqlite3.Connection = self._db()
            if search:
                pattern: str = "%" + escape_like(search) + "%"
                total: int = conn.execute(
                    "SELECT COUNT(*) FROM books WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\'",
                    (pattern, pattern),
                ).fetchone()[0]
                rows: List[sqlite3.Row] = conn.execute(
                    "SELECT * FROM books WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\' ORDER BY id ASC LIMIT ? OFFSET ?",
                    (pattern, pattern, page_size, (page - 1) * page_size),
                ).fetchall()
            else:
                total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                rows = conn.execute(
                    "SELECT * FROM books ORDER BY id ASC LIMIT ? OFFSET ?",
                    (page_size, (page - 1) * page_size),
                ).fetchall()
        total_pages: int = (total + page_size - 1) // page_size if total > 0 else 0
        self.send_json(200, {
            "items": [book_row_to_dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_book(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        cleaned: Optional[Dict[str, Any]]
        error: Optional[str]
        cleaned, error = validate_book_payload(data, partial=False)
        if error or cleaned is None:
            self.send_error_json(400, error or "Invalid book data")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            if cleaned.get("isbn"):
                existing: Optional[sqlite3.Row] = conn.execute("SELECT id FROM books WHERE isbn = ?", (cleaned["isbn"],)).fetchone()
                if existing is not None:
                    self.send_error_json(409, "Book with this isbn already exists")
                    return
            try:
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                    (cleaned.get("title"), cleaned.get("author"), cleaned.get("isbn"), cleaned.get("published_year")),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Book with this isbn already exists")
                return
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to create book")
            return
        self.send_json(201, book_row_to_dict(row))

    def _get_book(self, raw_id: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            return
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Book not found")
            return
        self.send_json(200, book_row_to_dict(row))

    def _update_book(self, raw_id: str, method: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            return
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        is_partial: bool = method == "PATCH"
        cleaned: Optional[Dict[str, Any]]
        error: Optional[str]
        cleaned, error = validate_book_payload(data, partial=is_partial)
        if error or cleaned is None:
            self.send_error_json(400, error or "Invalid book data")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Book not found")
                return
            if cleaned.get("isbn"):
                duplicate: Optional[sqlite3.Row] = conn.execute("SELECT id FROM books WHERE isbn = ? AND id != ?", (cleaned["isbn"], book_id)).fetchone()
                if duplicate is not None:
                    self.send_error_json(409, "Book with this isbn already exists")
                    return
            updates: Dict[str, Any] = dict(book_row_to_dict(existing))
            updates.update(cleaned)
            conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ? WHERE id = ?",
                (updates.get("title"), updates.get("author"), updates.get("isbn"), updates.get("published_year"), book_id),
            )
            conn.commit()
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to update book")
            return
        self.send_json(200, book_row_to_dict(row))

    def _delete_book(self, raw_id: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Book not found")
                return
            open_count: int = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)).fetchone()[0]
            if open_count > 0:
                self.send_error_json(409, "Book has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        self.send_no_content(204)

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        try:
            page: int
            page_size: int
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        search: Optional[str] = get_first_param(query, "search")
        if search is None:
            search = get_first_param(query, "q")
        with self._lock():
            conn: sqlite3.Connection = self._db()
            if search:
                pattern: str = "%" + escape_like(search) + "%"
                total: int = conn.execute(
                    "SELECT COUNT(*) FROM members WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\'",
                    (pattern, pattern),
                ).fetchone()[0]
                rows: List[sqlite3.Row] = conn.execute(
                    "SELECT * FROM members WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\' ORDER BY id ASC LIMIT ? OFFSET ?",
                    (pattern, pattern, page_size, (page - 1) * page_size),
                ).fetchall()
            else:
                total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
                rows = conn.execute(
                    "SELECT * FROM members ORDER BY id ASC LIMIT ? OFFSET ?",
                    (page_size, (page - 1) * page_size),
                ).fetchall()
        total_pages: int = (total + page_size - 1) // page_size if total > 0 else 0
        self.send_json(200, {
            "items": [member_row_to_dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_member(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        cleaned: Optional[Dict[str, Any]]
        error: Optional[str]
        cleaned, error = validate_member_payload(data, partial=False)
        if error or cleaned is None:
            self.send_error_json(400, error or "Invalid member data")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT id FROM members WHERE email = ?", (cleaned.get("email"),)).fetchone()
            if existing is not None:
                self.send_error_json(409, "Member with this email already exists")
                return
            try:
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (cleaned.get("name"), cleaned.get("email"), cleaned.get("phone")),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Member with this email already exists")
                return
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to create member")
            return
        self.send_json(201, member_row_to_dict(row))

    def _get_member(self, raw_id: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            return
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Member not found")
            return
        self.send_json(200, member_row_to_dict(row))

    def _update_member(self, raw_id: str, method: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            return
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        cleaned: Optional[Dict[str, Any]]
        error: Optional[str]
        cleaned, error = validate_member_payload(data, partial=(method == "PATCH"))
        if error or cleaned is None:
            self.send_error_json(400, error or "Invalid member data")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Member not found")
                return
            if cleaned.get("email"):
                duplicate: Optional[sqlite3.Row] = conn.execute("SELECT id FROM members WHERE email = ? AND id != ?", (cleaned["email"], member_id)).fetchone()
                if duplicate is not None:
                    self.send_error_json(409, "Member with this email already exists")
                    return
            updates: Dict[str, Any] = dict(member_row_to_dict(existing))
            updates.update(cleaned)
            conn.execute(
                "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                (updates.get("name"), updates.get("email"), updates.get("phone"), member_id),
            )
            conn.commit()
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to update member")
            return
        self.send_json(200, member_row_to_dict(row))

    def _delete_member(self, raw_id: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Member not found")
                return
            open_count: int = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)).fetchone()[0]
            if open_count > 0:
                self.send_error_json(409, "Member has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
        self.send_no_content(204)

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        try:
            page: int
            page_size: int
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        member_filter: Optional[str] = get_first_param(query, "member_id")
        book_filter: Optional[str] = get_first_param(query, "book_id")
        status_filter: Optional[str] = get_first_param(query, "status")
        search: Optional[str] = get_first_param(query, "search")
        if search is None:
            search = get_first_param(query, "q")
        if member_filter is not None:
            try:
                member_filter_int: int = int(member_filter)
                if member_filter_int <= 0:
                    raise ValueError()
            except ValueError:
                self.send_error_json(400, "Invalid 'member_id' parameter")
                return
        if book_filter is not None:
            try:
                book_filter_int: int = int(book_filter)
                if book_filter_int <= 0:
                    raise ValueError()
            except ValueError:
                self.send_error_json(400, "Invalid 'book_id' parameter")
                return
        if status_filter is not None and status_filter.lower() not in ("open", "returned"):
            self.send_error_json(400, "Invalid 'status' parameter: must be 'open' or 'returned'")
            return
        clauses: List[str] = []
        params: List[Any] = []
        if member_filter is not None:
            clauses.append("member_id = ?")
            params.append(int(member_filter))
        if book_filter is not None:
            clauses.append("book_id = ?")
            params.append(int(book_filter))
        if status_filter is not None:
            clauses.append("status = ?")
            params.append(status_filter.lower())
        if search:
            clauses.append("status LIKE ? ESCAPE '\\'")
            params.append("%" + escape_like(search) + "%")
        where_sql: str = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        with self._lock():
            conn: sqlite3.Connection = self._db()
            total: int = conn.execute("SELECT COUNT(*) FROM loans" + where_sql, params).fetchone()[0]
            rows: List[sqlite3.Row] = conn.execute(
                "SELECT * FROM loans" + where_sql + " ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [page_size, (page - 1) * page_size],
            ).fetchall()
        total_pages: int = (total + page_size - 1) // page_size if total > 0 else 0
        self.send_json(200, {
            "items": [loan_row_to_dict(r) for r in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        })

    def _create_loan(self) -> None:
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        cleaned: Optional[Dict[str, Any]]
        error: Optional[str]
        cleaned, error = validate_loan_payload(data)
        if error or cleaned is None:
            self.send_error_json(400, error or "Invalid loan data")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            book: Optional[sqlite3.Row] = conn.execute("SELECT id FROM books WHERE id = ?", (cleaned["book_id"],)).fetchone()
            if book is None:
                self.send_error_json(404, "Book not found")
                return
            member: Optional[sqlite3.Row] = conn.execute("SELECT id FROM members WHERE id = ?", (cleaned["member_id"],)).fetchone()
            if member is None:
                self.send_error_json(404, "Member not found")
                return
            open_member: int = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (cleaned["member_id"],)).fetchone()[0]
            if open_member >= LOAN_LIMIT:
                self.send_error_json(409, "Member has reached the limit of %d open loans" % LOAN_LIMIT)
                return
            open_book: int = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (cleaned["book_id"],)).fetchone()[0]
            if open_book > 0:
                self.send_error_json(409, "Book is already on loan")
                return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_date, due_date, returned_date, status) VALUES (?, ?, ?, ?, NULL, 'open')",
                (cleaned["book_id"], cleaned["member_id"], cleaned["borrowed_date"], cleaned["due_date"]),
            )
            conn.commit()
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to create loan")
            return
        self.send_json(201, loan_row_to_dict(row))

    def _get_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            return
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Loan not found")
            return
        self.send_json(200, loan_row_to_dict(row))

    def _update_loan(self, raw_id: str, method: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            return
        data: Optional[Dict[str, Any]] = self._read_json_body()
        if data is None:
            return
        allowed: List[str] = ["due_date", "status", "returned_date"]
        if not any(k in data for k in allowed):
            self.send_error_json(400, "At least one of 'due_date', 'status', 'returned_date' must be provided")
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Loan not found")
                return
            updates: Dict[str, Any] = dict(loan_row_to_dict(existing))
            if "due_date" in data:
                parsed_due: Optional[date] = parse_date_value(data.get("due_date"))
                if parsed_due is None:
                    self.send_error_json(400, "Field 'due_date' must be a valid date in YYYY-MM-DD format")
                    return
                borrowed_parsed: Optional[date] = parse_date_value(existing["borrowed_date"])
                if borrowed_parsed is not None and parsed_due < borrowed_parsed:
                    self.send_error_json(400, "Field 'due_date' must not be before 'borrowed_date'")
                    return
                updates["due_date"] = parsed_due.isoformat()
            if "status" in data:
                status_value: Any = data.get("status")
                if not isinstance(status_value, str) or status_value.lower() not in ("open", "returned"):
                    self.send_error_json(400, "Field 'status' must be 'open' or 'returned'")
                    return
                updates["status"] = status_value.lower()
                if updates["status"] == "returned" and "returned_date" not in data:
                    updates["returned_date"] = date.today().isoformat()
                if updates["status"] == "open" and "returned_date" not in data:
                    updates["returned_date"] = None
            if "returned_date" in data:
                if data.get("returned_date") is None:
                    updates["returned_date"] = None
                else:
                    parsed_ret: Optional[date] = parse_date_value(data.get("returned_date"))
                    if parsed_ret is None:
                        self.send_error_json(400, "Field 'returned_date' must be a valid date in YYYY-MM-DD format or null")
                        return
                    updates["returned_date"] = parsed_ret.isoformat()
            conn.execute(
                "UPDATE loans SET due_date = ?, status = ?, returned_date = ? WHERE id = ?",
                (updates.get("due_date"), updates.get("status"), updates.get("returned_date"), loan_id),
            )
            conn.commit()
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to update loan")
            return
        self.send_json(200, loan_row_to_dict(row))

    def _delete_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            return
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
        self.send_no_content(204)

    def _return_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            return
        data: Optional[Dict[str, Any]] = self._read_optional_json_body()
        if data is None:
            return
        returned_date_str: str = date.today().isoformat()
        if "returned_date" in data and data.get("returned_date") is not None:
            parsed: Optional[date] = parse_date_value(data.get("returned_date"))
            if parsed is None:
                self.send_error_json(400, "Field 'returned_date' must be a valid date in YYYY-MM-DD format")
                return
            returned_date_str = parsed.isoformat()
        with self._lock():
            conn: sqlite3.Connection = self._db()
            existing: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if existing is None:
                self.send_error_json(404, "Loan not found")
                return
            if existing["status"] == "returned":
                self.send_error_json(409, "Loan is already returned")
                return
            conn.execute(
                "UPDATE loans SET status = 'returned', returned_date = ? WHERE id = ?",
                (returned_date_str, loan_id),
            )
            conn.commit()
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self.send_error_json(500, "Failed to return loan")
            return
        self.send_json(200, loan_row_to_dict(row))


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> http.server.ThreadingHTTPServer:
    conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    server: http.server.ThreadingHTTPServer = http.server.ThreadingHTTPServer((host, port), LibraryRequestHandler)
    server.daemon_threads = True
    setattr(server, "db_conn", conn)
    setattr(server, "db_lock", threading.RLock())
    return server


class LibraryApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server: http.server.ThreadingHTTPServer = create_server("127.0.0.1", 0, db_path=":memory:")
        self.thread: threading.Thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port: int = self.server.server_address[1]

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, raw_body: Optional[str] = None, headers: Optional[Dict[str, str]] = None) -> Tuple[int, Optional[Dict[str, Any]], str]:
        conn: http.client.HTTPConnection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            payload: Optional[bytes] = None
            req_headers: Dict[str, str] = {"Content-Type": "application/json"}
            if headers:
                req_headers.update(headers)
            if raw_body is not None:
                payload = raw_body.encode("utf-8")
            elif body is not None:
                payload = json.dumps(body).encode("utf-8")
            conn.request(method, path, body=payload, headers=req_headers)
            resp: http.client.HTTPResponse = conn.getresponse()
            raw_text: str = resp.read().decode("utf-8")
            parsed: Optional[Dict[str, Any]] = None
            if raw_text:
                try:
                    parsed_value: Any = json.loads(raw_text)
                    if isinstance(parsed_value, dict):
                        parsed = parsed_value
                except json.JSONDecodeError:
                    parsed = None
            return resp.status, parsed, raw_text
        finally:
            conn.close()

    def create_book(self, title: str = "Python Basics", author: str = "Alice", isbn: Optional[str] = "111", published_year: Optional[int] = 2020) -> Dict[str, Any]:
        status: int
        body: Optional[Dict[str, Any]]
        _, _, _ = (None, None, None)
        status, body, _ = self.request("POST", "/books", body={"title": title, "author": author, "isbn": isbn, "published_year": published_year})
        self.assertEqual(status, 201)
        assert body is not None
        return body

    def create_member(self, name: str = "Bob", email: str = "bob@example.com", phone: Optional[str] = None) -> Dict[str, Any]:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/members", body={"name": name, "email": email, "phone": phone})
        self.assertEqual(status, 201)
        assert body is not None
        return body

    def create_loan(self, book_id: int, member_id: int) -> Dict[str, Any]:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/loans", body={"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        assert body is not None
        return body

    def test_root(self) -> None:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIsNotNone(body)

    def test_create_book_success(self) -> None:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/books", body={"title": "Clean Code", "author": "Robert Martin", "isbn": "978013", "published_year": 2008})
        self.assertEqual(status, 201)
        assert body is not None
        self.assertEqual(body["title"], "Clean Code")
        self.assertEqual(body["author"], "Robert Martin")
        self.assertIn("id", body)

    def test_create_book_missing_field(self) -> None:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/books", body={"author": "Someone"})
        self.assertEqual(status, 400)
        assert body is not None
        self.assertIn("error", body)

    def test_create_book_invalid_types(self) -> None:
        status: int
        _, _, _ = self.request("POST", "/books", body={"title": 123, "author": "A"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", body={"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", body={"title": "T", "author": "A", "published_year": -1})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", body={"title": "   ", "author": "A"})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status: int
        status, body, _ = self.request("POST", "/books", raw_body="{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", body or {})

    def test_create_book_duplicate_isbn(self) -> None:
        self.create_book(isbn="dup1")
        status: int
        status, _, _ = self.request("POST", "/books", body={"title": "Other", "author": "X", "isbn": "dup1"})
        self.assertEqual(status, 409)

    def test_get_book_by_id(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/books/%d" % book["id"])
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])

    def test_get_book_not_found(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/books/9999")
        self.assertEqual(status, 404)

    def test_get_book_invalid_id(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_empty(self) -> None:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/books")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 0)
        self.assertEqual(body["items"], [])

    def test_list_books_paging(self) -> None:
        self.create_book(title="B1", author="A1", isbn="p1")
        self.create_book(title="B2", author="A2", isbn="p2")
        self.create_book(title="B3", author="A3", isbn="p3")
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["total"], 3)
        self.assertEqual(body["total_pages"], 2)
        self.assertEqual(body["page"], 1)
        status, body, _ = self.request("GET", "/books?page=2&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

    def test_list_books_invalid_pagination(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/books?page_size=0")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/books?page=abc")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/books?page_size=999")
        self.assertEqual(status, 400)

    def test_list_books_search_title(self) -> None:
        self.create_book(title="Python Programming", author="Alice", isbn="s1")
        self.create_book(title="Java Guide", author="Bob", isbn="s2")
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/books?search=Python")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["title"], "Python Programming")

    def test_list_books_search_author(self) -> None:
        self.create_book(title="T1", author="UniqueAuthor", isbn="s3")
        self.create_book(title="T2", author="Other", isbn="s4")
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/books?search=uniqueauthor")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["author"], "UniqueAuthor")

    def test_update_book_put(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("PUT", "/books/%d" % book["id"], body={"title": "New Title", "author": "New Author", "isbn": "new1", "published_year": 2021})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "New Title")
        self.assertEqual(body["author"], "New Author")

    def test_update_book_put_not_found(self) -> None:
        status: int
        status, _, _ = self.request("PUT", "/books/9999", body={"title": "T", "author": "A"})
        self.assertEqual(status, 404)

    def test_update_book_put_invalid(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        status, _, _ = self.request("PUT", "/books/%d" % book["id"], body={"title": "Only"})
        self.assertEqual(status, 400)

    def test_patch_book(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("PATCH", "/books/%d" % book["id"], body={"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Patched")
        self.assertEqual(body["author"], book["author"])

    def test_patch_book_empty(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        status, _, _ = self.request("PATCH", "/books/%d" % book["id"], body={})
        self.assertEqual(status, 400)

    def test_update_book_duplicate_isbn(self) -> None:
        self.create_book(isbn="u1")
        second: Dict[str, Any] = self.create_book(title="Second", author="B", isbn="u2")
        status: int
        status, _, _ = self.request("PUT", "/books/%d" % second["id"], body={"title": "Second", "author": "B", "isbn": "u1"})
        self.assertEqual(status, 409)

    def test_delete_book(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status: int
        status, _, _ = self.request("DELETE", "/books/%d" % book["id"])
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", "/books/%d" % book["id"])
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status: int
        status, _, _ = self.request("DELETE", "/books/9999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        self.create_loan(book["id"], member["id"])
        status: int
        status, _, _ = self.request("DELETE", "/books/%d" % book["id"])
        self.assertEqual(status, 409)

    def test_create_member_success(self) -> None:
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/members", body={"name": "Carol", "email": "carol@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Carol")

    def test_create_member_invalid_email(self) -> None:
        status: int
        status, _, _ = self.request("POST", "/members", body={"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/members", body={"email": "x@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self.create_member(email="dup@example.com")
        status: int
        status, _, _ = self.request("POST", "/members", body={"name": "Other", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_member_by_id(self) -> None:
        member: Dict[str, Any] = self.create_member()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/members/%d" % member["id"])
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], member["id"])

    def test_get_member_not_found_and_invalid(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/members/9999")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/members/xyz")
        self.assertEqual(status, 400)

    def test_list_members_paging_and_search(self) -> None:
        self.create_member(name="Alice", email="alice@example.com")
        self.create_member(name="Bob", email="bob@example.com")
        self.create_member(name="Carol", email="carol@example.com")
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/members?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 2)
        status, body, _ = self.request("GET", "/members?search=Alice")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/members?search=bob@example.com")
        self.assertEqual(body["total"], 1)
        status, _, _ = self.request("GET", "/members?page=0")
        self.assertEqual(status, 400)

    def test_update_member_put_and_patch(self) -> None:
        member: Dict[str, Any] = self.create_member()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("PUT", "/members/%d" % member["id"], body={"name": "Robert", "email": "robert@example.com", "phone": "123"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Robert")
        status, body, _ = self.request("PATCH", "/members/%d" % member["id"], body={"phone": "999"})
        self.assertEqual(status, 200)
        self.assertEqual(body["phone"], "999")
        self.assertEqual(body["name"], "Robert")

    def test_update_member_not_found(self) -> None:
        status: int
        status, _, _ = self.request("PUT", "/members/9999", body={"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, _, _ = self.request("PATCH", "/members/9999", body={"name": "X"})
        self.assertEqual(status, 404)

    def test_delete_member(self) -> None:
        member: Dict[str, Any] = self.create_member()
        status: int
        status, _, _ = self.request("DELETE", "/members/%d" % member["id"])
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", "/members/%d" % member["id"])
        self.assertEqual(status, 404)

    def test_delete_member_not_found(self) -> None:
        status: int
        status, _, _ = self.request("DELETE", "/members/9999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        self.create_loan(book["id"], member["id"])
        status: int
        status, _, _ = self.request("DELETE", "/members/%d" % member["id"])
        self.assertEqual(status, 409)

    def test_borrow_success_and_due_date(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(body["status"], "open")
        borrowed: date = date.fromisoformat(body["borrowed_date"])
        due: date = date.fromisoformat(body["due_date"])
        self.assertEqual((due - borrowed).days, 14)
        self.assertIsNone(body["returned_date"])

    def test_borrow_missing_fields(self) -> None:
        status: int
        status, _, _ = self.request("POST", "/loans", body={"book_id": 1})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", body={"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)

    def test_borrow_nonexistent_book_or_member(self) -> None:
        member: Dict[str, Any] = self.create_member()
        book: Dict[str, Any] = self.create_book()
        status: int
        status, _, _ = self.request("POST", "/loans", body={"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": 9999})
        self.assertEqual(status, 404)

    def test_borrow_book_already_on_loan(self) -> None:
        book: Dict[str, Any] = self.create_book()
        m1: Dict[str, Any] = self.create_member(name="M1", email="m1@example.com")
        m2: Dict[str, Any] = self.create_member(name="M2", email="m2@example.com")
        self.create_loan(book["id"], m1["id"])
        status: int
        status, _, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_borrow_member_limit(self) -> None:
        member: Dict[str, Any] = self.create_member()
        books: List[Dict[str, Any]] = []
        for i in range(4):
            books.append(self.create_book(title="Limit %d" % i, author="A", isbn="lim%d" % i))
        for i in range(3):
            self.create_loan(books[i]["id"], member["id"])
        status: int
        status, _, _ = self.request("POST", "/loans", body={"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)

    def test_borrow_invalid_due_date(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        status: int
        status, _, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-10", "due_date": "2024-01-01"})
        self.assertEqual(status, 400)

    def test_get_loan_by_id(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/loans/%d" % loan["id"])
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], loan["id"])

    def test_get_loan_not_found(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/loans/9999")
        self.assertEqual(status, 404)

    def test_list_loans_paging_and_filters(self) -> None:
        b1: Dict[str, Any] = self.create_book(isbn="l1")
        b2: Dict[str, Any] = self.create_book(title="Second", author="B", isbn="l2")
        m1: Dict[str, Any] = self.create_member()
        m2: Dict[str, Any] = self.create_member(name="Second", email="second@example.com")
        self.create_loan(b1["id"], m1["id"])
        self.create_loan(b2["id"], m2["id"])
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("GET", "/loans?page=1&page_size=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)
        self.assertEqual(len(body["items"]), 1)
        status, body, _ = self.request("GET", "/loans?member_id=%d" % m1["id"])
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/loans?book_id=%d" % b2["id"])
        self.assertEqual(body["total"], 1)
        status, body, _ = self.request("GET", "/loans?status=open")
        self.assertEqual(body["total"], 2)
        status, _, _ = self.request("GET", "/loans?status=invalid")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/loans?page=0")
        self.assertEqual(status, 400)

    def test_update_loan_put_and_patch(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("PUT", "/loans/%d" % loan["id"], body={"due_date": "2030-01-01"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_date"], "2030-01-01")
        status, body, _ = self.request("PATCH", "/loans/%d" % loan["id"], body={"due_date": "2030-02-01"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_date"], "2030-02-01")
        status, _, _ = self.request("PUT", "/loans/9999", body={"due_date": "2030-01-01"})
        self.assertEqual(status, 404)
        status, _, _ = self.request("PUT", "/loans/%d" % loan["id"], body={"due_date": "bad"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", "/loans/%d" % loan["id"], body={})
        self.assertEqual(status, 400)

    def test_delete_loan(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        status, _, _ = self.request("DELETE", "/loans/%d" % loan["id"])
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", "/loans/%d" % loan["id"])
        self.assertEqual(status, 404)

    def test_delete_loan_not_found(self) -> None:
        status: int
        status, _, _ = self.request("DELETE", "/loans/9999")
        self.assertEqual(status, 404)

    def test_return_loan_success(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        body: Optional[Dict[str, Any]]
        status, body, _ = self.request("POST", "/loans/%d/return" % loan["id"], body={})
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "returned")
        self.assertIsNotNone(body["returned_date"])

    def test_return_loan_already_returned(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        status, _, _ = self.request("POST", "/loans/%d/return" % loan["id"])
        self.assertEqual(status, 200)
        status, _, _ = self.request("POST", "/loans/%d/return" % loan["id"])
        self.assertEqual(status, 409)

    def test_return_loan_not_found(self) -> None:
        status: int
        status, _, _ = self.request("POST", "/loans/9999/return")
        self.assertEqual(status, 404)

    def test_return_allows_new_borrow(self) -> None:
        book: Dict[str, Any] = self.create_book()
        member: Dict[str, Any] = self.create_member()
        loan: Dict[str, Any] = self.create_loan(book["id"], member["id"])
        status: int
        status, _, _ = self.request("POST", "/loans/%d/return" % loan["id"])
        self.assertEqual(status, 200)
        status, _, _ = self.request("POST", "/loans", body={"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)

    def test_unknown_route(self) -> None:
        status: int
        status, _, _ = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/1/extra")
        self.assertEqual(status, 404)

    def test_method_not_allowed(self) -> None:
        status: int
        status, _, _ = self.request("DELETE", "/books")
        self.assertEqual(status, 405)
        status, _, _ = self.request("PUT", "/books")
        self.assertEqual(status, 405)
        status, _, _ = self.request("POST", "/books/1")
        self.assertEqual(status, 405)
        status, _, _ = self.request("GET", "/loans/1/return")
        self.assertEqual(status, 405)
        status, _, _ = self.request("DELETE", "/members")
        self.assertEqual(status, 405)
        status, _, _ = self.request("POST", "/loans/1")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main(verbosity=2)
