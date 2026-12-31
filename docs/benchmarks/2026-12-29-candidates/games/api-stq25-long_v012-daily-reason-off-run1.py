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
            if method == "PUT":
                self._return_loan(int(m.group(1)))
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
        q: Optional[str] = params.get("q", [None])[0]  # type: ignore

        conn = self._conn()
        with _db_lock:
            if q:
                offset = (page - 1) * per_page
                rows = conn.execute(
                    "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? LIMIT ? OFFSET ?",
                    (f"%{q}%", f"%{q}%", per_page, offset),
                ).fetchall()
                total: int = conn.execute(
                    "SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?",
                    (f"%{q}%", f"%{q}%"),
                ).fetchone()[0]
            else:
                offset = (page - 1) * per_page
                rows = conn.execute(
                    "SELECT * FROM books LIMIT ? OFFSET ?", (per_page, offset)
                ).fetchall()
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
                (data["title"].strip(), data["author"].strip(),
                 data.get("isbn", ""), data.get("year", 0)),
            )
            conn.commit()
            book_id: int = cur.lastrowid  # type: ignore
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
            title: str = data.get("title", existing["title"]).strip()
            author: str = data.get("author", existing["author"]).strip()
            isbn: str = data.get("isbn", existing["isbn"])
            year: int = data.get("year", existing["year"])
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
            existing = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if existing is None:
                conn.close()
                self._send_json(404, {"error": "Book not found."})
                return
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            conn.commit()
        conn.close()
        self._send_json(204, "")

    # ---- Members ----------------------------------------------------------

    def _list_members(self, query: str) -> None:
        page, per_page = self._paging(query)
        conn = self._conn()
        with _db_lock:
            offset = (page - 1) * per_page
            rows = conn.execute(
                "SELECT * FROM members LIMIT ? OFFSET ?", (per_page, offset)
            ).fetchall()
            total: int = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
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
            except sqlite3.IntegrityError:
                conn.close()
                self._send_json(409, {"error": "Email already exists."})
                return
            member_id: int = cur.lastrowid  # type: ignore
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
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
            name: str = data.get("name", existing["name"]).strip()
            email: str = data.get("email", existing["email"]).strip()
            try:
                conn.execute(
                    "UPDATE members SET name=?, email=? WHERE id=?",
                    (name, email, member_id),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                conn.close()
                self._send_json(409, {"error": "Email already exists."})
                return
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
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
            existing = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if existing is None:
                conn.close()
                self._send_json(404, {"error": "Member not found."})
                return
            conn.execute("DELETE FROM members WHERE id=?", (member_id,))
            conn.commit()
        conn.close()
        self._send_json(204, "")

    # ---- Loans ------------------------------------------------------------

    def _list_loans(self, query: str) -> None:
        page, per_page = self._paging(query)
        params = parse_qs(query)
        member_id_str: Optional[str] = params.get("member_id", [None])[0]  # type: ignore

        conn = self._conn()
        with _db_lock:
            offset = (page - 1) * per_page
            if member_id_str:
                rows = conn.execute(
                    """SELECT l.*, b.title AS book_title, b.author AS book_author,
                              m.name AS member_name
                       FROM loans l
                       JOIN books b ON b.id = l.book_id
                       JOIN members m ON m.id = l.member_id
                       WHERE l.member_id=?
                       ORDER BY l.id DESC LIMIT ? OFFSET ?""",
                    (int(member_id_str), per_page, offset),
                ).fetchall()
                total: int = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE member_id=?",
                    (int(member_id_str),),
                ).fetchone()[0]
            else:
                rows = conn.execute(
                    """SELECT l.*, b.title AS book_title, b.author AS book_author,
                              m.name AS member_name
                       FROM loans l
                       JOIN books b ON b.id = l.book_id
                       JOIN members m ON m.id = l.member_id
                       ORDER BY l.id DESC LIMIT ? OFFSET ?""",
                    (per_page, offset),
                ).fetchall()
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
            row = conn.execute(
                """SELECT l.*, b.title AS book_title, b.author AS book_author,
                          m.name AS member_name
                   FROM loans l
                   JOIN books b ON b.id = l.book_id
                   JOIN members m ON m.id = l.member_id
                   WHERE l.id=?""",
                (loan_id,),
            ).fetchone()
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
            # Verify member exists
            member = conn.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            if member is None:
                conn.close()
                self._send_json(404, {"error": "Member not found."})
                return
            # Verify book exists
            book = conn.execute("SELECT id FROM books WHERE id=?", (book_id,)).fetchone()
            if book is None:
                conn.close()
                self._send_json(404, {"error": "Book not found."})
                return
            # Check open loan limit
            open_count: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_count >= MAX_LOANS_PER_MEMBER:
                conn.close()
                self._send_json(409, {
                    "error": f"Member already has {MAX_LOANS_PER_MEMBER} open loans."
                })
                return
            # Check book not already borrowed by this member (open)
            already = conn.execute(
                "SELECT id FROM loans WHERE member_id=? AND book_id=? AND returned_at IS NULL",
                (member_id, book_id),
            ).fetchone()
            if already:
                conn.close()
                self._send_json(409, {"error": "Book is already borrowed by this member."})
                return

            from datetime import datetime, timedelta
            now = datetime.utcnow()
            due = now + timedelta(days=14)
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?,?,?,?)",
                (member_id, book_id, now.isoformat(), due.isoformat()),
            )
            conn.commit()
            loan_id: int = cur.lastrowid  # type: ignore
            row = conn.execute(
                """SELECT l.*, b.title AS book_title, b.author AS book_author,
                          m.name AS member_name
                   FROM loans l
                   JOIN books b ON b.id = l.book_id
                   JOIN members m ON m.id = l.member_id
                   WHERE l.id=?""",
                (loan_id,),
            ).fetchone()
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
            updated = conn.execute(
                """SELECT l.*, b.title AS book_title, b.author AS book_author,
                          m.name AS member_name
                   FROM loans l
                   JOIN books b ON b.id = l.book_id
                   JOIN members m ON m.id = l.member_id
                   WHERE l.id=?""",
                (loan_id,),
            ).fetchone()
        conn.close()
        self._send_json(200, dict(updated))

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
        self._send_json(204, "")


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------


