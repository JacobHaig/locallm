```python
#!/usr/bin/env python3
"""Library REST API using only the standard library (http.server + sqlite3)."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from typing import Any, Optional


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init(self) -> None:
        conn = self._connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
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
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    returned_at TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    def query(self, sql: str, params: tuple = ()) -> list:
        with self._lock:
            conn = self._connect()
            try:
                return conn.execute(sql, params).fetchall()
            finally:
                conn.close()

    def execute(self, sql: str, params: tuple = ()) -> int:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(sql, params)
                conn.commit()
                return cur.lastrowid
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()


class LibraryApp:
    def __init__(self, db_path: str) -> None:
        self.db = Database(db_path)


class Handler(BaseHTTPRequestHandler):
    app: LibraryApp = None  # set by tests / main

    def log_message(self, *args: Any) -> None:
        pass

    # ---------- helpers ----------
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "Invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError(400, "JSON object expected")
        return data

    def _id(self, s: str) -> int:
        try:
            n = int(s)
            if n < 1:
                raise ValueError
            return n
        except ValueError:
            raise ApiError(400, "Invalid id")

    def _pagination(self, query: dict) -> tuple:
        try:
            page = int(query.get("page", ["1"])[0])
            size = int(query.get("page_size", ["20"])[0])
        except ValueError:
            raise ApiError(400, "Invalid page or page_size")
        if page < 1:
            raise ApiError(400, "page must be >= 1")
        if size < 1 or size > 100:
            raise ApiError(400, "page_size must be between 1 and 100")
        return page, size

    def _paged(self, rows: list, total: int, page: int, size: int) -> dict:
        pages = (total + size - 1) // size if size else 0
        return {
            "items": [dict(r) for r in rows],
            "page": page,
            "page_size": size,
            "total": total,
            "pages": pages,
        }

    # ---------- routing ----------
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
            parsed = urlparse(self.path)
            segments = [s for s in parsed.path.split("/") if s]
            query = parse_qs(parsed.query)
            status, payload = self.route(method, segments, query)
            self._send(status, payload)
        except ApiError as e:
            self._send(e.status, {"error": e.message})
        except Exception:
            self._send(500, {"error": "Internal server error"})

    def route(self, method: str, segments: list, query: dict) -> tuple:
        if not segments:
            if method == "GET":
                return 200, {"message": "Library API", "version": "1.0"}
            raise ApiError(405, "Method not allowed")
        resource = segments[0]
        if resource == "books":
            if len(segments) == 1:
                if method == "GET":
                    return self.list_books(query)
                if method == "POST":
                    return self.create_book()
                raise ApiError(405, "Method not allowed")
            if len(segments) == 2:
                bid = self._id(segments[1])
                if method == "GET":
                    return self.get_book(bid)
                if method == "PUT":
                    return self.update_book(bid)
                if method == "DELETE":
                    return self.delete_book(bid)
                raise ApiError(405, "Method not allowed")
            raise ApiError(404, "Not found")
        if resource == "members":
            if len(segments) == 1:
                if method == "GET":
                    return self.list_members(query)
                if method == "POST":
                    return self.create_member()
                raise ApiError(405, "Method not allowed")
            if len(segments) == 2:
                mid = self._id(segments[1])
                if method == "GET":
                    return self.get_member(mid)
                if method == "PUT":
                    return self.update_member(mid)
                if method == "DELETE":
                    return self.delete_member(mid)
                raise ApiError(405, "Method not allowed")
            raise ApiError(404, "Not found")
        if resource == "loans":
            if len(segments) == 1:
                if method == "GET":
                    return self.list_loans(query)
                if method == "POST":
                    return self.borrow()
                raise ApiError(405, "Method not allowed")
            if len(segments) == 2:
                lid = self._id(segments[1])
                if method == "GET":
                    return self.get_loan(lid)
                raise ApiError(405, "Method not allowed")
            if len(segments) == 3 and segments[2] == "return":
                lid = self._id(segments[1])
                if method == "POST":
                    return self.return_loan(lid)
                raise ApiError(405, "Method not allowed")
            raise ApiError(404, "Not found")
        raise ApiError(404, "Not found")

    # ---------- books ----------
    def list_books(self, query: dict) -> tuple:
        page, size = self._pagination(query)
        search = query.get("search", [None])[0]
        where = ""
        params: list = []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = [f"%{search}%", f"%{search}%"]
        total = self.app.db.query(f"SELECT COUNT(*) AS n FROM books {where}", tuple(params))[0]["n"]
        rows = self.app.db.query(
            f"SELECT * FROM books {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            tuple(params + [size, (page - 1) * size]),
        )
        return 200, self._paged(rows, total, page, size)

    def create_book(self) -> tuple:
        data = self._read_json()
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip():
            raise ApiError(400, "title is required")
        if not isinstance(author, str) or not author.strip():
            raise ApiError(400, "author is required")
        bid = self.app.db.execute(
            "INSERT INTO books (title, author, created_at) VALUES (?, ?, ?)",
            (title.strip(), author.strip(), utc_now()),
        )
        row = self.app.db.query("SELECT * FROM books WHERE id = ?", (bid,))
        return 201, dict(row[0])

    def get_book(self, bid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM books WHERE id = ?", (bid,))
        if not row:
            raise ApiError(404, "Book not found")
        return 200, dict(row[0])

    def update_book(self, bid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM books WHERE id = ?", (bid,))
        if not row:
            raise ApiError(404, "Book not found")
        data = self._read_json()
        fields: dict = {}
        if "title" in data:
            t = data["title"]
            if not isinstance(t, str) or not t.strip():
                raise ApiError(400, "title must be a non-empty string")
            fields["title"] = t.strip()
        if "author" in data:
            a = data["author"]
            if not isinstance(a, str) or not a.strip():
                raise ApiError(400, "author must be a non-empty string")
            fields["author"] = a.strip()
        if not fields:
            raise ApiError(400, "No fields to update")
        sets = ", ".join(f"{k} = ?" for k in fields)
        self.app.db.execute(
            f"UPDATE books SET {sets} WHERE id = ?",
            tuple(fields.values()) + (bid,),
        )
        row = self.app.db.query("SELECT * FROM books WHERE id = ?", (bid,))
        return 200, dict(row[0])

    def delete_book(self, bid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM books WHERE id = ?", (bid,))
        if not row:
            raise ApiError(404, "Book not found")
        open_loans = self.app.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE book_id = ? AND status = 'open'",
            (bid,),
        )[0]["n"]
        if open_loans:
            raise ApiError(409, "Book has open loans")
        self.app.db.execute("DELETE FROM books WHERE id = ?", (bid,))
        return 200, {"deleted": True, "id": bid}

    # ---------- members ----------
    def list_members(self, query: dict) -> tuple:
        page, size = self._pagination(query)
        total = self.app.db.query("SELECT COUNT(*) AS n FROM members")[0]["n"]
        rows = self.app.db.query(
            "SELECT * FROM members ORDER BY id DESC LIMIT ? OFFSET ?",
            (size, (page - 1) * size),
        )
        return 200, self._paged(rows, total, page, size)

    def create_member(self) -> tuple:
        data = self._read_json()
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ApiError(400, "name is required")
        email = data.get("email")
        if email is not None and not isinstance(email, str):
            raise ApiError(400, "email must be a string")
        mid = self.app.db.execute(
            "INSERT INTO members (name, email, created_at) VALUES (?, ?, ?)",
            (name.strip(), email, utc_now()),
        )
        row = self.app.db.query("SELECT * FROM members WHERE id = ?", (mid,))
        return 201, dict(row[0])

    def get_member(self, mid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM members WHERE id = ?", (mid,))
        if not row:
            raise ApiError(404, "Member not found")
        return 200, dict(row[0])

    def update_member(self, mid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM members WHERE id = ?", (mid,))
        if not row:
            raise ApiError(404, "Member not found")
        data = self._read_json()
        fields: dict = {}
        if "name" in data:
            n = data["name"]
            if not isinstance(n, str) or not n.strip():
                raise ApiError(400, "name must be a non-empty string")
            fields["name"] = n.strip()
        if "email" in data:
            e = data["email"]
            if e is not None and not isinstance(e, str):
                raise ApiError(400, "email must be a string")
            fields["email"] = e
        if not fields:
            raise ApiError(400, "No fields to update")
        sets = ", ".join(f"{k} = ?" for k in fields)
        self.app.db.execute(
            f"UPDATE members SET {sets} WHERE id = ?",
            tuple(fields.values()) + (mid,),
        )
        row = self.app.db.query("SELECT * FROM members WHERE id = ?", (mid,))
        return 200, dict(row[0])

    def delete_member(self, mid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM members WHERE id = ?", (mid,))
        if not row:
            raise ApiError(404, "Member not found")
        open_loans = self.app.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND status = 'open'",
            (mid,),
        )[0]["n"]
        if open_loans:
            raise ApiError(409, "Member has open loans")
        self.app.db.execute("DELETE FROM members WHERE id = ?", (mid,))
        return 200, {"deleted": True, "id": mid}

    # ---------- loans ----------
    def list_loans(self, query: dict) -> tuple:
        page, size = self._pagination(query)
        where: list = []
        params: list = []
        if "member_id" in query:
            try:
                mid = int(query["member_id"][0])
            except ValueError:
                raise ApiError(400, "Invalid member_id")
            where.append("member_id = ?")
            params.append(mid)
        if "status" in query:
            st = query["status"][0]
            if st not in ("open", "returned"):
                raise ApiError(400, "Invalid status")
            where.append("status = ?")
            params.append(st)
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        total = self.app.db.query(
            f"SELECT COUNT(*) AS n FROM loans {where_sql}", tuple(params)
        )[0]["n"]
        rows = self.app.db.query(
            f"SELECT * FROM loans {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            tuple(params + [size, (page - 1) * size]),
        )
        return 200, self._paged(rows, total, page, size)

    def get_loan(self, lid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM loans WHERE id = ?", (lid,))
        if not row:
            raise ApiError(404, "Loan not found")
        return 200, dict(row[0])

    def borrow(self) -> tuple:
        data = self._read_json()
        member_id = data.get("member_id")
        book_id = data.get("book_id")
        if isinstance(member_id, bool) or not isinstance(member_id, int):
            raise ApiError(400, "member_id must be an integer")
        if isinstance(book_id, bool) or not isinstance(book_id, int):
            raise ApiError(400, "book_id must be an integer")
        member = self.app.db.query("SELECT * FROM members WHERE id = ?", (member_id,))
        if not member:
            raise ApiError(404, "Member not found")
        book = self.app.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not book:
            raise ApiError(404, "Book not found")
        open_count = self.app.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND status = 'open'",
            (member_id,),
        )[0]["n"]
        if open_count >= 3:
            raise ApiError(409, "Member has reached the limit of 3 open loans")
        book_open = self.app.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE book_id = ? AND status = 'open'",
            (book_id,),
        )[0]["n"]
        if book_open:
            raise ApiError(409, "Book is currently on loan")
        due_date = data.get("due_date")
        if due_date is None:
            due_date = (datetime.now(timezone.utc).date() + timedelta(days=14)).isoformat()
        else:
            if not isinstance(due_date, str):
                raise ApiError(400, "due_date must be a string")
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                raise ApiError(400, "due_date must be YYYY-MM-DD")
        lid = self.app.db.execute(
            "INSERT INTO loans (book_id, member_id, due_date, status, created_at) VALUES (?, ?, ?, 'open', ?)",
            (book_id, member_id, due_date, utc_now()),
        )
        row = self.app.db.query("SELECT * FROM loans WHERE id = ?", (lid,))
        return 201, dict(row[0])

    def return_loan(self, lid: int) -> tuple:
        row = self.app.db.query("SELECT * FROM loans WHERE id = ?", (lid,))
        if not row:
            raise ApiError(404, "Loan not found")
        loan = dict(row[0])
        if loan["status"] == "returned":
            raise ApiError(409, "Loan already returned")
        self.app.db.execute(
            "UPDATE loans SET status = 'returned', returned_at = ? WHERE id = ?",
            (utc_now(), lid),
        )
        row = self.app.db.query("SELECT * FROM loans WHERE id = ?", (lid,))
        return 200, dict(row[0])


def make_server(app: LibraryApp) -> ThreadingHTTPServer:
    Handler.app = app
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


class LibraryApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.app = LibraryApp(os.path.join(self.tmp.name, "library.db"))
        self.server = make_server(self.app)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def req(self, method: str, path: str, body: Optional[dict] = None) -> tuple:
        url = self.base + path
        data = json.dumps(body).encode("utf-8") if body is not None else None
        r = Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urlopen(r) as resp:
                return resp.status, json.loads(resp.read())
        except HTTPError as e:
            return e.code, json.loads(e.read())

    def test_root(self) -> None:
        status, body = self.req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("message", body)

    def test_books_crud_and_search_paging(self) -> None:
        status, body = self.req("POST", "/books", {"title": "Dune", "author": "Herbert"})
        self.assertEqual(status, 201)
        book_id = body["id"]
        self.assertEqual(body["title"], "Dune")

        status, body = self.req("POST", "/books", {"title": "", "author": "Herbert"})
        self.assertEqual(status, 400)
        status, body = self.req("POST", "/books", {"author": "Herbert"})
        self.assertEqual(status, 400)

        status, body = self.req("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["author"], "Herbert")

        status, body = self.req("GET", "/books/9999")
        self.assertEqual(status, 404)

        status, body = self.req("PUT", f"/books/{book_id}", {"author": "Frank Herbert"})
        self.assertEqual(status, 200)
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertEqual(body["title"], "Dune")

        status, body = self.req("PUT", f"/books/{book_id}", {})
        self.assertEqual(status, 400)

        self.req("POST", "/books", {"title": "Foundation", "author": "Asimov"})
        self.req("POST", "/books", {"title": "Dune Messiah", "author": "Herbert"})

        status, body = self.req("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["pages"], 2)

        status, body = self.req("GET", "/books?search=Herbert")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)

        status, body = self.req("GET", "/books?page=0")
        self.assertEqual(status, 400)

        status, body = self.req("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertTrue(body["deleted"])

        status, body = self.req("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_members_crud_and_paging(self) -> None:
        status, body = self.req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        member_id = body["id"]

        status, body = self.req("POST", "/members", {"name": ""})
        self.assertEqual(status, 400)

        status, body = self.req("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "alice@example.com")

        status, body = self.req("PUT", f"/members/{member_id}", {"email": "new@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "new@example.com")

        self.req("POST", "/members", {"name": "Bob"})
        self.req("POST", "/members", {"name": "Carol"})

        status, body = self.req("GET", "/members?page=2&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 1)

        status, body = self.req("DELETE", f"/members/{member_id}")
    