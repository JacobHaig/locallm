```python
import json
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Set, Tuple


MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
MAX_PAGE_SIZE: int = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    published_year INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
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
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'returned')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message


class ValidationError(ApiError):
    def __init__(self, message: str) -> None:
        super().__init__(400, message)


class NotFoundError(ApiError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(404, message)


class ConflictError(ApiError):
    def __init__(self, message: str) -> None:
        super().__init__(409, message)


class LibraryDatabase:
    def __init__(self, path: str = ":memory:") -> None:
        self.path: str = path
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock: threading.RLock = threading.RLock()
        with self.lock:
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def reset(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM loans")
            self.conn.execute("DELETE FROM books")
            self.conn.execute("DELETE FROM members")
            self.conn.commit()
            try:
                self.conn.execute("DELETE FROM sqlite_sequence")
                self.conn.commit()
            except sqlite3.Error:
                pass

    def close(self) -> None:
        with self.lock:
            self.conn.close()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def check_unknown_fields(data: Dict[str, Any], allowed: Set[str]) -> None:
    unknown: Set[str] = set(data.keys()) - allowed
    if unknown:
        raise ValidationError(f"Unknown field(s): {', '.join(sorted(unknown))}")


def parse_date_value(value: Any, field: str) -> date:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a valid ISO date string")
    text: str = value.strip()
    try:
        return date.fromisoformat(text)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        raise ValidationError(f"{field} must be a valid ISO date string") from None


def validate_book_payload(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    check_unknown_fields(data, {"title", "author", "isbn", "published_year"})
    cleaned: Dict[str, Any] = {}
    if not partial or "title" in data:
        title: Any = data.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("title is required and must be a non-empty string")
        cleaned["title"] = title.strip()
    if not partial or "author" in data:
        author: Any = data.get("author")
        if not isinstance(author, str) or not author.strip():
            raise ValidationError("author is required and must be a non-empty string")
        cleaned["author"] = author.strip()
    if "isbn" in data:
        isbn: Any = data["isbn"]
        if isbn is not None and (not isinstance(isbn, str) or not isbn.strip()):
            raise ValidationError("isbn must be a non-empty string or null")
        cleaned["isbn"] = isbn.strip() if isinstance(isbn, str) else None
    if "published_year" in data:
        year: Any = data["published_year"]
        if year is not None and (not is_int(year) or year < 0 or year > 9999):
            raise ValidationError("published_year must be an integer between 0 and 9999 or null")
        cleaned["published_year"] = year
    if partial and not cleaned:
        raise ValidationError("At least one field must be provided")
    return cleaned


def validate_member_payload(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    check_unknown_fields(data, {"name", "email", "phone"})
    cleaned: Dict[str, Any] = {}
    if not partial or "name" in data:
        name: Any = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("name is required and must be a non-empty string")
        cleaned["name"] = name.strip()
    if not partial or "email" in data:
        email: Any = data.get("email")
        if not isinstance(email, str) or not email.strip():
            raise ValidationError("email is required and must be a non-empty string")
        if not EMAIL_RE.match(email.strip()):
            raise ValidationError("email must be a valid email address")
        cleaned["email"] = email.strip()
    if "phone" in data:
        phone: Any = data["phone"]
        if phone is not None and (not isinstance(phone, str) or not phone.strip()):
            raise ValidationError("phone must be a non-empty string or null")
        cleaned["phone"] = phone.strip() if isinstance(phone, str) else None
    if partial and not cleaned:
        raise ValidationError("At least one field must be provided")
    return cleaned


def validate_loan_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    check_unknown_fields(data, {"book_id", "member_id", "due_date", "due_days"})
    if "book_id" not in data or "member_id" not in data:
        raise ValidationError("book_id and member_id are required")
    book_id: Any = data["book_id"]
    member_id: Any = data["member_id"]
    if not is_int(book_id) or book_id <= 0:
        raise ValidationError("book_id must be a positive integer")
    if not is_int(member_id) or member_id <= 0:
        raise ValidationError("member_id must be a positive integer")
    if "due_date" in data and "due_days" in data:
        raise ValidationError("Provide either due_date or due_days, not both")
    cleaned: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
    if "due_days" in data:
        days: Any = data["due_days"]
        if not is_int(days) or days < 1 or days > 365:
            raise ValidationError("due_days must be an integer between 1 and 365")
        cleaned["due_days"] = days
    if "due_date" in data:
        parsed: date = parse_date_value(data["due_date"], "due_date")
        if parsed <= date.today():
            raise ValidationError("due_date must be in the future")
        cleaned["due_date"] = parsed.isoformat()
    return cleaned


def validate_loan_update_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    check_unknown_fields(data, {"due_date", "due_days"})
    if "due_date" not in data and "due_days" not in data:
        raise ValidationError("At least one of due_date or due_days must be provided")
    if "due_date" in data and "due_days" in data:
        raise ValidationError("Provide either due_date or due_days, not both")
    cleaned: Dict[str, Any] = {}
    if "due_days" in data:
        days: Any = data["due_days"]
        if not is_int(days) or days < 1 or days > 365:
            raise ValidationError("due_days must be an integer between 1 and 365")
        cleaned["due_days"] = days
    if "due_date" in data:
        parsed: date = parse_date_value(data["due_date"], "due_date")
        if parsed <= date.today():
            raise ValidationError("due_date must be in the future")
        cleaned["due_date"] = parsed.isoformat()
    return cleaned


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int, int]:
    def _first(name: str, default: str) -> str:
        values: List[str] = query.get(name, [])
        return values[0] if values else default

    try:
        page: int = int(_first("page", "1"))
    except ValueError:
        raise ValidationError("page must be an integer") from None
    try:
        page_size: int = int(_first("page_size", "10"))
    except ValueError:
        raise ValidationError("page_size must be an integer") from None
    if page < 1:
        raise ValidationError("page must be at least 1")
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise ValidationError(f"page_size must be between 1 and {MAX_PAGE_SIZE}")
    return page, page_size, (page - 1) * page_size


def first_query_value(query: Dict[str, List[str]], name: str) -> Optional[str]:
    values: List[str] = query.get(name, [])
    if not values:
        return None
    value: str = values[0].strip()
    return value if value else None


def total_pages(total: int, page_size: int) -> int:
    return (total + page_size - 1) // page_size if total > 0 else 0


class LibraryRequestHandler(BaseHTTPRequestHandler):
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, msg: str, *args: Any) -> None:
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

    def _get_db(self) -> LibraryDatabase:
        return self.server.library_db  # type: ignore[attr-defined]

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

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": {"code": status, "message": message}})

    def _method_not_allowed(self, allowed: List[str]) -> None:
        body: bytes = json.dumps(
            {"error": {"code": 405, "message": "Method not allowed"}}
        ).encode("utf-8")
        self.send_response(405)
        self.send_header("Allow", ", ".join(allowed))
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        header: Optional[str] = self.headers.get("Content-Length")
        try:
            length: int = int(header) if header else 0
        except ValueError:
            raise ValidationError("Invalid Content-Length header") from None
        if length <= 0:
            raise ValidationError("Request body is required")
        raw: bytes = self.rfile.read(length)
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValidationError("Invalid JSON in request body") from None
        if not isinstance(parsed, dict):
            raise ValidationError("JSON body must be an object")
        return parsed

    def _parse_id(self, segment: str) -> int:
        try:
            value: int = int(segment)
        except ValueError:
            raise NotFoundError("Resource not found") from None
        if value <= 0:
            raise NotFoundError("Resource not found")
        return value

    def _dispatch(self, method: str) -> None:
        try:
            parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
            path: str = parsed.path
            if path != "/":
                path = path.rstrip("/") or "/"
            segments: List[str] = [seg for seg in path.split("/") if seg]
            query: Dict[str, List[str]] = urllib.parse.parse_qs(parsed.query)
            if not segments:
                if method == "GET":
                    self._send_json(200, {"status": "ok", "service": "Library API"})
                else:
                    self._method_not_allowed(["GET"])
                return
            resource: str = segments[0]
            if resource == "books":
                self._handle_books(method, segments, query)
            elif resource == "members":
                self._handle_members(method, segments, query)
            elif resource == "loans":
                self._handle_loans(method, segments, query)
            else:
                raise NotFoundError("Resource not found")
        except ApiError as exc:
            self._send_error_json(exc.status, exc.message)
        except Exception as exc:
            self._send_error_json(500, f"Internal server error: {exc}")

    def _handle_books(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._method_not_allowed(["GET", "POST"])
        elif len(segments) == 2:
            book_id: int = self._parse_id(segments[1])
            if method == "GET":
                self._get_book(book_id)
            elif method in ("PUT", "PATCH"):
                self._update_book(book_id, method == "PUT")
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
        else:
            raise NotFoundError("Resource not found")

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page, page_size, offset = parse_pagination(query)
        search: Optional[str] = first_query_value(query, "search")
        title_q: Optional[str] = first_query_value(query, "title")
        author_q: Optional[str] = first_query_value(query, "author")
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if title_q:
            clauses.append("title LIKE ?")
            params.append(f"%{title_q}%")
        if author_q:
            clauses.append("author LIKE ?")
            params.append(f"%{author_q}%")
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        db: LibraryDatabase = self._get_db()
        with db.lock:
            total_row: Optional[sqlite3.Row] = db.conn.execute(
                f"SELECT COUNT(*) AS cnt FROM books{where_sql}", params
            ).fetchone()
            total: int = int(total_row["cnt"]) if total_row else 0
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [page_size, offset],
            ).fetchall()
            data: List[Dict[str, Any]] = [row_to_dict(r) for r in rows]
        self._send_json(200, {
            "data": data,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages(total, page_size),
        })

    def _create_book(self) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_book_payload(data, partial=False)
        db: LibraryDatabase = self._get_db()
        with db.lock:
            if cleaned.get("isbn"):
                exists: Optional[sqlite3.Row] = db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ?", (cleaned["isbn"],)
                ).fetchone()
                if exists:
                    raise ConflictError("A book with this ISBN already exists")
            now: str = utc_now_iso()
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (cleaned["title"], cleaned["author"], cleaned.get("isbn"), cleaned.get("published_year"), now, now),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        assert row is not None
        self._send_json(201, row_to_dict(row))

    def _get_book(self, book_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError("Book not found")
        self._send_json(200, row_to_dict(row))

    def _update_book(self, book_id: int, full_update: bool) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_book_payload(data, partial=not full_update)
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Book not found")
            if full_update:
                title: Any = cleaned["title"]
                author: Any = cleaned["author"]
                isbn: Any = cleaned.get("isbn")
                published_year: Any = cleaned.get("published_year")
            else:
                title = cleaned.get("title", existing["title"])
                author = cleaned.get("author", existing["author"])
                isbn = cleaned.get("isbn", existing["isbn"]) if "isbn" in cleaned else existing["isbn"]
                published_year = cleaned.get("published_year", existing["published_year"]) if "published_year" in cleaned else existing["published_year"]
            if isbn is not None:
                duplicate: Optional[sqlite3.Row] = db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (isbn, book_id)
                ).fetchone()
                if duplicate:
                    raise ConflictError("A book with this ISBN already exists")
            db.conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ?, updated_at = ? WHERE id = ?",
                (title, author, isbn, published_year, utc_now_iso(), book_id),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        assert row is not None
        self._send_json(200, row_to_dict(row))

    def _delete_book(self, book_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Book not found")
            loan: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM loans WHERE book_id = ? LIMIT 1", (book_id,)
            ).fetchone()
            if loan:
                raise ConflictError("Book cannot be deleted because it has associated loans")
            db.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            db.conn.commit()
        self._send_no_content()

    def _handle_members(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._method_not_allowed(["GET", "POST"])
        elif len(segments) == 2:
            member_id: int = self._parse_id(segments[1])
            if method == "GET":
                self._get_member(member_id)
            elif method in ("PUT", "PATCH"):
                self._update_member(member_id, method == "PUT")
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
        else:
            raise NotFoundError("Resource not found")

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        page, page_size, offset = parse_pagination(query)
        search: Optional[str] = first_query_value(query, "search")
        name_q: Optional[str] = first_query_value(query, "name")
        email_q: Optional[str] = first_query_value(query, "email")
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if name_q:
            clauses.append("name LIKE ?")
            params.append(f"%{name_q}%")
        if email_q:
            clauses.append("email LIKE ?")
            params.append(f"%{email_q}%")
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        db: LibraryDatabase = self._get_db()
        with db.lock:
            total_row: Optional[sqlite3.Row] = db.conn.execute(
                f"SELECT COUNT(*) AS cnt FROM members{where_sql}", params
            ).fetchone()
            total: int = int(total_row["cnt"]) if total_row else 0
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM members{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [page_size, offset],
            ).fetchall()
            data: List[Dict[str, Any]] = [row_to_dict(r) for r in rows]
        self._send_json(200, {
            "data": data,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages(total, page_size),
        })

    def _create_member(self) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_member_payload(data, partial=False)
        db: LibraryDatabase = self._get_db()
        with db.lock:
            exists: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE lower(email) = lower(?)", (cleaned["email"],)
            ).fetchone()
            if exists:
                raise ConflictError("A member with this email already exists")
            now: str = utc_now_iso()
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO members (name, email, phone, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (cleaned["name"], cleaned["email"], cleaned.get("phone"), now, now),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        assert row is not None
        self._send_json(201, row_to_dict(row))

    def _get_member(self, member_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError("Member not found")
        self._send_json(200, row_to_dict(row))

    def _update_member(self, member_id: int, full_update: bool) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_member_payload(data, partial=not full_update)
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Member not found")
            if full_update:
                name: Any = cleaned["name"]
                email: Any = cleaned["email"]
                phone: Any = cleaned.get("phone")
            else:
                name = cleaned.get("name", existing["name"])
                email = cleaned.get("email", existing["email"])
                phone = cleaned.get("phone", existing["phone"]) if "phone" in cleaned else existing["phone"]
            duplicate: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE lower(email) = lower(?) AND id != ?", (email, member_id)
            ).fetchone()
            if duplicate:
                raise ConflictError("A member with this email already exists")
            db.conn.execute(
                "UPDATE members SET name = ?, email = ?, phone = ?, updated_at = ? WHERE id = ?",
                (name, email, phone, utc_now_iso(), member_id),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        assert row is not None
        self._send_json(200, row_to_dict(row))

    def _delete_member(self, member_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Member not found")
            loan: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM loans WHERE member_id = ? LIMIT 1", (member_id,)
            ).fetchone()
            if loan:
                raise ConflictError("Member cannot be deleted because they have associated loans")
            db.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            db.conn.commit()
        self._send_no_content()

    def _handle_loans(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._method_not_allowed(["GET", "POST"])
        elif len(segments) == 2 and segments[1] == "borrow":
            if method == "POST":
                self._create_loan()
            else:
                self._method_not_allowed(["POST"])
        elif len(segments) == 2:
            loan_id: int = self._parse_id(segments[1])
            if method == "GET":
                self._get_loan(loan_id)
            elif method in ("PUT", "PATCH"):
                self._update_loan(loan_id, method == "PUT")
            elif method == "DELETE":
                self._delete_loan(loan_id)
            else:
                self._method_not_allowed(["GET", "PUT", "PATCH", "DELETE"])
        elif len(segments) == 3 and segments[2] == "return":
            loan_id = self._parse_id(segments[1])
            if method == "POST":
                self._return_loan(loan_id)
            else:
                self._method_not_allowed(["POST"])
        else:
            raise NotFoundError("Resource not found")

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        page, page_size, offset = parse_pagination(query)
        clauses: List[str] = []
        params: List[Any] = []
        member_raw: Optional[str] = first_query_value(query, "member_id")
        if member_raw is not None:
            try:
                member_id: int = int(member_raw)
            except ValueError:
                raise ValidationError("member_id must be an integer") from None
            if member_id <= 0:
                raise ValidationError("member_id must be a positive integer")
            clauses.append("member_id = ?")
            params.append(member_id)
        book_raw: Optional[str] = first_query_value(query, "book_id")
        if book_raw is not None:
            try:
                book_id: int = int(book_raw)
            except ValueError:
                raise ValidationError("book_id must be an integer") from None
            if book_id <= 0:
                raise ValidationError("book_id must be a positive integer")
            clauses.append("book_id = ?")
            params.append(book_id)
        status_raw: Optional[str] = first_query_value(query, "status")
        if status_raw is not None:
            if status_raw not in ("open", "returned"):
                raise ValidationError("status must be 'open' or 'returned'")
            clauses.append("status = ?")
            params.append(status_raw)
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        db: LibraryDatabase = self._get_db()
        with db.lock:
            total_row: Optional[sqlite3.Row] = db.conn.execute(
                f"SELECT COUNT(*) AS cnt FROM loans{where_sql}", params
            ).fetchone()
            total: int = int(total_row["cnt"]) if total_row else 0
            rows: List[sqlite3.Row] = db.conn.execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [page_size, offset],
            ).fetchall()
            data: List[Dict[str, Any]] = [row_to_dict(r) for r in rows]
        self._send_json(200, {
            "data": data,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages(total, page_size),
        })

    def _create_loan(self) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_loan_payload(data)
        if "due_date" in cleaned:
            due_date_str: str = cleaned["due_date"]
        elif "due_days" in cleaned:
            due_date_str = (date.today() + timedelta(days=int(cleaned["due_days"]))).isoformat()
        else:
            due_date_str = (date.today() + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
        db: LibraryDatabase = self._get_db()
        with db.lock:
            book: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM books WHERE id = ?", (cleaned["book_id"],)
            ).fetchone()
            if book is None:
                raise NotFoundError("Book not found")
            member: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM members WHERE id = ?", (cleaned["member_id"],)
            ).fetchone()
            if member is None:
                raise NotFoundError("Member not found")
            open_book: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND status = 'open' LIMIT 1",
                (cleaned["book_id"],),
            ).fetchone()
            if open_book:
                raise ConflictError("Book is already loaned out")
            count_row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND status = 'open'",
                (cleaned["member_id"],),
            ).fetchone()
            open_count: int = int(count_row["cnt"]) if count_row else 0
            if open_count >= MAX_OPEN_LOANS:
                raise ConflictError("Member has reached the limit of 3 open loans")
            now: str = utc_now_iso()
            cursor: sqlite3.Cursor = db.conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'open', ?, ?)",
                (cleaned["book_id"], cleaned["member_id"], now, due_date_str, None, now, now),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        assert row is not None
        self._send_json(201, row_to_dict(row))

    def _get_loan(self, loan_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError("Loan not found")
        self._send_json(200, row_to_dict(row))

    def _update_loan(self, loan_id: int, full_update: bool) -> None:
        data: Dict[str, Any] = self._read_json_body()
        cleaned: Dict[str, Any] = validate_loan_update_payload(data)
        if "due_date" in cleaned:
            new_due: str = cleaned["due_date"]
        else:
            new_due = (date.today() + timedelta(days=int(cleaned["due_days"]))).isoformat()
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Loan not found")
            if existing["status"] == "returned":
                raise ConflictError("Cannot update a returned loan")
            db.conn.execute(
                "UPDATE loans SET due_date = ?, updated_at = ? WHERE id = ?",
                (new_due, utc_now_iso(), loan_id),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        assert row is not None
        self._send_json(200, row_to_dict(row))

    def _return_loan(self, loan_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Loan not found")
            if existing["status"] == "returned":
                raise ConflictError("Loan has already been returned")
            now: str = utc_now_iso()
            db.conn.execute(
                "UPDATE loans SET status = 'returned', returned_at = ?, updated_at = ? WHERE id = ?",
                (now, now, loan_id),
            )
            db.conn.commit()
            row: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        assert row is not None
        self._send_json(200, row_to_dict(row))

    def _delete_loan(self, loan_id: int) -> None:
        db: LibraryDatabase = self._get_db()
        with db.lock:
            existing: Optional[sqlite3.Row] = db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                raise NotFoundError("Loan not found")
            if existing["status"] == "open":
                raise ConflictError("Cannot delete an open loan")
            db.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            db.conn.commit()
        self._send_no_content()


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> ThreadingHTTPServer:
    db: LibraryDatabase = LibraryDatabase(db_path)
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryRequestHandler)
    server.library_db = db  # type: ignore[attr-defined]
    server.daemon_threads = True
    return server


def main() -> None:
    server: ThreadingHTTPServer = create_server("127.0.0.1", 8000, "library.db")
    print("Library API listening on http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    port: int
    thread: threading.Thread

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0)
        cls.port = int(cls.server.server_address[1])
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        try:
            cls.server.library_db.close()  # type: ignore[attr-defined]
        except Exception:
            pass

    def setUp(self) -> None:
        self.server.library_db.reset()  # type: ignore[attr-defined]

    def _request(self, method: str, path: str, body: Any = None, raw_body: Optional[str] = None) -> Tuple[int, Any]:
        url: str = f"http://127.0.0.1:{self.port}{path}"
        data: Optional[bytes] = None
        if raw_body is not None:
            data = raw_body.encode("utf-8")
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
        request: urllib.request.Request = urllib.request.Request(
            url, data=data, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request) as response:
                text: str = response.read().decode("utf-8")
                parsed: Any = json.loads(text) if text else None
                return response.status, parsed
        except urllib.error.HTTPError as error:
            text = error.read().decode("utf-8")
            try:
                parsed = json.loads(text) if text else None
            except json.JSONDecodeError:
                parsed = None
            return error.code, parsed

    def _make_book(self, title: str = "Python Guide", author: str = "Alice Smith", isbn: Optional[str] = None, published_year: int = 2020) -> Dict[str, Any]:
        body: Dict[str, Any] = {"title": title, "author": author, "published_year": published_year}
        if isbn is not None:
            body["isbn"] = isbn
        status, data = self._request("POST", "/books", body=body)
        self.assertEqual(status, 201, data)
        return data

    def _make_member(self, name: str = "John Doe", email: str = "john@example.com", phone: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {"name": name, "email": email}
        if phone is not None:
            body["phone"] = phone
        status, data = self._request("POST", "/members", body=body)
        self.assertEqual(status, 201, data)
        return data

    def _make_loan(self, book_id: int, member_id: int, **kwargs: Any) -> Dict[str, Any]:
        body: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        body.update(kwargs)
        status, data = self._request("POST", "/loans", body=body)
        self.assertEqual(status, 201, data)
        return data

    def test_health(self) -> None:
        status, data = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_create_book_success(self) -> None:
        status, data = self._request("POST", "/books", body={"title": "Python Guide", "author": "Alice Smith", "isbn": "111", "published_year": 2020})
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Python Guide")
        self.assertEqual(data["author"], "Alice Smith")
        self.assertEqual(data["isbn"], "111")
        self.assertIn("id", data)

    def test_create_book_validation(self) -> None:
        status, data = self._request("POST", "/books", body={"author": "Alice"})
        self.assertEqual(status, 400)
        self.assertEqual(data["error"]["code"], 400)
        status, _ = self._request("POST", "/books", body={"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/books", body={"title": "T", "author": "A", "rating": 5})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status, data = self._request("POST", "/books", raw_body="{invalid json")
        self.assertEqual(status, 400)
        self.assertEqual(data["error"]["code"], 400)

    def test_create_book_duplicate_isbn(self) -> None:
        self._make_book(isbn="111")
        status, _ = self._request("POST", "/books", body={"title": "Other", "author": "Bob", "isbn": "111"})
        self.assertEqual(status, 409)

    def test_get_book(self) -> None:
        book = self._make_book()
        status, data = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Python Guide")
        status, _ = self._request("GET", "/books/9999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/books/abc")
        self.assertEqual(status, 404)

    def test_list_books_paging(self) -> None:
        self._make_book(title="Book 1", author="Author 1")
        self._make_book(title="Book 2", author="Author 2")
        self._make_book(title="Book 3", author="Author 3")
        status, data = self._request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(len(data["data"]), 2)
        status, data = self._request("GET", "/books?page=2&page_size=2")
        self.assertEqual(len(data["data"]), 1)
        status, _ = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books?page_size=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books?page_size=101")
        self.assertEqual(status, 400)

    def test_list_books_search(self) -> None:
        self._make_book(title="Python Guide", author="Alice Smith")
        self._make_book(title="Java Basics", author="Bob Jones")
        self._make_book(title="Data Science", author="Alice Smith")
        status, data = self._request("GET", "/books?search=python")
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["data"][0]["title"], "Python Guide")
        status, data = self._request("GET", "/books?search=alice")
        self.assertEqual(data["total"], 2)
        status, data = self._request("GET", "/books?search=nonexistent")
        self.assertEqual(data["total"], 0)
        status, data = self._request("GET", "/books?author=Bob")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/books?title=Java")
        self.assertEqual(data["total"], 1)

    def test_update_book_put_and_patch(self) -> None:
        book = self._make_book()
        status, data = self._request("PUT", f"/books/{book['id']}", body={"title": "Updated", "author": "New Author", "isbn": "999", "published_year": 2021})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated")
        status, data = self._request("PATCH", f"/books/{book['id']}", body={"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Patched")
        self.assertEqual(data["author"], "New Author")
        status, _ = self._request("PUT", "/books/9999", body={"title": "T", "author": "A"})
        self.assertEqual(status, 404)
        status, _ = self._request("PUT", f"/books/{book['id']}", body={"title": "Only Title"})
        self.assertEqual(status, 400)
        status, _ = self._request("PATCH", f"/books/{book['id']}", body={})
        self.assertEqual(status, 400)

    def test_update_book_duplicate_isbn(self) -> None:
        first = self._make_book(title="First", author="A", isbn="111")
        second = self._make_book(title="Second", author="B", isbn="222")
        status, _ = self._request("PATCH", f"/books/{second['id']}", body={"isbn": "111"})
        self.assertEqual(status, 409)
        self.assertEqual(first["isbn"], "111")

    def test_delete_book(self) -> None:
        book = self._make_book()
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/books/9999")
        self.assertEqual(status, 404)

    def test_delete_book_with_loan_conflict(self) -> None:
        book = self._make_book()
        member = self._make_member()
        self._make_loan(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    def test_create_member_success_and_validation(self) -> None:
        status, data = self._request("POST", "/members", body={"name": "John Doe", "email": "john@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(data["email"], "john@example.com")
        status, _ = self._request("POST", "/members", body={"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/members", body={"email": "x@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self._make_member(email="dup@example.com")
        status, _ = self._request("POST", "/members", body={"name": "Other", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_member(self) -> None:
        member = self._make_member()
        status, data = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "John Doe")
        status, _ = self._request("GET", "/members/9999")
        self.assertEqual(status, 404)

    def test_list_members_paging_and_search(self) -> None:
        self._make_member(name="John Doe", email="john@example.com")
        self._make_member(name="Jane Smith", email="jane@example.com")
        status, data = self._request("GET", "/members?page=1&page_size=1")
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/members?search=john")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/members?search=smith")
        self.assertEqual(data["total"], 1)

    def test_update_member(self) -> None:
        member = self._make_member()
        status, data = self._request("PUT", f"/members/{member['id']}", body={"name": "Johnny", "email": "johnny@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Johnny")
        status, data = self._request("PATCH", f"/members/{member['id']}", body={"phone": "555"})
        self.assertEqual(status, 200)
        self.assertEqual(data["phone"], "555")
        self.assertEqual(data["email"], "johnny@example.com")
        status, _ = self._request("PUT", "/members/9999", body={"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, _ = self._request("PATCH", f"/members/{member['id']}", body={"email": "bad"})
        self.assertEqual(status, 400)

    def test_update_member_duplicate_email(self) -> None:
        self._make_member(name="Alice", email="alice@example.com")
        second = self._make_member(name="Bob", email="bob@example.com")
        status, _ = self._request("PATCH", f"/members/{second['id']}", body={"email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_delete_member(self) -> None:
        member = self._make_member()
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/members/9999")
        self.assertEqual(status, 404)

    def test_delete_member_with_loan_conflict(self) -> None:
        book = self._make_book()
        member = self._make_member()
        self._make_loan(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_borrow_default_due_date(self) -> None:
        book = self._make_book()
        member = self._make_member()
        loan = self._make_loan(book["id"], member["id"])
        self.assertEqual(loan["status"], "open")
        self.assertIsNone(loan["returned_at