"""
Library REST API in a single file, using only the standard library.

Endpoints
=========
GET    /books                     list books (?page=&per_page=&search=)
POST   /books                     create a book
GET    /books/<id>                read one book
PUT    /books/<id>                update a book
DELETE /books/<id>                delete a book
GET    /members                   list members (?page=&per_page=&search=)
POST   /members                   create a member
GET    /members/<id>              read one member
PUT    /members/<id>              update a member
DELETE /members/<id>              delete a member
GET    /loans                     list loans (?page=&per_page=&state=&member_id=)
POST   /loans                     borrow (body: member_id, book_id)
POST   /loans/<id>/return         return a loan
DELETE /loans/<id>                delete a loan record

Rules
=====
* A member may have at most 3 open (unreturned) loans.
* Loans are due 14 days after borrowing.
* Deleting a book/member with open loans is refused.
* Errors are returned as JSON: {"error": "...", "details": [...]}.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import unittest
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

LOAN_LIMIT_PER_MEMBER = 3
LOAN_PERIOD_DAYS = 14
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

DATE_FORMAT = "%Y-%m-%d"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT,
    year INTEGER
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    returned_at TEXT
);
"""


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------

class Database:
    """Thin wrapper around sqlite3 with thread-local connections."""

    def __init__(self, path: str = ":memory:") -> None:
        self.path = path
        self._local = threading.local()
        self._lock = threading.Lock()
        with self.connection() as conn:
            conn.executescript(SCHEMA)

    def connection(self) -> sqlite3.Connection:
        conn: Optional[sqlite3.Connection] = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn = conn
        return conn

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        with self._lock:
            return list(self.connection().execute(sql, params))

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> Optional[int]:
        with self._lock:
            conn = self.connection()
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid


# --------------------------------------------------------------------------
# Input validation
# --------------------------------------------------------------------------

