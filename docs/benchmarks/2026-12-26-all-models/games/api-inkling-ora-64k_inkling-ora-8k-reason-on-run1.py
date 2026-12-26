#!/usr/bin/env python3
"""Library REST API — standard library only (http.server + sqlite3).

Endpoints
  GET    /health
  GET    /books?q=&page=&page_size=        list/search books
  POST   /books                            create book
  GET    /books/{id}                       read book
  PUT    /books/{id}                       update book
  DELETE /books/{id}                       delete book
  GET    /members?q=&page=&page_size=      list/search members
  POST   /members                          create member
  GET    /members/{id}                     read member
  PUT    /members/{id}                     update member
  DELETE /members/{id}                     delete member
  GET    /loans?member_id=&book_id=&status=&page=&page_size=
  POST   /loans                            borrow (limit: 3 open loans/member)
  GET    /loans/{id}                       read loan
  PUT    /loans/{id}                       update open loan (due_date)
  DELETE /loans/{id}                       delete a returned loan
  POST   /loans/{id}/return                return loan

Run: python library_api.py [--host HOST] [--port PORT] [--db PATH]
Tests: python -m unittest -v (runs automatically in __main__ when run directly)
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import traceback
import unittest
import urllib.error
import urllib.request
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

# ---------------------------------------------------------------------------
# Errors and validation
# ---------------------------------------------------------------------------

class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _require_string(value: object, field: str, max_len: int = 200) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"'{field}' must be a non-empty string")
    text = value.strip()
    if len(text) > max_len:
        raise ApiError(400, f"'{field}' must be at most {max_len} characters")
    return text


def _optional_int(value: object, field: str, minimum: int | None = None,
                  maximum: int | None = None) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' must be an integer")
    if minimum is not None and value < minimum:
        raise ApiError(400, f"'{field}' must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ApiError(400, f"'{field}' must be <= {maximum}")
    return value


def _optional_date(value: object, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a string in YYYY-MM-DD format")
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, f"'{field}' must be a string in YYYY-MM-DD format")
    return value


def _like_escape(q: str) -> str:
    return q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _int_query(raw: str | None, default: int, field: str, minimum: int, maximum: int) -> int:
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, f"'{field}' must be an integer")
    if value < minimum or value > maximum:
        raise ApiError(400, f"'{field}' must be between {minimum} and {maximum}")
    return value


def _today() -> str:
    return datetime.date.today().isoformat()


def _now_iso() -> str:
    return datetime.datetime.now().replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER,
    available INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT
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
CREATE INDEX IF NOT EXISTS idx_books_search ON books(title, author);
CREATE INDEX IF NOT EXISTS idx_loans_status ON loans(status);
"""


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def wipe(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            conn.commit()


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

class ApiHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"
    max_request_bytes = 1_000_000

    def log_message(self, format: str, *args: object) -> None:  # quiet for tests
        pass

    # -- dispatch -----------------------------------------------------------

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Allow", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _dispatch(self, method: str) -> None:
        try:
            url = urlparse(self.path)
            parts = [p for p in url.path.split("/") if p]
            query = dict(parse_qsl(url.query, keep_blank_values=True))
            body = self._read_json() if method in ("POST", "PUT") else None
            status, payload = self._handle(method, parts, query, body)
            self._send_json(status, payload)
        except ApiError as exc:
            self._send_json(exc.status, {"error": exc.message, "code": exc.status})
        except Exception:
            traceback.print_exc()
            self._send_json(500, {"error": "internal server error", "code": 500})

    def _handle(self, method: str, parts: list[str], query: dict,
                body: dict | None) -> tuple[int, dict | None]:
        if not parts:
            return 404, {"error": "not found", "code": 404}

        resource, rest = parts[0], parts[1:]

        if resource == "health" and method == "GET" and not rest:
            return 200, {"status": "ok"}

        if resource == "books":
            if not rest:
                if method == "GET":
                    return self._list_books(query)
                if method == "POST":
                    return self._create_book(body)
                raise ApiError(405, "method not allowed")
            if len(rest) == 1:
                bid = self._parse_id(rest[0], "book id")
                if method == "GET":
                    return self._get_book(bid)
                if method == "PUT":
                    return self._update_book(bid, body)
                if method == "DELETE":
                    return self._delete_book(bid)
                raise ApiError(405, "method not allowed")
            raise ApiError(404, "not found")

        if resource == "members":
            if not rest:
                if method == "GET":
                    return self._list_members(query)
                if method == "POST":
                    return self._create_member(body)
                raise ApiError(405, "method not allowed")
            if len(rest) == 1:
                mid = self._parse_id(rest[0], "member id")
                if method == "GET":
                    return self._get_member(mid)
                if method == "PUT":
                    return self._update_member(mid, body)
                if method == "DELETE":
                    return self._delete_member(mid)
                raise ApiError(405, "method not allowed")
            raise ApiError(404, "not found")

        if resource == "loans":
            if not rest:
                if method == "GET":
                    return self._list_loans(query)
                if method == "POST":
                    return self._borrow(body)
                raise ApiError(405, "method not allowed")
            if len(rest) == 1:
                lid = self._parse_id(rest[0], "loan id")
                if method == "GET":
                    return self._get_loan(lid)
                if method == "PUT":
                    return self._update_loan(lid, body)
                if method == "DELETE":
                    return self._delete_loan(lid)
                raise ApiError(405, "method not allowed")
            if len(rest) == 2 and rest[1] == "return":
                lid = self._parse_id(rest[0], "loan id")
                if method == "POST":
                    return self._return_loan(lid)
                raise ApiError(405, "method not allowed")
            raise ApiError(404, "not found")

        raise ApiError(404, "not found")

    # -- helpers --------------------------------------------------------------

    def _db(self) -> Database:
        return self.server.database  # type: ignore[return-value]

    def _parse_id(self, raw: str, label: str) -> int:
        try:
            value = int(raw)
        except ValueError:
            raise ApiError(400, f"invalid {label}: {raw!r}")
        if value < 1:
            raise ApiError(400, f"invalid {label}: {raw!r}")
        return value

    def _read_json(self) -> dict:
        content_type = (self.headers.get("Content-Type") or "").lower()
        if "application/json" not in content_type:
            raise ApiError(400, "Content-Type must be application/json")
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            raise ApiError(400, "request body is required")
        if length > self.max_request_bytes:
            raise ApiError(413, "request body too large")
        try:
            raw = self.rfile.read(length).decode("utf-8")
            data = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "request body must be valid JSON")
        if not isinstance(data, dict):
            raise ApiError(400, "request body must be a JSON object")
        return data

    def _send_json(self, status: int, payload: dict | None) -> None:
        data = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(data)

    def _envelope(self, items: list, page: int, page_size: int, total: int) -> dict:
        pages = (total + page_size - 1) // page_size if total else 0
        return {"items": items, "page": page, "page_size": page_size,
                "total": total, "pages": pages}

    def _get_book(self, bid: int) -> sqlite3.Row:
        with self._db()._connect() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (bid,)).fetchone()
        if row is None:
            raise ApiError(404, f"book {bid} not found")
        return row

    def _get_member(self, mid: int) -> sqlite3.Row:
        with self._db()._connect() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (mid,)).fetchone()
        if row is None:
            raise ApiError(404, f"member {mid} not found")
        return row

    def _get_loan(self, lid: int) -> sqlite3.Row:
        with self._db()._connect() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        if row is None:
            raise ApiError(404, f"loan {lid} not found")
        return row

    # -- books ----------------------------------------------------------------

    def _list_books(self, query: dict) -> tuple[int, dict]:
        page = _int_query(query.get("page"), 1, "page", 1, 10_000)
        page_size = _int_query(query.get("page_size"), 10, "page_size", 1, 100)
        q = (query.get("q") or "").strip()
        where, params = [], []
        if q:
            like = f"%{_like_escape(q)}%"
            where.append("(title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')")
            params.extend([like, like])
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        with self._db()._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM books {where_sql}", params).fetchone()["n"]
            rows = conn.execute(
                f"SELECT * FROM books {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                [*params, page_size, (page - 1) * page_size]).fetchall()
        return 200, self._envelope([dict(r) for r in rows], page, page_size, total)

    def _create_book(self, body: dict | None) -> tuple[int, dict]:
        if body is None:
            raise ApiError(400, "request body is required")
        title = _require_string(body.get("title"), "title")
        author = _require_string(body.get("author"), "author")
        year = _optional_int(body.get("year"), "year", 0, datetime.date.today().year + 1)
        available = _optional_int(body.get("available"), "available", 0, 1000)
        if available is None:
            available = 1
        with self._db()._connect() as conn:
            cur = conn.execute(
                "INSERT INTO books (title, author, year, available) VALUES (?, ?, ?, ?)",
                (title, author, year, available))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        return 201, dict(row)

    def _get_book(self, bid: int) -> tuple[int, dict]:
        return 200, dict(self._get_book(bid))

    def _update_book(self, bid: int, body: dict | None) -> tuple[int, dict]:
        row = self._get_book(bid)
        if body is None:
            raise ApiError(400, "request body is required")
        title, author, year, available = row["title"], row["author"], row["year"], row["available"]
        if "title" in body:
            title = _require_string(body["title"], "title")
        if "author" in body:
            author = _require_string(body["author"], "author")
        if "year" in body:
            year = _optional_int(body["year"], "year", 0, datetime.date.today().year + 1)
        if "available" in body:
            available = _optional_int(body["available"], "available", 0, 1000)
            if available is None:
                raise ApiError(400, "'available' must be an integer")
        if not any(k in body for k in ("title", "author", "year", "available")):
            raise ApiError(400, "body must contain at least one updatable field")
        with self._db()._connect() as conn:
            conn.execute(
                "UPDATE books SET title = ?, author = ?, year = ?, available = ? WHERE id = ?",
                (title, author, year, available, bid))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (bid,)).fetchone()
        return 200, dict(row)

    def _delete_book(self, bid: int) -> tuple[int, dict | None]:
        self._get_book(bid)
        with self._db()._connect() as conn:
            open_loans = conn.execute(
                "SELECT COUNT(*) AS n FROM loans WHERE book_id = ? AND status = 'open'",
                (bid,)).fetchone()["n"]
            if open_loans:
                raise ApiError(409, f"book {bid} has {open_loans} open loan(s); return them first")
            conn.execute("DELETE FROM books WHERE id = ?", (bid,))
            conn.commit()
        return 204, None

    # -- members ----------------------------------------------------------------

    def _list_members(self, query: dict) -> tuple[int, dict]:
        page = _int_query(query.get("page"), 1, "page", 1, 10_000)
        page_size = _int_query(query.get("page_size"), 10, "page_size", 1, 100)
        q = (query.get("q") or "").strip()
        where, params = [], []
        if q:
            like = f"%{_like_escape(q)}%"
            where.append("name LIKE ? ESCAPE '\\'")
            params.append(like)
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        with self._db()._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM members {where_sql}", params).fetchone()["n"]
            rows = conn.execute(
                f"SELECT * FROM members {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                [*params, page_size, (page - 1) * page_size]).fetchall()
        return 200, self._envelope([dict(r) for r in rows], page, page_size, total)

    def _validate_member_body(self, body: dict, partial: bool = False) -> tuple:
        name = body.get("name", None)
        if name is not None:
            name = _require_string(name, "name")
        elif not partial:
            raise ApiError(400, "'name' is required")
        email = body.get("email", None)
        if email is not None:
            email = _require_string(email, "email", 254)
            if "@" not in email or "." not in email.split("@", 1)[1]:
                raise ApiError(400, "'email' must be a valid email address")
        return name, email

    def _create_member(self, body: dict | None) -> tuple[int, dict]:
        if body is None:
            raise ApiError(400, "request body is required")
        name, email = self._validate_member_body(body)
        with self._db()._connect() as conn:
            cur = conn.execute("INSERT INTO members (name, email) VALUES (?, ?)", (name, email))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        return 201, dict(row)

    def _get_member(self, mid: int) -> tuple[int, dict]:
        return 200, dict(self._get_member(mid))

    def _update_member(self, mid: int, body: dict | None) -> tuple[int, dict]:
        row = self._get_member(mid)
        if body is None:
            raise ApiError(400, "request body is required")
        if not any(k in body for k in ("name", "email")):
            raise ApiError(400, "body must contain at least one updatable field")
        name, email = self._validate_member_body(body, partial=True)
        if name is None:
            name = row["name"]
        if email is None and "email" in body:
            email = None  # explicit clear
        elif "email" not in body:
            email = row["email"]
        with self._db()._connect() as conn:
            conn.execute("UPDATE members SET name = ?, email = ? WHERE id = ?", (name, email, mid))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id = ?", (mid,)).fetchone()
        return 200, dict(row)

    def _delete_member(self, mid: int) -> tuple[int, dict | None]:
        self._get_member(mid)
        with self._db()._connect() as conn:
            open_loans = conn.execute(
                "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND status = 'open'",
                (mid,)).fetchone()["n"]
            if open_loans:
                raise ApiError(409, f"member {mid} has {open_loans} open loan(s); return them first")
            conn.execute("DELETE FROM members WHERE id = ?", (mid,))
            conn.commit()
        return 204, None

    # -- loans ------------------------------------------------------------------

    def _list_loans(self, query: dict) -> tuple[int, dict]:
        page = _int_query(query.get("page"), 1, "page", 1, 10_000)
        page_size = _int_query(query.get("page_size"), 10, "page_size", 1, 100)
        where, params = [], []
        for key, col in (("member_id", "member_id"), ("book_id", "book_id")):
            raw = query.get(key)
            if raw is not None:
                try:
                    val = int(raw)
                except ValueError:
                    raise ApiError(400, f"'{key}' must be an integer")
                where.append(f"{col} = ?")
                params.append(val)
        status = query.get("status")
        if status is not None:
            if status not in ("open", "returned"):
                raise ApiError(400, "'status' must be 'open' or 'returned'")
            where.append("status = ?")
            params.append(status)
        where_sql = "WHERE " + " AND ".join(where) if where else ""
        with self._db()._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM loans {where_sql}", params).fetchone()["n"]
            rows = conn.execute(
                f"SELECT * FROM loans {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                [*params, page_size, (page - 1) * page_size]).fetchall()
        return 200, self._envelope([dict(r) for r in rows], page, page_size, total)

    def _borrow(self, body: dict | None) -> tuple[int, dict]:
        if body is None:
            raise ApiError(400, "request body is required")
        member_id = _optional_int(body.get("member_id"), "member_id", 1)
        book_id = _optional_int(body.get("book_id"), "book_id", 1)
        if member_id is None:
            raise ApiError(400, "'member_id' is required")
        if book_id is None:
            raise ApiError(400, "'book_id' is required")
        due_date = _optional_date(body.get("due_date"), "due_date")

        with self._db()._connect() as conn:
            member = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                raise ApiError(404, f"member {member_id} not found")
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise ApiError(404, f"book {book_id} not found")

            open_count = conn.execute(
                "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND status = 'open'",
                (member_id,)).fetchone()["n"]
            if open_count >= 3:
                raise ApiError(409, "member has reached the limit of 3 open loans")

            active = conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND status = 'open'",
                (book_id,)).fetchone()
            if active is not None:
                raise ApiError(409, f"book {book_id} is already on loan")

            borrowed_at = _today()
            if due_date is None:
                due_date = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
            elif due_date < borrowed_at:
                raise ApiError(400, "'due_date' cannot be before 'borrowed_at'")

            cur = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, status) "
                "VALUES (?, ?, ?, ?, 'open')",
                (book_id, member_id, borrowed_at, due_date))
            conn.execute("UPDATE books SET available = 0 WHERE id = ?", (book_id,))
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        return 201, dict(row)

    def _get_loan(self, lid: int) -> tuple[int, dict]:
        return 200, dict(self._get_loan(lid))

    def _update_loan(self, lid: int, body: dict | None) -> tuple[int, dict]:
        row = self._get_loan(lid)
        if body is None:
            raise ApiError(400, "request body is required")
        if row["status"] != "open":
            raise ApiError(409, f"loan {lid} is already returned")
        if "due_date" not in body:
            raise ApiError(400, "body must contain 'due_date'")
        due_date = _optional_date(body["due_date"], "due_date")
        if due_date is None:
            raise ApiError(400, "'due_date' must be a string in YYYY-MM-DD format")
        if due_date < row["borrowed_at"]:
            raise ApiError(400, "'due_date' cannot be before the borrow date")
        with self._db()._connect() as conn:
            conn.execute("UPDATE loans SET due_date = ? WHERE id = ?", (due_date, lid))
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        return 200, dict(row)

    def _return_loan(self, lid: int) -> tuple[int, dict]:
        row = self._get_loan(lid)
        if row["status"] == "returned":
            raise ApiError(409, f"loan {lid} is already returned")
        with self._db()._connect() as conn:
            conn.execute(
                "UPDATE loans SET status = 'returned', returned_at = ? WHERE id = ?",
                (_now_iso(), lid))
            conn.execute("UPDATE books SET available = 1 WHERE id = ?", (row["book_id"],))
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        return 200, dict(row)

    def _delete_loan(self, lid: int) -> tuple[int, dict | None]:
        row = self._get_loan(lid)
        if row["status"] != "returned":
            raise ApiError(409, f"loan {lid} is open; return it before deleting")
        with self._db()._connect() as conn:
            conn.execute("DELETE FROM loans WHERE id = ?", (lid,))
            conn.commit()
        return 204, None


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------

