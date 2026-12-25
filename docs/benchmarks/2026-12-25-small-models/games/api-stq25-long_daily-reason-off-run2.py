"""
Library REST API — single-file implementation using only the Python standard library.

Endpoints
---------
GET    /books              — list books (paging: ?page=1&per_page=10, search: ?q=term)
POST   /books              — create a book
GET    /books/<id>         — read a book
PUT    /books/<id>         — update a book
DELETE /books/<id>         — delete a book

GET    /members            — list members (paging)
POST   /members            — create a member
GET    /members/<id>       — read a member
PUT    /members/<id>       — update a member
DELETE /members/<id>       — delete a member

GET    /loans              — list loans (paging, optional ?member_id=)
POST   /loans              — borrow a book (member_id, book_id)
PUT    /loans/<id>/return  — return a loan
GET    /loans/<id>         — read a loan

DELETE /loans/<id>         — delete a loan record (only if returned)
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

DB_PATH: str = ":memory:"  # overridden per-server instance
_db_lock: threading.Lock = threading.Lock()


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT NOT NULL DEFAULT '',
            year INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            FOREIGN KEY (member_id) REFERENCES members(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        );
    """)
    conn.commit()


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

MAX_LOANS_PER_MEMBER: int = 3


def _validate_book(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    """Return error message or None."""
    if not partial:
        for field in ("title", "author"):
            if field not in data or not isinstance(data[field], str) or not data[field].strip():
                return f"Field '{field}' is required and must be a non-empty string."
    else:
        if "title" in data and (not isinstance(data["title"], str) or not data["title"].strip()):
            return "Field 'title' must be a non-empty string."
        if "author" in data and (not isinstance(data["author"], str) or not data["author"].strip()):
            return "Field 'author' must be a non-empty string."

    if "isbn" in data and not isinstance(data["isbn"], str):
        return "Field 'isbn' must be a string."
    if "year" in data:
        if not isinstance(data["year"], int) or data["year"] < 0:
            return "Field 'year' must be a non-negative integer."
    return None


def _validate_member(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    if not partial:
        for field in ("name", "email"):
            if field not in data or not isinstance(data[field], str) or not data[field].strip():
                return f"Field '{field}' is required and must be a non-empty string."
    else:
        if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
            return "Field 'name' must be a non-empty string."
        if "email" in data and (not isinstance(data["email"], str) or not data["email"].strip()):
            return "Field 'email' must be a non-empty string."

    if "email" in data and not re.match(r"[^@\s]+@[^@\s]+", data["email"]):
        return "Field 'email' is not a valid email address."
    return None


def _validate_loan_create(data: Dict[str, Any]) -> Optional[str]:
    for field in ("member_id", "book_id"):
        if field not in data:
            return f"Field '{field}' is required."
        if not isinstance(data[field], int) or data[field] <= 0:
            return f"Field '{field}' must be a positive integer."
    return None


# ---------------------------------------------------------------------------
# Request Handler
# ---------------------------------------------------------------------------


class LibraryHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the library API."""

    db_path: str = ":memory:"

    # Silence default logging
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    # ---- helpers ----------------------------------------------------------

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self.db_path)

    def _send_json(self, status: int, body: Any) -> None:
        payload = json.dumps(body, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _read_json(self) -> Optional[Dict[str, Any]]:
        length: int = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return None
        raw: bytes = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            self._send_json(400, {"error": "Invalid JSON."})
            return None
        if not isinstance(data, dict):
            self._send_json(400, {"error": "JSON body must be an object."})
            return None
        return data

    def _paging(self, query: str) -> Tuple[int, int]:
        params = parse_qs(query)
        page: int = int(params.get("page", ["1"])[0])
        per_page: int = int(params.get("per_page", ["20"])[0])
        page = max(page, 1)
        per_page = max(1, min(per_page, 100))
        return page, per_page

    # ---- routing ----------------------------------------------------------

    def route(self) -> None:
        parsed = urlparse(self.path)
        path: str = parsed.path.rstrip("/")
        query: str = parsed.query
        method: str = self.command

        # /books
        if path == "/books":
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        m = re.match(r"^/books/(\d+)$", path)
        if m:
            book_id: int = int(m.group(1))
            if method == "GET":
                self._get_book(book_id)
            elif method == "PUT":
                self._update_book(book_id)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        # /members
        if path == "/members":
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        m = re.match(r"^/members/(\d+)$", path)
        if m:
            member_id: int = int(m.group(1))
            if method == "GET":
                self._get_member(member_id)
            elif method == "PUT":
                self._update_member(member_id)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        # /loans
        if path == "/loans":
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        m = re.match(r"^/loans/(\d+)/return$", path)
        if m:
            loan_id: int = int(m.group(1))
            if method == "PUT":
                self._return_loan(loan_id)
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        m = re.match(r"^/loans/(\d+)$", path)
        if m:
            loan_id: int = int(m.group(1))
            if method == "GET":
                self._get_loan(loan_id)
            elif method == "DELETE":
                self._delete_loan(loan_id)
            else:
                self._send_json(405, {"error": "Method not allowed."})
            return

        self._send_json(404, {"error": "Not found."})

    # ---- HTTP verbs -------------------------------------------------------

    def do_GET(self) -> None:
        self.route()

    def do_POST(self) -> None:
        self.route()

    def do_PUT(self) -> None:
        self.route()

    def do_DELETE(self) -> None:
        self.route()

    # ---- Books ------------------------------------------------------------

    def _list_books(self, query: str) -> None:
        page, per_page = self._paging(query)
        params = parse_qs(query)
        q: Optional[str] = params.get("q", [None])[0]

        conn = self._conn()
        with _db_lock:
            if q:
                offset = (page - 1) * per_page
                rows = conn.execute(
                    "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? LIMIT ? OFFSET ?",
                    (f"%{q}%", f"%{q}%", per_page, offset),
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?",
                    (f"%{q}%", f"%{q}%"),
                ).fetchone()[0]
            else:
                offset = (page - 1) * per_page
                rows = conn.execute("SELECT * FROM books LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        conn.close()

        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def _get_book(self, book_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_json(404, {"error": "Book not found."})
        else:
            self._send_json(200, dict(row))

    def _create_book(self) -> None:
        data = self._read_json()
        if data is None:
            return
        err = _validate_book(data)
        if err:
            self._send_json(400, {"error": err})
            return
        conn = self._conn()
        with _db_lock:
            cur = conn.execute(
                "INSERT INTO books (title, author, isbn, year) VALUES (?,?,?,?)",
                (data["title"].strip(), data["author"].strip(), data.get("isbn", ""), data.get("year", 0)),
            )
            conn.commit()
            book_id = cur.lastrowid
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        conn.close()
        self._send_json(201, dict(row))

    def _update_book(self, book_id: int) -> None:
        data = self._read_json()
        if data is None:
            return
        err = _validate_book(data, partial=True)
        if err:
            self._send_json(400, {"error": err})
            return
        conn = self._conn()
        with _db_lock:
            existing = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if existing is None:
                conn.close()
                self._send_json(404, {"error": "Book not found."})
                return
            title = data.get("title", existing["title"]).strip()
            author = data.get("author", existing["author"]).strip()
            isbn = data.get("isbn", existing["isbn"])
            year = data.get("year", existing["year"])
            conn.execute(
                "UPDATE books SET title=?, author=?, isbn=?, year=? WHERE id=?",
                (title, author, isbn, year, book_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        conn.close()
        self._send_json(200, dict(row))

    def _delete_book(self, book_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            # Check open loans
            open_loan = conn.execute(
                "SELECT id FROM loans WHERE book_id=? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            if open_loan:
                conn.close()
                self._send_json(409, {"error": "Cannot delete book with open loans."})
                return
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                conn.close()
                self._send_json(404, {"error": "Book not found."})
                return
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            conn.commit()
        conn.close()
        self._send_json(200, {"message": "Book deleted."})

    # ---- Members ----------------------------------------------------------

    def _list_members(self, query: str) -> None:
        page, per_page = self._paging(query)
        conn = self._conn()
        with _db_lock:
            offset = (page - 1) * per_page
            rows = conn.execute("SELECT * FROM members LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        conn.close()
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def _get_member(self, member_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_json(404, {"error": "Member not found."})
        else:
            self._send_json(200, dict(row))

    def _create_member(self) -> None:
        data = self._read_json()
        if data is None:
            return
        err = _validate_member(data)
        if err:
            self._send_json(400, {"error": err})
            return
        conn = self._conn()
        with _db_lock:
            try:
                cur = conn.execute(
                    "INSERT INTO members (name, email) VALUES (?,?)",
                    (data["name"].strip(), data["email"].strip()),
                )
                conn.commit()
                member_id = cur.lastrowid
                row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            except sqlite3.IntegrityError:
                conn.close()
                self._send_json(409, {"error": "Email already exists."})
                return
        conn.close()
        self._send_json(201, dict(row))

    def _update_member(self, member_id: int) -> None:
        data = self._read_json()
        if data is None:
            return
        err = _validate_member(data, partial=True)
        if err:
            self._send_json(400, {"error": err})
            return
        conn = self._conn()
        with _db_lock:
            existing = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if existing is None:
                conn.close()
                self._send_json(404, {"error": "Member not found."})
                return
            name = data.get("name", existing["name"]).strip()
            email = data.get("email", existing["email"]).strip()
            try:
                conn.execute("UPDATE members SET name=?, email=? WHERE id=?", (name, email, member_id))
                conn.commit()
                row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            except sqlite3.IntegrityError:
                conn.close()
                self._send_json(409, {"error": "Email already exists."})
                return
        conn.close()
        self._send_json(200, dict(row))

    def _delete_member(self, member_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            open_loan = conn.execute(
                "SELECT id FROM loans WHERE member_id=? AND returned_at IS NULL", (member_id,)
            ).fetchone()
            if open_loan:
                conn.close()
                self._send_json(409, {"error": "Cannot delete member with open loans."})
                return
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if row is None:
                conn.close()
                self._send_json(404, {"error": "Member not found."})
                return
            conn.execute("DELETE FROM members WHERE id=?", (member_id,))
            conn.commit()
        conn.close()
        self._send_json(200, {"message": "Member deleted."})

    # ---- Loans ------------------------------------------------------------

    def _list_loans(self, query: str) -> None:
        page, per_page = self._paging(query)
        params = parse_qs(query)
        member_id_str: Optional[str] = params.get("member_id", [None])[0]

        conn = self._conn()
        with _db_lock:
            offset = (page - 1) * per_page
            if member_id_str:
                rows = conn.execute(
                    "SELECT * FROM loans WHERE member_id=? LIMIT ? OFFSET ?",
                    (int(member_id_str), per_page, offset),
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE member_id=?", (int(member_id_str),)
                ).fetchone()[0]
            else:
                rows = conn.execute("SELECT * FROM loans LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        conn.close()
        self._send_json(200, {
            "items": [dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def _get_loan(self, loan_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_json(404, {"error": "Loan not found."})
        else:
            self._send_json(200, dict(row))

    def _create_loan(self) -> None:
        data = self._read_json()
        if data is None:
            return
        err = _validate_loan_create(data)
        if err:
            self._send_json(400, {"error": err})
            return

        member_id: int = data["member_id"]
        book_id: int = data["book_id"]

        conn = self._conn()
        with _db_lock:
            # Check member exists
            member = conn.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            if member is None:
                conn.close()
                self._send_json(404, {"error": "Member not found."})
                return
            # Check book exists
            book = conn.execute("SELECT id FROM books WHERE id=?", (book_id,)).fetchone()
            if book is None:
                conn.close()
                self._send_json(404, {"error": "Book not found."})
                return
            # Check book not already on loan
            existing_loan = conn.execute(
                "SELECT id FROM loans WHERE book_id=? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            if existing_loan:
                conn.close()
                self._send_json(409, {"error": "Book is already on loan."})
                return
            # Check loan limit
            open_count = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_at IS NULL", (member_id,)
            ).fetchone()[0]
            if open_count >= MAX_LOANS_PER_MEMBER:
                conn.close()
                self._send_json(400, {"error": f"Member already has {MAX_LOANS_PER_MEMBER} open loans."})
                return

            from datetime import datetime, timedelta
            now = datetime.utcnow()
            due = now + timedelta(days=14)
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?,?,?,?)",
                (member_id, book_id, now.isoformat(), due.isoformat()),
            )
            conn.commit()
            loan_id = cur.lastrowid
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        conn.close()
        self._send_json(201, dict(row))

    def _return_loan(self, loan_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if row is None:
                conn.close()
                self._send_json(404, {"error": "Loan not found."})
                return
            if row["returned_at"] is not None:
                conn.close()
                self._send_json(409, {"error": "Loan already returned."})
                return
            from datetime import datetime
            now = datetime.utcnow().isoformat()
            conn.execute("UPDATE loans SET returned_at=? WHERE id=?", (now, loan_id))
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        conn.close()
        self._send_json(200, dict(row))

    def _delete_loan(self, loan_id: int) -> None:
        conn = self._conn()
        with _db_lock:
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if row is None:
                conn.close()
                self._send_json(404, {"error": "Loan not found."})
                return
            if row["returned_at"] is None:
                conn.close()
                self._send_json(409, {"error": "Cannot delete an open loan. Return it first."})
                return
            conn.execute("DELETE FROM loans WHERE id=?", (loan_id,))
            conn.commit()
        conn.close()
        self._send_json(200, {"message": "Loan deleted."})


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------


def create_server(db_path: str = ":memory:") -> Tuple[HTTPServer, threading.Thread]:
    """Create and start the HTTP server on a free port. Returns (server, thread)."""
    # Use a file-based DB if path is not :memory:
    # For testing with threads, we use a shared file or :memory: with check_same_thread=False
    conn = get_connection(db_path)
    init_db(conn)
    conn.close()

    server = HTTPServer(("127.0.0.1", 0), LibraryHandler)
    server.db_path = db_path  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

import urllib.request
import urllib.error


class LibraryAPITest(unittest.TestCase):
    """Comprehensive tests for the Library REST API."""

    server: HTTPServer
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        import tempfile
        import os
        fd, cls.db_file = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cls.server, cls.thread = create_server(cls.db_file)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        import os
        os.unlink(cls.db_file)

    def setUp(self) -> None:
        # Clean tables before each test
        conn = get_connection(self.db_file)
        conn.execute("DELETE FROM loans")
        conn.execute("DELETE FROM members")
        conn.execute("DELETE FROM books")
        conn.commit()
        conn.close()

    # ---- HTTP helpers -----------------------------------------------------

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        url = f"{self.base_url}{path}"
        body: Optional[bytes] = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(url, data=body, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def _get(self, path: str) -> Tuple[int, Any]:
        return self._request("GET", path)

    def _post(self, path: str, data: Dict[str, Any]) -> Tuple[int, Any]:
        return self._request("POST", path, data)

    def _put(self, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        return self._request("PUT", path, data or {})

    def _delete(self, path: str) -> Tuple[int, Any]:
        return self._request("DELETE", path)

    # ---- Book tests -------------------------------------------------------

    def test_create_book(self) -> None:
        status, body = self._post("/books", {"title": "1984", "author": "George Orwell", "isbn": "123", "year": 1949})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "1984")
        self.assertEqual(body["author"], "George Orwell")

    def test_create_book_missing_fields(self) -> None:
        status, body = self._post("/books", {"title": ""})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_json(self) -> None:
        # Send raw bytes that are not valid JSON
        req = urllib.request.Request(f"{self.base_url}/books", data=b"not json", method="POST")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                self.fail("Expected HTTP error")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

    def test_get_book(self) -> None:
        _, created = self._post("/books", {"title": "Dune", "author": "Frank Herbert"})
        status, body = self._get(f"/books/{created['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Dune")

    def test_get_book_not_found(self) -> None:
        status, body = self._get("/books/9999")
        self.assertEqual(status, 404)

    def test_list_books_paging(self) -> None:
        for i in range(5):
            self._post("/books", {"title": f"Book {i}", "author": f"Author {i}"})
        status, body = self._get("/books?page=1&per_page=3")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(body["total"], 5)
        self.assertEqual(body["page"], 1)

        status, body = self._get("/books?page=2&per_page=3")
        self.assertEqual(len(body["items"]), 2)

    def test_search_books(self) -> None:
        self._post("/books", {"title": "Python Cookbook", "author": "Beazley"})
        self._post("/books", {"title": "Java Guide", "author": "Smith"})
        status, body = self._get("/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["title"], "Python Cookbook")

    def test_search_books_by_author(self) -> None:
        self._post("/books", {"title": "Python Cookbook", "author": "Beazley"})
        self._post("/books", {"title": "Java Guide", "author": "Smith"})
        status, body = self._get("/books?q=Smith")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

    def test_update_book(self) -> None:
        _, created = self._post("/books", {"title": "Old Title", "author": "Author"})
        status, body = self._put(f"/books/{created['id']}", {"title": "New Title"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "New Title")
        self.assertEqual(body["author"], "Author")

    def test_update_book_not_found(self) -> None:
        status, body = self._put("/books/9999", {"title": "X"})
        self.assertEqual(status, 404)

    def test_delete_book(self) -> None:
        _, created = self._post("/books", {"title": "Temp", "author": "A"})
        status, body = self._delete(f"/books/{created['id']}")
        self.assertEqual(status, 200)
        status, body = self._get(f"/books/{created['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 409)

    # ---- Member tests -----------------------------------------------------

    def test_create_member(self) -> None:
        status, body = self._post("/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Alice")

    def test_create_member_duplicate_email(self) -> None:
        self._post("/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._post("/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_create_member_invalid_email(self) -> None:
        status, body = self._post("/members", {"name": "X", "email": "notanemail"})
        self.assertEqual(status, 400)

    def test_create_member_missing_fields(self) -> None:
        status, body = self._post("/members", {"name": ""})
        self.assertEqual(status, 400)

    def test_get_member(self) -> None:
        _, created = self._post("/members", {"name": "Bob", "email": "bob@x.com"})
        status, body = self._get(f"/members/{created['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Bob")

    def test_get_member_not_found(self) -> None:
        status, body = self._get("/members/9999")
        self.assertEqual(status, 404)

    def test_list_members_paging(self) -> None:
        for i in range(4):
            self._post("/members", {"name": f"M{i}", "email": f"m{i}@test.com"})
        status, body = self._get("/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["total"], 4)

    def test_update_member(self) -> None:
        _, created = self._post("/members", {"name": "Old", "email": "old@x.com"})
        status, body = self._put(f"/members/{created['id']}", {"name": "New"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "New")

    def test_update_member_not_found(self) -> None:
        status, body = self._put("/members/9999", {"name": "X"})
        self.assertEqual(status, 404)

    def test_delete_member(self) -> None:
        _, created = self._post("/members", {"name": "Del", "email": "del@x.com"})
        status, body = self._delete(f"/members/{created['id']}")
        self.assertEqual(status, 200)
        status, body = self._get(f"/members/{created['id']}")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # ---- Loan tests -------------------------------------------------------

    def test_create_loan(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        status, body = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 201)
        self.assertIsNotNone(body["due_date"])
        self.assertIsNone(body["returned_at"])

    def test_create_loan_member_not_found(self) -> None:
        _, book = self._post("/books", {"title": "B", "author": "A"})
        status, body = self._post("/loans", {"member_id": 9999, "book_id": book["id"]})
        self.assertEqual(status, 404)

    def test_create_loan_book_not_found(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        status, body = self._post("/loans", {"member_id": member["id"], "book_id": 9999})
        self.assertEqual(status, 404)

    def test_create_loan_book_already_on_loan(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        _, member2 = self._post("/members", {"name": "M2", "email": "m2@e.com"})
        status, body = self._post("/loans", {"member_id": member2["id"], "book_id": book["id"]})
        self.assertEqual(status, 409)

    def test_loan_limit_three(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        for i in range(3):
            _, book = self._post("/books", {"title": f"B{i}", "author": "A"})
            status, _ = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
            self.assertEqual(status, 201)
        _, book4 = self._post("/books", {"title": "B4", "author": "A"})
        status, body = self._post("/loans", {"member_id": member["id"], "book_id": book4["id"]})
        self.assertEqual(status, 400)
        self.assertIn("3", body["error"])

    def test_create_loan_missing_fields(self) -> None:
        status, body = self._post("/loans", {"member_id": 1})
        self.assertEqual(status, 400)

    def test_get_loan(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], loan["id"])

    def test_get_loan_not_found(self) -> None:
        status, body = self._get("/loans/9999")
        self.assertEqual(status, 404)

    def test_list_loans(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        for i in range(3):
            _, book = self._post("/books", {"title": f"B{i}", "author": "A"})
            self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._get("/loans")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)

    def test_list_loans_filter_by_member(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._get(f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)

    def test_return_loan(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._put(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(body["returned_at"])

    def test_return_loan_already_returned(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self._put(f"/loans/{loan['id']}/return")
        status, body = self._put(f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_return_loan_not_found(self) -> None:
        status, body = self._put("/loans/9999/return")
        self.assertEqual(status, 404)

    def test_delete_loan_returned(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        self._put(f"/loans/{loan['id']}/return")
        status, body = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, body = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_delete_loan_open(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        _, book = self._post("/books", {"title": "B", "author": "A"})
        _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, body = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 409)

    def test_delete_loan_not_found(self) -> None:
        status, body = self._delete("/loans/9999")
        self.assertEqual(status, 404)

    # ---- Misc / routing ---------------------------------------------------

    def test_unknown_route(self) -> None:
        status, body = self._get("/unknown")
        self.assertEqual(status, 404)

    def test_method_not_allowed(self) -> None:
        # PUT on /books (no id)
        status, body = self._put("/books", {"title": "X"})
        self.assertEqual(status, 405)

    def test_loan_limit_reset_after_return(self) -> None:
        _, member = self._post("/members", {"name": "M", "email": "m@e.com"})
        loans = []
        for i in range(3):
            _, book = self._post("/books", {"title": f"B{i}", "author": "A"})
            _, loan = self._post("/loans", {"member_id": member["id"], "book_id": book["id"]})
            loans.append(loan)
        # Return one
        self._put(f"/loans/{loans[0]['id']}/return")
        # Now can borrow again
        _, book_new = self._post("/books", {"title": "New", "author": "A"})
        status, body = self._post("/loans", {"member_id": member["id"], "book_id": book_new["id"]})
        self.assertEqual(status, 201)


if __name__ == "__main__":
    unittest.main()