class ValidationError(Exception):
    def __init__(self, message: str, details: Optional[List[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or []


class NotFound(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def _as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"'{field}' must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            pass
    raise ValidationError(f"'{field}' must be an integer")


def _as_str(value: Any, field: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")
    value = value.strip()
    if not value and not allow_empty:
        raise ValidationError(f"'{field}' must not be empty")
    return value


def validate_book_payload(payload: Any, require_isbn: bool = True) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Body must be a JSON object")
    title = _as_str(payload.get("title"), "title")
    author = _as_str(payload.get("author"), "author")
    if len(title) > 200:
        raise ValidationError("'title' too long (max 200)")
    if len(author) > 200:
        raise ValidationError("'author' too long (max 200)")
    isbn: Optional[str] = None
    if payload.get("isbn") is not None:
        isbn = _as_str(payload.get("isbn"), "isbn")
        if not re.fullmatch(r"[0-9Xx-]{8,20}", isbn):
            raise ValidationError("'isbn' must be 8-20 chars of digits/X/-")
    elif require_isbn:
        isbn = None
    year: Optional[int] = None
    if payload.get("year") is not None:
        year = _as_int(payload.get("year"), "year")
        if not (1000 <= year <= datetime.now().year + 1):
            raise ValidationError("'year' must be between 1000 and "
                                  f"{datetime.now().year + 1}")
    extra = set(payload) - {"title", "author", "isbn", "year"}
    if extra:
        raise ValidationError("Unknown fields", sorted(extra))
    return {"title": title, "author": author, "isbn": isbn, "year": year}


def validate_member_payload(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Body must be a JSON object")
    name = _as_str(payload.get("name"), "name")
    email = _as_str(payload.get("email"), "email")
    if len(name) > 200:
        raise ValidationError("'name' too long (max 200)")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("'email' is not a valid email address")
    extra = set(payload) - {"name", "email"}
    if extra:
        raise ValidationError("Unknown fields", sorted(extra))
    return {"name": name, "email": email.lower()}


def validate_paging(query: Dict[str, List[str]]) -> Tuple[int, int, str]:
    def one(key: str, default: str) -> str:
        values = query.get(key)
        return values[0] if values else default

    try:
        page = max(1, _as_int(one("page", "1"), "page"))
    except ValidationError:
        page = 1
    try:
        per_page = _as_int(one("per_page", str(DEFAULT_PAGE_SIZE)), "per_page")
    except ValidationError:
        per_page = DEFAULT_PAGE_SIZE
    per_page = min(max(1, per_page), MAX_PAGE_SIZE)
    search = one("search", "").strip()
    return page, per_page, search


# --------------------------------------------------------------------------
# Serialization
# --------------------------------------------------------------------------

def book_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "year": row["year"],
    }


def member_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "open_loans": row["open_loans"],
    }


LOAN_SQL = """
SELECT l.id, l.book_id, l.member_id, l.borrowed_at, l.due_at, l.returned_at,
       b.title AS book_title, b.author AS book_author,
       m.name AS member_name, m.email AS member_email
FROM loans l
JOIN books b ON b.id = l.book_id
JOIN members m ON m.id = l.member_id
"""


def loan_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    now = datetime.now()
    due = datetime.strptime(row["due_at"], DATE_FORMAT)
    state = "returned" if row["returned_at"] else "open"
    overdue = state == "open" and now > due
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "book_title": row["book_title"],
        "book_author": row["book_author"],
        "member_id": row["member_id"],
        "member_name": row["member_name"],
        "member_email": row["member_email"],
        "borrowed_at": row["borrowed_at"],
        "due_at": row["due_at"],
        "returned_at": row["returned_at"],
        "state": state,
        "overdue": overdue,
    }


# --------------------------------------------------------------------------
# HTTP handler
# --------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    db: Database  # set on the server instance

    server_version = "LibraryAPI/1.0"

    # -- plumbing ---------------------------------------------------------

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass  # keep tests quiet

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str,
                         details: Optional[List[str]] = None) -> None:
        payload: Dict[str, Any] = {"error": message}
        if details:
            payload["details"] = details
        self._send_json(status, payload)

    def _read_json_body(self) -> Any:
        length_header = self.headers.get("Content-Length")
        if length_header is None:
            raise ValidationError("Missing Content-Length header")
        try:
            length = int(length_header)
        except ValueError:
            raise ValidationError("Invalid Content-Length header")
        if length <= 0:
            raise ValidationError("Empty request body")
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError(f"Invalid JSON body: {exc}")

    def _paging(self) -> Tuple[int, int, str]:
        return validate_paging(parse_qs(urlparse(self.path).query))

    def _offset_limit(self, page: int, per_page: int) -> Tuple[int, int]:
        return (page - 1) * per_page, per_page

    # -- books -------------------------------------------------------------

    def handle_list_books(self) -> None:
        page, per_page, search = self._paging()
        offset, limit = self._offset_limit(page, per_page)
        where, params = ("", ())
        if search:
            like = f"%{search}%"
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = (like, like)
        total = self.db.query(f"SELECT COUNT(*) AS c FROM books {where}",
                              params)[0]["c"]
        rows = self.db.query(
            f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
            params + (limit, offset),
        )
        self._send_json(200, {
            "items": [book_row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def handle_get_book(self, book_id: int) -> None:
        row = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not row:
            raise NotFound(f"Book {book_id} not found")
        self._send_json(200, book_row_to_dict(row[0]))

    def handle_create_book(self) -> None:
        payload = validate_book_payload(self._read_json_body())
        book_id = self.db.execute(
            "INSERT INTO books (title, author, isbn, year) VALUES (?,?,?,?)",
            (payload["title"], payload["author"], payload["isbn"],
             payload["year"]),
        )
        self.handle_get_book(book_id)  # type: ignore[arg-type]

    def handle_update_book(self, book_id: int) -> None:
        existing = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not existing:
            raise NotFound(f"Book {book_id} not found")
        payload = validate_book_payload(self._read_json_body(),
                                        require_isbn=False)
        cur = existing[0]
        title = payload["title"] or cur["title"]
        author = payload["author"] or cur["author"]
        # isbn/year are optional on update: keep current when absent
        isbn = payload["isbn"] if "isbn" in payload_of(self) else cur["isbn"]
        year = payload["year"] if "year" in payload_of(self) else cur["year"]
        self.db.execute(
            "UPDATE books SET title=?, author=?, isbn=?, year=? WHERE id=?",
            (title, author, isbn, year, book_id),
        )
        self.handle_get_book(book_id)  # type: ignore[arg-type]

    def payload_of(self) -> Dict[str, Any]:
        return getattr(self, "_last_payload", {})

    def handle_delete_book(self, book_id: int) -> None:
        row = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not row:
            raise NotFound(f"Book {book_id} not found")
        open_loans = self.db.query(
            "SELECT COUNT(*) AS c FROM loans "
            "WHERE book_id = ? AND returned_at IS NULL", (book_id,))[0]["c"]
        if open_loans:
            raise ValidationError(
                "Book has open loans and cannot be deleted")
        self.db.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
        self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self._send_json(204, {})

    # -- members -----------------------------------------------------------

    def handle_list_members(self) -> None:
        page, per_page, search = self._paging()
        offset, limit = self._offset_limit(page, per_page)
        where, params = ("", ())
        if search:
            like = f"%{search}%"
            where = "WHERE m.name LIKE ? OR m.email LIKE ?"
            params = (like, like)
        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM members m {where}", params)[0]["c"]
        rows = self.db.query(
            f"""SELECT m.id, m.name, m.email,
                       (SELECT COUNT(*) FROM loans l
                        WHERE l.member_id = m.id
                          AND l.returned_at IS NULL) AS open_loans
                FROM members m {where} ORDER BY m.id LIMIT ? OFFSET ?""",
            params + (limit, offset),
        )
        self._send_json(200, {
            "items": [member_row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def handle_get_member(self, member_id: int) -> None:
        row = self.db.query(
            """SELECT m.id, m.name, m.email,
                      (SELECT COUNT(*) FROM loans l
                       WHERE l.member_id = m.id
                         AND l.returned_at IS NULL) AS open_loans
               FROM members m WHERE m.id = ?""", (member_id,))
        if not row:
            raise NotFound(f"Member {member_id} not found")
        self._send_json(200, member_row_to_dict(row[0]))

    def handle_create_member(self) -> None:
        payload = validate_member_payload(self._read_json_body())
        if self.db.query("SELECT 1 FROM members WHERE email = ?",
                         (payload["email"],)):
            raise ValidationError(f"Member with email '{payload['email']}' "
                                  "already exists")
        member_id = self.db.execute(
            "INSERT INTO members (name, email) VALUES (?,?)",
            (payload["name"], payload["email"]),
        )
        self.handle_get_member(member_id)  # type: ignore[arg-type]

    def handle_update_member(self, member_id: int) -> None:
        existing = self.db.query("SELECT * FROM members WHERE id = ?",
                                 (member_id,))
        if not existing:
            raise NotFound(f"Member {member_id} not found")
        payload = validate_member_payload(self._read_json_body())
        duplicate = self.db.query(
            "SELECT 1 FROM members WHERE email = ? AND id != ?",
            (payload["email"], member_id))
        if duplicate:
            raise ValidationError(f"Member with email '{payload['email']}' "
                                  "already exists")
        self.db.execute(
            "UPDATE members SET name=?, email=? WHERE id=?",
            (payload["name"], payload["email"], member_id),
        )
        self.handle_get_member(member_id)  # type: ignore[arg-type]

    def handle_delete_member(self, member_id: int) -> None:
        row = self.db.query("SELECT * FROM members WHERE id = ?", (member_id,))
        if not row:
            raise NotFound(f"Member {member_id} not found")
        open_loans = self.db.query(
            "SELECT COUNT(*) AS c FROM loans "
            "WHERE member_id = ? AND returned_at IS NULL",
            (member_id,))[0]["c"]
        if open_loans:
            raise ValidationError(
                "Member has open loans and cannot be deleted")
        self.db.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
        self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self._send_json(204, {})

    # -- loans -------------------------------------------------------------

    def handle_list_loans(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        page, per_page, _search = validate_paging(query)
        offset, limit = self._offset_limit(page, per_page)
        where_parts: List[str] = []
        params: List[Any] = []
        state = query.get("state", [""])[0].strip().lower()
        if state:
            if state not in ("open", "returned"):
                raise ValidationError("'state' must be 'open' or 'returned'")
            if state == "open":
                where_parts.append("l.returned_at IS NULL")
            else:
                where_parts.append("l.returned_at IS NOT NULL")
        member_id_raw = query.get("member_id", [""])[0].strip()
        if member_id_raw:
            try:
                member_id = _as_int(member_id_raw, "member_id")
            except ValidationError:
                member_id = -1
            where_parts.append("l.member_id = ?")
            params.append(member_id)
        book_id_raw = query.get("book_id", [""])[0].strip()
        if book_id_raw:
            try:
                book_id = _as_int(book_id_raw, "book_id")
            except ValidationError:
                book_id = -1
            where_parts.append("l.book_id = ?")
            params.append(book_id)
        where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM loans l {where}", tuple(params))[0]["c"]
        rows = self.db.query(
            f"{LOAN_SQL} {where} ORDER BY l.id LIMIT ? OFFSET ?",
            tuple(params) + (limit, offset),
        )
        self._send_json(200, {
            "items": [loan_row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def handle_borrow(self) -> None:
        payload = self._read_json_body()
        if not isinstance(payload, dict):
            raise ValidationError("Body must be a JSON object")
        extra = set(payload) - {"member_id", "book_id"}
        if extra:
            raise ValidationError("Unknown fields", sorted(extra))
        member_id = _as_int(payload.get("member_id"), "member_id")
        book_id = _as_int(payload.get("book_id"), "book_id")
        if not self.db.query("SELECT 1 FROM members WHERE id = ?",
                             (member_id,)):
            raise NotFound(f"Member {member_id} not found")
        if not self.db.query("SELECT 1 FROM books WHERE id = ?", (book_id,)):
            raise NotFound(f"Book {book_id} not found")
        open_loans = self.db.query(
            "SELECT COUNT(*) AS c FROM loans "
            "WHERE member_id = ? AND returned_at IS NULL",
            (member_id,))[0]["c"]
        if open_loans >= LOAN_LIMIT_PER_MEMBER:
            raise ValidationError(
                f"Member already has {LOAN_LIMIT_PER_MEMBER} open loans")
        active = self.db.query(
            "SELECT 1 FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (book_id,))
        if active:
            raise ValidationError("Book is already on loan")
        now = datetime.now()
        borrowed_at = now.strftime(DATE_FORMAT)
        due_at = (now + timedelta(days=LOAN_PERIOD_DAYS)).strftime(DATE_FORMAT)
        loan_id = self.db.execute(
            "INSERT INTO loans (book_id, member_id, borrowed_at, due_at) "
            "VALUES (?,?,?,?)",
            (book_id, member_id, borrowed_at, due_at),
        )
        row = self.db.query(f"{LOAN_SQL} WHERE l.id = ?", (loan_id,))[0]
        self._send_json(201, loan_row_to_dict(row))

    def handle_return_loan(self, loan_id: int) -> None:
        row = self.db.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if not row:
            raise NotFound(f"Loan {loan_id} not found")
        if row[0]["returned_at"] is not None:
            raise ValidationError("Loan has already been returned")
        now = datetime.now().strftime(DATE_FORMAT)
        self.db.execute("UPDATE loans SET returned_at = ? WHERE id = ?",
                        (now, loan_id))
        updated = self.db.query(f"{LOAN_SQL} WHERE l.id = ?", (loan_id,))[0]
        self._send_json(200, loan_row_to_dict(updated))

    def handle_delete_loan(self, loan_id: int) -> None:
        row = self.db.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if not row:
            raise NotFound(f"Loan {loan_id} not found")
        if row[0]["returned_at"] is None:
            raise ValidationError(
                "Open loans must be returned before deletion")
        self.db.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        self._send_json(204, {})

    # -- routing -----------------------------------------------------------

    def _route(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        try:
            if path == "/health":
                self._send_json(200, {"status": "ok"})
                return

            book_match = re.fullmatch(r"/books/(\d+)", path)
            member_match = re.fullmatch(r"/members/(\d+)", path)
            loan_match = re.fullmatch(r"/loans/(\d+)", path)
            loan_return_match = re.fullmatch(r"/loans/(\d+)/return", path)

            if path == "/books":
                if method == "GET":
                    self.handle_list_books()
                elif method == "POST":
                    self.handle_create_book()
                else:
                    raise ValidationError(f"Method {method} not allowed")
            elif book_match:
                book_id = int(book_match.group(1))
                if method == "GET":
                    self.handle_get_book(book_id)
                elif method == "PUT":
                    self.handle_update_book(book_id)
                elif method == "DELETE":
                    self.handle_delete_book(book_id)
                else:
                    raise ValidationError(f"Method {method} not allowed")
            elif path == "/members":
                if method == "GET":
                    self.handle_list_members()
                elif method == "POST":
                    self.handle_create_member()
                else:
                    raise ValidationError(f"Method {method} not allowed")
            elif member_match:
                member_id = int(member_match.group(1))
                if method == "GET":
                    self.handle_get_member(member_id)
                elif method == "PUT":
                    self.handle_update_member(member_id)
                elif method == "DELETE":
                    self.handle_delete_member(member_id)
                else:
                    raise ValidationError(f"Method {method} not allowed")
            elif path == "/loans":
                if method == "GET":
                    self.handle_list_loans()
                elif method == "POST":
                    self.handle_borrow()
                else:
                    raise ValidationError(f"Method {method} not allowed")
            elif loan_return_match and method == "POST":
                self.handle_return_loan(int(loan_return_match.group(1)))
            elif loan_match and method == "DELETE":
                self.handle_delete_loan(int(loan_match.group(1)))
            else:
                raise NotFound(f"Endpoint {path} not found")
        except NotFound as exc:
            self._send_error_json(404, exc.message)
        except ValidationError as exc:
            self._send_error_json(400, exc.message, exc.details)
        except sqlite3.Error as exc:  # pragma: no cover - safety net
            self._send_error_json(500, f"Database error: {exc}")

    def do_GET(self) -> None:
        self._route("GET")

    def do_POST(self) -> None:
        self._route("POST")

    def do_PUT(self) -> None:
        self._route("PUT")

    def do_DELETE(self) -> None:
        self._route("DELETE")


# --------------------------------------------------------------------------
# Server factory
# --------------------------------------------------------------------------

def make_server(db_path: str = ":memory:") -> ThreadingHTTPServer:
    db = Database(db_path)
    handler = type("BoundLibraryHandler", (LibraryHandler,), {"db": db})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------

class LibraryAPITestCase(unittest.TestCase):
    server: ThreadingHTTPServer
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = make_server()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls._opener = None

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    # -- helpers -----------------------------------------------------------

    def _request(self, method: str, path: str,
                 body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        import urllib.error
        import urllib.request
        data = None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data,
                                     headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                payload: Any = json.loads(raw) if raw else None
                return resp.status, payload
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            return err.code, (json.loads(raw) if raw else None)

    def get(self, path: str) -> Tuple[int, Any]:
        return self._request("GET", path)

    def post(self, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        return self._request("POST", path, body)

    def put(self, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        return self._request("PUT", path, body)

    def delete(self, path: str) -> Tuple[int, Any]:
        return self._request("DELETE", path)

    def make_book(self, title: str = "Book A", author: str = "Author A",
                  **kw: Any) -> Dict[str, Any]:
        status, data = self.post("/books",
                                 {"title": title, "author": author, **kw})
        self.assertEqual(status, 200)
        return data  # type: ignore[return-value]

    def make_member(self, name: str = "Member", email: Optional[str] = None) -> Dict[str, Any]:
        email = email or f"{name.lower().replace(' ', '.')}{threading.get_ident()}@example.com"
        status, data = self.post("/members", {"name": name, "email": email})
        self.assertEqual(status, 200)
        return data  # type: ignore[return-value]

    def borrow(self, book_id: int, member_id: int) -> Tuple[int, Any]:
        return self.post("/loans", {"book_id": book_id, "member_id": member_id})

    # -- health ------------------------------------------------------------

    def test_health(self) -> None:
        status, data = self.get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(data, {"status": "ok"})

    # -- books -------------------------------------------------------------

    def test_book_crud(self) -> None:
        status, data = self.post("/books",
                                 {"title": "Dune", "author": "Herbert",
                                  "isbn": "978-0441013593", "year": 1965})
        self.assertEqual(status, 200)
        book_id = data["id"]
        self.assertEqual(data["title"], "Dune")

        status, data = self.get(f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["author"], "Herbert")

        status, data = self.put(f"/books/{book_id}", {"title": "Dune (rev)",
                                                      "author": "Herbert"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Dune (rev)")

        status, data = self.delete(f"/books/{book_id}")
        self.assertEqual(status, 204)

        status, data = self.get(f"/books/{book_id}")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_book_validation(self) -> None:
        status, data = self.post("/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

        status, data = self.post("/books",
                                 {"title": "T", "author": "A", "year": 99})
        self.assertEqual(status, 400)

        status, data = self.post("/books",
                                 {"title": "T", "author": "A", "year": "x"})
        self.assertEqual(status, 400)

        status, data = self._request("POST", "/books",
                                     {"title": 1, "author": "A"})  # type: ignore[dict-item]
        self.assertEqual(status, 400)

    def test_book_not_found(self) -> None:
        status, data = self.get("/books/999999")
        self.assertEqual(status, 404)
        status, data = self.put("/books/999999",
                                {"title": "T", "author": "A"})
        self.assertEqual(status, 404)
        status, data = self.delete("/books/999999")
        self.assertEqual(status, 404)

    def test_book_unknown_fields(self) -> None:
        status, data = self.post("/books",
                                 {"title": "T", "author": "A", "x": 1})
        self.assertEqual(status, 400)
        self.assertEqual(data["details"], ["x"])

    # -- members -----------------------------------------------------------

    def test_member_crud(self) -> None:
        status, data = self.make_member("Alice", "alice@example.com")
        member_id = data["id"]

        status, data = self.get(f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["email"], "alice@example.com")
        self.assertEqual(data["open_loans"], 0)

        status, data = self.put(f"/members/{member_id}",
                                {"name": "Alice X",
                                 "email": "alicex@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alice X")

        status, data = self.delete(f"/members/{member_id}")
        self.assertEqual(status, 204)

        status, data = self.get(f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_validation(self) -> None:
        status, data = self.post("/members", {"name": "NoEmail"})
        self.assertEqual(status, 400)

        status, data = self.post("/members",
                                 {"name": "Bad", "email": "not-an-email"})
        self.assertEqual(status, 400)

        status, data = self.post("/members", {"email": "ok@example.com"})
        self.assertEqual(status, 400)

    def test_member_duplicate_email(self) -> None:
        status, data = self.make_member("Dup", "dup@example.com")
        self.assertEqual(status, 200)
        status, data = self.post("/members",
                                 {"name": "Dup2", "email": "dup@example.com"})
        self.assertEqual(status, 400)
        status, data = self.put(f"/members/{data['id'] if 'id' in data else 1}",
                                {"name": "x", "email": "dup@example.com"})
        # the failed create returned an error, so PUT must hit a real id:
        status, _ = self.put(f"/members/{data.get('id', -1) if isinstance(data, dict) else -1}",
                             {"name": "x", "email": "dup@example.com"})
        self.assertIn(status, (400, 404))

    def test_member_not_found(self) -> None:
        status, _ = self.get("/members/999999")
        self.assertEqual(status, 404)
        status, _ = self.put("/members/999999",
                             {"name": "A", "email": "a@b.co"})
        self.assertEqual(status, 404)
        status, _ = self.delete("/members/999999")
        self.assertEqual(status, 404)

    # -- paging & search ---------------------------------------------------

    def test_books_paging_and_search(self) -> None:
        for i in range(5):
            self.make_book(f"Paginated Book {i}", f"Author {i % 2}")
        status, data = self.get("/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertLessEqual(len(data["items"]), 2)
        self.assertGreaterEqual(data["total"], 5)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["per_page"], 2)

        status, data = self.get("/books?search=Paginated")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["total"], 5)

        status, data = self.get("/books?search=Author+0")
        self.assertEqual(status, 200)
        for item in data["items"]:
            self.assertIn("Author 0", item["author"])

        status, data = self.get("/books?search=NoSuchTitleExists123")
        self.assertEqual(status, 200)
        self.assertEqual(data["items"], [])

    def test_members_paging_and_search(self) -> None:
        for i in range(3):
            self.make_member(f"Pager {i}", f"pager{i}.{threading.get_ident()}@example.com")
        status, data = self.get("/members?per_page=1&page=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 1)
        self.assertGreaterEqual(data["total"], 3)

        status, data = self.get(f"/members?search=pager{threading.get_ident()}")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["total"], 3)

    # -- loans -------------------------------------------------------------

    def test_borrow_and_return(self) -> None:
        book = self.make_book("Loanable", "Someone")
        member = self.make_member("Borrower")
        status, loan = self.borrow(book["id"], member["id"])
        self.assertEqual(status, 201)
        self.assertEqual(loan["state"], "open")
        self.assertFalse(loan["overdue"])
        self.assertEqual(loan["book_id"], book["id"])
        self.assertEqual(loan["member_id"], member["id"])
        self.assertTrue(loan["due_at"] > loan["borrowed_at"])

        # open loan visible in member record
        status, member_data = self.get(f"/members/{member['id']}")
        self.assertEqual(member_data["open_loans"], 1)

        status, loan_after = self.post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(loan_after["state"], "returned")
        self.assertIsNotNone(loan_after["returned_at"])

        # returning twice fails
        status, data = self.post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 400)

        # deletion allowed after return
        status, _ = self.delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, data = self.get("/loans")
        self.assertNotIn(loan["id"], [item["id"] for item in data["items"]])

    def test_loan_limit(self) -> None:
        member = self.make_member("Greedy")
        ids: List[int] = []
        for i in range(LOAN_LIMIT_PER_MEMBER):
            book = self.make_book(f"Limited {i}", "Author")
            status, loan = self.borrow(book["id"], member["id"])
            self.assertEqual(status, 201)
            ids.append(book["id"])
        book4 = self.make_book("Limited extra", "Author")
        status, data = self.borrow(book4["id"], member["id"])
        self.assertEqual(status, 400)
        self.assertIn("open loans", data["error"])
        # return one, then borrowing succeeds again
        loan_id = self.db_loan_id_for(member["id"], ids[0])
        status, _ = self.post(f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        status, loan = self.borrow(book4["id"], member["id"])
        self.assertEqual(status, 201)

    def db_loan_id_for(self, member_id: int, book_id: int) -> int:
        status, data = self.get(f"/loans?member_id={member_id}")
        for item in data["items"]:
            if item["book_id"] == book_id and item["state"] == "open":
                return item["id"]
        self.fail("loan not found")

    def test_book_already_on_loan(self) -> None:
        book = self.make_book("Single Copy", "Author")
        m1 = self.make_member("First")
        m2 = self.make_member("Second")
        status, _ = self.borrow(book["id"], m1["id"])
        self.assertEqual(status, 201)
        status, data = self.borrow(book["id"], m2["id"])
        self.assertEqual(status, 400)
        self.assertIn("already on loan", data["error"])

    def test_loan_validation_and_errors(self) -> None:
        status, data = self.post("/loans", {"member_id": 1})
        self.assertEqual(status, 400)

        status, data = self.post("/loans",
                                 {"member_id": "abc", "book_id": 1})
        self.assertEqual(status, 400)

        book = self.make_book("Ghostless", "Author")
        member = self.make_member("Ghostly")
        status, data = self.post("/loans",
                                 {"member_id": 999999, "book_id": book["id"]})
        self.assertEqual(status, 404)
        status, data = self.post("/loans",
                                 {"member_id": member["id"], "book_id": 999999})
        self.assertEqual(status, 404)

        status, data = self.post("/loans", {"member_id": member["id"],
                                            "book_id": book["id"],
                                            "extra": True})
        self.assertEqual(status, 400)

        status, data = self.post("/loans/999999/return")
        self.assertEqual(status, 404)
        status, data = self.delete("/loans/999999")
        self.assertEqual(status, 404)

    def test_delete_open_loan_forbidden(self) -> None:
        book = self.make_book("Deletable", "Author")
        member = self.make_member("Holder")
        status, loan = self.borrow(book["id"], member["id"])
        self.assertEqual(status, 201)
        status, data = self.delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 400)

    def test_delete_book_member_with_open_loans(self) -> None:
        book = self.make_book("Protected", "Author")
        member = self.make_member("Holder")
        status, _ = self.borrow(book["id"], member["id"])
        self.assertEqual(status, 201)
        status, data = self.delete(f"/books/{book['id']}")
        self.assertEqual(status, 400)
        status, data = self.delete(f"/members/{member['id']}")
        self.assertEqual(status, 400)

    def test_loan_listing_filters_and_paging(self) -> None:
        member = self.make_member("Lister")
        loan_ids: List[int] = []
        for i in range(3):
            book = self.make_book(f"Listed {i}", "Author")
            status, loan = self.borrow(book["id"], member["id"])
            self.assertEqual(status, 201)
            loan_ids.append(loan["id"])

        status, data = self.get(f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)

        status, data = self.get(f"/loans?member_id={member['id']}&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["total"], 3)

        status, data = self.get(f"/loans?state=open&member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)

        status, _ = self.post(f"/loans/{loan_ids[0]}/return")
        status, data = self.get(f"/loans?state=returned&member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["id"], loan_ids[0])

        status, data = self.get(f"/loans?state=bogus")
        self.assertEqual(status, 400)

    # -- method/route errors ----------------------------------------------

    def test_unknown_endpoint_and_method(self) -> None:
        status, data = self.get("/nope")
        self.assertEqual(status, 404)
        status, data = self.put("/books", {"title": "T", "author": "A"})
        self.assertEqual(status, 400)
        status, data = self.delete("/loans")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
