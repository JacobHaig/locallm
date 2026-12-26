#!/usr/bin/env python3
"""
Single-file REST API for a library using only standard library.
"""

import json
import sqlite3
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

DB_PATH = ":memory:"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE,
            published_year INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            returned INTEGER NOT NULL DEFAULT 0,
            borrowed_at TEXT NOT NULL,
            returned_at TEXT,
            FOREIGN KEY (book_id) REFERENCES books(id),
            FOREIGN KEY (member_id) REFERENCES members(id)
        )
    """)
    conn.commit()


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"

    def _send_json(self, status: int, data: Any) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        body = json.dumps(data).encode("utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Optional[Dict[str, Any]]:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        try:
            raw = self.rfile.read(content_length)
            return json.loads(raw)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON"})
            return None

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _paging(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[int]]:
        try:
            page = int(query.get("page", [1])[0])
            per_page = int(query.get("per_page", [20])[0])
        except ValueError:
            return 0, 0, 400
        if page < 1 or per_page < 1 or per_page > 100:
            return 0, 0, 400
        return page, per_page, None

    # ---------- Books ----------
    def handle_books_list(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self._paging(query)
        if err:
            self._send_error(400, "Invalid page/per_page")
            return
        title = query.get("title", [None])[0]
        author = query.get("author", [None])[0]
        where: List[str] = []
        params: List[Any] = []
        if title:
            where.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            where.append("author LIKE ?")
            params.append(f"%{author}%")
        base_sql = "SELECT id, title, author, isbn, published_year FROM books"
        count_sql = "SELECT COUNT(*) FROM books"
        if where:
            base_sql += " WHERE " + " AND ".join(where)
            count_sql += " WHERE " + " AND ".join(where)
        conn = get_db()
        total = conn.execute(count_sql, params).fetchone()[0]
        offset = (page - 1) * per_page
        items = conn.execute(base_sql + " ORDER BY id LIMIT ? OFFSET ?", params + [per_page, offset]).fetchall()
        conn.close()
        self._send_json(200, {
            "items": [dict(row) for row in items],
            "page": page,
            "per_page": per_page,
            "total": total
        })

    def handle_books_get(self, book_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT id, title, author, isbn, published_year FROM books WHERE id = ?", (book_id,)).fetchone()
        conn.close()
        if not row:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, dict(row))

    def handle_books_create(self) -> None:
        data = self._read_json()
        if data is None:
            return
        if not all(k in data for k in ("title", "author")):
            self._send_error(400, "Missing required fields: title, author")
            return
        title = data["title"]
        author = data["author"]
        if not isinstance(title, str) or not isinstance(author, str):
            self._send_error(400, "title and author must be strings")
            return
        isbn = data.get("isbn")
        published_year = data.get("published_year")
        if isbn is not None and not isinstance(isbn, str):
            self._send_error(400, "isbn must be a string")
            return
        if published_year is not None and not isinstance(published_year, int):
            self._send_error(400, "published_year must be an integer")
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                               (title, author, isbn, published_year))
            book_id = cur.lastrowid
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            self._send_error(400, "Duplicate ISBN or other constraint violation")
            return
        conn.close()
        self._send_json(201, {"id": book_id, "title": title, "author": author, "isbn": isbn, "published_year": published_year})

    def handle_books_update(self, book_id: int) -> None:
        data = self._read_json()
        if data is None:
            return
        conn = get_db()
        if not conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone():
            conn.close()
            self._send_error(404, "Book not found")
            return
        title = data.get("title")
        author = data.get("author")
        if title is None or author is None:
            conn.close()
            self._send_error(400, "Missing title or author")
            return
        if not isinstance(title, str) or not isinstance(author, str):
            conn.close()
            self._send_error(400, "title and author must be strings")
            return
        isbn = data.get("isbn")
        published_year = data.get("published_year")
        if isbn is not None and not isinstance(isbn, str):
            conn.close()
            self._send_error(400, "isbn must be a string")
            return
        if published_year is not None and not isinstance(published_year, int):
            conn.close()
            self._send_error(400, "published_year must be an integer")
            return
        conn.execute("UPDATE books SET title=?, author=?, isbn=?, published_year=? WHERE id=?",
                     (title, author, isbn, published_year, book_id))
        conn.commit()
        conn.close()
        self._send_json(200, {"id": book_id, "title": title, "author": author, "isbn": isbn, "published_year": published_year})

    def handle_books_delete(self, book_id: int) -> None:
        conn = get_db()
        if not conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone():
            conn.close()
            self._send_error(404, "Book not found")
            return
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
        conn.close()
        self._send_json(200, {"message": "Book deleted"})

    # ---------- Members ----------
    def handle_members_list(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self._paging(query)
        if err:
            self._send_error(400, "Invalid page/per_page")
            return
        conn = get_db()
        total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        offset = (page - 1) * per_page
        items = conn.execute("SELECT id, name, email, phone FROM members ORDER BY id LIMIT ? OFFSET ?",
                             (per_page, offset)).fetchall()
        conn.close()
        self._send_json(200, {
            "items": [dict(row) for row in items],
            "page": page,
            "per_page": per_page,
            "total": total
        })

    def handle_members_get(self, member_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT id, name, email, phone FROM members WHERE id = ?", (member_id,)).fetchone()
        conn.close()
        if not row:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, dict(row))

    def handle_members_create(self) -> None:
        data = self._read_json()
        if data is None:
            return
        if not all(k in data for k in ("name", "email")):
            self._send_error(400, "Missing required fields: name, email")
            return
        name = data["name"]
        email = data["email"]
        if not isinstance(name, str) or not isinstance(email, str):
            self._send_error(400, "name and email must be strings")
            return
        phone = data.get("phone")
        if phone is not None and not isinstance(phone, str):
            self._send_error(400, "phone must be a string")
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO members (name, email, phone) VALUES (?, ?, ?)", (name, email, phone))
            member_id = cur.lastrowid
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            self._send_error(400, "Duplicate email or other constraint violation")
            return
        conn.close()
        self._send_json(201, {"id": member_id, "name": name, "email": email, "phone": phone})

    def handle_members_update(self, member_id: int) -> None:
        data = self._read_json()
        if data is None:
            return
        conn = get_db()
        if not conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone():
            conn.close()
            self._send_error(404, "Member not found")
            return
        name = data.get("name")
        email = data.get("email")
        phone = data.get("phone")
        if name is not None and not isinstance(name, str):
            conn.close()
            self._send_error(400, "name must be a string")
            return
        if email is not None and not isinstance(email, str):
            conn.close()
            self._send_error(400, "email must be a string")
            return
        if phone is not None and not isinstance(phone, str):
            conn.close()
            self._send_error(400, "phone must be a string")
            return
        if name is None and email is None and phone is None:
            conn.close()
            self._send_error(400, "No fields provided to update")
            return
        conn.execute("UPDATE members SET name=?, email=?, phone=? WHERE id=?", (name, email, phone, member_id))
        conn.commit()
        updated = conn.execute("SELECT id, name, email, phone FROM members WHERE id = ?", (member_id,)).fetchone()
        conn.close()
        self._send_json(200, dict(updated))

    def handle_members_delete(self, member_id: int) -> None:
        conn = get_db()
        if not conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone():
            conn.close()
            self._send_error(404, "Member not found")
            return
        conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        conn.commit()
        conn.close()
        self._send_json(200, {"message": "Member deleted"})

    # ---------- Loans ----------
    def handle_loans_list(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self._paging(query)
        if err:
            self._send_error(400, "Invalid page/per_page")
            return
        conn = get_db()
        total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        offset = (page - 1) * per_page
        items = conn.execute("SELECT id, book_id, member_id, due_date, returned, borrowed_at FROM loans ORDER BY id LIMIT ? OFFSET ?",
                             (per_page, offset)).fetchall()
        conn.close()
        self._send_json(200, {
            "items": [dict(row) for row in items],
            "page": page,
            "per_page": per_page,
            "total": total
        })

    def handle_loans_get(self, loan_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT id, book_id, member_id, due_date, returned, borrowed_at FROM loans WHERE id = ?", (loan_id,)).fetchone()
        conn.close()
        if not row:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, dict(row))

    def handle_borrow(self, member_id: int) -> None:
        data = self._read_json()
        if data is None:
            return
        book_id = data.get("book_id")
        if book_id is None or not isinstance(book_id, int) or book_id < 1:
            self._send_error(400, "book_id is required and must be a positive integer")
            return
        conn = get_db()
        if not conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone():
            conn.close()
            self._send_error(404, "Member not found")
            return
        if not conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone():
            conn.close()
            self._send_error(404, "Book not found")
            return
        open_count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned = 0", (member_id,)).fetchone()[0]
        if open_count >= 3:
            conn.close()
            self._send_error(409, "Member has too many open loans (max 3)")
            return
        due_date_str = None
        if "due_date" in data:
            due_date_str = data["due_date"]
            try:
                datetime.strptime(due_date_str, "%Y-%m-%d")
            except (TypeError, ValueError):
                conn.close()
                self._send_error(400, "due_date must be a valid YYYY-MM-DD date")
                return
        else:
            due_date_str = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")
        cur = conn.execute("INSERT INTO loans (book_id, member_id, due_date, returned, borrowed_at) VALUES (?, ?, ?, 0, ?)",
                           (book_id, member_id, due_date_str, datetime.now().isoformat()))
        loan_id = cur.lastrowid
        conn.commit()
        loan = conn.execute("SELECT id, book_id, member_id, due_date, returned, borrowed_at FROM loans WHERE id = ?", (loan_id,)).fetchone()
        conn.close()
        self._send_json(201, dict(loan))

    def handle_return_loan(self, loan_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT id, book_id, member_id, due_date, returned, borrowed_at FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if not row:
            conn.close()
            self._send_error(404, "Loan not found")
            return
        if row["returned"]:
            conn.close()
            self._send_error(400, "Loan already returned")
            return
        conn.execute("UPDATE loans SET returned = 1, returned_at = ? WHERE id = ?", (datetime.now().isoformat(), loan_id))
        conn.commit()
        updated = conn.execute("SELECT id, book_id, member_id, due_date, returned, borrowed_at, returned_at FROM loans WHERE id = ?", (loan_id,)).fetchone()
        conn.close()
        self._send_json(200, dict(updated))

    # ---------- Routing ----------
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/books":
            self.handle_books_list(query)
        elif path.startswith("/books/"):
            book_id = path.split("/")[-1]
            if book_id.isdigit():
                self.handle_books_get(int(book_id))
            else:
                self._send_error(400, "Invalid book id")
        elif path == "/members":
            self.handle_members_list(query)
        elif path.startswith("/members/"):
            member_id = path.split("/")[-1]
            if member_id.isdigit():
                self.handle_members_get(int(member_id))
            else:
                self._send_error(400, "Invalid member id")
        elif path == "/loans":
            self.handle_loans_list(query)
        elif path.startswith("/loans/"):
            loan_id = path.split("/")[-1]
            if loan_id.isdigit():
                self.handle_loans_get(int(loan_id))
            else:
                self._send_error(400, "Invalid loan id")
        else:
            self._send_error(404, "Not Found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/books":
            self.handle_books_create()
        elif path == "/members":
            self.handle_members_create()
        elif path.startswith("/members/") and path.endswith("/loans"):
            member_id = path.split("/")[-2]
            if member_id.isdigit():
                self.handle_borrow(int(member_id))
            else:
                self._send_error(400, "Invalid member id")
        else:
            self._send_error(404, "Not Found")

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/books":
            book_id = path.split("/")[-1]
            if book_id.isdigit():
                self.handle_books_update(int(book_id))
            else:
                self._send_error(400, "Invalid book id")
        elif path == "/members":
            member_id = path.split("/")[-1]
            if member_id.isdigit():
                self.handle_members_update(int(member_id))
            else:
                self._send_error(400, "Invalid member id")
        else:
            self._send_error(404, "Not Found")

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/books":
            book_id = path.split("/")[-1]
            if book_id.isdigit():
                self.handle_books_delete(int(book_id))
            else:
                self._send_error(400, "Invalid book id")
        elif path == "/members":
            member_id = path.split("/")[-1]
            if member_id.isdigit():
                self.handle_members_delete(int(member_id))
            else:
                self._send_error(400, "Invalid member id")
        else:
            self._send_error(404, "Not Found")


class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global DB_PATH
        DB_PATH = ":memory:"
        conn = get_db()
        init_db(conn)
        conn.close()
        cls.server = HTTPServer(("localhost", 0), LibraryHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        import urllib.request
        import urllib.error
        url = f"http://localhost:{self.port}{path}"
        headers = {"Content-Type": "application/json"}
        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_books_crud_and_search(self):
        status, body = self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien", "isbn": "1234567890", "published_year": 1937})
        self.assertEqual(status, 201)
        book_id = body["id"]
        self.assertEqual(body["title"], "The Hobbit")

        status, body = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Hobbit")

        status, body = self._request("PUT", f"/books/{book_id}", {"title": "The Lord of the Rings", "author": "Tolkien"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Lord of the Rings")

        status, body = self._request("GET", "/books?title=Tolkien&author=Tolkien")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

        status, body = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)

        status, body = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_members_crud(self):
        status, body = self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        member_id = body["id"]

        status, body = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice")

        status, body = self._request("PUT", f"/members/{member_id}", {"name": "Alice Smith", "email": "alice@example.com", "phone": "456"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice Smith")

        status, body = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 200)

        status, body = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_loans_borrow_return(self):
        # Create book and member
        status, book = self._request("POST", "/books", {"title": "Dune", "author": "Herbert"})
        book_id = book["id"]
        status, member = self._request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        member_id = member["id"]

        # Borrow
        status, loan = self._request("POST", f"/members/{member_id}/loans", {"book_id": book_id})
        self.assertEqual(status, 201)
        self.assertEqual(loan["returned"], 0)
        self.assertIn("due_date", loan)

        # Return
        status, updated = self._request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(updated["returned"], 1)

        # Try borrow again
        status, body = self._request("POST", f"/members/{member_id}/loans", {"book_id": book_id})
        self.assertEqual(status, 201)

        # Limit 3 open loans
        for i in range(3):
            status, loan = self._request("POST", f"/members/{member_id}/loans", {"book_id": book_id})
            self.assertEqual(status, 201)
        status, body = self._request("POST", f"/members/{member_id}/loans", {"book_id": book_id})
        self.assertEqual(status, 409)

    def test_input_validation(self):
        # Invalid JSON
        import urllib.request
        import urllib.error
        url = f"http://localhost:{self.port}/books"
        req = urllib.request.Request(url, data=b"{invalid}", headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

        # Missing fields
        status, body = self._request("POST", "/books", {"title": "Test"})
        self.assertEqual(status, 400)

        # Invalid member id
        status, body = self._request("POST", "/members/999/loans", {"book_id": 1})
        self.assertEqual(status, 400)

        # Book not found
        status, body = self._request("GET", "/books/999")
        self.assertEqual(status, 404)

    def test_paging(self):
        status, book = self._request("POST", "/books", {"title": "Book1", "author": "A"})
        book_id = book["id"]
        status, book2 = self._request("POST", "/books", {"title": "Book2", "author": "B"})
        book2_id = book2["id"]

        status, body = self._request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["per_page"], 1)
        self.assertEqual(body["total"], 2)
        self.assertEqual(len(body["items"]), 1)

        status, body = self._request("GET", "/books?page=2&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["page"], 2)
        self.assertEqual(len(body["items"]), 1)

        # Invalid page
        status, body = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400)

    def test_loans_list_paging(self):
        status, member = self._request("POST", "/members", {"name": "Test", "email": "test@example.com"})
        member_id = member["id"]
        status, book = self._request("POST", "/books", {"title": "LoanTest", "author": "Author"})
        book_id = book["id"]
        self._request("POST", f"/members/{member_id}/loans", {"book_id": book_id})

        status, body = self._request("GET", "/loans?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)


if __name__ == "__main__":
    unittest.main()
