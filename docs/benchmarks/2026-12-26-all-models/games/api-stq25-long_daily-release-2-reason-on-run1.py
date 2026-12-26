"""REST API for a library, using only the standard library.

Endpoints
---------
GET    /books                    list books (paging + search)
POST   /books                    create a book
GET    /books/<id>               read a book
PUT    /books/<id>               update a book
DELETE /books/<id>               delete a book
GET    /members                  list members (paging)
POST   /members                  create a member
GET    /members/<id>             read a member
PUT    /members/<id>             update a member
DELETE /members/<id>             delete a member
GET    /loans                    list loans (paging, optional filters)
POST   /loans                    borrow a book
PUT    /loans/<id>               return a loan
GET    /health                   health check

Run:  python library_api.py serve [--port N]
Test: python library_api.py test
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS_PER_MEMBER = 3
LOAN_PERIOD_DAYS = 14
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20
NAME_RE = re.compile(r"^[\w .'-]{1,100}$")
ISBN_RE = re.compile(r"^[\d-Xx]{5,20}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT NOT NULL,
    year INTEGER
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL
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


class ApiError(Exception):
    """Error that maps directly to an HTTP response."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _require(data: Any, field: str, typ: type) -> Any:
    if not isinstance(data, dict):
        raise ApiError(400, "Request body must be a JSON object.")
    if field not in data:
        raise ApiError(400, f"Missing required field: {field!r}.")
    value = data[field]
    if not isinstance(value, typ) or isinstance(value, bool):
        raise ApiError(400, f"Field {field!r} must be of type {typ.__name__}.")
    return value


def _check_name(value: str, field: str) -> str:
    value = value.strip()
    if not value:
        raise ApiError(400, f"Field {field!r} must not be empty.")
    if not NAME_RE.match(value):
        raise ApiError(400, f"Field {field!r} contains invalid characters.")
    return value


def _parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    def _int(name: str, default: int) -> int:
        raw = query.get(name, [str(default)])[0]
        try:
            value = int(raw)
        except ValueError:
            raise ApiError(400, f"Query parameter {name!r} must be an integer.")
        if value < 1:
            raise ApiError(400, f"Query parameter {name!r} must be >= 1.")
        return value

    page = _int("page", 1)
    size = min(_int("page_size", DEFAULT_PAGE_SIZE), MAX_PAGE_SIZE)
    return page, size


