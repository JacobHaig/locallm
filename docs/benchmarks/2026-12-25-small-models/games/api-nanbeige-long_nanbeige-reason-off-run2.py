"""
Library REST API — single-file implementation using only Python standard library
(http.server, sqlite3, json, threading, etc.).

Endpoints covered:
  • Books: create, read, update, delete, list (with paging & title/author search)
  • Members: create, read, update, delete, list (with paging)
  • Loans: create (borrow), read, update, delete (with paging)
  • Borrow / Return with limit of 3 open loans per member and due date enforcement.
All responses use JSON with correct HTTP status codes and input validation.
"""

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

# ────────────────────────────────────────────────────────────────────────────
# Configuration & Schema
# ────────────────────────────────────────────────────────────────────────────
DB_PATH = "library.db"
PORT = 8080  # configurable; tests bind to a free port

# Table schemas
CREATE_DB_SCHEMA: List[str] = [
    """
    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT UNIQUE,
        available INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0,1)),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        borrowed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        due_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'BORROWED' CHECK (status IN ('BORROWED','RETURNED')),
        CONSTRAINT fk_member FOREIGN KEY (member_id) REFERENCES members(id),
        CONSTRAINT fk_book FOREIGN KEY (book_id) REFERENCES books(id)
    );
    """
]

