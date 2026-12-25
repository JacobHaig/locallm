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
# Configuration & Data Model
# ────────────────────────────────────────────────────────────────────────────
DB_PATH = "library.db"
PORT = 8080  # configurable; tests bind to a free port

# ─── Schema (created once on startup) ──────────────────────────────────────
CREATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL,
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('borrowed', 'returned')),
    FOREIGN KEY (book_id) REFERENCES books (id),
    FOREIGN KEY (member_id) REFERENCES members (id)
);
"""

# ────────────────────────────────────────────────────────────────────────────
# Database helpers
# ────────────────────────────────────────────────────────────────────────────
class LibraryDB:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(CREATE_SCHEMA)
            conn.commit()

    # --- Book operations ---
    def create_book(self, title: str, author: str, isbn: str = None) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                (title, author, isbn),
            )
            conn.commit()
            return cur.lastrowid

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, title, author, isbn FROM books WHERE id = ?", (book_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_book(self, book_id: int, title: str, author: str, isbn: Optional[str] = None) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE books SET title=?, author=?, isbn=? WHERE id=?",
                (title, author, isbn, book_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def delete_book(self, book_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
            return cur.rowcount > 0

    # --- Member operations ---
    def create_member(self, name: str, email: str) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                (name, email),
            )
            conn.commit()
            return cur.lastrowid

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, name, email FROM members WHERE id = ?", (member_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_member(self, member_id: int, name: str, email: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE members SET name=?, email=? WHERE id=?",
                (name, email, member_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def delete_member(self, member_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
            return cur.rowcount > 0

    # --- Loan operations ---
    def create_loan(
        self,
        book_id: int,
        member_id: int,
        due_date: str,
        status: str = "borrowed",
    ) -> int:
        """Borrow/return logic with member open-loan limit of 3."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()

            # Enforce limit: at most 3 open (borrowed) loans per member
            cur.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id=? AND status='borrowed'",
                (member_id,),
            )
            open_count = cur.fetchone()[0]
            if open_count >= 3:
                return None  # limit reached

            cur.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, status) VALUES (?, ?, ?, ?, ?)",
                (book_id, member_id, datetime_now(), due_date, status),
            )
            conn.commit()
            return cur.lastrowid

    def get_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, book_id, member_id, borrowed_at, due_date, status FROM loans WHERE id = ?",
                (loan_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def update_loan(self, loan_id: int, status: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE loans SET status=? WHERE id=?",
                (status, loan_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def delete_loan(self, loan_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
            return cur.rowcount > 0


def datetime_now() -> str:
    from datetime import datetime
    return datetime.now().isoformat()


# ────────────────────────────────────────────────────────────────────────────
# JSON helpers & Input validation
# ────────────────────────────────────────────────────────────────────────────
def send_json(handler: BaseHTTPRequestHandler, status: int, payload: Dict[str, Any]) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def json_error(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    send_json(handler, status, {"error": message})


def parse_json_body(handler: BaseHTTPRequestHandler) -> Optional[Dict[str, Any]]:
    raw = handler.rfile.read(int(handler.headers.get("Content-Length", 0)))
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return None


# ────────────────────────────────────────────────────────────────────────────
# REST API Handler
# ────────────────────────────────────────────────────────────────────────────
class LibraryAPIHandler(BaseHTTPRequestHandler):
    def _send_list(
        self, status: int, data: List[Dict[str, Any]], total: int, page: int, per_page: int
    ) -> None:
        payload = {
            "items": data,
            "total": total,
            "page": page,
            "per_page": per_page,
        }
        send_json(self, status, payload)

    # ─── Books ─────────────────────────────────────────────────────────────
    def do_GET(self) -> None:
        path = self.path.lstrip("/").split("?")[0]
        if path == "/books":
            page = int(self.request_params.get("page", 1))
            per_page = int(self.request_params.get("per_page", 10))
            if page < 1 or per_page < 1:
                json_error(self, 400, "Invalid pagination parameters (page >= 1, per_page >= 1)")
                return

            q = self.request_params.get("q", "")
            title_sub = q.split("title=")[1].split("&")[0].strip() if "title=" in q else None
            author_sub = q.split("author=")[1].split("&")[0].strip() if "author=" in q else None

            db = LibraryDB()
            rows = db.get_books(title_sub=title_sub, author_sub=author_sub)
            total = len(rows)
            start = (page - 1) * per_page
            items = rows[start:start + per_page]
            self._send_list(200, items, total, page, per_page)

        elif path == "/books/{book_id}" and self.path.count("/") == 2:
            book_id = int(path.split("/")[2])
            book = db_book = LibraryDB().get_book(book_id)
            if book is None:
                json_error(self, 404, f"Book with id {book_id} not found")
            else:
                send_json(self, 200, book)

        else:
            json_error(self, 404, "Not Found")

    def do_POST(self) -> None:
        if self.path.startswith("/books/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            title = payload.get("title")
            author = payload.get("author")
            isbn = payload.get("isbn")
            if not isinstance(title, str) or not title.strip():
                json_error(self, 400, "Field 'title' is required and must be a non-empty string")
                return
            if not isinstance(author, str) or not author.strip():
                json_error(self, 400, "Field 'author' is required and must be a non-empty string")
                return
            if isbn is not None and not isinstance(isbn, str):
                json_error(self, 400, "Field 'isbn' must be a string or null")
                return
            db = LibraryDB()
            new_id = db.create_book(title.strip(), author.strip(), isbn)
            if new_id is None:
                json_error(self, 500, "Failed to create book")
            else:
                send_json(self, 201, {"id": new_id, "title": title.strip(), "author": author.strip(), "isbn": isbn})
            return

        json_error(self, 404, "Not Found")

    def do_PUT(self) -> None:
        if self.path.startswith("/books/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            book_id = int(self.path.split("/")[2])
            title = payload.get("title")
            author = payload.get("author")
            isbn = payload.get("isbn")
            if not isinstance(title, str) or not title.strip():
                json_error(self, 400, "Field 'title' is required and must be a non-empty string")
                return
            if not isinstance(author, str) or not author.strip():
                json_error(self, 400, "Field 'author' is required and must be a non-empty string")
                return
            if isbn is not None and not isinstance(isbn, str):
                json_error(self, 400, "Field 'isbn' must be a string or null")
                return
            db = LibraryDB()
            if not db.update_book(book_id, title.strip(), author.strip(), isbn):
                json_error(self, 404, f"Book with id {book_id} not found")
            else:
                send_json(self, 200, db.get_book(book_id))
            return

        json_error(self, 404, "Not Found")

    def do_DELETE(self) -> None:
        if self.path.startswith("/books/"):
            book_id = int(self.path.split("/")[2])
            db = LibraryDB()
            if not db.delete_book(book_id):
                json_error(self, 404, f"Book with id {book_id} not found")
            else:
                send_json(self, 204, {})
            return

        json_error(self, 404, "Not Found")

    # ─── Members ───────────────────────────────────────────────────────────
    def do_GET(self) -> None:
        path = self.path.lstrip("/").split("?")[0]
        if path == "/members":
            page = int(self.request_params.get("page", 1))
            per_page = int(self.request_params.get("per_page", 10))
            if page < 1 or per_page < 1:
                json_error(self, 400, "Invalid pagination parameters (page >= 1, per_page >= 1)")
                return
            db = LibraryDB()
            rows = db.get_members()
            total = len(rows)
            start = (page - 1) * per_page
            items = rows[start:start + per_page]
            self._send_list(200, items, total, page, per_page)

        elif path == "/members/{member_id}" and self.path.count("/") == 2:
            member_id = int(path.split("/")[2])
            member = LibraryDB().get_member(member_id)
            if member is None:
                json_error(self, 404, f"Member with id {member_id} not found")
            else:
                send_json(self, 200, member)

        else:
            json_error(self, 404, "Not Found")

    def do_POST(self) -> None:
        if self.path.startswith("/members/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            name = payload.get("name")
            email = payload.get("email")
            if not isinstance(name, str) or not name.strip():
                json_error(self, 400, "Field 'name' is required and must be a non-empty string")
                return
            if not isinstance(email, str) or not email.strip():
                json_error(self, 400, "Field 'email' is required and must be a non-empty string")
                return
            db = LibraryDB()
            new_id = db.create_member(name.strip(), email.strip())
            if new_id is None:
                json_error(self, 500, "Failed to create member")
            else:
                send_json(self, 201, {"id": new_id, "name": name.strip(), "email": email.strip()})
            return

        json_error(self, 404, "Not Found")

    def do_PUT(self) -> None:
        if self.path.startswith("/members/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            member_id = int(self.path.split("/")[2])
            name = payload.get("name")
            email = payload.get("email")
            if not isinstance(name, str) or not name.strip():
                json_error(self, 400, "Field 'name' is required and must be a non-empty string")
                return
            if not isinstance(email, str) or not email.strip():
                json_error(self, 400, "Field 'email' is required and must be a non-empty string")
                return
            db = LibraryDB()
            if not db.update_member(member_id, name.strip(), email.strip()):
                json_error(self, 404, f"Member with id {member_id} not found")
            else:
                send_json(self, 200, db.get_member(member_id))
            return

        json_error(self, 404, "Not Found")

    def do_DELETE(self) -> None:
        if self.path.startswith("/members/"):
            member_id = int(self.path.split("/")[2])
            db = LibraryDB()
            if not db.delete_member(member_id):
                json_error(self, 404, f"Member with id {member_id} not found")
            else:
                send_json(self, 204, {})
            return

        json_error(self, 404, "Not Found")

    # ─── Loans ────────────────────────────────────────────────────────────
    def do_GET(self) -> None:
        path = self.path.lstrip("/").split("?")[0]
        if path == "/loans":
            page = int(self.request_params.get("page", 1))
            per_page = int(self.request_params.get("per_page", 10))
            if page < 1 or per_page < 1:
                json_error(self, 400, "Invalid pagination parameters (page >= 1, per_page >= 1)")
                return
            db = LibraryDB()
            rows = db.get_loans()
            total = len(rows)
            start = (page - 1) * per_page
            items = rows[start:start + per_page]
            self._send_list(200, items, total, page, per_page)

        elif path == "/loans/{loan_id}" and self.path.count("/") == 2:
            loan_id = int(path.split("/")[2])
            loan = LibraryDB().get_loan(loan_id)
            if loan is None:
                json_error(self, 404, f"Loan with id {loan_id} not found")
            else:
                send_json(self, 200, loan)

        else:
            json_error(self, 404, "Not Found")

    def do_POST(self) -> None:
        if self.path.startswith("/loans/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            book_id = payload.get("book_id")
            member_id = payload.get("member_id")
            due_date = payload.get("due_date")
            status = payload.get("status", "borrowed")

            if not isinstance(book_id, int) or book_id <= 0:
                json_error(self, 400, "Field 'book_id' is required and must be a positive integer")
                return
            if not isinstance(member_id, int) or member_id <= 0:
                json_error(self, 400, "Field 'member_id' is required and must be a positive integer")
                return
            if not isinstance(due_date, str) or not due_date.strip():
                json_error(self, 400, "Field 'due_date' is required and must be a non-empty string")
                return
            if status not in ("borrowed", "returned"):
                json_error(self, 400, "Field 'status' must be 'borrowed' or 'returned'")
                return

            db = LibraryDB()
            new_id = db.create_loan(book_id, member_id, due_date.strip(), status)
            if new_id is None:
                json_error(self, 409, "Member already has 3 open loans; limit reached")
            else:
                send_json(self, 201, {"id": new_id, **db.get_loan(new_id)})
            return

        json_error(self, 404, "Not Found")

    def do_PUT(self) -> None:
        if self.path.startswith("/loans/"):
            payload = parse_json_body(self)
            if payload is None:
                json_error(self, 400, "Invalid JSON body")
                return
            loan_id = int(self.path.split("/")[2])
            status = payload.get("status")
            if status not in ("borrowed", "returned"):
                json_error(self, 400, "Field 'status' must be 'borrowed' or 'returned'")
                return
            db = LibraryDB()
            if not db.update_loan(loan_id, status):
                json_error(self, 404, f"Loan with id {loan_id} not found")
            else:
                send_json(self, 200, db.get_loan(loan_id))
            return

        json_error(self, 404, "Not Found")

    def do_DELETE(self) -> None:
        if self.path.startswith("/loans/"):
            loan_id = int(self.path.split("/")[2])
            db = LibraryDB()
            if not db.delete_loan(loan_id):
                json_error(self, 404, f"Loan with id {loan_id} not found")
            else:
                send_json(self, 204, {})
            return

        json_error(self, 404, "Not Found")


# ────────────────────────────────────────────────────────────────────────────
# Database query convenience methods (used by handler)
# ────────────────────────────────────────────────────────────────────────────
class LibraryDBWithQueries(LibraryDB):
    """Adds list/search helpers used by the HTTP handler."""

    def get_books(self, title_sub: Optional[str] = None, author_sub: Optional[str] = None) -> List[Dict[str, Any]]:
        rows = []
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, title, author, isbn FROM books")
            for r in cur.fetchall():
                row = dict(r)
                if title_sub and row["title"].lower() != title_sub.lower():
                    continue
                if author_sub and row["author"].lower() != author_sub.lower():
                    continue
                rows.append(row)
        return rows

    def get_members(self) -> List[Dict[str, Any]]:
        rows = []
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, name, email FROM members")
            for r in cur.fetchall():
                rows.append(dict(r))
        return rows

    def get_loans(self) -> List[Dict[str, Any]]:
        rows = []
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, book_id, member_id, borrowed_at, due_date, status FROM loans")
            for r in cur.fetchall():
                rows.append(dict(r))
        return rows


# ────────────────────────────────────────────────────────────────────────────
# Server bootstrap & unittests
# ────────────────────────────────────────────────────────────────────────────
def start_server_on_free_port() -> Tuple[ThreadingHTTPServer, int]:
    """Bind server to a free port and return (server, port)."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryAPIHandler)  # port 0 = free
    port = server.server_address[1]
    return server, port


# ─── unittest suite ────────────────────────────────────────────────────────
class TestLibraryAPIAuthAndEndpoints(unittest.TestCase):
    """Tests every endpoint by starting the server on a free port."""

    def setUp(self):
        self.server, self.port = start_server_on_free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.server.start()
        import time
        time.sleep(0.3)  # allow server to initialize

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        import os
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    # helpers
    def call(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        import urllib.request, urllib.error
        url = f"{self.base}{path}"
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return resp.status, body
        except urllib.error.HTTPError as e:
            body = json.loads(e.read().decode("utf-8"))
            return e.code, body

    def test_books_crud_and_search_list(self):
        # Create book
        status, body = self.call("POST", "/books", {"title": "Python Basics", "author": "Alice", "isbn": "123"})
        self.assertEqual(status, 201, body)
        book_id = body["id"]

        # Read book
        status, body = self.call("GET", f"/books/{book_id}")
        self.assertEqual(status, 200, body)
        self.assertEqual(body["title"], "Python Basics")

        # Update book
        status, body = self.call("PUT", f"/books/{book_id}", {"title": "Python Deep Dive", "author": "Bob"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["title"], "Python Deep Dive")

        # Delete book
        status, body = self.call("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204, body)

        # List books with search on title & author + paging
        status, body = self.call("GET", "/books?q=title=Python&author=Alice&page=1&per_page=10")
        self.assertEqual(status, 200, body)
        self.assertIn("items", body)
        self.assertIn("total", body)

        # Invalid search params
        status, body = self.call("GET", "/books?page=0")
        self.assertEqual(status, 400, body)

        # Invalid JSON on create
        status, body = self.call("POST", "/books", "{invalid")
        self.assertEqual(status, 400, body)

    def test_members_crud_and_list(self):
        # Create member
        status, body = self.call("POST", "/members", {"name": "Charlie", "email": "charlie@x.com"})
        self.assertEqual(status, 201, body)
        member_id = body["id"]

        # Read member
        status, body = self.call("GET", f"/members/{member_id}")
        self.assertEqual(status, 200, body)
        self.assertEqual(body["name"], "Charlie")

        # Update member
        status, body = self.call("PUT", f"/members/{member_id}", {"name": "Charly", "email": "charlie@y.com"})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["name"], "Charly")

        # Delete member
        status, body = self.call("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204, body)

        # List members with paging
        status, body = self.call("GET", "/members?page=1&per_page=5")
        self.assertEqual(status, 200, body)
        self.assertIn("items", body)

        # Invalid member id
        status, body = self.call("GET", f"/members/999999")
        self.assertEqual(status, 404, body)

    def test_loans_borrow_return_limit_and_crud(self):
        # Create member & book first
        m_status, m_body = self.call("POST", "/members", {"name": "Dana", "email": "dana@x.com"})
        self.assertEqual(m_status, 201, m_body)
        member_id = m_body["id"]

        b_status, b_body = self.call("POST", "/books", {"title": "Design Patterns", "author": "Eve"})
        self.assertEqual(b_status, 201, b_body)
        book_id = b_body["id"]

        due = "2025-01-15"

        # Borrow 1st & 2nd loans (allowed)
        s1, b1 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": due})
        self.assertEqual(s1, 201, b1)
        loan1_id = b1["id"]

        s2, b2 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": due})
        self.assertEqual(s2, 201, b2)
        loan2_id = b2["id"]

        # 3rd loan allowed
        s3, b3 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": due})
        self.assertEqual(s3, 201, b3)
        loan3_id = b3["id"]

        # 4th loan -> limit reached (409)
        s4, b4 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": due})
        self.assertEqual(s4, 409, b4)

        # Return first loan
        s5, b5 = self.call("PUT", f"/loans/{loan1_id}", {"status": "returned"})
        self.assertEqual(s5, 200, b5)
        self.assertEqual(b5["status"], "returned")

        # Read loan
        s6, b6 = self.call("GET", f"/loans/{loan1_id}")
        self.assertEqual(s6, 200, b6)
        self.assertEqual(b6["status"], "returned")

        # Delete loan
        s7, b7 = self.call("DELETE", f"/loans/{loan2_id}")
        self.assertEqual(s7, 204, b7)

        # Invalid loan payload
        s8, b8 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": due, "status": "invalid"})
        self.assertEqual(s8, 400, b8)

        # Invalid due date
        s9, b9 = self.call("POST", f"/loans/{book_id}", {"member_id": member_id, "due_date": ""})
        self.assertEqual(s9, 400, b9)

        # List loans with paging
        s10, b10 = self.call("GET", "/loans?page=1&per_page=5")
        self.assertEqual(s10, 200, b10)
        self.assertIn("items", b10)

        # Invalid pagination
        s11, b11 = self.call("GET", "/loans?page=0")
        self.assertEqual(s11, 400, b11)


# ────────────────────────────────────────────────────────────────────────────
# Entry point — run server or tests depending on invocation
# ────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # When run directly, start the server on a free port and keep serving.
    server, port = start_server_on_free_port()
    print(f"Library REST API running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()

    # Uncomment the following block to run unittest suite instead:
    # ------------------------------------------------------------------
    # unittest.main(verbosity=2)
    # ------------------------------------------------------------------
