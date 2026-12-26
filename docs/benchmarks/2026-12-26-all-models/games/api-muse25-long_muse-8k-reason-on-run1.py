from __future__ import annotations

import datetime
import http.client
import json
import re
import sqlite3
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS: int = 3
LOAN_DAYS: int = 14
DEFAULT_PAGE_SIZE: int = 10
MAX_PAGE_SIZE: int = 100
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ApiError(Exception):
    """Error carrying an HTTP status code and a JSON-friendly message."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _iso_now() -> str:
    return _utc_now().isoformat()


def _add_days_iso(iso_value: str, days: int) -> str:
    dt: datetime.datetime = datetime.datetime.fromisoformat(iso_value)
    return (dt + datetime.timedelta(days=days)).isoformat()


def _require_non_empty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' must be a non-empty string")
    return value.strip()


def _optional_string(value: Any, field: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' must be a non-empty string or null")
    return value.strip()


def _validate_email(value: Any) -> str:
    if not isinstance(value, str) or not EMAIL_RE.match(value.strip()):
        raise ApiError(400, "'email' must be a valid email address")
    return value.strip()


def _parse_iso_datetime(value: Any, field: str) -> datetime.datetime:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' must be an ISO 8601 date-time string")
    try:
        return datetime.datetime.fromisoformat(value.strip())
    except ValueError:
        raise ApiError(400, f"'{field}' must be an ISO 8601 date-time string") from None


def _check_unknown_fields(body: Dict[str, Any], allowed: set[str]) -> None:
    unknown: List[str] = sorted(set(body.keys()) - allowed)
    if unknown:
        raise ApiError(400, f"Unknown field(s): {', '.join(unknown)}")


class Database:
    """Thread-safe SQLite database wrapper using only sqlite3."""

    def __init__(self, path: str = ":memory:") -> None:
        self.lock: threading.RLock = threading.RLock()
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self.lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT UNIQUE,
                    year INTEGER,
                    copies INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    borrowed_at TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_at TEXT,
                    status TEXT NOT NULL CHECK(status IN ('open', 'returned'))
                )
                """
            )
            self.conn.commit()

    def clear(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM loans")
            self.conn.execute("DELETE FROM books")
            self.conn.execute("DELETE FROM members")
            self.conn.execute(
                "DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')"
            )
            self.conn.commit()


class LibraryRequestHandler(BaseHTTPRequestHandler):
    """HTTP handler implementing the library REST API."""

    def log_message(self, format: str, *args: Any) -> None:  # type: ignore[override]
        return

    # -- HTTP verb entry points -------------------------------------------------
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

    # -- Helpers ----------------------------------------------------------------
    @property
    def _db(self) -> Database:
        return self.server.db  # type: ignore[attr-defined]

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.end_headers()

    def _read_json_body(self) -> Dict[str, Any]:
        length_header: Optional[str] = self.headers.get("Content-Length")
        if length_header is None:
            raise ApiError(400, "Request body is required")
        try:
            length: int = int(length_header)
        except ValueError:
            raise ApiError(400, "Invalid Content-Length") from None
        if length <= 0:
            raise ApiError(400, "Request body is required")
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "Invalid JSON") from None
        if not isinstance(data, dict):
            raise ApiError(400, "JSON body must be an object")
        return data

    def _parse_pagination(self, query: Dict[str, List[str]]) -> Tuple[int, int]:
        raw_page: str = query.get("page", ["1"])[0]
        raw_size: str = query.get("page_size", query.get("per_page", [str(DEFAULT_PAGE_SIZE)]))[0]
        try:
            page: int = int(raw_page)
        except ValueError:
            raise ApiError(400, "'page' must be an integer") from None
        try:
            page_size: int = int(raw_size)
        except ValueError:
            raise ApiError(400, "'page_size' must be an integer") from None
        if page < 1:
            raise ApiError(400, "'page' must be >= 1")
        if page_size < 1 or page_size > MAX_PAGE_SIZE:
            raise ApiError(400, f"'page_size' must be between 1 and {MAX_PAGE_SIZE}")
        return page, page_size

    def _parse_id(self, value: str) -> int:
        if not value.isdigit():
            raise ApiError(400, "Invalid id: must be a positive integer")
        return int(value)

    def _fetch_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        with self._db.lock:
            row = self._db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return dict(row) if row is not None else None

    def _fetch_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        with self._db.lock:
            row = self._db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        return dict(row) if row is not None else None

    def _fetch_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        with self._db.lock:
            row = self._db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        return dict(row) if row is not None else None

    def _paginate_response(
        self, rows: List[Dict[str, Any]], total: int, page: int, page_size: int
    ) -> Dict[str, Any]:
        total_pages: int = (total + page_size - 1) // page_size if total > 0 else 0
        return {
            "data": rows,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    # -- Routing ----------------------------------------------------------------
    def _handle(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            path: str = parsed.path
            if len(path) > 1:
                path = path.rstrip("/")
            query: Dict[str, List[str]] = parse_qs(parsed.query)
            parts: List[str] = [p for p in path.split("/") if p]
            if not parts:
                if method == "GET":
                    self._send_json(
                        200,
                        {
                            "message": "Library API",
                            "resources": ["/api/books", "/api/members", "/api/loans"],
                        },
                    )
                    return
                raise ApiError(405, "Method not allowed")
            if parts[0] != "api" or len(parts) < 2:
                raise ApiError(404, "Resource not found")
            resource: str = parts[1]
            if resource == "books":
                self._handle_books(method, parts, query)
            elif resource == "members":
                self._handle_members(method, parts, query)
            elif resource == "loans":
                self._handle_loans(method, parts, query)
            else:
                raise ApiError(404, "Resource not found")
        except ApiError as exc:
            self._send_error(exc.status, exc.message)
        except sqlite3.IntegrityError:
            self._send_error(409, "Conflict: unique constraint violated")
        except Exception as exc:  # pragma: no cover - defensive
            self._send_error(500, f"Internal server error: {exc}")

    def _handle_books(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 2:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                raise ApiError(405, "Method not allowed")
        elif len(parts) == 3:
            book_id: int = self._parse_id(parts[2])
            if method == "GET":
                self._get_book(book_id)
            elif method == "PUT":
                self._update_book(book_id, full=True)
            elif method == "PATCH":
                self._update_book(book_id, full=False)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                raise ApiError(405, "Method not allowed")
        else:
            raise ApiError(404, "Resource not found")

    def _handle_members(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 2:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                raise ApiError(405, "Method not allowed")
        elif len(parts) == 3:
            member_id: int = self._parse_id(parts[2])
            if method == "GET":
                self._get_member(member_id)
            elif method == "PUT":
                self._update_member(member_id, full=True)
            elif method == "PATCH":
                self._update_member(member_id, full=False)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                raise ApiError(405, "Method not allowed")
        else:
            raise ApiError(404, "Resource not found")

    def _handle_loans(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 2:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                raise ApiError(405, "Method not allowed")
        elif len(parts) == 3:
            loan_id: int = self._parse_id(parts[2])
            if method == "GET":
                self._get_loan(loan_id)
            elif method == "PUT":
                self._update_loan(loan_id, full=True)
            elif method == "PATCH":
                self._update_loan(loan_id, full=False)
            elif method == "DELETE":
                self._delete_loan(loan_id)
            else:
                raise ApiError(405, "Method not allowed")
        elif len(parts) == 4 and parts[3] == "return":
            loan_id = self._parse_id(parts[2])
            if method == "POST":
                self._return_loan(loan_id)
            else:
                raise ApiError(405, "Method not allowed")
        else:
            raise ApiError(404, "Resource not found")

    # -- Books ------------------------------------------------------------------
    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page, page_size = self._parse_pagination(query)
        clauses: List[str] = []
        params: List[Any] = []
        q: Optional[str] = query.get("q", [None])[0]
        title: Optional[str] = query.get("title", [None])[0]
        author: Optional[str] = query.get("author", [None])[0]
        if q:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        if title:
            clauses.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            clauses.append("author LIKE ?")
            params.append(f"%{author}%")
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db.lock:
            total_row = self._db.conn.execute(
                f"SELECT COUNT(*) AS c FROM books{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            offset: int = (page - 1) * page_size
            rows = self._db.conn.execute(
                f"SELECT * FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
        self._send_json(200, self._paginate_response([dict(r) for r in rows], total, page, page_size))

    def _create_book(self) -> None:
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"title", "author", "isbn", "year", "copies"})
        if "title" not in body or "author" not in body:
            raise ApiError(400, "'title' and 'author' are required")
        title: str = _require_non_empty_string(body["title"], "title")
        author: str = _require_non_empty_string(body["author"], "author")
        isbn: Optional[str] = _optional_string(body.get("isbn"), "isbn") if "isbn" in body else None
        year: Optional[int] = None
        if "year" in body and body["year"] is not None:
            if not _is_int(body["year"]) or body["year"] < 0 or body["year"] > 9999:
                raise ApiError(400, "'year' must be an integer between 0 and 9999")
            year = int(body["year"])
        copies: int = 1
        if "copies" in body:
            if not _is_int(body["copies"]) or int(body["copies"]) < 0:
                raise ApiError(400, "'copies' must be an integer >= 0")
            copies = int(body["copies"])
        with self._db.lock:
            if isbn is not None:
                existing = self._db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ?", (isbn,)
                ).fetchone()
                if existing is not None:
                    raise ApiError(409, "A book with this ISBN already exists")
            try:
                cursor = self._db.conn.execute(
                    "INSERT INTO books (title, author, isbn, year, copies, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (title, author, isbn, year, copies, _iso_now()),
                )
                self._db.conn.commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A book with this ISBN already exists") from None
            book_id: int = int(cursor.lastrowid)
            row = self._db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(201, dict(row))

    def _get_book(self, book_id: int) -> None:
        book: Optional[Dict[str, Any]] = self._fetch_book(book_id)
        if book is None:
            raise ApiError(404, "Book not found")
        self._send_json(200, book)

    def _update_book(self, book_id: int, full: bool) -> None:
        existing: Optional[Dict[str, Any]] = self._fetch_book(book_id)
        if existing is None:
            raise ApiError(404, "Book not found")
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"title", "author", "isbn", "year", "copies"})
        if full and ("title" not in body or "author" not in body):
            raise ApiError(400, "'title' and 'author' are required")
        if not full and not body:
            raise ApiError(400, "At least one field must be provided")
        title: str = _require_non_empty_string(body["title"], "title") if "title" in body else existing["title"]
        author: str = _require_non_empty_string(body["author"], "author") if "author" in body else existing["author"]
        if "isbn" in body:
            isbn = _optional_string(body["isbn"], "isbn")
        elif full:
            isbn = None
        else:
            isbn = existing["isbn"]
        if "year" in body:
            if body["year"] is None:
                year = None
            elif not _is_int(body["year"]) or int(body["year"]) < 0 or int(body["year"]) > 9999:
                raise ApiError(400, "'year' must be an integer between 0 and 9999 or null")
            else:
                year = int(body["year"])
        elif full:
            year = None
        else:
            year = existing["year"]
        if "copies" in body:
            if not _is_int(body["copies"]) or int(body["copies"]) < 0:
                raise ApiError(400, "'copies' must be an integer >= 0")
            copies = int(body["copies"])
        elif full:
            copies = 1
        else:
            copies = int(existing["copies"])
        with self._db.lock:
            if isbn is not None:
                dup = self._db.conn.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (isbn, book_id)
                ).fetchone()
                if dup is not None:
                    raise ApiError(409, "A book with this ISBN already exists")
            try:
                self._db.conn.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ?, year = ?, copies = ? WHERE id = ?",
                    (title, author, isbn, year, copies, book_id),
                )
                self._db.conn.commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A book with this ISBN already exists") from None
            row = self._db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(200, dict(row))

    def _delete_book(self, book_id: int) -> None:
        if self._fetch_book(book_id) is None:
            raise ApiError(404, "Book not found")
        with self._db.lock:
            open_row = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'",
                (book_id,),
            ).fetchone()
            if int(open_row["c"]) > 0:
                raise ApiError(409, "Cannot delete a book with open loans")
            self._db.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self._db.conn.commit()
        self._send_no_content()

    # -- Members ----------------------------------------------------------------
    def _list_members(self, query: Dict[str, List[str]]) -> None:
        page, page_size = self._parse_pagination(query)
        clauses: List[str] = []
        params: List[Any] = []
        q: Optional[str] = query.get("q", [None])[0]
        name: Optional[str] = query.get("name", [None])[0]
        email: Optional[str] = query.get("email", [None])[0]
        if q:
            clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        if name:
            clauses.append("name LIKE ?")
            params.append(f"%{name}%")
        if email:
            clauses.append("email LIKE ?")
            params.append(f"%{email}%")
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db.lock:
            total_row = self._db.conn.execute(
                f"SELECT COUNT(*) AS c FROM members{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            offset: int = (page - 1) * page_size
            rows = self._db.conn.execute(
                f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
        self._send_json(
            200, self._paginate_response([dict(r) for r in rows], total, page, page_size)
        )

    def _create_member(self) -> None:
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"name", "email"})
        if "name" not in body or "email" not in body:
            raise ApiError(400, "'name' and 'email' are required")
        name: str = _require_non_empty_string(body["name"], "name")
        email: str = _validate_email(body["email"])
        with self._db.lock:
            existing = self._db.conn.execute(
                "SELECT id FROM members WHERE email = ?", (email,)
            ).fetchone()
            if existing is not None:
                raise ApiError(409, "A member with this email already exists")
            try:
                cursor = self._db.conn.execute(
                    "INSERT INTO members (name, email, created_at) VALUES (?, ?, ?)",
                    (name, email, _iso_now()),
                )
                self._db.conn.commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A member with this email already exists") from None
            row = self._db.conn.execute(
                "SELECT * FROM members WHERE id = ?", (int(cursor.lastrowid),)
            ).fetchone()
        self._send_json(201, dict(row))

    def _get_member(self, member_id: int) -> None:
        member: Optional[Dict[str, Any]] = self._fetch_member(member_id)
        if member is None:
            raise ApiError(404, "Member not found")
        self._send_json(200, member)

    def _update_member(self, member_id: int, full: bool) -> None:
        existing: Optional[Dict[str, Any]] = self._fetch_member(member_id)
        if existing is None:
            raise ApiError(404, "Member not found")
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"name", "email"})
        if full and ("name" not in body or "email" not in body):
            raise ApiError(400, "'name' and 'email' are required")
        if not full and not body:
            raise ApiError(400, "At least one field must be provided")
        name: str = _require_non_empty_string(body["name"], "name") if "name" in body else existing["name"]
        email: str = _validate_email(body["email"]) if "email" in body else existing["email"]
        with self._db.lock:
            dup = self._db.conn.execute(
                "SELECT id FROM members WHERE email = ? AND id != ?", (email, member_id)
            ).fetchone()
            if dup is not None:
                raise ApiError(409, "A member with this email already exists")
            try:
                self._db.conn.execute(
                    "UPDATE members SET name = ?, email = ? WHERE id = ?",
                    (name, email, member_id),
                )
                self._db.conn.commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A member with this email already exists") from None
            row = self._db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(200, dict(row))

    def _delete_member(self, member_id: int) -> None:
        if self._fetch_member(member_id) is None:
            raise ApiError(404, "Member not found")
        with self._db.lock:
            open_row = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,),
            ).fetchone()
            if int(open_row["c"]) > 0:
                raise ApiError(409, "Cannot delete a member with open loans")
            self._db.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            self._db.conn.commit()
        self._send_no_content()

    # -- Loans ------------------------------------------------------------------
    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        page, page_size = self._parse_pagination(query)
        clauses: List[str] = []
        params: List[Any] = []
        if "member_id" in query:
            try:
                member_id: int = int(query["member_id"][0])
            except ValueError:
                raise ApiError(400, "'member_id' must be an integer") from None
            if member_id < 1:
                raise ApiError(400, "'member_id' must be >= 1")
            clauses.append("member_id = ?")
            params.append(member_id)
        if "book_id" in query:
            try:
                book_id: int = int(query["book_id"][0])
            except ValueError:
                raise ApiError(400, "'book_id' must be an integer") from None
            if book_id < 1:
                raise ApiError(400, "'book_id' must be >= 1")
            clauses.append("book_id = ?")
            params.append(book_id)
        if "status" in query:
            status: str = query["status"][0]
            if status not in ("open", "returned"):
                raise ApiError(400, "'status' must be 'open' or 'returned'")
            clauses.append("status = ?")
            params.append(status)
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db.lock:
            total_row = self._db.conn.execute(
                f"SELECT COUNT(*) AS c FROM loans{where}", tuple(params)
            ).fetchone()
            total: int = int(total_row["c"])
            offset: int = (page - 1) * page_size
            rows = self._db.conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
        self._send_json(
            200, self._paginate_response([dict(r) for r in rows], total, page, page_size)
        )

    def _create_loan(self) -> None:
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"book_id", "member_id"})
        if "book_id" not in body or "member_id" not in body:
            raise ApiError(400, "'book_id' and 'member_id' are required")
        if not _is_int(body["book_id"]) or int(body["book_id"]) < 1:
            raise ApiError(400, "'book_id' must be a positive integer")
        if not _is_int(body["member_id"]) or int(body["member_id"]) < 1:
            raise ApiError(400, "'member_id' must be a positive integer")
        book_id: int = int(body["book_id"])
        member_id: int = int(body["member_id"])
        book: Optional[Dict[str, Any]] = self._fetch_book(book_id)
        if book is None:
            raise ApiError(404, "Book not found")
        if self._fetch_member(member_id) is None:
            raise ApiError(404, "Member not found")
        with self._db.lock:
            open_member = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,),
            ).fetchone()
            if int(open_member["c"]) >= MAX_OPEN_LOANS:
                raise ApiError(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans")
            open_book = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'",
                (book_id,),
            ).fetchone()
            if int(open_book["c"]) >= int(book["copies"]):
                raise ApiError(409, "Book is not available")
            borrowed_at: str = _iso_now()
            due_date: str = _add_days_iso(borrowed_at, LOAN_DAYS)
            cursor = self._db.conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status) VALUES (?, ?, ?, ?, ?, ?)",
                (book_id, member_id, borrowed_at, due_date, None, "open"),
            )
            self._db.conn.commit()
            row = self._db.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (int(cursor.lastrowid),)
            ).fetchone()
        self._send_json(201, dict(row))

    def _get_loan(self, loan_id: int) -> None:
        loan: Optional[Dict[str, Any]] = self._fetch_loan(loan_id)
        if loan is None:
            raise ApiError(404, "Loan not found")
        self._send_json(200, loan)

    def _return_loan(self, loan_id: int) -> None:
        loan: Optional[Dict[str, Any]] = self._fetch_loan(loan_id)
        if loan is None:
            raise ApiError(404, "Loan not found")
        if loan["status"] != "open":
            raise ApiError(409, "Loan already returned")
        with self._db.lock:
            self._db.conn.execute(
                "UPDATE loans SET status = ?, returned_at = ? WHERE id = ?",
                ("returned", _iso_now(), loan_id),
            )
            self._db.conn.commit()
            row = self._db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(200, dict(row))

    def _update_loan(self, loan_id: int, full: bool) -> None:
        existing: Optional[Dict[str, Any]] = self._fetch_loan(loan_id)
        if existing is None:
            raise ApiError(404, "Loan not found")
        if existing["status"] != "open":
            raise ApiError(409, "Cannot update a returned loan")
        body: Dict[str, Any] = self._read_json_body()
        _check_unknown_fields(body, {"book_id", "member_id", "due_date"})
        if full and ("book_id" not in body or "member_id" not in body):
            raise ApiError(400, "'book_id' and 'member_id' are required")
        if not full and not body:
            raise ApiError(400, "At least one field must be provided")
        if "book_id" in body and (not _is_int(body["book_id"]) or int(body["book_id"]) < 1):
            raise ApiError(400, "'book_id' must be a positive integer")
        if "member_id" in body and (not _is_int(body["member_id"]) or int(body["member_id"]) < 1):
            raise ApiError(400, "'member_id' must be a positive integer")
        book_id: int = int(body["book_id"]) if "book_id" in body else int(existing["book_id"])
        member_id: int = int(body["member_id"]) if "member_id" in body else int(existing["member_id"])
        due_date: str = str(existing["due_date"])
        if "due_date" in body:
            parsed: datetime.datetime = _parse_iso_datetime(body["due_date"], "due_date")
            borrowed: datetime.datetime = datetime.datetime.fromisoformat(str(existing["borrowed_at"]))
            if parsed <= borrowed:
                raise ApiError(400, "'due_date' must be after 'borrowed_at'")
            due_date = parsed.isoformat()
        book: Optional[Dict[str, Any]] = self._fetch_book(book_id)
        if book is None:
            raise ApiError(404, "Book not found")
        if self._fetch_member(member_id) is None:
            raise ApiError(404, "Member not found")
        with self._db.lock:
            open_member = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open' AND id != ?",
                (member_id, loan_id),
            ).fetchone()
            if int(open_member["c"]) >= MAX_OPEN_LOANS:
                raise ApiError(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans")
            open_book = self._db.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open' AND id != ?",
                (book_id, loan_id),
            ).fetchone()
            if int(open_book["c"]) >= int(book["copies"]):
                raise ApiError(409, "Book is not available")
            self._db.conn.execute(
                "UPDATE loans SET book_id = ?, member_id = ?, due_date = ? WHERE id = ?",
                (book_id, member_id, due_date, loan_id),
            )
            self._db.conn.commit()
            row = self._db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(200, dict(row))

    def _delete_loan(self, loan_id: int) -> None:
        if self._fetch_loan(loan_id) is None:
            raise ApiError(404, "Loan not found")
        with self._db.lock:
            self._db.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self._db.conn.commit()
        self._send_no_content()


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """Create a server bound to host:port (port 0 selects a free port)."""
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryRequestHandler)
    server.db = Database(":memory:")  # type: ignore[attr-defined]
    return server


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server: ThreadingHTTPServer = create_server(host, port)
    print(f"Library API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


class LibraryApiTest(unittest.TestCase):
    """Integration tests starting the real HTTP server on a free port."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server: ThreadingHTTPServer = create_server("127.0.0.1", 0)
        cls.host: str = str(cls.server.server_address[0])
        cls.port: int = int(cls.server.server_address[1])
        cls.thread: threading.Thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True
        )
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        self.server.db.clear()  # type: ignore[attr-defined]

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        raw_body: Optional[str] = None,
    ) -> Tuple[int, Optional[Dict[str, Any]]]:
        headers: Dict[str, str] = {}
        data: Optional[bytes] = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif raw_body is not None:
            data = raw_body.encode("utf-8")
            headers["Content-Type"] = "application/json"
        conn: http.client.HTTPConnection = http.client.HTTPConnection(
            self.host, self.port, timeout=5
        )
        try:
            conn.request(method, path, body=data, headers=headers)
            resp: http.client.HTTPResponse = conn.getresponse()
            raw: bytes = resp.read()
            status: int = resp.status
        finally:
            conn.close()
        parsed: Optional[Dict[str, Any]] = None
        if raw:
            parsed = json.loads(raw.decode("utf-8"))
        return status, parsed

    def _create_book(self, title: str = "Title", author: str = "Author", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"title": title, "author": author}
        payload.update(kwargs)
        status, data = self._request("POST", "/api/books", payload)
        self.assertEqual(status, 201)
        assert data is not None
        return data

    def _create_member(self, name: str = "Alice", email: str = "alice@example.com") -> Dict[str, Any]:
        status, data = self._request("POST", "/api/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        assert data is not None
        return data

    def _borrow(self, book_id: int, member_id: int) -> Dict[str, Any]:
        status, data = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        assert data is not None
        return data

    # Root / routing
    def test_root(self) -> None:
        status, data = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("message", data or {})

    def test_unknown_route_404(self) -> None:
        status, data = self._request("GET", "/api/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", data or {})

    def test_method_not_allowed(self) -> None:
        status, data = self._request("DELETE", "/api/books")
        self.assertEqual(status, 405)
        self.assertIn("error", data or {})

    # Books
    def test_create_book(self) -> None:
        status, data = self._request(
            "POST", "/api/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "year": 1965, "copies": 2}
        )
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Dune")
        self.assertEqual(data["author"], "Frank Herbert")
        self.assertEqual(data["copies"], 2)
        self.assertIn("id", data or {})

    def test_create_book_validation(self) -> None:
        status, data = self._request("POST", "/api/books", {"author": "A"})
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})
        status, _ = self._request("POST", "/api/books", {"title": 123, "author": "A"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/books", {"title": "T", "author": "A", "copies": -1})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/books", {"title": "T", "author": "A", "unknown": 1})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status, data = self._request("POST", "/api/books", raw_body="{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data or {})

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="111")
        status, _ = self._request("POST", "/api/books", {"title": "Other", "author": "B", "isbn": "111"})
        self.assertEqual(status, 409)

    def test_get_book(self) -> None:
        book = self._create_book()
        status, data = self._request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], book["id"])
        status, _ = self._request("GET", "/api/books/99999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/api/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_paging_and_search(self) -> None:
        self._create_book("Dune", "Frank Herbert")
        self._create_book("Dune Messiah", "Frank Herbert")
        self._create_book("Foundation", "Isaac Asimov")
        status, data = self._request("GET", "/api/books")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["data"]), 3)
        status, data = self._request("GET", "/api/books?page=1&page_size=2")
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["total_pages"], 2)
        status, data = self._request("GET", "/api/books?page=2&page_size=2")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/books?q=Dune")
        self.assertEqual(data["total"], 2)
        status, data = self._request("GET", "/api/books?q=Asimov")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/api/books?title=Foundation")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/api/books?author=Herbert")
        self.assertEqual(data["total"], 2)
        status, _ = self._request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?page_size=999")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?page=abc")
        self.assertEqual(status, 400)

    def test_put_book(self) -> None:
        book = self._create_book()
        status, data = self._request(
            "PUT", f"/api/books/{book['id']}", {"title": "New", "author": "New Author", "copies": 3}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "New")
        self.assertEqual(data["copies"], 3)
        status, _ = self._request("PUT", f"/api/books/{book['id']}", {"title": "Only"})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", "/api/books/99999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)

    def test_patch_book(self) -> None:
        book = self._create_book(title="Old", author="Old Author")
        status, data = self._request("PATCH", f"/api/books/{book['id']}", {"author": "New Author"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Old")
        self.assertEqual(data["author"], "New Author")
        status, _ = self._request("PATCH", f"/api/books/{book['id']}", {})
        self.assertEqual(status, 400)
        status, _ = self._request("PATCH", "/api/books/99999", {"author": "X"})
        self.assertEqual(status, 404)

    def test_delete_book(self) -> None:
        book = self._create_book()
        status, _ = self._request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/api/books/99999")
        self.assertEqual(status, 404)

    # Members
    def test_create_member(self) -> None:
        status, data = self._request("POST", "/api/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(data["name"], "Bob")

    def test_create_member_validation_and_duplicate(self) -> None:
        status, _ = self._request("POST", "/api/members", {"name": "Bob", "email": "invalid"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)
        self._create_member(email="dup@example.com")
        status, _ = self._request("POST", "/api/members", {"name": "Other", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_and_list_members(self) -> None:
        m1 = self._create_member("Alice", "alice@example.com")
        self._create_member("Bob", "bob@example.com")
        status, data = self._request("GET", f"/api/members/{m1['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alice")
        status, _ = self._request("GET", "/api/members/99999")
        self.assertEqual(status, 404)
        status, data = self._request("GET", "/api/members")
        self.assertEqual(data["total"], 2)
        status, data = self._request("GET", "/api/members?q=Bob")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/api/members?page=1&page_size=1")
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["total_pages"], 2)

    def test_put_and_patch_member(self) -> None:
        member = self._create_member()
        status, data = self._request(
            "PUT", f"/api/members/{member['id']}", {"name": "Alice2", "email": "alice2@example.com"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alice2")
        status, _ = self._request("PUT", f"/api/members/{member['id']}", {"name": "X"})
        self.assertEqual(status, 400)
        status, data = self._request("PATCH", f"/api/members/{member['id']}", {"name": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Patched")
        self.assertEqual(data["email"], "alice2@example.com")
        status, _ = self._request("PATCH", "/api/members/99999", {"name": "X"})
        self.assertEqual(status, 404)
        status, _ = self._request("PUT", "/api/members/99999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)

    def test_delete_member(self) -> None:
        member = self._create_member()
        status, _ = self._request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("DELETE", "/api/members/99999")
        self.assertEqual(status, 404)

    # Loans
    def test_borrow_and_due_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        status, data = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(data["status"], "open")
        self.assertIsNone(data["returned_at"])
        borrowed: datetime.datetime = datetime.datetime.fromisoformat(data["borrowed_at"])
        due: datetime.datetime = datetime.datetime.fromisoformat(data["due_date"])
        self.assertEqual((due - borrowed).days, 14)

    def test_borrow_validation_and_not_found(self) -> None:
        book = self._create_book()
        member = self._create_member()
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/api/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)

    def test_borrow_limit_three(self) -> None:
        member = self._create_member()
        books = [self._create_book(f"B{i}", f"A{i}", copies=1) for i in range(4)]
        for book in books[:3]:
            self._borrow(book["id"], member["id"])
        status, data = self._request("POST", "/api/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data or {})

    def test_borrow_unavailable_book(self) -> None:
        book = self._create_book(copies=1)
        m1 = self._create_member("One", "one@example.com")
        m2 = self._create_member("Two", "two@example.com")
        self._borrow(book["id"], m1["id"])
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_return_loan(self) -> None:
        book = self._create_book(copies=1)
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, data = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "returned")
        self.assertIsNotNone(data["returned_at"])
        status, _ = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, _ = self._request("POST", "/api/loans/99999/return")
        self.assertEqual(status, 404)
        # After return, the book is available again.
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)

    def test_list_and_get_loans(self) -> None:
        book = self._create_book(copies=2)
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, data = self._request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan["id"])
        status, _ = self._request("GET", "/api/loans/99999")
        self.assertEqual(status, 404)
        status, data = self._request("GET", "/api/loans")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", f"/api/loans?member_id={member['id']}")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", f"/api/loans?book_id={book['id']}")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/api/loans?status=open")
        self.assertEqual(data["total"], 1)
        status, data = self._request("GET", "/api/loans?status=returned")
        self.assertEqual(data["total"], 0)
        status, _ = self._request("GET", "/api/loans?status=bad")
        self.assertEqual(status, 400)

    def test_put_and_patch_loan(self) -> None:
        b1 = self._create_book("B1", "A1", copies=2)
        b2 = self._create_book("B2", "A2", copies=2)
        m1 = self._create_member("M1", "m1@example.com")
        m2 = self._create_member("M2", "m2@example.com")
        loan = self._borrow(b1["id"], m1["id"])
        status, data = self._request("PATCH", f"/api/loans/{loan['id']}", {"member_id": m2["id"]})
        self.assertEqual(status, 200)
        self.assertEqual(data["member_id"], m2["id"])
        status, data = self._request(
            "PUT", f"/api/loans/{loan['id']}", {"book_id": b2["id"], "member_id": m1["id"]}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["book_id"], b2["id"])
        status, _ = self._request("PATCH", f"/api/loans/{loan['id']}", {})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", "/api/loans/99999", {"book_id": b1["id"], "member_id": m1["id"]})
        self.assertEqual(status, 404)
        status, _ = self._request("PATCH", "/api/loans/99999", {"book_id": b1["id"]})
        self.assertEqual(status, 404)
        # Returned loans cannot be updated.
        self._request("POST", f"/api/loans/{loan['id']}/return")
        status, _ = self._request("PATCH", f"/api/loans/{loan['id']}", {"member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_delete_loan(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/api/loans/99999")
        self.assertEqual(status, 404)

    def test_delete_book_or_member_with_open_loan_conflict(self) -> None:
        book = self._create_book()
        member = self._create_member()
        loan = self._borrow(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self._request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 409)
        self._request("POST", f"/api/loans/{loan['id']}/return")
        status, _ = self._request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 204)


if __name__ == "__main__":
    unittest.main(verbosity=2)