class LibraryDb:
    """Thin wrapper around a sqlite3 connection (thread-local)."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._local = threading.local()

    @property
    def conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn = conn
        return conn

    def init(self) -> None:
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> Any:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur


class LibraryApi:
    """Implements the business logic; framework-independent."""

    def __init__(self, db: LibraryDb) -> None:
        self.db = db

    # ---- books -------------------------------------------------------
    def list_books(
        self, query: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        page, size = _parse_paging(query)
        where = "1=1"
        params: List[Any] = []
        search = query.get("search", [""])[0].strip()
        if search:
            where += " AND (title LIKE ? OR author LIKE ?)"
            like = f"%{search}%"
            params += [like, like]
        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM books WHERE {where}", tuple(params)
        )[0]["c"]
        rows = self.db.query(
            f"SELECT * FROM books WHERE {where} ORDER BY id LIMIT ? OFFSET ?",
            tuple(params) + (size, (page - 1) * size),
        )
        return {
            "items": [dict(r) for r in rows],
            "page": page,
            "page_size": size,
            "total": total,
        }

    def create_book(self, data: Any) -> Dict[str, Any]:
        title = _check_name(str(_require(data, "title", str)), "title")
        author = _check_name(str(_require(data, "author", str)), "author")
        isbn = _require(data, "isbn", str)
        if not ISBN_RE.match(isbn.strip()):
            raise ApiError(400, "Field 'isbn' has an invalid format.")
        year: Optional[int] = None
        if "year" in data:
            year = data["year"]
            if not isinstance(year, int) or isinstance(year, bool):
                raise ApiError(400, "Field 'year' must be an integer.")
            if not 0 <= year <= 2100:
                raise ApiError(400, "Field 'year' is out of range.")
        dup = self.db.query(
            "SELECT id FROM books WHERE isbn = ?", (isbn.strip(),)
        )
        if dup:
            raise ApiError(409, f"A book with ISBN {isbn!r} already exists.")
        cur = self.db.execute(
            "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
            (title, author, isbn.strip(), year),
        )
        return self.get_book(int(cur.lastrowid))

    def get_book(self, book_id: int) -> Dict[str, Any]:
        row = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not row:
            raise ApiError(404, f"Book {book_id} not found.")
        return dict(row[0])

    def update_book(self, book_id: int, data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ApiError(400, "Request body must be a JSON object.")
        book = self.get_book(book_id)
        title = _check_name(str(data.get("title", book["title"])), "title")
        author = _check_name(str(data.get("author", book["author"])), "author")
        isbn = str(data.get("isbn", book["isbn"]))
        if not ISBN_RE.match(isbn.strip()):
            raise ApiError(400, "Field 'isbn' has an invalid format.")
        dup = self.db.query(
            "SELECT id FROM books WHERE isbn = ? AND id != ?",
            (isbn.strip(), book_id),
        )
        if dup:
            raise ApiError(409, f"A book with ISBN {isbn!r} already exists.")
        year = data.get("year", book["year"])
        if year is not None:
            if not isinstance(year, int) or isinstance(year, bool):
                raise ApiError(400, "Field 'year' must be an integer.")
            if not 0 <= year <= 2100:
                raise ApiError(400, "Field 'year' is out of range.")
        self.db.execute(
            "UPDATE books SET title = ?, author = ?, isbn = ?, year = ? WHERE id = ?",
            (title, author, isbn.strip(), year, book_id),
        )
        return self.get_book(book_id)

    def delete_book(self, book_id: int) -> None:
        open_loan = self.db.query(
            "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (book_id,),
        )
        if open_loan:
            raise ApiError(
                409, f"Book {book_id} is currently borrowed and cannot be deleted."
            )
        if self.db.execute("DELETE FROM books WHERE id = ?", (book_id,)).rowcount == 0:
            raise ApiError(404, f"Book {book_id} not found.")

    # ---- members ------------------------------------------------------
    def list_members(self, query: Dict[str, List[str]]) -> Dict[str, Any]:
        page, size = _parse_paging(query)
        total = self.db.query("SELECT COUNT(*) AS c FROM members")[0]["c"]
        rows = self.db.query(
            "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
            (size, (page - 1) * size),
        )
        return {
            "items": [dict(r) for r in rows],
            "page": page,
            "page_size": size,
            "total": total,
        }

    def create_member(self, data: Any) -> Dict[str, Any]:
        name = _check_name(str(_require(data, "name", str)), "name")
        email = str(_require(data, "email", str)).strip()
        if not email or "@" not in email:
            raise ApiError(400, "Field 'email' is not a valid email address.")
        cur = self.db.execute(
            "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
        )
        return self.get_member(int(cur.lastrowid))

    def get_member(self, member_id: int) -> Dict[str, Any]:
        rows = self.db.query("SELECT * FROM members WHERE id = ?", (member_id,))
        if not rows:
            raise ApiError(404, f"Member {member_id} not found.")
        return dict(rows[0])

    def update_member(self, member_id: int, data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ApiError(400, "Request body must be a JSON object.")
        member = self.get_member(member_id)
        name = _check_name(str(data.get("name", member["name"])), "name")
        email = str(data.get("email", member["email"])).strip()
        if not email or "@" not in email:
            raise ApiError(400, "Field 'email' is not a valid email address.")
        self.db.execute(
            "UPDATE members SET name = ?, email = ? WHERE id = ?",
            (name, email, member_id),
        )
        return self.get_member(member_id)

    def delete_member(self, member_id: int) -> None:
        open_loan = self.db.query(
            "SELECT id FROM loans WHERE member_id = ? AND returned_at IS NULL",
            (member_id,),
        )
        if open_loan:
            raise ApiError(
                409,
                f"Member {member_id} still has open loans and cannot be deleted.",
            )
        if self.db.execute(
            "DELETE FROM members WHERE id = ?", (member_id,)
        ).rowcount == 0:
            raise ApiError(404, f"Member {member_id} not found.")

    # ---- loans --------------------------------------------------------
    def list_loans(self, query: Dict[str, List[str]]) -> Dict[str, Any]:
        page, size = _parse_paging(query)
        where = "1=1"
        params: List[Any] = []
        if "member_id" in query:
            try:
                member_id = int(query["member_id"][0])
            except ValueError:
                raise ApiError(400, "Query parameter 'member_id' must be an integer.")
            where += " AND l.member_id = ?"
            params.append(member_id)
        if query.get("open", [""])[0] in ("1", "true"):
            where += " AND l.returned_at IS NULL"
        sql = (
            "SELECT l.id, l.book_id, b.title, b.author, l.member_id, m.name "
            "AS member_name, l.borrowed_at, l.due_at, l.returned_at "
            "FROM loans l JOIN books b ON b.id = l.book_id "
            "JOIN members m ON m.id = l.member_id "
            f"WHERE {where} ORDER BY l.id LIMIT ? OFFSET ?"
        )
        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM loans l WHERE {where.replace('l.', 'l.')}",
            tuple(params),
        )[0]["c"]
        rows = self.db.query(
            sql, tuple(params) + (size, (page - 1) * size)
        )
        return {
            "items": [dict(r) for r in rows],
            "page": page,
            "page_size": size,
            "total": total,
        }

    def borrow(self, data: Any) -> Dict[str, Any]:
        book_id = _require(data, "book_id", int)
        member_id = _require(data, "member_id", int)
        self.get_book(book_id)
        self.get_member(member_id)
        if self.db.query(
            "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (book_id,),
        ):
            raise ApiError(409, f"Book {book_id} is already borrowed.")
        open_count = self.db.query(
            "SELECT COUNT(*) AS c FROM loans "
            "WHERE member_id = ? AND returned_at IS NULL",
            (member_id,),
        )[0]["c"]
        if open_count >= MAX_OPEN_LOANS_PER_MEMBER:
            raise ApiError(
                409,
                f"Member {member_id} already has {MAX_OPEN_LOANS_PER_MEMBER} "
                "open loans and cannot borrow more.",
            )
        from datetime import datetime, timedelta

        now = datetime.now()
        due = (now + timedelta(days=LOAN_PERIOD_DAYS)).strftime("%Y-%m-%d")
        cur = self.db.execute(
            "INSERT INTO loans (book_id, member_id, borrowed_at, due_at) "
            "VALUES (?, ?, ?, ?)",
            (book_id, member_id, now.strftime("%Y-%m-%d"), due),
        )
        return self.get_loan(int(cur.lastrowid))

    def get_loan(self, loan_id: int) -> Dict[str, Any]:
        rows = self.db.query(
            "SELECT l.id, l.book_id, b.title, b.author, l.member_id, m.name "
            "AS member_name, l.borrowed_at, l.due_at, l.returned_at "
            "FROM loans l JOIN books b ON b.id = l.book_id "
            "JOIN members m ON m.id = l.member_id WHERE l.id = ?",
            (loan_id,),
        )
        if not rows:
            raise ApiError(404, f"Loan {loan_id} not found.")
        return dict(rows[0])

    def return_loan(self, loan_id: int, data: Any = None) -> Dict[str, Any]:
        loan = self.get_loan(loan_id)
        if loan["returned_at"] is not None:
            raise ApiError(409, f"Loan {loan_id} has already been returned.")
        from datetime import datetime

        today = datetime.now().strftime("%Y-%m-%d")
        self.db.execute(
            "UPDATE loans SET returned_at = ? WHERE id = ?", (today, loan_id)
        )
        return self.get_loan(loan_id)


class LibraryHandler(BaseHTTPRequestHandler):
    api: LibraryApi  # set on the server class
    server_version = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass  # keep tests quiet

    # -- helpers --------------------------------------------------------
    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Any:
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b""
        if not raw:
            raise ApiError(400, "Request body is empty; expected JSON.")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, "Request body is not valid JSON.")

    def _query(self) -> Dict[str, List[str]]:
        return parse_qs(urlparse(self.path).query)

    def _path(self) -> List[str]:
        return [p for p in urlparse(self.path).path.split("/") if p]

    def _id(self, parts: List[str], index: int = 1) -> int:
        try:
            return int(parts[index])
        except ValueError:
            raise ApiError(400, "Resource id must be an integer.")

    # -- routing --------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        try:
            parts = self._path()
            resource = parts[0] if parts else ""
            if resource == "health":
                self._send_json(200, {"status": "ok"})
            elif resource == "books" and len(parts) == 1:
                self._send_json(200, self.api.list_books(self._query()))
            elif resource == "books" and len(parts) == 2:
                self._send_json(200, self.api.get_book(self._id(parts)))
            elif resource == "members" and len(parts) == 1:
                self._send_json(200, self.api.list_members(self._query()))
            elif resource == "members" and len(parts) == 2:
                self._send_json(200, self.api.get_member(self._id(parts)))
            elif resource == "loans" and len(parts) == 1:
                self._send_json(200, self.api.list_loans(self._query()))
            elif resource == "loans" and len(parts) == 2:
                self._send_json(200, self.api.get_loan(self._id(parts)))
            else:
                raise ApiError(404, "Endpoint not found.")
        except ApiError as err:
            self._send_json(err.status, {"error": err.message})

    def do_POST(self) -> None:  # noqa: N802
        try:
            parts = self._path()
            data = self._read_json()
            if parts and parts[0] == "books" and len(parts) == 1:
                self._send_json(201, self.api.create_book(data))
            elif parts and parts[0] == "members" and len(parts) == 1:
                self._send_json(201, self.api.create_member(data))
            elif parts and parts[0] == "loans" and len(parts) == 1:
                self._send_json(201, self.api.borrow(data))
            else:
                raise ApiError(404, "Endpoint not found.")
        except ApiError as err:
            self._send_json(err.status, {"error": err.message})

    def do_PUT(self) -> None:  # noqa: N802
        try:
            parts = self._path()
            data = self._read_json()
            if parts and parts[0] == "books" and len(parts) == 2:
                self._send_json(200, self.api.update_book(self._id(parts), data))
            elif parts and parts[0] == "members" and len(parts) == 2:
                self._send_json(200, self.api.update_member(self._id(parts), data))
            elif parts and parts[0] == "loans" and len(parts) == 2:
                self._send_json(200, self.api.return_loan(self._id(parts), data))
            else:
                raise ApiError(404, "Endpoint not found.")
        except ApiError as err:
            self._send_json(err.status, {"error": err.message})

    def do_DELETE(self) -> None:  # noqa: N802
        try:
            parts = self._path()
            if parts and parts[0] == "books" and len(parts) == 2:
                self.api.delete_book(self._id(parts))
                self._send_json(204, "")
            elif parts and parts[0] == "members" and len(parts) == 2:
                self.api.delete_member(self._id(parts))
                self._send_json(204, "")
            else:
                raise ApiError(404, "Endpoint not found.")
        except ApiError as err:
            self._send_json(err.status, {"error": err.message})


def make_server(db_path: str) -> Tuple[ThreadingHTTPServer, LibraryApi]:
    db = LibraryDb(db_path)
    db.init()
    api = LibraryApi(db)
    handler = type("Handler", (LibraryHandler,), {"api": api})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)  # type: ignore[arg-type]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, api


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
import urllib.request
import urllib.error
import tempfile
import os


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def request(
        self, method: str, path: str, body: Any = None
    ) -> Tuple[int, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            self.base_url + path, data=data, method=method
        )
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                payload = json.loads(raw) if raw else None
                return resp.status, payload
        except urllib.error.HTTPError as err:
            raw = err.read()
            payload = json.loads(raw) if raw else None
            return err.code, payload


class LibraryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        cls.tmp.close()
        cls.server, cls.api = make_server(cls.tmp.name)
        cls.port = cls.server.server_address[1]
        cls.client = ApiClient(f"http://127.0.0.1:{cls.port}")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        os.unlink(cls.tmp.name)

    def setUp(self) -> None:
        self.api.db.execute("DELETE FROM loans")
        self.api.db.execute("DELETE FROM books")
        self.api.db.execute("DELETE FROM members")

    # -- helpers --------------------------------------------------------
    def _make_book(self, title: str = "Python", author: str = "Guido") -> int:
        status, body = self.client.request(
            "POST", "/books",
            {"title": title, "author": author, "isbn": f"ISBN-{title}"},
        )
        self.assertEqual(status, 201)
        return body["id"]

    def _make_member(self, name: str = "Alice") -> int:
        status, body = self.client.request(
            "POST", "/members", {"name": name, "email": f"{name.lower()}@x.io"}
        )
        self.assertEqual(status, 201)
        return body["id"]

    # -- health ---------------------------------------------------------
    def test_health(self) -> None:
        status, body = self.client.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")

    # -- books ----------------------------------------------------------
    def test_book_crud_and_list(self) -> None:
        book_id = self._make_book("Dune", "Herbert")
        status, body = self.client.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Dune")

        status, body = self.client.request(
            "PUT", f"/books/{book_id}", {"year": 1965}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["year"], 1965)
        self.assertEqual(body["title"], "Dune")

        status, body = self.client.request("GET", "/books")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(len(body["items"]), 1)

        status, body = self.client.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        status, _ = self.client.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_book_validation(self) -> None:
        status, body = self.client.request("POST", "/books", {"title": "x"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

        status, _ = self.client.request("POST", "/books", "not-an-object")
        self.assertEqual(status, 400)

        status, _ = self.client.request(
            "POST", "/books",
            {"title": "x", "author": "y", "isbn": "bad isbn!!"},
        )
        self.assertEqual(status, 400)

    def test_book_duplicate_isbn(self) -> None:
        self._make_book("A", "B")
        status, body = self.client.request(
            "POST", "/books",
            {"title": "C", "author": "D", "isbn": "ISBN-A"},
        )
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_book_search_and_paging(self) -> None:
        for i in range(5):
            self._make_book(f"Book {i}", "Author")
        status, body = self.client.request("GET", "/books?search=Book+3")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["title"], "Book 3")

        status, body = self.client.request("GET", "/books?search=Author&page=2&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 5)
        self.assertEqual(len(body["items"]), 2)

        status, body = self.client.request("GET", "/books?page=0")
        self.assertEqual(status, 400)

    def test_book_missing_and_bad_id(self) -> None:
        status, _ = self.client.request("GET", "/books/999")
        self.assertEqual(status, 404)
        status, _ = self.client.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_delete_book_while_borrowed(self) -> None:
        book_id = self._make_book()
        member_id = self._make_member()
        self.client.request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        status, _ = self.client.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 409)

    # -- members --------------------------------------------------------
    def test_member_crud(self) -> None:
        member_id = self._make_member("Bob")
        status, body = self.client.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Bob")

        status, body = self.client.request(
            "PUT", f"/members/{member_id}", {"email": "bob@new.io"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "bob@new.io")

        status, body = self.client.request("GET", "/members")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)

        status, _ = self.client.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)
        status, _ = self.client.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_validation(self) -> None:
        status, _ = self.client.request(
            "POST", "/members", {"name": "NoEmail"}
        )
        self.assertEqual(status, 400)
        status, _ = self.client.request(
            "POST", "/members", {"name": "X", "email": "not-an-email"}
        )
        self.assertEqual(status, 400)
        status, _ = self.client.request("DELETE", "/members/xyz")
        self.assertEqual(status, 400)

    def test_member_paging(self) -> None:
        for i in range(3):
            self._make_member(f"M{i}")
        status, body = self.client.request("GET", "/members?page_size=2&page=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 1)

    def test_delete_member_with_open_loan(self) -> None:
        member_id = self._make_member()
        book_id = self._make_book()
        self.client.request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        status, _ = self.client.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 409)

    # -- loans ----------------------------------------------------------
    def test_borrow_and_return(self) -> None:
        book_id = self._make_book("Neuromancer", "Gibson")
        member_id = self._make_member("Case")
        status, loan = self.client.request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        self.assertEqual(status, 201)
        self.assertIsNotNone(loan["due_at"])
        self.assertIsNone(loan["returned_at"])

        status, _ = self.client.request("POST", "/loans",
                                        {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 409)  # already borrowed

        status, loan = self.client.request("PUT", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertIsNotNone(loan["returned_at"])

        status, _ = self.client.request("PUT", f"/loans/{loan['id']}")
        self.assertEqual(status, 409)  # already returned

    def test_borrow_limit(self) -> None:
        member_id = self._make_member("Limit")
        for i in range(MAX_OPEN_LOANS_PER_MEMBER):
            book_id = self._make_book(f"B{i}", "A")
            status, _ = self.client.request(
                "POST", "/loans", {"book_id": book_id, "member_id": member_id}
            )
            self.assertEqual(status, 201)
        extra = self._make_book("Extra", "A")
        status, body = self.client.request(
            "POST", "/loans", {"book_id": extra, "member_id": member_id}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_borrow_validation(self) -> None:
        status, _ = self.client.request("POST", "/loans", {"member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.client.request(
            "POST", "/loans", {"book_id": 999, "member_id": 1}
        )
        self.assertEqual(status, 404)
        status, _ = self.client.request(
            "POST", "/loans", {"book_id": 1, "member_id": 999}
        )
        self.assertEqual(status, 404)
        status, _ = self.client.request("GET", "/loans/abc")
        self.assertEqual(status, 400)

    def test_loan_list_and_filters(self) -> None:
        member_id = self._make_member("Reader")
        other = self._make_member("Other")
        book_id = self._make_book()
        self.client.request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        book2 = self._make_book("Two", "T")
        self.client.request(
            "POST", "/loans", {"book_id": book2, "member_id": other}
        )
        status, body = self.client.request("GET", "/loans")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)

        status, body = self.client.request(
            "GET", f"/loans?member_id={member_id}&open=1"
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["member_id"], member_id)

        status, _ = self.client.request("GET", "/loans?member_id=notanint")
        self.assertEqual(status, 400)

    def test_return_allows_new_borrow(self) -> None:
        member_id = self._make_member("Again")
        for i in range(MAX_OPEN_LOANS_PER_MEMBER):
            book_id = self._make_book(f"R{i}", "A")
            _, loan = self.client.request(
                "POST", "/loans", {"book_id": book_id, "member_id": member_id}
            )
            self.client.request("PUT", f"/loans/{loan['id']}")
        extra = self._make_book("Extra2", "A")
        status, _ = self.client.request(
            "POST", "/loans", {"book_id": extra, "member_id": member_id}
        )
        self.assertEqual(status, 201)

    # -- unknown routes -------------------------------------------------
    def test_unknown_endpoints(self) -> None:
        status, body = self.client.request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, _ = self.client.request("POST", "/nope", {})
        self.assertEqual(status, 404)
        status, _ = self.client.request("PUT", "/nope", {})
        self.assertEqual(status, 404)
        status, _ = self.client.request("DELETE", "/nope")
        self.assertEqual(status, 404)


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Library REST API")
    parser.add_argument("command", choices=["serve", "test"], nargs="?",
                        default="serve")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=str, default="library.db")
    args = parser.parse_args(argv)

    if args.command == "test":
        unittest.main(argv=[sys.argv[0]], exit=False)
        return 0

    server, _ = make_server(args.db)
    if args.port:
        server.server_close()
        server = ThreadingHTTPServer(("127.0.0.1", args.port),
                                     LibraryHandler)  # type: ignore[arg-type]
    print(f"Serving on http://127.0.0.1:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