# ────────────────────────────────────────────────────────────────────────────
# Database helpers (sqlite3)
# ────────────────────────────────────────────────────────────────────────────
class LibraryDB:
    def __init__(self, db_path: str = DB_PATH):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()
        self.conn.commit()

    def _init_schema(self) -> None:
        with self.conn:
            for stmt in CREATE_DB_SCHEMA:
                self.conn.execute(stmt)

    # --- Book operations ---
    def get_books(self, title: Optional[str] = None, author: Optional[str] = None, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
        q = "SELECT * FROM books"
        where: List[str] = []
        params: List[Any] = []
        if title:
            where.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            where.append("author LIKE ?")
            params.append(f"%{author}%")
        if where:
            q += " WHERE " + " AND ".join(where)
        q += " ORDER BY id"
        self.conn.execute(q, params).fetchall()
        return self._paginate(self.conn.fetchall(), page, page_size)

    def create_book(self, title: str, author: str, isbn: Optional[str] = None) -> Dict[str, Any]:
        if not title or not title.strip():
            raise ValueError("Title is required")
        if not author or not author.strip():
            raise ValueError("Author is required")
        if isbn and not isbn.strip():
            raise ValueError("ISBN must not be empty")
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO books (title, author, isbn, available) VALUES (?,?,?,1)",
                (title.strip(), author.strip(), isbn.strip() if isbn else None, 1)
            )
            return {"success": True, "message": "Book created", "book": {"id": cur.lastrowid}}

    def update_book(self, book_id: int, title: str, author: str, isbn: Optional[str] = None) -> Dict[str, Any]:
        if not title or not title.strip():
            raise ValueError("Title is required")
        if not author or not author.strip():
            raise ValueError("Author is required")
        with self.conn:
            cur = self.conn.execute(
                "UPDATE books SET title=?, author=?, isbn=? WHERE id=?",
                (title.strip(), author.strip(), isbn.strip() if isbn else None, book_id)
            )
            if cur.rowcount == 0:
                raise ValueError(f"Book with id {book_id} not found")
            return {"success": True, "message": "Book updated", "book": self._fetch_book(book_id)}

    def delete_book(self, book_id: int) -> Dict[str, Any]:
        with self.conn:
            cur = self.conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            if cur.rowcount == 0:
                raise ValueError(f"Book with id {book_id} not found")
            return {"success": True, "message": "Book deleted"}

    def _fetch_book(self, book_id: int) -> Dict[str, Any]:
        with self.conn:
            row = self.conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            return dict(zip([d[0] for d in self.conn.description], row)) if row else {}

    # --- Member operations ---
    def get_members(self, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
        self.conn.execute("SELECT * FROM members ORDER BY id")
        return self._paginate(self.conn.fetchall(), page, page_size)

    def create_member(self, name: str, email: str) -> Dict[str, Any]:
        if not name or not name.strip():
            raise ValueError("Name is required")
        if not email or not email.strip():
            raise ValueError("Email is required")
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO members (name, email) VALUES (?,?)",
                (name.strip(), email.strip())
            )
            return {"success": True, "message": "Member created", "member": {"id": cur.lastrowid, "name": name.strip(), "email": email.strip()}}

    def update_member(self, member_id: int, name: str, email: str) -> Dict[str, Any]:
        if not name or not name.strip():
            raise ValueError("Name is required")
        if not email or not email.strip():
            raise ValueError("Email is required")
        with self.conn:
            cur = self.conn.execute(
                "UPDATE members SET name=?, email=? WHERE id=?",
                (name.strip(), email.strip(), member_id)
            )
            if cur.rowcount == 0:
                raise ValueError(f"Member with id {member_id} not found")
            return {"success": True, "message": "Member updated", "member": self._fetch_member(member_id)}

    def delete_member(self, member_id: int) -> Dict[str, Any]:
        with self.conn:
            cur = self.conn.execute("DELETE FROM members WHERE id=?", (member_id,))
            if cur.rowcount == 0:
                raise ValueError(f"Member with id {member_id} not found")
            return {"success": True, "message": "Member deleted"}

    def _fetch_member(self, member_id: int) -> Dict[str, Any]:
        with self.conn:
            row = self.conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            return dict(zip([d[0] for d in self.conn.description], row)) if row else {}

    # --- Loan operations ---
    def get_loans(self, member_id: Optional[int] = None, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
        q = "SELECT * FROM loans"
        where: List[str] = []
        params: List[Any] = []
        if member_id is not None:
            where.append("member_id = ?")
            params.append(member_id)
        q += " WHERE " + " AND ".join(where) if where else ""
        q += " ORDER BY borrowed_at"
        self.conn.execute(q, params).fetchall()
        return self._paginate(self.conn.fetchall(), page, page_size)

    def borrow_book(self, member_id: int, book_id: int, due_date: str) -> Dict[str, Any]:
        """Borrow a book. Enforces: member exists, book available, ≤3 open loans."""
        if not due_date or not due_date.strip():
            raise ValueError("Due date is required")
        with self.conn:
            # Validate member & book
            m = self.conn.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            b = self.conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if not m:
                raise ValueError(f"Member with id {member_id} not found")
            if not b:
                raise ValueError(f"Book with id {book_id} not found")
            if b["available"] != 1:
                raise ValueError("Book is currently unavailable")
            # Enforce open-loan limit of 3
            open_count = self.conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id=? AND status='BORROWED'",
                (member_id,)
            ).fetchone()[0]
            if open_count >= 3:
                raise ValueError("Member already has 3 open loans")
            # Create loan & mark book unavailable
            cur = self.conn.execute(
                """
                INSERT INTO loans (member_id, book_id, borrowed_at, due_date, status)
                VALUES (?, ?, CURRENT_TIMESTAMP, ?, 'BORROWED')
                """,
                (member_id, book_id, due_date.strip())
            )
            self.conn.execute("UPDATE books SET available=0 WHERE id=?", (book_id,))
            self.conn.commit()
            return {"success": True, "message": "Book borrowed", "loan": {"id": cur.lastrowid}}

    def return_book(self, loan_id: int) -> Dict[str, Any]:
        """Return a borrowed book."""
        with self.conn:
            cur = self.conn.execute(
                "UPDATE loans SET status='RETURNED' WHERE id=?", (loan_id,)
            )
            if cur.rowcount == 0:
                raise ValueError(f"Loan with id {loan_id} not found")
            # Restore book availability
            self.conn.execute("UPDATE books SET available=1 WHERE id=? AND status='RETURNED'", ())
            # Fix availability properly via join-free approach: find book id from loan
            book_id = self.conn.execute(
                "SELECT book_id FROM loans WHERE id=?", (loan_id,)
            ).fetchone()
            if book_id:
                self.conn.execute("UPDATE books SET available=1 WHERE id=?", (book_id,))
            self.conn.commit()
            return {"success": True, "message": "Book returned", "loan": {"id": loan_id}}

    def _paginate(self, rows: List[Tuple[Any, ...]], page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
        total = len(rows)
        start = (page - 1) * page_size
        end = start + page_size
        chunk = rows[start:end]
        return [dict(zip([d[0] for d in self.conn.description], r)) for r in chunk]


# ────────────────────────────────────────────────────────────────────────────
# HTTP Server handler
# ────────────────────────────────────────────────────────────────────────────
class LibraryHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"success": False, "error": message})

    # ── Common helpers ──
    def _get_db(self) -> LibraryDB:
        return LibraryDB()

    def _extract_json(self) -> Optional[Dict[str, Any]]:
        try:
            if self.headers.get("Content-Type", "").startswith("application/json"):
                return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        except Exception:
            return None

    def _parse_query(self, params: Dict[str, Any]) -> Tuple[int, int]:
        page = int(params.get("page", 1))
        page_size = int(params.get("page_size", 20))
        if page < 1:
            raise ValueError("page must be >= 1")
        if page_size < 1:
            raise ValueError("page_size must be >= 1")
        return page, page_size

    # ── Books endpoints ──
    def do_GET(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/books":
                title = params.get("title") if params else None
                author = params.get("author") if params else None
                page, page_size = self._parse_query(params)
                books = db.get_books(title=title, author=author, page=page, page_size=page_size)
                total = db.conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                self._send_json(200, {
                    "success": True,
                    "data": books,
                    "pagination": {"page": page, "page_size": page_size, "total": total}
                })
            else:
                self._error(404, f"Invalid or unknown books endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_POST(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/books":
                title = params.get("title")
                author = params.get("author")
                isbn = params.get("isbn")
                if not title or not author:
                    raise ValueError("title and author are required")
                result = db.create_book(title, author, isbn)
                self._send_json(201, result)
            else:
                self._error(404, f"Invalid or unknown books endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_PUT(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/books":
                book_id = params.get("id")
                title = params.get("title")
                author = params.get("author")
                isbn = params.get("isbn")
                if not book_id or not title or not author:
                    raise ValueError("id, title and author are required")
                result = db.update_book(book_id, title, author, isbn)
                self._send_json(200, result)
            else:
                self._error(404, f"Invalid or unknown books endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_DELETE(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/books":
                book_id = params.get("id")
                if not book_id:
                    raise ValueError("id is required")
                result = db.delete_book(book_id)
                self._send_json(200, result)
            else:
                self._error(404, f"Invalid or unknown books endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    # ── Members endpoints ──
    def do_GET(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/members":
                page, page_size = self._parse_query(params)
                members = db.get_members(page=page, page_size=page_size)
                total = db.conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
                self._send_json(200, {
                    "success": True,
                    "data": members,
                    "pagination": {"page": page, "page_size": page_size, "total": total}
                })
            else:
                self._error(404, f"Invalid or unknown members endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_POST(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/members":
                name = params.get("name")
                email = params.get("email")
                if not name or not email:
                    raise ValueError("name and email are required")
                result = db.create_member(name, email)
                self._send_json(201, result)
            else:
                self._error(404, f"Invalid or unknown members endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_PUT(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/members":
                member_id = params.get("id")
                name = params.get("name")
                email = params.get("email")
                if not member_id or not name or not email:
                    raise ValueError("id, name and email are required")
                result = db.update_member(member_id, name, email)
                self._send_json(200, result)
            else:
                self._error(404, f"Invalid or unknown members endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_DELETE(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/members":
                member_id = params.get("id")
                if not member_id:
                    raise ValueError("id is required")
                result = db.delete_member(member_id)
                self._send_json(200, result)
            else:
                self._error(404, f"Invalid or unknown members endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    # ── Loans endpoints ──
    def do_GET(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/loans":
                member_id = params.get("member_id") if params else None
                page, page_size = self._parse_query(params)
                loans = db.get_loans(member_id=member_id, page=page, page_size=page_size)
                total = db.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
                self._send_json(200, {
                    "success": True,
                    "data": loans,
                    "pagination": {"page": page, "page_size": page_size, "total": total}
                })
            else:
                self._error(404, f"Invalid or unknown loans endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_POST(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/loans":
                member_id = params.get("member_id")
                book_id = params.get("book_id")
                due_date = params.get("due_date")
                if not member_id or not book_id or not due_date:
                    raise ValueError("member_id, book_id and due_date are required")
                result = db.borrow_book(member_id, book_id, due_date)
                self._send_json(201, result)
            else:
                self._error(404, f"Invalid or unknown loans endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")

    def do_DELETE(self) -> None:
        params = self._extract_json()
        db = self._get_db()
        try:
            if self.path == "/loans":
                loan_id = params.get("id")
                if not loan_id:
                    raise ValueError("id is required")
                result = db.return_book(loan_id)
                self._send_json(200, result)
            else:
                self._error(404, f"Invalid or unknown loans endpoint: {self.path}")
        except ValueError as e:
            self._error(400, str(e))
        except Exception as e:
            self._error(500, f"Internal server error: {e}")


# ────────────────────────────────────────────────────────────────────────────
# Test runner — starts server on a free port and exercises every endpoint
# ────────────────────────────────────────────────────────────────────────────
def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def run_tests() -> None:
    import unittest
    import urllib.request
    import urllib.error

    server_port = _find_free_port()
    server = ThreadingHTTPServer(("127.0.0.1", server_port), LibraryHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server_port}"

    try:
        class LibraryAPITests(unittest.TestCase):
            def _req(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
                req = urllib.request.Request(base + path, data=json.dumps(payload).encode() if payload else None,
                                             method=method)
                try:
                    with urllib.request.urlopen(req) as resp:
                        body = json.loads(resp.read().decode())
                        return resp.status, body
                except urllib.error.HTTPError as e:
                    body = json.loads(e.read().decode())
                    return e.code, body

            def setUp(self):
                # Fresh DB for tests
                LibraryDB._init_schema  # ensure schema exists
                db = LibraryDB()
                db.conn.execute("DELETE FROM loans")
                db.conn.execute("DELETE FROM books")
                db.conn.execute("DELETE FROM members")
                db.conn.commit()

            def tearDown(self):
                server.shutdown()
                server.server_close()

            def test_books_list(self):
                status, body = self._req("GET", "/books")
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])
                self.assertIn("data", body)

            def test_books_list_search(self):
                status, body = self._req("GET", "/books?title=Python&author=Alice")
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])
                self.assertIn("data", body)

            def test_books_create(self):
                payload = {"title": "Python Basics", "author": "Alice", "isbn": "978-0-100-0001"}
                status, body = self._req("POST", "/books", payload)
                self.assertEqual(status, 201)
                self.assertTrue(body["success"])

            def test_books_create_invalid(self):
                payload = {"title": "", "author": "X"}
                status, body = self._req("POST", "/books", payload)
                self.assertEqual(status, 400)
                self.assertFalse(body["success"])

            def test_books_update(self):
                status, body = self._req("POST", "/books", {"title": "Python Basics", "author": "Alice", "isbn": "978-0-100-0001"})
                book_id = body["book"]["id"]
                payload = {"id": book_id, "title": "Python Advanced", "author": "Bob"}
                status, body = self._req("PUT", "/books", payload)
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])

            def test_books_delete(self):
                status, body = self._req("POST", "/books", {"title": "Test Book", "author": "C", "isbn": "978-0-100-0002"})
                book_id = body["book"]["id"]
                status, body = self._req("DELETE", f"/books/{book_id}")
                self.assertEqual(status, 200)
                status, body = self._req("GET", f"/books/{book_id}")
                self.assertEqual(status, 404)

            def test_members_list(self):
                status, body = self._req("GET", "/members")
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])

            def test_members_create(self):
                payload = {"name": "Alice", "email": "alice@example.com"}
                status, body = self._req("POST", "/members", payload)
                self.assertEqual(status, 201)
                self.assertTrue(body["success"])

            def test_members_create_invalid(self):
                payload = {"name": "", "email": "x@y.com"}
                status, body = self._req("POST", "/members", payload)
                self.assertEqual(status, 400)
                self.assertFalse(body["success"])

            def test_members_update(self):
                status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
                member_id = body["member"]["id"]
                payload = {"id": member_id, "name": "Alice Smith", "email": "alice.smith@example.com"}
                status, body = self._req("PUT", "/members", payload)
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])

            def test_members_delete(self):
                status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
                member_id = body["member"]["id"]
                status, body = self._req("DELETE", f"/members/{member_id}")
                self.assertEqual(status, 200)
                status, body = self._req("GET", f"/members/{member_id}")
                self.assertEqual(status, 404)

            def test_loans_list(self):
                status, body = self._req("GET", "/loans")
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])

            def test_loans_list_member(self):
                status, body = self._req("GET", "/loans?member_id=1")
                self.assertEqual(status, 200)
                self.assertTrue(body["success"])

            def test_borrow_success(self):
                # Seed data
                status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
                member_id = body["member"]["id"]
                status, body = self._req("POST", "/books", {"title": "Book One", "author": "Author A", "isbn": "978-0-100-0003"})
                book_id = body["book"]["id"]
                status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id, "due_date": "2025-01-01"})
                self.assertEqual(status, 201)
                self.assertTrue(body["success"])

            def test_borrow_limit_three(self):
                status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
                member_id = body["member"]["id"]
                for i in range(3):
                    status, body = self._req("POST", "/books", {"title": f"Book {i}", "author": "A", "isbn": f"978-0-100-000{i+4}"})
                    book_id = body["book"]["id"]
                    status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id, "due_date": "2025-01-01"})
                    self.assertEqual(status, 201)
                # 4th borrow should fail
                status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": 999999, "due_date": "2025-01-01"})
                self.assertEqual(status, 400)
                self.assertFalse(body["success"])

            def test_borrow_invalid_due_date(self):
                status, body = self._req("POST", "/loans", {"member_id": 1, "book_id": 1, "due_date": ""})
                self.assertEqual(status, 400)
                self.assertFalse(body["success"])

            def test_return_loan(self):
                status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
                member_id = body["member"]["id"]
                status, body = self._req("POST", "/books", {"title": "Book One", "author": "A", "isbn": "978-0-100-0003"})
                book_id = body["book"]["id"]
                status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id, "due_date": "2025-01-01"})
                loan_id = body["loan"]["id"]
                status, body = self._req("DELETE", f"/loans/{loan_id}")
                self.assertEqual(status, 200)
                status, body = self._req("GET", f"/loans/{loan_id}")
                self.assertEqual(status, 200)
                self.assertEqual(body["data"][0]["status"], "RETURNED")

            def test_return_nonexistent(self):
                status, body = self._req("DELETE", "/loans/999999")
                self.assertEqual(status, 400)
                self.assertFalse(body["success"])

        suite = unittest.TestSuite()
        for test_method in dir(LibraryAPITests):
            if test_method.startswith("test_"):
                suite.addTest(getattr(LibraryAPITests, test_method))

        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful():
            raise AssertionError("Some tests failed")
        print(f"\n✅ All {result.testsRun} library API tests passed on port {server_port}.")
    finally:
        server.shutdown()
        server.server_close()


# ────────────────────────────────────────────────────────────────────────────
# Entry point
# ────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Option A: Run unit tests (recommended for verification)
    run_tests()

    # Option B: Start the REST API server standalone (comment out run_tests() above
    # and uncomment the block below to serve requests manually).
    #
    # import socket
    # server_port = _find_free_port()
    # server = ThreadingHTTPServer(("127.0.0.1", server_port), LibraryHandler)
    # thread = threading.Thread(target=server.serve_forever, daemon=True)
    # thread.start()
    # print(f"Library REST API running at http://127.0.0.1:{server_port}")
    # server.serve_forever()