def create_server(host: str, port: int, db_path: str) -> ThreadingHTTPServer:
    db = Database(db_path)
    server = ThreadingHTTPServer((host, port), ApiHandler)
    server.database = db  # type: ignore[attr-defined]
    return server


def main() -> None:
    parser = ArgumentParser(description="Library REST API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", default="library.db")
    args = parser.parse_args()
    server = create_server(args.host, args.port, args.db)
    host, port = server.server_address[:2]
    print(f"Library API listening on http://{host}:{port} (db: {args.db})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="library_api_test_")
        cls.db_path = os.path.join(cls.tmpdir, "test.db")
        cls.server = create_server("127.0.0.1", 0, cls.db_path)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def setUp(self):
        self.server.database.wipe()

    def _request(self, method: str, path: str, body: dict | None = None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8")
            return e.code, (json.loads(raw) if raw else None)

    def _get(self, path): return self._request("GET", path)
    def _post(self, path, body=None): return self._request("POST", path, body)
    def _put(self, path, body): return self._request("PUT", path, body)
    def _delete(self, path): return self._request("DELETE", path)

    def _make_book(self, title="Dune", author="Herbert", **extra):
        payload = {"title": title, "author": author, **extra}
        status, data = self._post("/books", payload)
        self.assertEqual(status, 201)
        return data

    def _make_member(self, name="Alice", **extra):
        payload = {"name": name, **extra}
        status, data = self._post("/members", payload)
        self.assertEqual(status, 201)
        return data

    def _make_loan(self, member_id, book_id, **extra):
        payload = {"member_id": member_id, "book_id": book_id, **extra}
        status, data = self._post("/loans", payload)
        self.assertEqual(status, 201)
        return data

    # -- health & routing ------------------------------------------------------

    def test_health(self):
        status, data = self._get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_not_found(self):
        status, data = self._get("/nope")
        self.assertEqual(status, 404)
        self.assertEqual(data["code"], 404)

    def test_method_not_allowed(self):
        status, _ = self._post("/books/1", {"title": "x", "author": "y"})
        self.assertEqual(status, 405)

    # -- books ------------------------------------------------------------------

    def test_books_crud_and_list(self):
        status, book = self._post("/books", {"title": "Foundation", "author": "Asimov", "year": 1951})
        self.assertEqual(status, 201)
        self.assertEqual(book["title"], "Foundation")
        self.assertEqual(book["author"], "Asimov")
        self.assertEqual(book["year"], 1951)
        self.assertEqual(book["available"], 1)
        bid = book["id"]

        status, data = self._get(f"/books/{bid}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], bid)

        status, data = self._get("/books")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["page_size"], 10)
        self.assertEqual(len(data["items"]), 1)

        status, data = self._get("/books?q=Foundation")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._get("/books?q=Asimov")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._get("/books?q=zzz")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 0)

        self._make_book("Snow", "Martin")
        status, data = self._get("/books?page=2&page_size=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["page"], 2)
        self.assertEqual(data["page_size"], 1)
        self.assertEqual(data["total"], 2)
        self.assertEqual(len(data["items"]), 1)

        status, data = self._put(f"/books/{bid}", {"year": 1952, "available": 0})
        self.assertEqual(status, 200)
        self.assertEqual(data["year"], 1952)
        self.assertEqual(data["available"], 0)
        self.assertEqual(data["title"], "Foundation")

        status, _ = self._delete(f"/books/{bid}")
        self.assertEqual(status, 204)

        status, _ = self._get(f"/books/{bid}")
        self.assertEqual(status, 404)

    def test_books_validation(self):
        status, _ = self._post("/books", {"author": "Asimov"})
        self.assertEqual(status, 400)

        status, _ = self._post("/books", {"title": "  ", "author": "Asimov"})
        self.assertEqual(status, 400)

        status, _ = self._post("/books", {"title": "X", "author": "Y", "year": "abc"})
        self.assertEqual(status, 400)

        status, _ = self._post("/books", {"title": "X", "author": "Y", "year": 18000})
        self.assertEqual(status, 400)

        status, _ = self._post("/books", {"title": "X", "author": "Y", "available": -1})
        self.assertEqual(status, 400)

        status, _ = self._get("/books/abc")
        self.assertEqual(status, 400)

        status, _ = self._get("/books?page=0")
        self.assertEqual(status, 400)

    def test_books_conflict_delete_with_open_loan(self):
        book = self._make_book()
        member = self._make_member()
        self._make_loan(member["id"], book["id"])
        status, data = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 409)
        self.assertIn("open loan", data["error"])

    # -- members -----------------------------------------------------------------

    def test_members_crud_and_list(self):
        status, member = self._post("/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(member["name"], "Bob")
        mid = member["id"]

        status, data = self._get(f"/members/{mid}")
        self.assertEqual(status, 200)

        self._make_member("Carol")
        status, data = self._get("/members?page=2&page_size=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        self.assertEqual(len(data["items"]), 1)

        status, data = self._get("/members?q=bob")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._put(f"/members/{mid}", {"email": "bob2@example.org"})
        self.assertEqual(status, 200)
        self.assertEqual(data["email"], "bob2@example.org")
        self.assertEqual(data["name"], "Bob")

        status, _ = self._delete(f"/members/{mid}")
        self.assertEqual(status, 204)

        status, _ = self._get(f"/members/{mid}")
        self.assertEqual(status, 404)

    def test_members_validation(self):
        status, _ = self._post("/members", {"email": "x@y.z"})
        self.assertEqual(status, 400)

        status, _ = self._post("/members", {"name": "X", "email": "not-an-email"})
        self.assertEqual(status, 400)

        status, _ = self._post("/members", {"name": ""})
        self.assertEqual(status, 400)

        status, _ = self._put("/members/1", {})
        self.assertEqual(status, 400)

    def test_members_conflict_delete_with_open_loan(self):
        member = self._make_member()
        book = self._make_book()
        self._make_loan(member["id"], book["id"])
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # -- loans / borrow / return --------------------------------------------------

    def test_borrow_list_get_return_flow(self):
        member = self._make_member()
        book = self._make_book()

        status, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(loan["status"], "open")
        self.assertIn("due_date", loan)
        self.assertEqual(loan["borrowed_at"], loan["borrowed_at"])  # sanity
        lid = loan["id"]

        status, book_after = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(book_after["available"], 0)

        status, data = self._get("/loans?member_id=%d&status=open" % member["id"])
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._get("/loans?book_id=%d" % book["id"])
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._get(f"/loans/{lid}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], lid)

        status, loan = self._post(f"/loans/{lid}/return")
        self.assertEqual(status, 200)
        self.assertEqual(loan["status"], "returned")
        self.assertIsNotNone(loan["returned_at"])

        status, book_after = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(book_after["available"], 1)

        status, _ = self._post(f"/loans/{lid}/return")
        self.assertEqual(status, 409)

        # book is available again
        status, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 201)
        # delete the open loan is not allowed
        status, _ = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 409)
        status, _ = self._post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        # now the returned loan can be deleted
        status, _ = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 204)

    def test_borrow_limit_three_open_loans(self):
        member = self._make_member()
        books = [self._make_book(title=f"B{i}", author=f"A{i}") for i in range(3)]
        for b in books:
            status, _ = self._post("/loans", {"member_id": member["id"], "book_id": b["id"]})
            self.assertEqual(status, 201)

        # fourth distinct book -> limit
        fourth = self._make_book("Fourth", "Author")
        status, data = self._post("/loans", {"member_id": member["id"], "book_id": fourth["id"]})
        self.assertEqual(status, 409)
        self.assertIn("limit", data["error"].lower())

        # return one -> borrow again succeeds
        status, loans = self._get(f"/loans?member_id={member['id']}&status=open")
        first = loans["items"][0]
        status, _ = self._post(f"/loans/{first['id']}/return")
        self.assertEqual(status, 200)

        status, _ = self._post("/loans", {"member_id": member["id"], "book_id": fourth["id"]})
        self.assertEqual(status, 201)

    def test_book_already_on_loan(self):
        member = self._make_member()
        book = self._make_book()
        self._make_loan(member["id"], book["id"])
        status, data = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 409)

    def test_borrow_validation(self):
        member = self._make_member()
        book = self._make_book()

        status, _ = self._post("/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)

        status, _ = self._post("/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)

        status, _ = self._post("/loans", {"member_id": 99999, "book_id": book["id"]})
        self.assertEqual(status, 404)

        status, _ = self._post("/loans", {"member_id": member["id"], "book_id": 99999})
        self.assertEqual(status, 404)

        status, _ = self._post("/loans", {"member_id": member["id"], "book_id": book["id"],
                                          "due_date": "not-a-date"})
        self.assertEqual(status, 400)

        status, _ = self._post("/loans", {"member_id": member["id"], "book_id": book["id"],
                                          "due_date": "2000-01-01"})
        self.assertEqual(status, 400)

    def test_loan_update_due_date(self):
        member = self._make_member()
        book = self._make_book()
        loan = self._make_loan(member["id"], book["id"])
        status, updated = self._put(f"/loans/{loan['id']}", {"due_date": "2099-12-31"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["due_date"], "2099-12-31")

        status, _ = self._put(f"/loans/{loan['id']}", {"due_date": "not-a-date"})
        self.assertEqual(status, 400)

        status, _ = self._put(f"/loans/{loan['id']}", {})
        self.assertEqual(status, 400)

        status, _ = self._post(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, _ = self._put(f"/loans/{loan['id']}", {"due_date": "2099-12-31"})
        self.assertEqual(status, 409)

    def test_invalid_json_body(self):
        url = self.base + "/books"
        req = urllib.request.Request(
            url, data=b"not json", method="POST",
            headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=10)
            self.fail("expected 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

    def test_missing_content_type(self):
        url = self.base + "/books"
        req = urllib.request.Request(url, data=b'{"title":"X","author":"Y"}', method="POST")
        try:
            urllib.request.urlopen(req, timeout=10)
            self.fail("expected 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

    def test_non_object_body(self):
        url = self.base + "/books"
        req = urllib.request.Request(
            url, data=b'[1,2,3]', method="POST",
            headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=10)
            self.fail("expected 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 1:
        # default: run tests
        unittest.main(verbosity=2, exit=False)
        main()
    else:
        main()
