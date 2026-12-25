```python
#!/usr/bin/env python3
"""Library REST API using only the standard library (http.server + sqlite3)."""
import json
import math
import sqlite3
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import urllib.request
import urllib.error


class ApiError(Exception):
    def __init__(self, status: int, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details


class Database:
    def __init__(self, path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.executescript("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL REFERENCES books(id),
                    member_id INTEGER NOT NULL REFERENCES members(id),
                    borrowed_at TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_at TEXT,
                    status TEXT NOT NULL DEFAULT 'open'
                );
            """)
            self.conn.commit()

    def query(self, sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: Tuple = ()) -> sqlite3.Cursor:
        with self.lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur


class LibraryHTTPServer(ThreadingHTTPServer):
    def __init__(self, address: Tuple[str, int], handler_class: type, db_path: str = ":memory:") -> None:
        self.db = Database(db_path)
        super().__init__(address, handler_class)


class Handler(BaseHTTPRequestHandler):
    server: LibraryHTTPServer
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    # ---------- plumbing ----------
    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def _handle(self, method: str) -> None:
        try:
            self._route(method)
        except ApiError as e:
            self._error(e.status, e.message, e.details)
        except Exception:
            self._error(500, "Internal server error")

    def _route(self, method: str) -> None:
        parsed = urlparse(self.path)
        segments = [s for s in parsed.path.split("/") if s]
        query = parse_qs(parsed.query, keep_blank_values=True)
        if not segments:
            raise ApiError(404, "Not found")
        resource = segments[0]
        if resource == "books":
            self._route_books(method, segments, query)
        elif resource == "members":
            self._route_members(method, segments, query)
        elif resource == "loans":
            self._route_loans(method, segments, query)
        else:
            raise ApiError(404, "Not found")

    def _route_books(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                return self._list_books(query)
            if method == "POST":
                return self._create_book()
            raise ApiError(405, "Method not allowed")
        if len(segments) == 2:
            book_id = self._parse_id(segments[1])
            if method == "GET":
                return self._get_book(book_id)
            if method == "PUT":
                return self._update_book(book_id)
            if method == "DELETE":
                return self._delete_book(book_id)
            raise ApiError(405, "Method not allowed")
        raise ApiError(404, "Not found")

    def _route_members(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                return self._list_members(query)
            if method == "POST":
                return self._create_member()
            raise ApiError(405, "Method not allowed")
        if len(segments) == 2:
            member_id = self._parse_id(segments[1])
            if method == "GET":
                return self._get_member(member_id)
            if method == "PUT":
                return self._update_member(member_id)
            if method == "DELETE":
                return self._delete_member(member_id)
            raise ApiError(405, "Method not allowed")
        raise ApiError(404, "Not found")

    def _route_loans(self, method: str, segments: List[str], query: Dict[str, List[str]]) -> None:
        if len(segments) == 1:
            if method == "GET":
                return self._list_loans(query)
            raise ApiError(405, "Method not allowed")
        if len(segments) == 2 and segments[1] == "borrow":
            if method == "POST":
                return self._borrow()
            raise ApiError(405, "Method not allowed")
        if len(segments) == 2:
            loan_id = self._parse_id(segments[1])
            if method == "GET":
                return self._get_loan(loan_id)
            raise ApiError(405, "Method not allowed")
        if len(segments) == 3 and segments[2] == "return":
            loan_id = self._parse_id(segments[1])
            if method == "POST":
                return self._return_loan(loan_id)
            raise ApiError(405, "Method not allowed")
        raise ApiError(404, "Not found")

    # ---------- helpers ----------
    def _send_json(self, status: int, payload: Any) -> None:
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _error(self, status: int, message: str, details: Any = None) -> None:
        payload: Dict[str, Any] = {"error": message}
        if details is not None:
            payload["details"] = details
        self._send_json(status, payload)

    def _read_json(self) -> Dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise ApiError(400, "Invalid Content-Length")
        if length <= 0:
            raise ApiError(400, "Request body must be a JSON object")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "Invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError(400, "Request body must be a JSON object")
        return data

    def _parse_id(self, raw: str) -> int:
        try:
            value = int(raw)
        except ValueError:
            raise ApiError(400, "Invalid id")
        if value < 1:
            raise ApiError(400, "Invalid id")
        return value

    def _pagination(self, query: Dict[str, List[str]]) -> Tuple[int, int]:
        raw_page = query.get("page", ["1"])[0]
        raw_per = query.get("per_page", ["10"])[0]
        try:
            page = int(raw_page)
        except ValueError:
            raise ApiError(400, "'page' must be an integer")
        try:
            per_page = int(raw_per)
        except ValueError:
            raise ApiError(400, "'per_page' must be an integer")
        if page < 1:
            raise ApiError(400, "'page' must be >= 1")
        if per_page < 1 or per_page > 100:
            raise ApiError(400, "'per_page' must be between 1 and 100")
        return page, per_page

    def _require_str(self, data: Dict[str, Any], field: str, max_len: int = 200) -> str:
        v = data.get(field)
        if not isinstance(v, str) or not v.strip():
            raise ApiError(400, f"'{field}' is required and must be a non-empty string")
        v = v.strip()
        if len(v) > max_len:
            raise ApiError(400, f"'{field}' must be at most {max_len} characters")
        return v

    def _optional_str(self, data: Dict[str, Any], field: str, max_len: int = 200) -> Optional[str]:
        v = data.get(field)
        if v is None:
            return None
        if not isinstance(v, str):
            raise ApiError(400, f"'{field}' must be a string")
        v = v.strip()
        if not v:
            return None
        if len(v) > max_len:
            raise ApiError(400, f"'{field}' must be at most {max_len} characters")
        return v

    def _require_int(self, data: Dict[str, Any], field: str) -> int:
        v = data.get(field)
        if isinstance(v, bool) or not isinstance(v, int):
            raise ApiError(400, f"'{field}' is required and must be an integer")
        if v < 1:
            raise ApiError(400, f"'{field}' must be a positive integer")
        return v

    def _optional_date(self, v: Any) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ApiError(400, "'due_date' must be a string in YYYY-MM-DD format")
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ApiError(400, "'due_date' must be in YYYY-MM-DD format")
        return v

    def _optional_email(self, v: Any) -> Optional[str]:
        if v is None:
            return None
        if not isinstance(v, str):
            raise ApiError(400, "'email' must be a string")
        v = v.strip()
        if not v:
            return None
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ApiError(400, "'email' must be a valid email address")
        return v

    # ---------- books ----------
    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page, per_page = self._pagination(query)
        search = (query.get("search", [""])[0] or "").strip()
        where = ""
        params: List[Any] = []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = [f"%{search}%", f"%{search}%"]
        total = self.server.db.query_one(f"SELECT COUNT(*) AS c FROM books {where}", tuple(params))["c"]
        offset = (page - 1) * per_page
        rows = self.server.db.query(
            f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
            tuple(params + [per_page, offset]),
        )
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": math.ceil(total / per_page) if total else 0,
        })

    def _create_book(self) -> None:
        data = self._read_json()
        title = self._require_str(data, "title")
        author = self._require_str(data, "author")
        isbn = self._optional_str(data, "isbn", 50)
        now = datetime.now(timezone.utc).isoformat()
        cur = self.server.db.execute(
            "INSERT INTO books (title, author, isbn, created_at) VALUES (?, ?, ?, ?)",
            (title, author, isbn, now),
        )
        row = self.server.db.query_one("SELECT * FROM books WHERE id = ?", (cur.lastrowid,))
        self._send_json(201, dict(row))

    def _get_book(self, book_id: int) -> None:
        row = self.server.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        if row is None:
            raise ApiError(404, "Book not found")
        self._send_json(200, dict(row))

    def _update_book(self, book_id: int) ->