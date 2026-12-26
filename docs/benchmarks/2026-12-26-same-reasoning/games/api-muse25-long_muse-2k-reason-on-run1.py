import json
import re
import sqlite3
import threading
import socket
import unittest
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta, date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs, unquote

MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
DEFAULT_PER_PAGE: int = 20
MAX_PER_PAGE: int = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso_date(value: str) -> Optional[date]:
    try:
        # YYYY-MM-DD
        if len(value) == 10:
            return date.fromisoformat(value)
        # ISO datetime
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.date()
    except Exception:
        return None


def normalize_date_iso(value: str) -> Optional[str]:
    d = parse_iso_date(value)
    if d is None:
        return None
    return d.isoformat()


def is_non_empty_str(v: Any) -> bool:
    return isinstance(v, str) and len(v.strip()) > 0


def is_valid_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


class LibraryDB:
    def __init__(self, path: str = ":memory:") -> None:
        self.path: str = path
        self.lock: threading.Lock = threading.Lock()
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self) -> None:
        with self.lock:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT,
                    published_year INTEGER,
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
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    borrowed_at TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_at TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(book_id) REFERENCES books(id),
                    FOREIGN KEY(member_id) REFERENCES members(id)
                );
                """
            )
            self.conn.commit()

    def clear(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM loans")
            self.conn.execute("DELETE FROM books")
            self.conn.execute("DELETE FROM members")
            self.conn.commit()

    def close(self) -> None:
        with self.lock:
            self.conn.close()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: row[k] for k in row.keys()}


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    # page
    raw_page: str = query.get("page", ["1"])[0]
    raw_per: Optional[str] = None
    for key in ("per_page", "limit", "page_size"):
        if key in query:
            raw_per = query[key][0]
            break
    if raw_per is None:
        raw_per = str(DEFAULT_PER_PAGE)
    try:
        page: int = int(raw_page)
        per_page: int = int(raw_per)
    except (ValueError, TypeError):
        raise ValueError("page and per_page must be integers")
    if page < 1:
        raise ValueError("page must be >= 1")
    if per_page < 1 or per_page > MAX_PER_PAGE:
        raise ValueError(f"per_page must be between 1 and {MAX_PER_PAGE}")
    return page, per_page


def paginate_response(items: List[Dict[str, Any]], total: int, page: int, per_page: int) -> Dict[str, Any]:
    total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
    return {
        "items": items,
        "data": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }


class LibraryHandler(BaseHTTPRequestHandler):
    db: LibraryDB  # set on server instance

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        pass

    # ---------- helpers ----------
    def _send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str, errors: Optional[List[str]] = None) -> None:
        payload: Dict[str, Any] = {"error": message, "message": message}
        if errors:
            payload["errors"] = errors
        self._send_json(status, payload)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length_str: Optional[str] = self.headers.get("Content-Length")
        if not length_str:
            return {}, None
        try:
            length: int = int(length_str)
        except ValueError:
            return None, "Invalid Content-Length"
        raw: bytes = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}, None
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def _query(self) -> Dict[str, List[str]]:
        parsed = urlparse(self.path)
        return parse_qs(parsed.query)

    def _path_parts(self) -> List[str]:
        parsed = urlparse(self.path)
        parts: List[str] = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        return parts

    # ---------- routing ----------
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

    def _dispatch(self, method: str) -> None:
        parts: List[str] = self._path_parts()
        query: Dict[str, List[str]] = self._query()
        try:
            if not parts:
                self._send_error(404, "Not found")
                return
            if parts == ["health"]:
                if method != "GET":
                    self._send_error(405, "Method not allowed")
                    return
                self._send_json(200, {"status": "ok"})
                return
            if parts[0] == "books":
                self._handle_books(method, parts, query)
                return
            if parts[0] == "members":
                self._handle_members(method, parts, query)
                return
            if parts[0] == "loans":
                self._handle_loans(method, parts, query)
                return
            # Legacy aliases
            if parts == ["borrow"] and method == "POST":
                self._create_loan()
                return
            if len(parts) == 2 and parts[0] == "return" and method == "POST":
                self._return_loan_by_id(parts[1])
                return
            self._send_error(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self._send_error(500, f"Internal server error: {exc}")

    # ---------- Books ----------
    def _validate_book_payload(self, data: Dict[str, Any], partial: bool = False) -> Tuple[Dict[str, Any], List[str]]:
        errors: List[str] = []
        cleaned: Dict[str, Any] = {}
        if not partial or "title" in data:
            if not is_non_empty_str(data.get("title")):
                errors.append("title is required and must be a non-empty string")
            else:
                cleaned["title"] = data["title"].strip()
        if not partial or "author" in data:
            if not is_non_empty_str(data.get("author")):
                errors.append("author is required and must be a non-empty string")
            else:
                cleaned["author"] = data["author"].strip()
        if "isbn" in data:
            if data["isbn"] is not None and not is_non_empty_str(data["isbn"]):
                errors.append("isbn must be a non-empty string or null")
            else:
                cleaned["isbn"] = data["isbn"].strip() if isinstance(data["isbn"], str) else None
        # published_year aliases: published_year, year
        year_val: Any = data.get("published_year", data.get("year"))
        if "published_year" in data or "year" in data:
            if year_val is not None and not (is_valid_int(year_val) and 0 <= year_val <= datetime.now(timezone.utc).year + 1):
                errors.append("published_year must be a valid integer")
            else:
                cleaned["published_year"] = year_val
        if "genre" in data:
            if data["genre"] is not None and not is_non_empty_str(data["genre"]):
                errors.append("genre must be a non-empty string or null")
            else:
                cleaned["genre"] = data["genre"].strip() if isinstance(data["genre"], str) else None
        return cleaned, errors

    def _handle_books(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 1:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error(405, "Method not allowed")
            return
        if len(parts) == 2:
            book_id_str: str = parts[1]
            if not book_id_str.isdigit():
                self._send_error(400, "Invalid book id")
                return
            book_id: int = int(book_id_str)
            if method == "GET":
                self._get_book(book_id)
            elif method in ("PUT", "PATCH"):
                self._update_book(book_id, partial=(method == "PATCH"))
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_error(405, "Method not allowed")
            return
        self._send_error(404, "Not found")

    def _create_book(self) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        cleaned, errors = self._validate_book_payload(data, partial=False)
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        now: str = utc_now_iso()
        with self.db.lock:
            cur = self.db.conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, genre, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cleaned["title"], cleaned["author"], cleaned.get("isbn"), cleaned.get("published_year"), cleaned.get("genre"), now, now),
            )
            self.db.conn.commit()
            book_id: int = cur.lastrowid
            row = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(201, row_to_dict(row))

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        search: str = ""
        for k in ("search", "q", "query"):
            if k in query and query[k][0].strip():
                search = query[k][0].strip()
                break
        title_filter: Optional[str] = query.get("title", [None])[0]
        author_filter: Optional[str] = query.get("author", [None])[0]
        where: List[str] = []
        params: List[Any] = []
        if search:
            where.append("(LOWER(title) LIKE ? OR LOWER(author) LIKE ?)")
            params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])
        if title_filter:
            where.append("LOWER(title) LIKE ?")
            params.append(f"%{title_filter.lower()}%")
        if author_filter:
            where.append("LOWER(author) LIKE ?")
            params.append(f"%{author_filter.lower()}%")
        where_sql: str = (" WHERE " + " AND ".join(where)) if where else ""
        with self.db.lock:
            total_row = self.db.conn.execute(f"SELECT COUNT(*) as c FROM books{where_sql}", params).fetchone()
            total: int = total_row["c"]
            rows = self.db.conn.execute(
                f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        items: List[Dict[str, Any]] = [row_to_dict(r) for r in rows]
        self._send_json(200, paginate_response(items, total, page, per_page))

    def _get_book(self, book_id: int) -> None:
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if not row:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, row_to_dict(row))

    def _update_book(self, book_id: int, partial: bool) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        if partial and not data:
            self._send_error(400, "No fields to update")
            return
        cleaned, errors = self._validate_book_payload(data, partial=partial)
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not existing:
                self._send_error(404, "Book not found")
                return
            if not partial:
                # PUT: missing optional fields become None
                for k in ("isbn", "published_year", "genre"):
                    cleaned.setdefault(k, None)
            sets: List[str] = []
            vals: List[Any] = []
            for k, v in cleaned.items():
                sets.append(f"{k} = ?")
                vals.append(v)
            sets.append("updated_at = ?")
            vals.append(utc_now_iso())
            vals.append(book_id)
            self.db.conn.execute(f"UPDATE books SET {', '.join(sets)} WHERE id = ?", vals)
            self.db.conn.commit()
            row = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(200, row_to_dict(row))

    def _delete_book(self, book_id: int) -> None:
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not existing:
                self._send_error(404, "Book not found")
                return
            active = self.db.conn.execute(
                "SELECT COUNT(*) as c FROM loans WHERE book_id = ? AND status = 'active'", (book_id,)
            ).fetchone()["c"]
            if active > 0:
                self._send_error(409, "Book has active loans and cannot be deleted")
                return
            self.db.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self.db.conn.commit()
        self._send_no_content()

    # ---------- Members ----------
    def _validate_member_payload(self, data: Dict[str, Any], partial: bool = False) -> Tuple[Dict[str, Any], List[str]]:
        errors: List[str] = []
        cleaned: Dict[str, Any] = {}
        if not partial or "name" in data:
            if not is_non_empty_str(data.get("name")):
                errors.append("name is required and must be a non-empty string")
            else:
                cleaned["name"] = data["name"].strip()
        if not partial or "email" in data:
            email = data.get("email")
            if not is_non_empty_str(email) or not EMAIL_RE.match(email.strip()):
                errors.append("email is required and must be a valid email address")
            else:
                cleaned["email"] = email.strip()
        if "phone" in data:
            if data["phone"] is not None and not is_non_empty_str(data["phone"]):
                errors.append("phone must be a non-empty string or null")
            else:
                cleaned["phone"] = data["phone"].strip() if isinstance(data["phone"], str) else None
        if "address" in data:
            if data["address"] is not None and not is_non_empty_str(data["address"]):
                errors.append("address must be a non-empty string or null")
            else:
                cleaned["address"] = data["address"].strip() if isinstance(data["address"], str) else None
        return cleaned, errors

    def _handle_members(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 1:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error(405, "Method not allowed")
            return
        if len(parts) == 2:
            if not parts[1].isdigit():
                self._send_error(400, "Invalid member id")
                return
            mid: int = int(parts[1])
            if method == "GET":
                self._get_member(mid)
            elif method in ("PUT", "PATCH"):
                self._update_member(mid, partial=(method == "PATCH"))
            elif method == "DELETE":
                self._delete_member(mid)
            else:
                self._send_error(405, "Method not allowed")
            return
        self._send_error(404, "Not found")

    def _create_member(self) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        cleaned, errors = self._validate_member_payload(data, partial=False)
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        now: str = utc_now_iso()
        with self.db.lock:
            dup = self.db.conn.execute("SELECT id FROM members WHERE email = ?", (cleaned["email"],)).fetchone()
            if dup:
                self._send_error(409, "Email already exists")
                return
            cur = self.db.conn.execute(
                "INSERT INTO members (name, email, phone, address, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (cleaned["name"], cleaned["email"], cleaned.get("phone"), cleaned.get("address"), now, now),
            )
            self.db.conn.commit()
            row = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        self._send_json(201, row_to_dict(row))

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        search: str = ""
        for k in ("search", "q", "query", "name", "email"):
            if k in query and query[k][0].strip():
                search = query[k][0].strip()
                break
        where: str = ""
        params: List[Any] = []
        if search:
            where = " WHERE (LOWER(name) LIKE ? OR LOWER(email) LIKE ?)"
            params = [f"%{search.lower()}%", f"%{search.lower()}%"]
        with self.db.lock:
            total: int = self.db.conn.execute(f"SELECT COUNT(*) as c FROM members{where}", params).fetchone()["c"]
            rows = self.db.conn.execute(
                f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        self._send_json(200, paginate_response([row_to_dict(r) for r in rows], total, page, per_page))

    def _get_member(self, member_id: int) -> None:
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if not row:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, row_to_dict(row))

    def _update_member(self, member_id: int, partial: bool) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        if partial and not data:
            self._send_error(400, "No fields to update")
            return
        cleaned, errors = self._validate_member_payload(data, partial=partial)
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if not existing:
                self._send_error(404, "Member not found")
                return
            if "email" in cleaned:
                dup = self.db.conn.execute(
                    "SELECT id FROM members WHERE email = ? AND id != ?", (cleaned["email"], member_id)
                ).fetchone()
                if dup:
                    self._send_error(409, "Email already exists")
                    return
            if not partial:
                for k in ("phone", "address"):
                    cleaned.setdefault(k, None)
            sets: List[str] = []
            vals: List[Any] = []
            for k, v in cleaned.items():
                sets.append(f"{k} = ?")
                vals.append(v)
            sets.append("updated_at = ?")
            vals.append(utc_now_iso())
            vals.append(member_id)
            self.db.conn.execute(f"UPDATE members SET {', '.join(sets)} WHERE id = ?", vals)
            self.db.conn.commit()
            row = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(200, row_to_dict(row))

    def _delete_member(self, member_id: int) -> None:
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if not existing:
                self._send_error(404, "Member not found")
                return
            active = self.db.conn.execute(
                "SELECT COUNT(*) as c FROM loans WHERE member_id = ? AND status = 'active'", (member_id,)
            ).fetchone()["c"]
            if active > 0:
                self._send_error(409, "Member has active loans and cannot be deleted")
                return
            self.db.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            self.db.conn.commit()
        self._send_no_content()

    # ---------- Loans ----------
    def _handle_loans(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        if len(parts) == 1:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error(405, "Method not allowed")
            return
        if len(parts) == 2:
            if not parts[1].isdigit():
                self._send_error(400, "Invalid loan id")
                return
            lid: int = int(parts[1])
            if method == "GET":
                self._get_loan(lid)
            elif method in ("PUT", "PATCH"):
                self._update_loan(lid, partial=(method == "PATCH"))
            elif method == "DELETE":
                self._delete_loan(lid)
            else:
                self._send_error(405, "Method not allowed")
            return
        if len(parts) == 3 and parts[2] == "return":
            if not parts[1].isdigit():
                self._send_error(400, "Invalid loan id")
                return
            if method == "POST":
                self._return_loan(int(parts[1]))
            else:
                self._send_error(405, "Method not allowed")
            return
        if len(parts) == 3 and parts[2] in ("borrow", "checkout"):
            self._send_error(405, "Method not allowed")
            return
        self._send_error(404, "Not found")

    def _create_loan(self) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        errors: List[str] = []
        book_id: Any = data.get("book_id")
        member_id: Any = data.get("member_id")
        if not is_valid_int(book_id) or book_id <= 0:
            errors.append("book_id is required and must be a positive integer")
        if not is_valid_int(member_id) or member_id <= 0:
            errors.append("member_id is required and must be a positive integer")
        # borrowed_at / loan_date aliases
        borrowed_raw: Any = data.get("borrowed_at", data.get("loan_date", data.get("borrow_date")))
        borrowed_date: Optional[date] = None
        borrowed_iso: str = utc_now_iso()
        if borrowed_raw is not None:
            if not is_non_empty_str(borrowed_raw):
                errors.append("borrowed_at must be a valid ISO date string")
            else:
                borrowed_date = parse_iso_date(borrowed_raw.strip())
                if borrowed_date is None:
                    errors.append("borrowed_at must be a valid ISO date string")
                else:
                    borrowed_iso = borrowed_raw.strip()
        else:
            borrowed_date = datetime.now(timezone.utc).date()
        due_raw: Any = data.get("due_date", data.get("due", data.get("return_date")))
        due_iso: Optional[str] = None
        if due_raw is not None:
            if not is_non_empty_str(due_raw):
                errors.append("due_date must be a valid ISO date string")
            else:
                parsed_due: Optional[date] = parse_iso_date(due_raw.strip())
                if parsed_due is None:
                    errors.append("due_date must be a valid ISO date string")
                else:
                    if borrowed_date and parsed_due <= borrowed_date:
                        errors.append("due_date must be after borrowed_at")
                    due_iso = parsed_due.isoformat()
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        if due_iso is None:
            base: date = borrowed_date or datetime.now(timezone.utc).date()
            due_iso = (base + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
        with self.db.lock:
            book = self.db.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not book:
                self._send_error(404, "Book not found")
                return
            member = self.db.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if not member:
                self._send_error(404, "Member not found")
                return
            book_active = self.db.conn.execute(
                "SELECT COUNT(*) as c FROM loans WHERE book_id = ? AND status = 'active'", (book_id,)
            ).fetchone()["c"]
            if book_active > 0:
                self._send_error(409, "Book is already on loan")
                return
            member_active = self.db.conn.execute(
                "SELECT COUNT(*) as c FROM loans WHERE member_id = ? AND status = 'active'", (member_id,)
            ).fetchone()["c"]
            if member_active >= MAX_OPEN_LOANS:
                self._send_error(409, f"Member already has {MAX_OPEN_LOANS} open loans")
                return
            now: str = utc_now_iso()
            cur = self.db.conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status, created_at, updated_at) VALUES (?, ?, ?, ?, NULL, 'active', ?, ?)",
                (book_id, member_id, borrowed_iso, due_iso, now, now),
            )
            self.db.conn.commit()
            row = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        self._send_json(201, row_to_dict(row))

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        where_parts: List[str] = []
        params: List[Any] = []
        for field in ("member_id", "book_id"):
            if field in query:
                try:
                    val: int = int(query[field][0])
                except ValueError:
                    self._send_error(400, f"{field} must be an integer")
                    return
                where_parts.append(f"{field} = ?")
                params.append(val)
        if "status" in query:
            st: str = query["status"][0].strip()
            if st not in ("active", "returned", "open"):
                self._send_error(400, "status must be 'active' or 'returned'")
                return
            where_parts.append("status = ?")
            params.append("active" if st == "open" else st)
        where: str = (" WHERE " + " AND ".join(where_parts)) if where_parts else ""
        with self.db.lock:
            total: int = self.db.conn.execute(f"SELECT COUNT(*) as c FROM loans{where}", params).fetchone()["c"]
            rows = self.db.conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        self._send_json(200, paginate_response([row_to_dict(r) for r in rows], total, page, per_page))

    def _get_loan(self, loan_id: int) -> None:
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if not row:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, row_to_dict(row))

    def _update_loan(self, loan_id: int, partial: bool) -> None:
        data, err = self._read_json()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON")
            return
        if partial and not data:
            self._send_error(400, "No fields to update")
            return
        errors: List[str] = []
        cleaned: Dict[str, Any] = {}
        if "book_id" in data:
            if not is_valid_int(data["book_id"]) or data["book_id"] <= 0:
                errors.append("book_id must be a positive integer")
            else:
                cleaned["book_id"] = data["book_id"]
        if "member_id" in data:
            if not is_valid_int(data["member_id"]) or data["member_id"] <= 0:
                errors.append("member_id must be a positive integer")
            else:
                cleaned["member_id"] = data["member_id"]
        if "due_date" in data:
            if not is_non_empty_str(data["due_date"]) or parse_iso_date(data["due_date"].strip()) is None:
                errors.append("due_date must be a valid ISO date string")
            else:
                cleaned["due_date"] = parse_iso_date(data["due_date"].strip()).isoformat()  # type: ignore
        if "borrowed_at" in data:
            if not is_non_empty_str(data["borrowed_at"]) or parse_iso_date(data["borrowed_at"].strip()) is None:
                errors.append("borrowed_at must be a valid ISO date string")
            else:
                cleaned["borrowed_at"] = data["borrowed_at"].strip()
        if not partial and ("book_id" not in cleaned or "member_id" not in cleaned or "due_date" not in cleaned):
            errors.append("book_id, member_id and due_date are required for PUT")
        if errors:
            self._send_error(400, "Validation failed", errors)
            return
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not existing:
                self._send_error(404, "Loan not found")
                return
            if "book_id" in cleaned and not self.db.conn.execute(
                "SELECT id FROM books WHERE id = ?", (cleaned["book_id"],)
            ).fetchone():
                self._send_error(404, "Book not found")
                return
            if "member_id" in cleaned and not self.db.conn.execute(
                "SELECT id FROM members WHERE id = ?", (cleaned["member_id"],)
            ).fetchone():
                self._send_error(404, "Member not found")
                return
            sets: List[str] = []
            vals: List[Any] = []
            for k, v in cleaned.items():
                sets.append(f"{k} = ?")
                vals.append(v)
            sets.append("updated_at = ?")
            vals.append(utc_now_iso())
            vals.append(loan_id)
            self.db.conn.execute(f"UPDATE loans SET {', '.join(sets)} WHERE id = ?", vals)
            self.db.conn.commit()
            row = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(200, row_to_dict(row))

    def _delete_loan(self, loan_id: int) -> None:
        with self.db.lock:
            existing = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not existing:
                self._send_error(404, "Loan not found")
                return
            self.db.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self.db.conn.commit()
        self._send_no_content()

    def _return_loan(self, loan_id: int) -> None:
        # Consume optional body if present (ignore content)
        try:
            _data, _err = self._read_json()
        except Exception:
            pass
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not row:
                self._send_error(404, "Loan not found")
                return
            if row["status"] == "returned":
                self._send_error(409, "Loan already returned")
                return
            now: str = utc_now_iso()
            self.db.conn.execute(
                "UPDATE loans SET status = 'returned', returned_at = ?, updated_at = ? WHERE id = ?",
                (now, now, loan_id),
            )
            self.db.conn.commit()
            updated = self.db.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(200, row_to_dict(updated))

    def _return_loan_by_id(self, loan_id_str: str) -> None:
        if not loan_id_str.isdigit():
            self._send_error(400, "Invalid loan id")
            return
        self._return_loan(int(loan_id_str))


def make_server(host: str = "127.0.0.1", port: int = 0, db: Optional[LibraryDB] = None) -> ThreadingHTTPServer:
    if db is None:
        db = LibraryDB()
    server = ThreadingHTTPServer((host, port), LibraryHandler)
    server.daemon_threads = True  # type: ignore[attr-defined]
    # Bind handler db via class attribute for this server instance pattern
    LibraryHandler.db = db  # type: ignore[misc]
    server.library_db = db  # type: ignore[attr-defined]
    return server


def _free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port: int = s.getsockname()[1]
    s.close()
    return port


# ---------------- Tests ----------------
class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str
    db: LibraryDB

    @classmethod
    def setUpClass(cls) -> None:
        cls.db = LibraryDB()
        port: int = _free_port()
        cls.server = make_server("127.0.0.1", port, db=cls.db)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.db.close()

    def setUp(self) -> None:
        self.db.clear()
        self._seq: int = 0

    def _uniq(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}{self._seq}_{id(self)}"

    def _request(self, method: str, path: str, body: Optional[Any] = None, raw: Optional[str] = None) -> Tuple[int, Any]:
        url: str = self.base_url + path
        data: Optional[bytes] = None
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        if raw is not None:
            data = raw.encode("utf-8")
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                raw_body: bytes = resp.read()
                if resp.status == 204 or not raw_body:
                    return resp.status, None
                return resp.status, json.loads(raw_body.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw_body = exc.read()
            if not raw_body:
                return exc.code, None
            try:
                return exc.code, json.loads(raw_body.decode("utf-8"))
            except Exception:
                return exc.code, raw_body.decode("utf-8")

    # Helpers to create resources
    def make_book(self, **kw: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"title": "The Hobbit", "author": "J.R.R. Tolkien"}
        payload.update(kw)
        status, body = self._request("POST", "/books", payload)
        self.assertEqual(status, 201, body)
        return body  # type: ignore

    def make_member(self, **kw: Any) -> Dict[str, Any]:
        email: str = kw.pop("email", f"{self._uniq('user')}@example.com")
        payload: Dict[str, Any] = {"name": "Alice", "email": email}
        payload.update(kw)
        status, body = self._request("POST", "/members", payload)
        self.assertEqual(status, 201, body)
        return body  # type: ignore

    # Health / routing
    def test_health_and_unknown(self) -> None:
        status, body = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        status, body = self._request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, _ = self._request("DELETE", "/books")  # collection DELETE not allowed
        self.assertEqual(status, 405)

    # Books CRUD
    def test_create_book(self) -> None:
        status, body = self._request("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "published_year": 1965, "genre": "Sci-Fi"})
        self.assertEqual(status, 201, body)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertIn("id", body)

    def test_create_book_validation(self) -> None:
        status, body = self._request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, body = self._request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", {"title": "T", "author": "A", "published_year": "bad"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", raw="{invalid json")
        self.assertEqual(status, 400)

    def test_get_book_and_404(self) -> None:
        book = self.make_book()
        status, body = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])
        status, _ = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_paging_and_search(self) -> None:
        self.make_book(title="Python in Action", author="Alice Dev")
        self.make_book(title="Python Tricks", author="Bob Dev")
        self.make_book(title="Garden Guide", author="Carol Green")
        status, body = self._request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["total"], 3)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["per_page"], 2)
        status, body = self._request("GET", "/books?page=2&per_page=2")
        self.assertEqual(len(body["items"]), 1)
        # search title
        status, body = self._request("GET", "/books?search=Python")
        self.assertEqual(body["total"], 2)
        # search author
        status, body = self._request("GET", "/books?search=Carol")
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["title"], "Garden Guide")
        # title filter
        status, body = self._request("GET", "/books?title=Tricks")
        self.assertEqual(body["total"], 1)
        # author filter
        status, body = self._request("GET", "/books?author=Alice")
        self.assertEqual(body["total"], 1)
        # q alias
        status, body = self._request("GET", "/books?q=Garden")
        self.assertEqual(body["total"], 1)
        # invalid paging
        status, _ = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books?per_page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/books?per_page=abc")
        self.assertEqual(status, 400)

    def test_update_book_put_and_patch(self) -> None:
        book = self.make_book()
        status, body = self._request("PUT", f"/books/{book['id']}", {"title": "New Title", "author": "New Author", "genre": "Drama"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["title"], "New Title")
        status, body = self._request("PATCH", f"/books/{book['id']}", {"genre": "Poetry"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["genre"], "Poetry")
        self.assertEqual(body["title"], "New Title")
        status, _ = self._request("PUT", "/books/999999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        status, _ = self._request("PATCH", f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book = self.make_book()
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/books/999999")
        self.assertEqual(status, 404)

    # Members CRUD
    def test_create_member(self) -> None:
        status, body = self._request("POST", "/members", {"name": "Bob", "email": "bob@example.com", "phone": "123"})
        self.assertEqual(status, 201, body)
        self.assertEqual(body["email"], "bob@example.com")

    def test_create_member_validation_and_duplicate(self) -> None:
        status, _ = self._request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/members", {"name": "X", "email": "not-email"})
        self.assertEqual(status, 400)
        self.make_member(email="dup@example.com")
        status, _ = self._request("POST", "/members", {"name": "Dup", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_list_members_paging_search(self) -> None:
        self.make_member(name="Alice Smith", email="alice@example.com")
        self.make_member(name="Bob Jones", email="bob@example.com")
        self.make_member(name="Carol", email="carol@example.com")
        status, body = self._request("GET", "/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 2)
        status, body = self._request("GET", "/members?search=Alice")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/members?search=bob@example")
        self.assertEqual(body["total"], 1)
        member_id = body["items"][0]["id"]
        status, body = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        status, _ = self._request("GET", "/members/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/members?page=0")
        self.assertEqual(status, 400)

    def test_update_member(self) -> None:
        member = self.make_member()
        status, body = self._request("PUT", f"/members/{member['id']}", {"name": "Updated", "email": "updated@example.com"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["name"], "Updated")
        status, body = self._request("PATCH", f"/members/{member['id']}", {"phone": "999"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["phone"], "999")
        status, _ = self._request("PUT", "/members/999999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, _ = self._request("PATCH", f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member = self.make_member()
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/members/999999")
        self.assertEqual(status, 404)

    # Loans
    def test_borrow_and_return(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, body = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201, body)
        self.assertEqual(body["status"], "active")
        self.assertIn("due_date", body)
        self.assertIn("borrowed_at", body)
        loan_id = body["id"]
        # GET loan
        status, body = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], loan_id)
        # Return
        status, body = self._request("POST", f"/loans/{loan_id}/return", {})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["status"], "returned")
        self.assertIsNotNone(body["returned_at"])
        # Return again -> 409
        status, _ = self._request("POST", f"/loans/{loan_id}/return", {})
        self.assertEqual(status, 409)
        # After return, book can be borrowed again
        status, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)

    def test_borrow_validation_and_not_found(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, _ = self._request("POST", "/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": 999999})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "bad-date"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "2020-01-01", "borrowed_at": "2020-01-02"})
        self.assertEqual(status, 400)

    def test_borrow_explicit_due_date(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, body = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_at": "2025-01-01", "due_date": "2025-01-15"})
        self.assertEqual(status, 201, body)
        self.assertEqual(body["due_date"], "2025-01-15")

    def test_borrow_duplicate_book_and_limit_three(self) -> None:
        member = self.make_member()
        other = self.make_member()
        books = [self.make_book(title=f"Book {i}") for i in range(4)]
        # Borrow 3 for member
        for b in books[:3]:
            status, _ = self._request("POST", "/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
        # Fourth loan for same member -> 409 limit
        status, _ = self._request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        # Same book to another member -> 409 already on loan
        status, _ = self._request("POST", "/loans", {"book_id": books[0]["id"], "member_id": other["id"]})
        self.assertEqual(status, 409)

    def test_list_loans_paging_filters(self) -> None:
        b1 = self.make_book()
        b2 = self.make_book(title="Second")
        m1 = self.make_member()
        m2 = self.make_member()
        s1, loan1 = self._request("POST", "/loans", {"book_id": b1["id"], "member_id": m1["id"]})
        self.assertEqual(s1, 201)
        s2, loan2 = self._request("POST", "/loans", {"book_id": b2["id"], "member_id": m2["id"]})
        self.assertEqual(s2, 201)
        status, body = self._request("GET", "/loans")
        self.assertEqual(body["total"], 2)
        status, body = self._request("GET", f"/loans?member_id={m1['id']}")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", f"/loans?book_id={b2['id']}")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/loans?status=active")
        self.assertEqual(body["total"], 2)
        self._request("POST", f"/loans/{loan1['id']}/return", {})
        status, body = self._request("GET", "/loans?status=returned")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/loans?page=1&per_page=1")
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["total"], 2)
        status, _ = self._request("GET", "/loans?status=bad")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)

    def test_update_and_delete_loan(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, body = self._request("PATCH", f"/loans/{loan['id']}", {"due_date": "2030-12-31"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["due_date"], "2030-12-31")
        status, body = self._request("PUT", f"/loans/{loan['id']}", {"book_id": book["id"], "member_id": member["id"], "due_date": "2031-01-15"})
        self.assertEqual(status, 200, body)
        status, _ = self._request("PUT", f"/loans/{loan['id']}", {"book_id": 999999, "member_id": member["id"], "due_date": "2031-01-15"})
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/loans/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/loans/999999")
        self.assertEqual(status, 404)

    def test_delete_protected_when_active_loan(self) -> None:
        book = self.make_book()
        member = self.make_member()
        self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_return_not_found(self) -> None:
        status, _ = self._request("POST", "/loans/999999/return", {})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
