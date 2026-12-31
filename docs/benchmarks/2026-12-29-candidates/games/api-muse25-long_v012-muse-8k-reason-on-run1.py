import json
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
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _like_pattern(term: str) -> str:
    escaped: str = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


class LibraryStore:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path: str = db_path
        self.lock: threading.RLock = threading.RLock()
        self.conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self.lock:
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT UNIQUE,
                    published_year INTEGER,
                    genre TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    phone TEXT,
                    address TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    loan_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    return_date TEXT,
                    status TEXT NOT NULL DEFAULT 'open',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (book_id) REFERENCES books(id),
                    FOREIGN KEY (member_id) REFERENCES members(id)
                );
                """
            )
            self.conn.commit()

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    @staticmethod
    def _to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return dict(row)

    # Books
    def create_book(self, data: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, genre, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (data.get("title"), data.get("author"), data.get("isbn"), data.get("published_year"), data.get("genre"), datetime.now().isoformat()),
            )
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
            assert row is not None
            return self._to_dict(row)

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            row = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def list_books(
        self,
        *,
        search: Optional[str] = None,
        title: Optional[str] = None,
        author: Optional[str] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> Tuple[List[Dict[str, Any]], int]:
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')")
            pattern: str = _like_pattern(search)
            params.extend([pattern, pattern])
        if title:
            clauses.append("title LIKE ? ESCAPE '\\'")
            params.append(_like_pattern(title))
        if author:
            clauses.append("author LIKE ? ESCAPE '\\'")
            params.append(_like_pattern(author))
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row = self.conn.execute(f"SELECT COUNT(*) AS c FROM books{where}", params).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            offset: int = (page - 1) * page_size
            rows = self.conn.execute(
                f"SELECT * FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                (*params, page_size, offset),
            ).fetchall()
            return [self._to_dict(r) for r in rows], total

    def update_book(self, book_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self.lock:
            if self.get_book(book_id) is None:
                return None
            fields: List[str] = ["title", "author", "isbn", "published_year", "genre"]
            updates: Dict[str, Any] = {k: data[k] for k in fields if k in data}
            if not updates:
                return self.get_book(book_id)
            set_clause: str = ", ".join(f"{k} = ?" for k in updates)
            self.conn.execute(f"UPDATE books SET {set_clause} WHERE id = ?", (*updates.values(), book_id))
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def delete_book(self, book_id: int) -> bool:
        with self.lock:
            cur = self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self.conn.commit()
            return cur.rowcount > 0

    # Members
    def create_member(self, data: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO members (name, email, phone, address, created_at) VALUES (?, ?, ?, ?, ?)",
                (data.get("name"), data.get("email"), data.get("phone"), data.get("address"), datetime.now().isoformat()),
            )
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
            assert row is not None
            return self._to_dict(row)

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            row = self.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def list_members(
        self,
        *,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> Tuple[List[Dict[str, Any]], int]:
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\')")
            pattern: str = _like_pattern(search)
            params.extend([pattern, pattern])
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row = self.conn.execute(f"SELECT COUNT(*) AS c FROM members{where}", params).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            offset: int = (page - 1) * page_size
            rows = self.conn.execute(
                f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                (*params, page_size, offset),
            ).fetchall()
            return [self._to_dict(r) for r in rows], total

    def update_member(self, member_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self.lock:
            if self.get_member(member_id) is None:
                return None
            fields: List[str] = ["name", "email", "phone", "address"]
            updates: Dict[str, Any] = {k: data[k] for k in fields if k in data}
            if not updates:
                return self.get_member(member_id)
            set_clause: str = ", ".join(f"{k} = ?" for k in updates)
            self.conn.execute(f"UPDATE members SET {set_clause} WHERE id = ?", (*updates.values(), member_id))
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def delete_member(self, member_id: int) -> bool:
        with self.lock:
            cur = self.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            self.conn.commit()
            return cur.rowcount > 0

    # Loans
    def create_loan(self, data: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO loans (book_id, member_id, loan_date, due_date, return_date, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    data.get("book_id"),
                    data.get("member_id"),
                    data.get("loan_date"),
                    data.get("due_date"),
                    data.get("return_date"),
                    data.get("status", "open"),
                    datetime.now().isoformat(),
                ),
            )
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
            assert row is not None
            return self._to_dict(row)

    def get_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def list_loans(
        self,
        *,
        member_id: Optional[int] = None,
        book_id: Optional[int] = None,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> Tuple[List[Dict[str, Any]], int]:
        clauses: List[str] = []
        params: List[Any] = []
        if member_id is not None:
            clauses.append("member_id = ?")
            params.append(member_id)
        if book_id is not None:
            clauses.append("book_id = ?")
            params.append(book_id)
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row = self.conn.execute(f"SELECT COUNT(*) AS c FROM loans{where}", params).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            offset: int = (page - 1) * page_size
            rows = self.conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                (*params, page_size, offset),
            ).fetchall()
            return [self._to_dict(r) for r in rows], total

    def update_loan(self, loan_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self.lock:
            if self.get_loan(loan_id) is None:
                return None
            fields: List[str] = ["due_date", "status", "return_date", "book_id", "member_id", "loan_date"]
            updates: Dict[str, Any] = {k: data[k] for k in fields if k in data}
            if not updates:
                return self.get_loan(loan_id)
            set_clause: str = ", ".join(f"{k} = ?" for k in updates)
            self.conn.execute(f"UPDATE loans SET {set_clause} WHERE id = ?", (*updates.values(), loan_id))
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def return_loan(self, loan_id: int, return_date: str) -> Optional[Dict[str, Any]]:
        with self.lock:
            if self.get_loan(loan_id) is None:
                return None
            self.conn.execute(
                "UPDATE loans SET status = ?, return_date = ? WHERE id = ?",
                ("returned", return_date, loan_id),
            )
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            return self._to_dict(row) if row is not None else None

    def delete_loan(self, loan_id: int) -> bool:
        with self.lock:
            cur = self.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def count_open_loans(self, member_id: int) -> int:
        with self.lock:
            row = self.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,),
            ).fetchone()
            return int(row["c"]) if row is not None else 0

    def book_has_open_loan(self, book_id: int) -> bool:
        with self.lock:
            row = self.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'open'",
                (book_id,),
            ).fetchone()
            return bool(row is not None and int(row["c"]) > 0)

    def member_has_open_loans(self, member_id: int) -> bool:
        return self.count_open_loans(member_id) > 0


def validate_book_payload(data: Dict[str, Any], *, require_all: bool) -> Tuple[Dict[str, Any], Optional[str]]:
    cleaned: Dict[str, Any] = {}
    if "title" in data:
        value: Any = data["title"]
        if not isinstance(value, str) or not value.strip():
            return {}, "title must be a non-empty string"
        cleaned["title"] = value.strip()
    elif require_all:
        return {}, "title is required"
    if "author" in data:
        value = data["author"]
        if not isinstance(value, str) or not value.strip():
            return {}, "author must be a non-empty string"
        cleaned["author"] = value.strip()
    elif require_all:
        return {}, "author is required"
    if "isbn" in data:
        value = data["isbn"]
        if value is None:
            cleaned["isbn"] = None
        elif not isinstance(value, str) or not value.strip():
            return {}, "isbn must be a non-empty string or null"
        else:
            cleaned["isbn"] = value.strip()
    if "published_year" in data:
        value = data["published_year"]
        if value is None:
            cleaned["published_year"] = None
        elif not _is_int(value) or not (1000 <= value <= 9999):
            return {}, "published_year must be an integer between 1000 and 9999"
        else:
            cleaned["published_year"] = value
    if "genre" in data:
        value = data["genre"]
        if value is None:
            cleaned["genre"] = None
        elif not isinstance(value, str):
            return {}, "genre must be a string or null"
        else:
            cleaned["genre"] = value.strip() or None
    return cleaned, None


def validate_member_payload(data: Dict[str, Any], *, require_all: bool) -> Tuple[Dict[str, Any], Optional[str]]:
    cleaned: Dict[str, Any] = {}
    if "name" in data:
        value: Any = data["name"]
        if not isinstance(value, str) or not value.strip():
            return {}, "name must be a non-empty string"
        cleaned["name"] = value.strip()
    elif require_all:
        return {}, "name is required"
    if "email" in data:
        value = data["email"]
        if not isinstance(value, str) or not value.strip() or not EMAIL_RE.match(value.strip()):
            return {}, "email must be a valid email address"
        cleaned["email"] = value.strip()
    elif require_all:
        return {}, "email is required"
    if "phone" in data:
        value = data["phone"]
        if value is None:
            cleaned["phone"] = None
        elif not isinstance(value, str) or not value.strip():
            return {}, "phone must be a non-empty string or null"
        else:
            cleaned["phone"] = value.strip()
    if "address" in data:
        value = data["address"]
        if value is None:
            cleaned["address"] = None
        elif not isinstance(value, str):
            return {}, "address must be a string or null"
        else:
            cleaned["address"] = value.strip() or None
    return cleaned, None


class LibraryHTTPServer(ThreadingHTTPServer):
    daemon_threads: bool = True

    def __init__(self, server_address: Tuple[str, int], handler_class: type[BaseHTTPRequestHandler], db_path: str = ":memory:") -> None:
        super().__init__(server_address, handler_class)
        self.store: LibraryStore = LibraryStore(db_path)


class LibraryRequestHandler(BaseHTTPRequestHandler):
    server: LibraryHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        return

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

    def do_HEAD(self) -> None:
        self._handle_request("HEAD")

    def do_OPTIONS(self) -> None:
        self._handle_request("OPTIONS")

    def _send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _method_not_allowed(self) -> None:
        self.send_response(405)
        self.send_header("Allow", "GET, POST, PUT, PATCH, DELETE")
        self.send_header("Content-Type", "application/json")
        body: bytes = json.dumps({"error": "Method not allowed"}).encode("utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _read_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length_raw: Optional[str] = self.headers.get("Content-Length")
        if length_raw is None:
            return None, "Request body is required"
        try:
            length: int = int(length_raw)
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return None, "Request body is required"
        raw: bytes = self.rfile.read(length)
        try:
            text: str = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None, "Request body must be valid UTF-8"
        try:
            parsed: Any = json.loads(text)
        except json.JSONDecodeError:
            return None, "Invalid JSON"
        if not isinstance(parsed, dict):
            return None, "JSON body must be an object"
        return parsed, None

    @staticmethod
    def _query_first(query: Dict[str, List[str]], key: str, default: Optional[str] = None) -> Optional[str]:
        values: List[str] = query.get(key, [])
        return values[0] if values else default

    def _parse_pagination(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
        page_raw: Optional[str] = self._query_first(query, "page", "1")
        page_size_raw: Optional[str] = self._query_first(query, "page_size", str(DEFAULT_PAGE_SIZE))
        try:
            page: int = int(page_raw) if page_raw is not None else 1
        except (ValueError, TypeError):
            return 1, DEFAULT_PAGE_SIZE, "page must be a positive integer"
        try:
            page_size: int = int(page_size_raw) if page_size_raw is not None else DEFAULT_PAGE_SIZE
        except (ValueError, TypeError):
            return 1, DEFAULT_PAGE_SIZE, "page_size must be a positive integer"
        if page < 1:
            return 1, DEFAULT_PAGE_SIZE, "page must be >= 1"
        if page_size < 1 or page_size > MAX_PAGE_SIZE:
            return 1, DEFAULT_PAGE_SIZE, f"page_size must be between 1 and {MAX_PAGE_SIZE}"
        return page, page_size, None

    @staticmethod
    def _parse_id(raw: str) -> Optional[int]:
        try:
            value: int = int(raw)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    def _paginated_response(self, items: List[Dict[str, Any]], total: int, page: int, page_size: int) -> None:
        total_pages: int = (total + page_size - 1) // page_size if total > 0 else 0
        self._send_json(200, {"items": items, "page": page, "page_size": page_size, "total": total, "total_pages": total_pages})

    def _handle_request(self, method: str) -> None:
        try:
            parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
            path: str = parsed.path
            if len(path) > 1 and path.endswith("/"):
                path = path.rstrip("/")
            segments: List[str] = [seg for seg in path.split("/") if seg]
            query: Dict[str, List[str]] = urllib.parse.parse_qs(parsed.query)
            if not segments:
                if method == "GET":
                    self._send_json(200, {"status": "ok"})
                else:
                    self._method_not_allowed()
                return
            resource: str = segments[0]
            if resource not in ("books", "members", "loans"):
                self._send_error(404, "Not found")
                return
            if len(segments) == 1:
                if method == "GET":
                    if resource == "books":
                        self._list_books(query)
                    elif resource == "members":
                        self._list_members(query)
                    else:
                        self._list_loans(query)
                elif method == "POST":
                    if resource == "books":
                        self._create_book()
                    elif resource == "members":
                        self._create_member()
                    else:
                        self._create_loan()
                else:
                    self._method_not_allowed()
                return
            if len(segments) == 3 and resource == "loans" and segments[2] == "return":
                if method == "POST":
                    self._return_loan(segments[1])
                else:
                    self._method_not_allowed()
                return
            if len(segments) == 2:
                if method == "GET":
                    if resource == "books":
                        self._get_book(segments[1])
                    elif resource == "members":
                        self._get_member(segments[1])
                    else:
                        self._get_loan(segments[1])
                elif method in ("PUT", "PATCH"):
                    if resource == "books":
                        self._update_book(segments[1])
                    elif resource == "members":
                        self._update_member(segments[1])
                    else:
                        self._update_loan(segments[1])
                elif method == "DELETE":
                    if resource == "books":
                        self._delete_book(segments[1])
                    elif resource == "members":
                        self._delete_member(segments[1])
                    else:
                        self._delete_loan(segments[1])
                else:
                    self._method_not_allowed()
                return
            self._send_error(404, "Not found")
        except BrokenPipeError:
            return
        except Exception as exc:
            self._send_error(500, f"Internal server error: {exc}")

    # Books handlers
    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page, page_size, err = self._parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        search: Optional[str] = self._query_first(query, "q") or self._query_first(query, "search")
        title: Optional[str] = self._query_first(query, "title")
        author: Optional[str] = self._query_first(query, "author")
        items, total = self.server.store.list_books(search=search, title=title, author=author, page=page, page_size=page_size)
        self._paginated_response(items, total, page, page_size)

    def _create_book(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        cleaned, err = validate_book_payload(data, require_all=True)
        if err:
            self._send_error(400, err)
            return
        try:
            book: Dict[str, Any] = self.server.store.create_book(cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "A book with this ISBN already exists")
            return
        self._send_json(201, book)

    def _get_book(self, raw_id: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        book: Optional[Dict[str, Any]] = self.server.store.get_book(book_id)
        if book is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, book)

    def _update_book(self, raw_id: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        if self.server.store.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        cleaned, err = validate_book_payload(data, require_all=False)
        if err:
            self._send_error(400, err)
            return
        if not cleaned:
            self._send_error(400, "No valid fields to update")
            return
        try:
            updated: Optional[Dict[str, Any]] = self.server.store.update_book(book_id, cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "A book with this ISBN already exists")
            return
        if updated is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, updated)

    def _delete_book(self, raw_id: str) -> None:
        book_id: Optional[int] = self._parse_id(raw_id)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        if self.server.store.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        if self.server.store.book_has_open_loan(book_id):
            self._send_error(409, "Book has open loans and cannot be deleted")
            return
        self.server.store.delete_book(book_id)
        self._send_no_content()

    # Members handlers
    def _list_members(self, query: Dict[str, List[str]]) -> None:
        page, page_size, err = self._parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        search: Optional[str] = self._query_first(query, "q") or self._query_first(query, "search")
        items, total = self.server.store.list_members(search=search, page=page, page_size=page_size)
        self._paginated_response(items, total, page, page_size)

    def _create_member(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        cleaned, err = validate_member_payload(data, require_all=True)
        if err:
            self._send_error(400, err)
            return
        try:
            member: Dict[str, Any] = self.server.store.create_member(cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "A member with this email already exists")
            return
        self._send_json(201, member)

    def _get_member(self, raw_id: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        member: Optional[Dict[str, Any]] = self.server.store.get_member(member_id)
        if member is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, member)

    def _update_member(self, raw_id: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        if self.server.store.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        cleaned, err = validate_member_payload(data, require_all=False)
        if err:
            self._send_error(400, err)
            return
        if not cleaned:
            self._send_error(400, "No valid fields to update")
            return
        try:
            updated: Optional[Dict[str, Any]] = self.server.store.update_member(member_id, cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "A member with this email already exists")
            return
        if updated is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, updated)

    def _delete_member(self, raw_id: str) -> None:
        member_id: Optional[int] = self._parse_id(raw_id)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        if self.server.store.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        if self.server.store.member_has_open_loans(member_id):
            self._send_error(409, "Member has open loans and cannot be deleted")
            return
        self.server.store.delete_member(member_id)
        self._send_no_content()

    # Loans handlers
    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        page, page_size, err = self._parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        member_id: Optional[int] = None
        book_id: Optional[int] = None
        status: Optional[str] = None
        member_raw: Optional[str] = self._query_first(query, "member_id")
        if member_raw is not None:
            try:
                member_id = int(member_raw)
            except ValueError:
                self._send_error(400, "member_id must be an integer")
                return
            if member_id <= 0:
                self._send_error(400, "member_id must be positive")
                return
        book_raw: Optional[str] = self._query_first(query, "book_id")
        if book_raw is not None:
            try:
                book_id = int(book_raw)
            except ValueError:
                self._send_error(400, "book_id must be an integer")
                return
            if book_id <= 0:
                self._send_error(400, "book_id must be positive")
                return
        status_raw: Optional[str] = self._query_first(query, "status")
        if status_raw is not None:
            if status_raw not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
            status = status_raw
        items, total = self.server.store.list_loans(member_id=member_id, book_id=book_id, status=status, page=page, page_size=page_size)
        self._paginated_response(items, total, page, page_size)

    def _create_loan(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        if "member_id" not in data:
            self._send_error(400, "member_id is required")
            return
        if "book_id" not in data:
            self._send_error(400, "book_id is required")
            return
        if not _is_int(data["member_id"]) or data["member_id"] <= 0:
            self._send_error(400, "member_id must be a positive integer")
            return
        if not _is_int(data["book_id"]) or data["book_id"] <= 0:
            self._send_error(400, "book_id must be a positive integer")
            return
        member_id: int = data["member_id"]
        book_id: int = data["book_id"]
        today: date = date.today()
        loan_date_value: date = today
        if "loan_date" in data and data["loan_date"] is not None:
            parsed_loan: Optional[date] = _parse_date(data["loan_date"])
            if parsed_loan is None:
                self._send_error(400, "loan_date must be a valid date in YYYY-MM-DD format")
                return
            loan_date_value = parsed_loan
        if "due_date" in data and data["due_date"] is not None:
            parsed_due: Optional[date] = _parse_date(data["due_date"])
            if parsed_due is None:
                self._send_error(400, "due_date must be a valid date in YYYY-MM-DD format")
                return
            if parsed_due < today:
                self._send_error(400, "due_date must not be in the past")
                return
            if parsed_due < loan_date_value:
                self._send_error(400, "due_date must not be before loan_date")
                return
            due_date_value: date = parsed_due
        else:
            due_date_value = loan_date_value + timedelta(days=DEFAULT_LOAN_DAYS)
        if self.server.store.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        if self.server.store.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        if self.server.store.count_open_loans(member_id) >= MAX_OPEN_LOANS:
            self._send_error(409, f"Member has reached the limit of {MAX_OPEN_LOANS} open loans")
            return
        if self.server.store.book_has_open_loan(book_id):
            self._send_error(409, "Book is already on loan")
            return
        loan_data: Dict[str, Any] = {
            "book_id": book_id,
            "member_id": member_id,
            "loan_date": loan_date_value.isoformat(),
            "due_date": due_date_value.isoformat(),
            "return_date": None,
            "status": "open",
        }
        loan: Dict[str, Any] = self.server.store.create_loan(loan_data)
        self._send_json(201, loan)

    def _get_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        loan: Optional[Dict[str, Any]] = self.server.store.get_loan(loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, loan)

    def _update_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        existing: Optional[Dict[str, Any]] = self.server.store.get_loan(loan_id)
        if existing is None:
            self._send_error(404, "Loan not found")
            return
        if existing.get("status") == "returned":
            self._send_error(409, "Returned loan cannot be updated")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid request body")
            return
        if "due_date" not in data:
            self._send_error(400, "due_date is required")
            return
        parsed_due: Optional[date] = _parse_date(data["due_date"])
        if parsed_due is None:
            self._send_error(400, "due_date must be a valid date in YYYY-MM-DD format")
            return
        if parsed_due < date.today():
            self._send_error(400, "due_date must not be in the past")
            return
        updated: Optional[Dict[str, Any]] = self.server.store.update_loan(loan_id, {"due_date": parsed_due.isoformat()})
        if updated is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, updated)

    def _return_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        loan: Optional[Dict[str, Any]] = self.server.store.get_loan(loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        if loan.get("status") != "open" or loan.get("return_date") is not None:
            self._send_error(409, "Loan is already returned")
            return
        updated: Optional[Dict[str, Any]] = self.server.store.return_loan(loan_id, date.today().isoformat())
        if updated is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, updated)

    def _delete_loan(self, raw_id: str) -> None:
        loan_id: Optional[int] = self._parse_id(raw_id)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        if self.server.store.get_loan(loan_id) is None:
            self._send_error(404, "Loan not found")
            return
        self.server.store.delete_loan(loan_id)
        self._send_no_content()


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> LibraryHTTPServer:
    return LibraryHTTPServer((host, port), LibraryRequestHandler, db_path=db_path)


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "library.db") -> None:
    server: LibraryHTTPServer = create_server(host, port, db_path)
    print(f"Library API running on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
        server.server_close()


class LibraryApiTest(unittest.TestCase):
    server: LibraryHTTPServer
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0, ":memory:")
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host: str = cls.server.server_address[0]
        port: int = cls.server.server_address[1]
        cls.base_url = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method: str, path: str, body: Any = None, raw_body: Optional[str] = None) -> Tuple[int, Any]:
        url: str = self.base_url + path
        data_bytes: Optional[bytes] = None
        headers: Dict[str, str] = {}
        if raw_body is not None:
            data_bytes = raw_body.encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif body is not None:
            data_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(url, data=data_bytes, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                raw: str = resp.read().decode("utf-8")
                parsed: Any = json.loads(raw) if raw and resp.status != 204 else None
                return resp.status, parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            parsed = json.loads(raw) if raw else None
            return exc.code, parsed

    def unique_suffix(self) -> str:
        return uuid.uuid4().hex[:8]

    def create_book(self, **overrides: Any) -> Dict[str, Any]:
        suffix: str = self.unique_suffix()
        payload: Dict[str, Any] = {
            "title": f"Book {suffix}",
            "author": f"Author {suffix}",
            "isbn": f"978-{suffix}",
            "published_year": 2020,
            "genre": "Fiction",
        }
        payload.update(overrides)
        status, body = self.request("POST", "/books", payload)
        self.assertEqual(status, 201, body)
        return body

    def create_member(self, **overrides: Any) -> Dict[str, Any]:
        suffix: str = self.unique_suffix()
        payload: Dict[str, Any] = {
            "name": f"Member {suffix}",
            "email": f"user-{suffix}@example.com",
            "phone": "123456789",
            "address": "1 Main St",
        }
        payload.update(overrides)
        status, body = self.request("POST", "/members", payload)
        self.assertEqual(status, 201, body)
        return body

    def borrow(self, member_id: int, book_id: int, **kwargs: Any) -> Tuple[int, Any]:
        payload: Dict[str, Any] = {"member_id": member_id, "book_id": book_id}
        payload.update(kwargs)
        return self.request("POST", "/loans", payload)

    def test_health(self) -> None:
        status, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body.get("status"), "ok")

    def test_unknown_route(self) -> None:
        status, body = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_create_and_get_book(self) -> None:
        book = self.create_book(title="My Title")
        status, fetched = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["title"], "My Title")
        self.assertEqual(fetched["id"], book["id"])

    def test_create_book_missing_title(self) -> None:
        status, body = self.request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_type(self) -> None:
        status, body = self.request("POST", "/books", {"title": 123, "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_json(self) -> None:
        status, body = self.request("POST", "/books", raw_body="{ invalid")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_duplicate_isbn(self) -> None:
        book = self.create_book()
        status, body = self.request("POST", "/books", {"title": "Other", "author": "Other", "isbn": book["isbn"]})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_get_book_not_found(self) -> None:
        status, _ = self.request("GET", "/books/999999999")
        self.assertEqual(status, 404)

    def test_get_book_invalid_id(self) -> None:
        status, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_pagination(self) -> None:
        self.create_book()
        self.create_book()
        self.create_book()
        status, body = self.request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["page_size"], 2)
        self.assertEqual(len(body["items"]), 2)
        self.assertGreaterEqual(body["total"], 3)
        self.assertEqual(body["total_pages"], (body["total"] + 1) // 2)

    def test_list_books_invalid_pagination(self) -> None:
        status, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?page_size=abc")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?page_size=0")
        self.assertEqual(status, 400)

    def test_search_books_by_title_q(self) -> None:
        suffix = self.unique_suffix()
        title = f"UniqueTitle{suffix}"
        self.create_book(title=title, author="Someone")
        status, body = self.request("GET", f"/books?q={urllib.parse.quote(title)}")
        self.assertEqual(status, 200)
        titles = [item["title"] for item in body["items"]]
        self.assertIn(title, titles)

    def test_search_books_by_author_q(self) -> None:
        suffix = self.unique_suffix()
        author = f"UniqueAuthor{suffix}"
        self.create_book(author=author)
        status, body = self.request("GET", f"/books?q={urllib.parse.quote(author)}")
        self.assertEqual(status, 200)
        authors = [item["author"] for item in body["items"]]
        self.assertIn(author, authors)

    def test_search_books_title_param(self) -> None:
        suffix = self.unique_suffix()
        title = f"ParamTitle{suffix}"
        self.create_book(title=title)
        status, body = self.request("GET", f"/books?title={urllib.parse.quote(title)}")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["title"] == title for item in body["items"]))

    def test_search_books_author_param(self) -> None:
        suffix = self.unique_suffix()
        author = f"ParamAuthor{suffix}"
        self.create_book(author=author)
        status, body = self.request("GET", f"/books?author={urllib.parse.quote(author)}")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["author"] == author for item in body["items"]))

    def test_update_book(self) -> None:
        book = self.create_book()
        status, updated = self.request("PUT", f"/books/{book['id']}", {"title": "New Title", "author": book["author"], "isbn": book["isbn"]})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "New Title")

    def test_update_book_not_found(self) -> None:
        status, _ = self.request("PUT", "/books/999999999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)

    def test_update_book_invalid(self) -> None:
        book = self.create_book()
        status, _ = self.request("PUT", f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book = self.create_book()
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status, _ = self.request("DELETE", "/books/999999999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)

    def test_method_not_allowed(self) -> None:
        status, _ = self.request("DELETE", "/books")
        self.assertEqual(status, 405)
        status, _ = self.request("PATCH", "/books")
        self.assertEqual(status, 405)

    def test_create_and_get_member(self) -> None:
        member = self.create_member(name="Alice")
        status, fetched = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["name"], "Alice")

    def test_create_member_invalid_email(self) -> None:
        status, _ = self.request("POST", "/members", {"name": "Bob", "email": "not-an-email"})
        self.assertEqual(status, 400)

    def test_create_member_missing_name(self) -> None:
        status, _ = self.request("POST", "/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        member = self.create_member()
        status, _ = self.request("POST", "/members", {"name": "Other", "email": member["email"]})
        self.assertEqual(status, 409)

    def test_get_member_not_found(self) -> None:
        status, _ = self.request("GET", "/members/999999999")
        self.assertEqual(status, 404)

    def test_list_members_pagination(self) -> None:
        self.create_member()
        self.create_member()
        status, body = self.request("GET", "/members?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertGreaterEqual(body["total"], 2)

    def test_list_members_invalid_pagination(self) -> None:
        status, _ = self.request("GET", "/members?page=abc")
        self.assertEqual(status, 400)

    def test_update_member(self) -> None:
        member = self.create_member()
        status, updated = self.request("PUT", f"/members/{member['id']}", {"name": "Updated Name", "email": member["email"]})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Updated Name")

    def test_update_member_not_found(self) -> None:
        status, _ = self.request("PUT", "/members/999999999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)

    def test_update_member_invalid(self) -> None:
        member = self.create_member()
        status, _ = self.request("PUT", f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member = self.create_member()
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_delete_member_not_found(self) -> None:
        status, _ = self.request("DELETE", "/members/999999999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, _ = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_borrow_success_default_due_date(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        self.assertEqual(loan["status"], "open")
        self.assertEqual(loan["member_id"], member["id"])
        self.assertEqual(loan["book_id"], book["id"])
        due = _parse_date(loan["due_date"])
        loan_date = _parse_date(loan["loan_date"])
        self.assertIsNotNone(due)
        self.assertIsNotNone(loan_date)
        self.assertEqual((due - loan_date).days, DEFAULT_LOAN_DAYS)

    def test_borrow_with_explicit_due_date(self) -> None:
        member = self.create_member()
        book = self.create_book()
        due = (date.today() + timedelta(days=10)).isoformat()
        status, loan = self.borrow(member["id"], book["id"], due_date=due)
        self.assertEqual(status, 201)
        self.assertEqual(loan["due_date"], due)

    def test_borrow_missing_fields(self) -> None:
        status, _ = self.request("POST", "/loans", {"member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/loans", {"book_id": 1})
        self.assertEqual(status, 400)

    def test_borrow_invalid_id_type(self) -> None:
        status, _ = self.request("POST", "/loans", {"member_id": "1", "book_id": 1})
        self.assertEqual(status, 400)

    def test_borrow_member_not_found(self) -> None:
        book = self.create_book()
        status, _ = self.borrow(999999999, book["id"])
        self.assertEqual(status, 404)

    def test_borrow_book_not_found(self) -> None:
        member = self.create_member()
        status, _ = self.borrow(member["id"], 999999999)
        self.assertEqual(status, 404)

    def test_borrow_invalid_due_date(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, _ = self.borrow(member["id"], book["id"], due_date="not-a-date")
        self.assertEqual(status, 400)
        status, _ = self.borrow(member["id"], book["id"], due_date=(date.today() - timedelta(days=1)).isoformat())
        self.assertEqual(status, 400)

    def test_borrow_limit_three(self) -> None:
        member = self.create_member()
        books = [self.create_book() for _ in range(4)]
        for book in books[:3]:
            status, _ = self.borrow(member["id"], book["id"])
            self.assertEqual(status, 201)
        status, body = self.borrow(member["id"], books[3]["id"])
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_borrow_book_unavailable(self) -> None:
        member1 = self.create_member()
        member2 = self.create_member()
        book = self.create_book()
        status, _ = self.borrow(member1["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.borrow(member2["id"], book["id"])
        self.assertEqual(status, 409)

    def test_list_loans_pagination(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, body = self.request("GET", "/loans?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertIn("items", body)
        self.assertIn("total", body)
        self.assertTrue(any(item["id"] == loan["id"] for item in body["items"]) or body["total"] > 0)

    def test_list_loans_filter_member(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, body = self.request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == loan["id"] for item in body["items"]))

    def test_list_loans_filter_status(self) -> None:
        status, body = self.request("GET", "/loans?status=open")
        self.assertEqual(status, 200)
        self.assertTrue(all(item["status"] == "open" for item in body["items"]))

    def test_list_loans_invalid_filter(self) -> None:
        status, _ = self.request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/loans?status=invalid")
        self.assertEqual(status, 400)

    def test_get_loan_and_not_found(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, fetched = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], loan["id"])
        status, _ = self.request("GET", "/loans/999999999")
        self.assertEqual(status, 404)

    def test_return_loan(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, returned = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(returned["status"], "returned")
        self.assertIsNotNone(returned["return_date"])

    def test_return_already_returned(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, _ = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_return_not_found(self) -> None:
        status, _ = self.request("POST", "/loans/999999999/return")
        self.assertEqual(status, 404)

    def test_update_loan_due_date(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        new_due = (date.today() + timedelta(days=30)).isoformat()
        status, updated = self.request("PUT", f"/loans/{loan['id']}", {"due_date": new_due})
        self.assertEqual(status, 200)
        self.assertEqual(updated["due_date"], new_due)

    def test_update_loan_not_found(self) -> None:
        status, _ = self.request("PUT", "/loans/999999999", {"due_date": (date.today() + timedelta(days=5)).isoformat()})
        self.assertEqual(status, 404)

    def test_update_loan_invalid_due_date(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": (date.today() - timedelta(days=1)).isoformat()})
        self.assertEqual(status, 400)

    def test_update_returned_loan(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": (date.today() + timedelta(days=5)).isoformat()})
        self.assertEqual(status, 409)

    def test_delete_loan(self) -> None:
        member = self.create_member()
        book = self.create_book()
        status, loan = self.borrow(member["id"], book["id"])
        self.assertEqual(status, 201)
        status, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_delete_loan_not_found(self) -> None:
        status, _ = self.request("DELETE", "/loans/999999999")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