def create_server(db_path: str = ":memory:") -> Tuple[HTTPServer, str]:
    """Create and return an HTTPServer bound to a free port, plus the db_path."""
    # Use a file-based DB for thread safety with :memory: won't work across threads
    # We'll use a temp file approach or shared memory. For simplicity, use a temp file.
    import tempfile
    import os

    if db_path == ":memory:":
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

    conn = get_connection(db_path)
    init_db(conn)
    conn.close()

    server = HTTPServer(("127.0.0.1", 0), LibraryHandler)  # type: ignore
    server.db_path = db_path  # type: ignore
    return server, db_path


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


import urllib.request
import urllib.error


class LibraryAPITest(unittest.TestCase):
    """Comprehensive tests for the Library REST API."""

    server: HTTPServer
    base_url: str
    db_path: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server, cls.db_path = create_server()
        port: int = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.daemon = True
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.thread.join()
        import os
        os.unlink(cls.db_path)

    # ---- helpers ----------------------------------------------------------

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        url = f"{self.base_url}{path}"
        body: Optional[bytes] = json.dumps(data).encode("utf-8") if data else None
        req = urllib.request.Request(url, data=body, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                status: int = resp.status
                result = json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read()
            status = e.code
            result = json.loads(raw) if raw else None
        return status, result

    def _create_book(self, title: str = "Test Book", author: str = "Author", isbn: str = "123", year: int = 2023) -> Dict[str, Any]:
        status, result = self._request("POST", "/books", {"title": title, "author": author, "isbn": isbn, "year": year})
        self.assertEqual(status, 201)
        assert result is not None
        return result

    def _create_member(self, name: str = "John", email: str = "john@example.com") -> Dict[str, Any]:
        status, result = self._request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        assert result is not None
        return result

    # ---- Book tests -------------------------------------------------------

    def test_01_create_book(self) -> None:
        book = self._create_book()
        self.assertEqual(book["title"], "Test Book")
        self.assertEqual(book["author"], "Author")
        self.assertIn("id", book)

    def test_02_create_book_missing_fields(self) -> None:
        status, result = self._request("POST", "/books", {"title": ""})
        self.assertEqual(status, 400)
        assert result is not None
        self.assertIn("error", result)

    def test_03_create_book_invalid_year(self) -> None:
        status, result = self._request("POST", "/books", {"title": "X", "author": "Y", "year": -1})
        self.assertEqual(status, 400)

    def test_04_list_books(self) -> None:
        status, result = self._request("GET", "/books")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertIn("items", result)
        self.assertIn("page", result)
        self.assertIn("total", result)
        self.assertGreaterEqual(result["total"], 1)

    def test_05_list_books_paging(self) -> None:
        status, result = self._request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["per_page"], 1)

    def test_06_search_books(self) -> None:
        status, result = self._request("GET", "/books?q=Test")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertGreaterEqual(result["total"], 1)

    def test_07_get_book(self) -> None:
        book = self._create_book(title="GetMe", author="Getter")
        status, result = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(result["title"], "GetMe")

    def test_08_get_book_not_found(self) -> None:
        status, result = self._request("GET", "/books/99999")
        self.assertEqual(status, 404)

    def test_09_update_book(self) -> None:
        book = self._create_book(title="Old", author="OldAuthor")
        status, result = self._request("PUT", f"/books/{book['id']}", {"title": "New", "year": 2024})
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(result["title"], "New")
        self.assertEqual(result["author"], "OldAuthor")
        self.assertEqual(result["year"], 2024)

    def test_10_update_book_not_found(self) -> None:
        status, result = self._request("PUT", "/books/99999", {"title": "X"})
        self.assertEqual(status, 404)

    def test_11_delete_book(self) -> None:
        book = self._create_book(title="DeleteMe", author="Del")
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_12_delete_book_not_found(self) -> None:
        status, _ = self._request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_13_delete_book_with_open_loan(self) -> None:
        book = self._create_book(title="BorrowedBook", author="Borrow")
        member = self._create_member(name="Borrower", email="borrower@test.com")
        self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, result = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    # ---- Member tests -----------------------------------------------------

    def test_20_create_member(self) -> None:
        member = self._create_member(name="Alice", email="alice@test.com")
        self.assertEqual(member["name"], "Alice")
        self.assertEqual(member["email"], "alice@test.com")

    def test_21_create_member_duplicate_email(self) -> None:
        self._request("POST", "/members", {"name": "Dup", "email": "dup@test.com"})
        status, result = self._request("POST", "/members", {"name": "Dup2", "email": "dup@test.com"})
        self.assertEqual(status, 409)

    def test_22_create_member_invalid_email(self) -> None:
        status, result = self._request("POST", "/members", {"name": "X", "email": "notanemail"})
        self.assertEqual(status, 400)

    def test_23_list_members(self) -> None:
        status, result = self._request("GET", "/members")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertIn("items", result)

    def test_24_get_member(self) -> None:
        member = self._create_member(name="Bob", email="bob@test.com")
        status, result = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(result["name"], "Bob")

    def test_25_get_member_not_found(self) -> None:
        status, _ = self._request("GET", "/members/99999")
        self.assertEqual(status, 404)

    def test_26_update_member(self) -> None:
        member = self._create_member(name="Carol", email="carol@test.com")
        status, result = self._request("PUT", f"/members/{member['id']}", {"name": "Caroline"})
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(result["name"], "Caroline")

    def test_27_update_member_not_found(self) -> None:
        status, _ = self._request("PUT", "/members/99999", {"name": "X"})
        self.assertEqual(status, 404)

    def test_28_delete_member(self) -> None:
        member = self._create_member(name="DeleteMember", email="delmember@test.com")
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)

    def test_29_delete_member_not_found(self) -> None:
        status, _ = self._request("DELETE", "/members/99999")
        self.assertEqual(status, 404)

    def test_30_delete_member_with_open_loan(self) -> None:
        member = self._create_member(name="HasLoan", email="hasloan@test.com")
        book = self._create_book(title="LoanBook", author="LoanAuthor")
        self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # ---- Loan tests -------------------------------------------------------

    def test_40_create_loan(self) -> None:
        member = self._create_member(name="Loaner", email="loaner@test.com")
        book = self._create_book(title="LoanTarget", author="LoanTargetAuthor")
        status, result = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 201)
        assert result is not None
        self.assertIn("due_date", result)
        self.assertIsNone(result["returned_at"])

    def test_41_create_loan_member_not_found(self) -> None:
        book = self._create_book(title="X", author="Y")
        status, result = self._request("POST", "/loans", {"member_id": 99999, "book_id": book["id"]})
        self.assertEqual(status, 404)

    def test_42_create_loan_book_not_found(self) -> None:
        member = self._create_member(name="NoBook", email="nobook@test.com")
        status, result = self._request("POST", "/loans", {"member_id": member["id"], "book_id": 99999})
        self.assertEqual(status, 404)

    def test_43_create_loan_limit(self) -> None:
        member = self._create_member(name="LimitUser", email="limit@test.com")
        for i in range(3):
            book = self._create_book(title=f"LimitBook{i}", author=f"LA{i}")
            status, _ = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
            self.assertEqual(status, 201)
        book4 = self._create_book(title="LimitBook4", author="LA4")
        status, result = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book4["id"]})
        self.assertEqual(status, 409)

    def test_44_create_loan_duplicate(self) -> None:
        member = self._create_member(name="DupLoan", email="duploan@test.com")
        book = self._create_book(title="DupLoanBook", author="DLA")
        self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, result = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 409)

    def test_45_list_loans(self) -> None:
        status, result = self._request("GET", "/loans")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertIn("items", result)

    def test_46_list_loans_by_member(self) -> None:
        member = self._create_member(name="FilterLoan", email="filterloan@test.com")
        book = self._create_book(title="FilterBook", author="FB")
        self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        status, result = self._request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertGreaterEqual(result["total"], 1)

    def test_47_get_loan(self) -> None:
        member = self._create_member(name="GetLoan", email="getloan@test.com")
        book = self._create_book(title="GetLoanBook", author="GLB")
        _, created = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        assert created is not None
        status, result = self._request("GET", f"/loans/{created['id']}")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertEqual(result["id"], created["id"])

    def test_48_get_loan_not_found(self) -> None:
        status, _ = self._request("GET", "/loans/99999")
        self.assertEqual(status, 404)

    def test_49_return_loan(self) -> None:
        member = self._create_member(name="Returner", email="returner@test.com")
        book = self._create_book(title="ReturnBook", author="RB")
        _, created = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        assert created is not None
        status, result = self._request("PUT", f"/loans/{created['id']}/return")
        self.assertEqual(status, 200)
        assert result is not None
        self.assertIsNotNone(result["returned_at"])

    def test_50_return_loan_already_returned(self) -> None:
        member = self._create_member(name="RetAgain", email="retagain@test.com")
        book = self._create_book(title="RetAgainBook", author="RAB")
        _, created = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        assert created is not None
        self._request("PUT", f"/loans/{created['id']}/return")
        status, result = self._request("PUT", f"/loans/{created['id']}/return")
        self.assertEqual(status, 409)

    def test_51_return_loan_not_found(self) -> None:
        status, _ = self._request("PUT", "/loans/99999/return")
        self.assertEqual(status, 404)

    def test_52_delete_loan_returned(self) -> None:
        member = self._create_member(name="DelLoan", email="delloan@test.com")
        book = self._create_book(title="DelLoanBook", author="DLB")
        _, created = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        assert created is not None
        self._request("PUT", f"/loans/{created['id']}/return")
        status, _ = self._request("DELETE", f"/loans/{created['id']}")
        self.assertEqual(status, 204)

    def test_53_delete_loan_open(self) -> None:
        member = self._create_member(name="DelOpen", email="delopen@test.com")
        book = self._create_book(title="DelOpenBook", author="DOB")
        _, created = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]})
        assert created is not None
        status, result = self._request("DELETE", f"/loans/{created['id']}")
        self.assertEqual(status, 409)

    def test_54_delete_loan_not_found(self) -> None:
        status, _ = self._request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)

    # ---- Misc tests -------------------------------------------------------

    def test_60_invalid_json(self) -> None:
        url = f"{self.base_url}/books"
        req = urllib.request.Request(url, data=b"not json", method="POST")
        req.add_header("Content-Type", "application/json")
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

    def test_61_unknown_route(self) -> None:
        status, result = self._request("GET", "/unknown")
        self.assertEqual(status, 404)

    def test_62_method_not_allowed(self) -> None:
        # PATCH is not handled
        url = f"{self.base_url}/books"
        req = urllib.request.Request(url, data=b"{}", method="PATCH")
        req.add_header("Content-Type", "application/json")
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 501)  # BaseHTTPRequestHandler returns 501 for unimplemented methods


if __name__ == "__main__":
    unittest.main()
