import json
import re
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse, unquote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

_db_lock: threading.Lock = threading.Lock()
_conn: Optional[sqlite3.Connection] = None


def init_db(db_path: str = ":memory:") -> sqlite3.Connection:
    """Create / initialise the SQLite database and return a connection."""
    global _conn
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    with _db_lock:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT,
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
                book_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                loan_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_date TEXT,
                status TEXT NOT NULL DEFAULT 'borrowed',
                FOREIGN KEY (book_id) REFERENCES books(id),
                FOREIGN KEY (member_id) REFERENCES members(id)
            );
            """
        )
        conn.commit()
    _conn = conn
    return conn


def get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = init_db()
    return _conn


def reset_db() -> None:
    """Delete all rows (used by tests)."""
    conn = get_conn()
    with _db_lock:
        conn.execute("DELETE FROM loans")
        conn.execute("DELETE FROM books")
        conn.execute("DELETE FROM members")
        conn.commit()


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(value: Any) -> bool:
    return isinstance(value, str) and bool(EMAIL_RE.match(value.strip()))


def parse_iso_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except (ValueError, TypeError):
        return None


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    """Return (page, per_page) or raise ValueError with message."""
    page_raw: str = query.get("page", ["1"])[0]
    per_page_raw: str = query.get("per_page", ["20"])[0]
    try:
        page: int = int(page_raw)
        per_page: int = int(per_page_raw)
    except (ValueError, TypeError):
        raise ValueError("page and per_page must be integers")
    if page < 1:
        raise ValueError("page must be >= 1")
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100")
    return page, per_page


def paginate_response(
    rows: List[Dict[str, Any]], total: int, page: int, per_page: int
) -> Dict[str, Any]:
    total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
    return {
        "items": rows,
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
    }


def validate_string(value: Any, field: str, allow_empty: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return f"{field} must be a string"
    if not allow_empty and not value.strip():
        return f"{field} must not be empty"
    return None


def validate_int(value: Any, field: str, min_value: Optional[int] = None,
                 max_value: Optional[int] = None) -> Optional[str]:
    if isinstance(value, bool) or not isinstance(value, int):
        return f"{field} must be an integer"
    if min_value is not None and value < min_value:
        return f"{field} must be >= {min_value}"
    if max_value is not None and value > max_value:
        return f"{field} must be <= {max_value}"
    return None


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    # -- low-level helpers --------------------------------------------------
    def send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def read_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length: int = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return None, "Request body is required and must be valid JSON"
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    # -- routing ------------------------------------------------------------
    def _route(self) -> Tuple[List[str], Dict[str, List[str]]]:
        parsed = urlparse(self.path)
        parts: List[str] = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        query: Dict[str, List[str]] = parse_qs(parsed.query)
        return parts, query

    def _is_int_id(self, value: str) -> bool:
        try:
            int(value)
            return True
        except ValueError:
            return False

    # -- entry points -------------------------------------------------------
    def do_GET(self) -> None:
        try:
            self._handle_get()
        except Exception as exc:  # pragma: no cover - safety net
            self.send_error_json(500, f"Internal server error: {exc}")

    def do_POST(self) -> None:
        try:
            self._handle_post()
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, f"Internal server error: {exc}")

    def do_PUT(self) -> None:
        try:
            self._handle_put()
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, f"Internal server error: {exc}")

    def do_PATCH(self) -> None:
        try:
            self._handle_patch()
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, f"Internal server error: {exc}")

    def do_DELETE(self) -> None:
        try:
            self._handle_delete()
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, f"Internal server error: {exc}")

    # -- GET ----------------------------------------------------------------
    def _handle_get(self) -> None:
        parts, query = self._route()
        if not parts:
            self.send_error_json(404, "Not found")
            return
        resource: str = parts[0]
        if resource == "books":
            if len(parts) == 1:
                self._list_books(query)
            elif len(parts) == 2:
                self._get_book(parts[1])
            else:
                self.send_error_json(404, "Not found")
        elif resource == "members":
            if len(parts) == 1:
                self._list_members(query)
            elif len(parts) == 2:
                self._get_member(parts[1])
            else:
                self.send_error_json(404, "Not found")
        elif resource == "loans":
            if len(parts) == 1:
                self._list_loans(query)
            elif len(parts) == 2:
                self._get_loan(parts[1])
            else:
                self.send_error_json(404, "Not found")
        else:
            self.send_error_json(404, "Not found")

    # -- POST ---------------------------------------------------------------
    def _handle_post(self) -> None:
        parts, _query = self._route()
        if not parts:
            self.send_error_json(404, "Not found")
            return
        if parts[0] == "books" and len(parts) == 1:
            self._create_book()
        elif parts[0] == "members" and len(parts) == 1:
            self._create_member()
        elif parts[0] == "loans" and len(parts) == 1:
            self._create_loan()
        elif parts[0] == "loans" and len(parts) == 3 and parts[2] == "return":
            self._return_loan(parts[1])
        else:
            self.send_error_json(404, "Not found")

    # -- PUT / PATCH ---------------------------------------------------------
    def _handle_put(self) -> None:
        parts, _ = self._route()
        if len(parts) != 2:
            self.send_error_json(404, "Not found")
            return
        if parts[0] == "books":
            self._update_book(parts[1], partial=False)
        elif parts[0] == "members":
            self._update_member(parts[1], partial=False)
        elif parts[0] == "loans":
            self._update_loan(parts[1], partial=False)
        else:
            self.send_error_json(404, "Not found")

    def _handle_patch(self) -> None:
        parts, _ = self._route()
        if len(parts) != 2:
            self.send_error_json(404, "Not found")
            return
        if parts[0] == "books":
            self._update_book(parts[1], partial=True)
        elif parts[0] == "members":
            self._update_member(parts[1], partial=True)
        elif parts[0] == "loans":
            self._update_loan(parts[1], partial=True)
        else:
            self.send_error_json(404, "Not found")

    # -- DELETE --------------------------------------------------------------
    def _handle_delete(self) -> None:
        parts, _ = self._route()
        if len(parts) != 2:
            self.send_error_json(404, "Not found")
            return
        if parts[0] == "books":
            self._delete_book(parts[1])
        elif parts[0] == "members":
            self._delete_member(parts[1])
        elif parts[0] == "loans":
            self._delete_loan(parts[1])
        else:
            self.send_error_json(404, "Not found")

    # -- Books ---------------------------------------------------------------
    def _list_books(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        q: str = query.get("q", [""])[0].strip()
        title_q: str = query.get("title", [""])[0].strip()
        author_q: str = query.get("author", [""])[0].strip()
        where: List[str] = []
        params: List[Any] = []
        if q:
            where.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        if title_q:
            where.append("title LIKE ?")
            params.append(f"%{title_q}%")
        if author_q:
            where.append("author LIKE ?")
            params.append(f"%{author_q}%")
        clause: str = f" WHERE {' AND '.join(where)}" if where else ""
        conn = get_conn()
        with _db_lock:
            total_row = conn.execute(f"SELECT COUNT(*) AS c FROM books{clause}", params).fetchone()
            total: int = int(total_row["c"])
            offset: int = (page - 1) * per_page
            rows = conn.execute(
                f"SELECT * FROM books{clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()
        self.send_json(200, paginate_response([row_to_dict(r) for r in rows], total, page, per_page))

    def _get_book(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (int(id_raw),)).fetchone()
        if row is None:
            self.send_error_json(404, "Book not found")
            return
        self.send_json(200, row_to_dict(row))

    def _create_book(self) -> None:
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if "title" not in data or "author" not in data:
            self.send_error_json(400, "title and author are required")
            return
        for field in ("title", "author"):
            msg = validate_string(data[field], field)
            if msg:
                self.send_error_json(400, msg)
                return
        isbn: Optional[str] = data.get("isbn")
        if isbn is not None:
            msg = validate_string(isbn, "isbn", allow_empty=True)
            if msg:
                self.send_error_json(400, msg)
                return
            if isinstance(isbn, str) and not isbn.strip():
                isbn = None
        year: Optional[int] = data.get("published_year")
        if year is not None:
            msg = validate_int(year, "published_year", min_value=0, max_value=9999)
            if msg:
                self.send_error_json(400, msg)
                return
        conn = get_conn()
        with _db_lock:
            cur = conn.execute(
                "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                (data["title"].strip(), data["author"].strip(), isbn, year),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def _update_book(self, id_raw: str, partial: bool) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if not partial and ("title" not in data or "author" not in data):
            self.send_error_json(400, "title and author are required")
            return
        if partial and not data:
            self.send_error_json(400, "No fields to update")
            return
        for field in ("title", "author"):
            if field in data:
                msg = validate_string(data[field], field)
                if msg:
                    self.send_error_json(400, msg)
                    return
        if "isbn" in data and data["isbn"] is not None:
            msg = validate_string(data["isbn"], "isbn", allow_empty=True)
            if msg:
                self.send_error_json(400, msg)
                return
        if "published_year" in data and data["published_year"] is not None:
            msg = validate_int(data["published_year"], "published_year", min_value=0, max_value=9999)
            if msg:
                self.send_error_json(400, msg)
                return
        conn = get_conn()
        with _db_lock:
            existing = conn.execute("SELECT * FROM books WHERE id = ?", (int(id_raw),)).fetchone()
            if existing is None:
                self.send_error_json(404, "Book not found")
                return
            current = row_to_dict(existing)
            updated: Dict[str, Any] = dict(current)
            for field in ("title", "author", "isbn", "published_year"):
                if field in data:
                    val = data[field]
                    if isinstance(val, str) and field in ("title", "author"):
                        val = val.strip()
                    if field == "isbn" and isinstance(val, str) and not val.strip():
                        val = None
                    updated[field] = val
            conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ? WHERE id = ?",
                (updated["title"], updated["author"], updated["isbn"], updated["published_year"], int(id_raw)),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (int(id_raw),)).fetchone()
        self.send_json(200, row_to_dict(row))

    def _delete_book(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            if conn.execute("SELECT 1 FROM books WHERE id = ?", (int(id_raw),)).fetchone() is None:
                self.send_error_json(404, "Book not found")
                return
            open_loans = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'borrowed'",
                (int(id_raw),),
            ).fetchone()["c"]
            if open_loans > 0:
                self.send_error_json(409, "Book has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (int(id_raw),))
            conn.commit()
        self.send_no_content()

    # -- Members -------------------------------------------------------------
    def _list_members(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        q: str = query.get("q", [""])[0].strip()
        name_q: str = query.get("name", [""])[0].strip()
        email_q: str = query.get("email", [""])[0].strip()
        where: List[str] = []
        params: List[Any] = []
        if q:
            where.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        if name_q:
            where.append("name LIKE ?")
            params.append(f"%{name_q}%")
        if email_q:
            where.append("email LIKE ?")
            params.append(f"%{email_q}%")
        clause: str = f" WHERE {' AND '.join(where)}" if where else ""
        conn = get_conn()
        with _db_lock:
            total: int = int(conn.execute(f"SELECT COUNT(*) AS c FROM members{clause}", params).fetchone()["c"])
            rows = conn.execute(
                f"SELECT * FROM members{clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        self.send_json(200, paginate_response([row_to_dict(r) for r in rows], total, page, per_page))

    def _get_member(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (int(id_raw),)).fetchone()
        if row is None:
            self.send_error_json(404, "Member not found")
            return
        self.send_json(200, row_to_dict(row))

    def _create_member(self) -> None:
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if "name" not in data or "email" not in data:
            self.send_error_json(400, "name and email are required")
            return
        msg = validate_string(data["name"], "name")
        if msg:
            self.send_error_json(400, msg)
            return
        if not is_valid_email(data["email"]):
            self.send_error_json(400, "email must be a valid email address")
            return
        phone: Optional[str] = data.get("phone")
        if phone is not None:
            msg = validate_string(phone, "phone", allow_empty=True)
            if msg:
                self.send_error_json(400, msg)
                return
            if isinstance(phone, str) and not phone.strip():
                phone = None
        conn = get_conn()
        with _db_lock:
            try:
                cur = conn.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (data["name"].strip(), data["email"].strip(), phone),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Email already exists")
                return
            row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def _update_member(self, id_raw: str, partial: bool) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if not partial and ("name" not in data or "email" not in data):
            self.send_error_json(400, "name and email are required")
            return
        if partial and not data:
            self.send_error_json(400, "No fields to update")
            return
        if "name" in data:
            msg = validate_string(data["name"], "name")
            if msg:
                self.send_error_json(400, msg)
                return
        if "email" in data and not is_valid_email(data["email"]):
            self.send_error_json(400, "email must be a valid email address")
            return
        if "phone" in data and data["phone"] is not None:
            msg = validate_string(data["phone"], "phone", allow_empty=True)
            if msg:
                self.send_error_json(400, msg)
                return
        conn = get_conn()
        with _db_lock:
            existing = conn.execute("SELECT * FROM members WHERE id = ?", (int(id_raw),)).fetchone()
            if existing is None:
                self.send_error_json(404, "Member not found")
                return
            current = row_to_dict(existing)
            updated: Dict[str, Any] = dict(current)
            for field in ("name", "email", "phone"):
                if field in data:
                    val = data[field]
                    if isinstance(val, str):
                        val = val.strip()
                        if field == "phone" and not val:
                            val = None
                    updated[field] = val
            try:
                conn.execute(
                    "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                    (updated["name"], updated["email"], updated["phone"], int(id_raw)),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Email already exists")
                return
            row = conn.execute("SELECT * FROM members WHERE id = ?", (int(id_raw),)).fetchone()
        self.send_json(200, row_to_dict(row))

    def _delete_member(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            if conn.execute("SELECT 1 FROM members WHERE id = ?", (int(id_raw),)).fetchone() is None:
                self.send_error_json(404, "Member not found")
                return
            open_loans = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed'",
                (int(id_raw),),
            ).fetchone()["c"]
            if open_loans > 0:
                self.send_error_json(409, "Member has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (int(id_raw),))
            conn.commit()
        self.send_no_content()

    # -- Loans ---------------------------------------------------------------
    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self.send_error_json(400, str(exc))
            return
        where: List[str] = []
        params: List[Any] = []
        if "member_id" in query:
            try:
                params.append(int(query["member_id"][0]))
            except ValueError:
                self.send_error_json(400, "member_id must be an integer")
                return
            where.append("member_id = ?")
        if "book_id" in query:
            try:
                params.append(int(query["book_id"][0]))
            except ValueError:
                self.send_error_json(400, "book_id must be an integer")
                return
            where.append("book_id = ?")
        if "status" in query:
            status_val: str = query["status"][0].strip()
            if status_val not in ("borrowed", "returned"):
                self.send_error_json(400, "status must be 'borrowed' or 'returned'")
                return
            where.append("status = ?")
            params.append(status_val)
        clause: str = f" WHERE {' AND '.join(where)}" if where else ""
        conn = get_conn()
        with _db_lock:
            total: int = int(conn.execute(f"SELECT COUNT(*) AS c FROM loans{clause}", params).fetchone()["c"])
            rows = conn.execute(
                f"SELECT * FROM loans{clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        self.send_json(200, paginate_response([row_to_dict(r) for r in rows], total, page, per_page))

    def _get_loan(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (int(id_raw),)).fetchone()
        if row is None:
            self.send_error_json(404, "Loan not found")
            return
        self.send_json(200, row_to_dict(row))

    def _create_loan(self) -> None:
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if "book_id" not in data or "member_id" not in data:
            self.send_error_json(400, "book_id and member_id are required")
            return
        for field in ("book_id", "member_id"):
            msg = validate_int(data[field], field, min_value=1)
            if msg:
                self.send_error_json(400, msg)
                return
        loan_date_obj: date = date.today()
        if "loan_date" in data and data["loan_date"] is not None:
            parsed = parse_iso_date(data["loan_date"])
            if parsed is None:
                self.send_error_json(400, "loan_date must be a valid ISO date (YYYY-MM-DD)")
                return
            loan_date_obj = parsed
        due_date_obj: date
        if "due_date" in data and data["due_date"] is not None:
            parsed_due = parse_iso_date(data["due_date"])
            if parsed_due is None:
                self.send_error_json(400, "due_date must be a valid ISO date (YYYY-MM-DD)")
                return
            if parsed_due <= loan_date_obj:
                self.send_error_json(400, "due_date must be after loan_date")
                return
            due_date_obj = parsed_due
        else:
            due_date_obj = loan_date_obj + timedelta(days=14)

        conn = get_conn()
        with _db_lock:
            if conn.execute("SELECT 1 FROM books WHERE id = ?", (data["book_id"],)).fetchone() is None:
                self.send_error_json(404, "Book not found")
                return
            if conn.execute("SELECT 1 FROM members WHERE id = ?", (data["member_id"],)).fetchone() is None:
                self.send_error_json(404, "Member not found")
                return
            book_open = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'borrowed'",
                (data["book_id"],),
            ).fetchone()["c"]
            if book_open > 0:
                self.send_error_json(409, "Book is already borrowed")
                return
            member_open = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed'",
                (data["member_id"],),
            ).fetchone()["c"]
            if member_open >= 3:
                self.send_error_json(409, "Member has reached the limit of 3 open loans")
                return
            cur = conn.execute(
                "INSERT INTO loans (book_id, member_id, loan_date, due_date, status) VALUES (?, ?, ?, ?, 'borrowed')",
                (data["book_id"], data["member_id"], loan_date_obj.isoformat(), due_date_obj.isoformat()),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def _update_loan(self, id_raw: str, partial: bool) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        data, err = self.read_json_body()
        if err or data is None:
            self.send_error_json(400, err or "Invalid body")
            return
        if partial and not data:
            self.send_error_json(400, "No fields to update")
            return
        if "book_id" in data:
            msg = validate_int(data["book_id"], "book_id", min_value=1)
            if msg:
                self.send_error_json(400, msg)
                return
        if "member_id" in data:
            msg = validate_int(data["member_id"], "member_id", min_value=1)
            if msg:
                self.send_error_json(400, msg)
                return
        if "due_date" in data and data["due_date"] is not None and parse_iso_date(data["due_date"]) is None:
            self.send_error_json(400, "due_date must be a valid ISO date (YYYY-MM-DD)")
            return
        if "loan_date" in data and data["loan_date"] is not None and parse_iso_date(data["loan_date"]) is None:
            self.send_error_json(400, "loan_date must be a valid ISO date (YYYY-MM-DD)")
            return
        conn = get_conn()
        with _db_lock:
            existing = conn.execute("SELECT * FROM loans WHERE id = ?", (int(id_raw),)).fetchone()
            if existing is None:
                self.send_error_json(404, "Loan not found")
                return
            current = row_to_dict(existing)
            if current["status"] == "returned":
                self.send_error_json(409, "Cannot update a returned loan")
                return
            new_book = data.get("book_id", current["book_id"])
            new_member = data.get("member_id", current["member_id"])
            new_loan_date: str = data.get("loan_date", current["loan_date"])
            new_due_date: str = data.get("due_date", current["due_date"])
            loan_d = parse_iso_date(new_loan_date)
            due_d = parse_iso_date(new_due_date)
            if loan_d is None or due_d is None or due_d <= loan_d:
                self.send_error_json(400, "due_date must be after loan_date")
                return
            if new_book != current["book_id"]:
                if conn.execute("SELECT 1 FROM books WHERE id = ?", (new_book,)).fetchone() is None:
                    self.send_error_json(404, "Book not found")
                    return
                if conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'borrowed' AND id != ?",
                    (new_book, int(id_raw)),
                ).fetchone()["c"] > 0:
                    self.send_error_json(409, "Book is already borrowed")
                    return
            if new_member != current["member_id"]:
                if conn.execute("SELECT 1 FROM members WHERE id = ?", (new_member,)).fetchone() is None:
                    self.send_error_json(404, "Member not found")
                    return
                if conn.execute(
                    "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed' AND id != ?",
                    (new_member, int(id_raw)),
                ).fetchone()["c"] >= 3:
                    self.send_error_json(409, "Member has reached the limit of 3 open loans")
                    return
            conn.execute(
                "UPDATE loans SET book_id = ?, member_id = ?, loan_date = ?, due_date = ? WHERE id = ?",
                (new_book, new_member, new_loan_date, new_due_date, int(id_raw)),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (int(id_raw),)).fetchone()
        self.send_json(200, row_to_dict(row))

    def _return_loan(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        # Body is optional; ignore empty body, validate if present.
        length: int = int(self.headers.get("Content-Length", 0) or 0)
        returned_date: str = date.today().isoformat()
        if length > 0:
            raw: bytes = self.rfile.read(length)
            try:
                payload: Any = json.loads(raw.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                self.send_error_json(400, "Invalid JSON")
                return
            if isinstance(payload, dict) and "returned_date" in payload and payload["returned_date"] is not None:
                parsed = parse_iso_date(payload["returned_date"])
                if parsed is None:
                    self.send_error_json(400, "returned_date must be a valid ISO date (YYYY-MM-DD)")
                    return
                returned_date = parsed.isoformat()
        conn = get_conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (int(id_raw),)).fetchone()
            if row is None:
                self.send_error_json(404, "Loan not found")
                return
            if row["status"] == "returned":
                self.send_error_json(409, "Loan has already been returned")
                return
            conn.execute(
                "UPDATE loans SET status = 'returned', returned_date = ? WHERE id = ?",
                (returned_date, int(id_raw)),
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM loans WHERE id = ?", (int(id_raw),)).fetchone()
        self.send_json(200, row_to_dict(updated))

    def _delete_loan(self, id_raw: str) -> None:
        if not self._is_int_id(id_raw):
            self.send_error_json(400, "id must be an integer")
            return
        conn = get_conn()
        with _db_lock:
            if conn.execute("SELECT 1 FROM loans WHERE id = ?", (int(id_raw),)).fetchone() is None:
                self.send_error_json(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (int(id_raw),))
            conn.commit()
        self.send_no_content()


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    get_conn()
    return ThreadingHTTPServer((host, port), LibraryHandler)


def main() -> None:
    init_db()
    server: ThreadingHTTPServer = create_server("127.0.0.1", 8000)
    print(f"Library API listening on http://127.0.0.1:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.server = create_server("127.0.0.1", 0)  # free port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        reset_db()

    # -- helpers -------------------------------------------------------------
    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None,
                raw: Optional[str] = None) -> Tuple[int, Any]:
        url: str = self.base_url + path
        data: Optional[bytes] = None
        headers: Dict[str, str] = {}
        if raw is not None:
            data = raw.encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(req) as resp:
                text = resp.read().decode("utf-8")
                return resp.status, (json.loads(text) if text else None)
        except HTTPError as exc:
            text = exc.read().decode("utf-8")
            try:
                return exc.code, json.loads(text) if text else None
            except json.JSONDecodeError:
                return exc.code, text

    def make_book(self, title: str = "The Hobbit", author: str = "J.R.R. Tolkien") -> Dict[str, Any]:
        status, payload = self.request("POST", "/books", {"title": title, "author": author})
        self.assertEqual(status, 201)
        return payload

    def make_member(self, name: str = "Alice", email: str = "alice@example.com") -> Dict[str, Any]:
        status, payload = self.request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        return payload

    # -- books ---------------------------------------------------------------
    def test_create_book(self) -> None:
        status, payload = self.request("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "published_year": 1965})
        self.assertEqual(status, 201)
        self.assertEqual(payload["title"], "Dune")
        self.assertEqual(payload["author"], "Frank Herbert")
        self.assertIn("id", payload)

    def test_create_book_validation(self) -> None:
        status, payload = self.request("POST", "/books", {"title": "Only title"})
        self.assertEqual(status, 400)
        self.assertIn("error", payload)
        status, _ = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {"title": 123, "author": "X"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/books", raw="{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_get_book_and_404(self) -> None:
        book = self.make_book()
        status, payload = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], book["id"])
        status, payload = self.request("GET", "/books/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)
        status, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_paging_and_search(self) -> None:
        self.make_book("The Hobbit", "J.R.R. Tolkien")
        self.make_book("The Lord of the Rings", "J.R.R. Tolkien")
        self.make_book("Dune", "Frank Herbert")
        status, payload = self.request("GET", "/books")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["items"]), 3)
        status, payload = self.request("GET", "/books?page=1&per_page=2")
        self.assertEqual(len(payload["items"]), 2)
        self.assertEqual(payload["total_pages"], 2)
        status, payload = self.request("GET", "/books?page=2&per_page=2")
        self.assertEqual(len(payload["items"]), 1)
        status, payload = self.request("GET", "/books?q=Hobbit")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/books?q=Tolkien")
        self.assertEqual(payload["total"], 2)
        status, payload = self.request("GET", "/books?title=Dune")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/books?author=Herbert")
        self.assertEqual(payload["total"], 1)
        status, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?per_page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?per_page=101")
        self.assertEqual(status, 400)

    def test_update_book_put_and_patch(self) -> None:
        book = self.make_book()
        status, payload = self.request("PUT", f"/books/{book['id']}", {"title": "New Title", "author": "New Author"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "New Title")
        status, payload = self.request("PATCH", f"/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "Patched")
        self.assertEqual(payload["author"], "New Author")
        status, _ = self.request("PUT", "/books/99999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", f"/books/{book['id']}", {"title": "X"})
        self.assertEqual(status, 400)
        status, _ = self.request("PATCH", f"/books/{book['id']}", {"published_year": "bad"})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book = self.make_book()
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    # -- members -------------------------------------------------------------
    def test_create_member_and_validation(self) -> None:
        status, payload = self.request("POST", "/members", {"name": "Bob", "email": "bob@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(payload["email"], "bob@example.com")
        status, _ = self.request("POST", "/members", {"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/members", raw="not-json")
        self.assertEqual(status, 400)
        self.make_member()
        status, _ = self.request("POST", "/members", {"name": "Dup", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_get_list_members_paging_search(self) -> None:
        self.make_member("Alice", "alice@example.com")
        self.make_member("Bob", "bob@example.com")
        self.make_member("Carol", "carol@example.com")
        status, payload = self.request("GET", "/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["items"]), 2)
        status, payload = self.request("GET", "/members?q=alice")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/members?name=Bob")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/members/email=Bob")
        self.assertEqual(status, 404)  # invalid path
        member = payload if isinstance(payload, dict) else {}
        # fetch one
        status, payload = self.request("GET", "/members/1")
        self.assertEqual(status, 200)
        status, _ = self.request("GET", "/members/99999")
        self.assertEqual(status, 404)

    def test_update_member_put_patch(self) -> None:
        member = self.make_member()
        status, payload = self.request("PUT", f"/members/{member['id']}", {"name": "Alicia", "email": "alicia@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Alicia")
        status, payload = self.request("PATCH", f"/members/{member['id']}", {"phone": "999"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["phone"], "999")
        status, _ = self.request("PUT", "/members/99999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, _ = self.request("PATCH", f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member = self.make_member()
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("DELETE", "/members/99999")
        self.assertEqual(status, 404)

    # -- loans / borrow / return ---------------------------------------------
    def test_borrow_and_return(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, payload = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(payload["status"], "borrowed")
        self.assertIn("due_date", payload)
        self.assertIn("loan_date", payload)
        loan_id = payload["id"]
        status, payload = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["book_id"], book["id"])
        status, payload = self.request("POST", f"/loans/{loan_id}/return", {})
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "returned")
        self.assertIsNotNone(payload["returned_date"])
        status, _ = self.request("POST", f"/loans/{loan_id}/return", {})
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/loans/99999/return", {})
        self.assertEqual(status, 404)

    def test_borrow_validation_and_not_found(self) -> None:
        status, _ = self.request("POST", "/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/loans", {"book_id": "x", "member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/loans", {"book_id": 99999, "member_id": 99999})
        self.assertEqual(status, 404)
        book = self.make_book()
        status, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)
        member = self.make_member()
        status, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "bad-date"})
        self.assertEqual(status, 400)

    def test_borrow_limit_three_and_book_conflict(self) -> None:
        member = self.make_member()
        books = [self.make_book(f"Book {i}", f"Author {i}") for i in range(4)]
        for b in books[:3]:
            status, _ = self.request("POST", "/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, payload = self.request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        other = self.make_member("Other", "other@example.com")
        status, _ = self.request("POST", "/loans", {"book_id": books[0]["id"], "member_id": other["id"]})
        self.assertEqual(status, 409)  # already borrowed

    def test_list_loans_filters_and_paging(self) -> None:
        b1 = self.make_book("One", "A1")
        b2 = self.make_book("Two", "A2")
        m = self.make_member()
        self.request("POST", "/loans", {"book_id": b1["id"], "member_id": m["id"]})
        loan2_status, loan2 = self.request("POST", "/loans", {"book_id": b2["id"], "member_id": m["id"]})
        self.assertEqual(loan2_status, 201)
        self.request("POST", f"/loans/{loan2['id']}/return", {})
        status, payload = self.request("GET", "/loans")
        self.assertEqual(payload["total"], 2)
        status, payload = self.request("GET", f"/loans?member_id={m['id']}")
        self.assertEqual(payload["total"], 2)
        status, payload = self.request("GET", f"/loans?book_id={b1['id']}")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/loans?status=borrowed")
        self.assertEqual(payload["total"], 1)
        status, payload = self.request("GET", "/loans?status=returned")
        self.assertEqual(payload["total"], 1)
        status, _ = self.request("GET", "/loans?status=bad")
        self.assertEqual(status, 400)
        status, payload = self.request("GET", "/loans?page=1&per_page=1")
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["total_pages"], 2)
        status, _ = self.request("GET", "/loans/99999")
        self.assertEqual(status, 404)

    def test_update_loan(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_date": "2024-01-01", "due_date": "2024-01-15"})
        self.assertEqual(status, 201)
        status, payload = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2024-02-01"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["due_date"], "2024-02-01")
        status, _ = self.request("PUT", "/loans/99999", {"due_date": "2024-02-01"})
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2023-12-01"})
        self.assertEqual(status, 400)

    def test_delete_loan(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)

    def test_delete_conflicts_with_open_loans(self) -> None:
        book = self.make_book()
        member = self.make_member()
        self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_unknown_routes(self) -> None:
        status, payload = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)
        status, _ = self.request("POST", "/unknown", {})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
