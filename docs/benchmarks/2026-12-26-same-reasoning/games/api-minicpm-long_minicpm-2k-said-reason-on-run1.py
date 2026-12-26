#!/usr/bin/env python3
"""
Library REST API - single file, standard library only.
Run: python library_api.py
Tests: python library_api.py --test
"""

import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

DB_PATH = os.environ.get("LIBRARY_DB", "library.db")

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE,
            published_year INTEGER
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            FOREIGN KEY(member_id) REFERENCES members(id),
            FOREIGN KEY(book_id) REFERENCES books(id)
        );
        CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
        """
    )
    db.commit()
    db.close()

# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def parse_page(param: Optional[str], default: int = 20) -> Tuple[int, int]:
    try:
        page = int(param) if param else 1
        per_page = int(param) if param else default
    except ValueError:
        raise ValueError("page and per_page must be integers")
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 20
    return page, per_page

def require_json_body(handler: "LibraryHandler") -> Dict[str, Any]:
    content_length = int(handler.headers.get("Content-Length", 0) or 0)
    if content_length == 0:
        return {}
    try:
        return json.loads(handler.rfile.read(content_length).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

def error_response(handler: "LibraryHandler", status: int, message: str, details: Optional[Dict[str, Any]] = None) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.end_headers()
    handler.wfile.write(json.dumps({"error": message, "details": details}).encode("utf-8"))

def send_json(handler: "LibraryHandler", status: int, data: Any) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.end_headers()
    handler.wfile.write(json.dumps(data).encode("utf-8"))

def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)

# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    # Allow CORS for simple testing
    def _set_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._set_cors()
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        pass  # silence default logging

    # ------------------------------------------------------------------
    # Books
    # ------------------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "/books" or path.startswith("/books/"):
            return self._handle_books(parsed, path)
        return self._not_found()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/books":
            return self._create_book()
        return self._not_found()

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/books/"):
            return self._update_book(parsed.path)
        return self._not_found()

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/books/"):
            return self._delete_book(parsed.path)
        return self._not_found()

    def _handle_books(self, parsed: urllib.parse.ParseResult, path: str):
        if path != "/books":
            return self._not_found()
        db = get_db()
        try:
            page, per_page = parse_page(urllib.parse.parse_qs(parsed.query).get("page", [])[0],
                                       urllib.parse.parse_qs(parsed.query).get("per_page", [])[0])
            title = urllib.parse.parse_qs(parsed.query).get("title", [""])[0]
            author = urllib.parse.parse_qs(parsed.query).get("author", [""])[0]
            where = []
            params = []
            if title:
                where.append("title LIKE ?")
                params.append(f"%{title}%")
            if author:
                where.append("author LIKE ?")
                params.append(f"%{author}%")
            where_clause = ("WHERE " + " AND ".join(where)) if where else ""
            total = db.execute(f"SELECT COUNT(*) FROM books {where_clause}", params).fetchone()[0]
            items = db.execute(
                f"SELECT * FROM books {where_clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page]
            ).fetchall()
            send_json(self, 200, {
                "items": [row_to_dict(r) for r in items],
                "page": page,
                "per_page": per_page,
                "total": total
            })
        finally:
            db.close()

    def _create_book(self):
        try:
            body = require_json_body(self)
        except ValueError as exc:
            return error_response(self, 400, str(exc))
        title = body.get("title")
        author = body.get("author")
        isbn = body.get("isbn")
        published_year = body.get("published_year")
        errors = {}
        if not isinstance(title, str) or not title.strip():
            errors["title"] = "must be a non-empty string"
        if not isinstance(author, str) or not author.strip():
            errors["author"] = "must be a non-empty string"
        if isbn is not None and (not isinstance(isbn, str) or len(isbn) > 50):
            errors["isbn"] = "must be a string up to 50 characters"
        if published_year is not None and not isinstance(published_year, int):
            errors["published_year"] = "must be an integer"
        if published_year is not None and (published_year < 1000 or published_year > 9999):
            errors["published_year"] = "must be between 1000 and 9999"
        if errors:
            return error_response(self, 400, "Invalid book data", errors)
        db = get_db()
        try:
            cur = db.execute(
                "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                (title.strip(), author.strip(), isbn, published_year)
            )
            book_id = cur.lastrowid
            book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            send_json(self, 201, row_to_dict(book))
        except sqlite3.IntegrityError as exc:
            db.close()
            return error_response(self, 409, f"Integrity error: {exc}")
        finally:
            db.close()

    def _update_book(self, path: str):
        parts = path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            book_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "book_id must be an integer")
        try:
            body = require_json_body(self)
        except ValueError as exc:
            return error_response(self, 400, str(exc))
        allowed = {"title", "author", "isbn", "published_year"}
        if not body or set(body.keys()) - allowed:
            return error_response(self, 400, "Only title, author, isbn, published_year are allowed")
        db = get_db()
        try:
            fields = []
            params = []
            if "title" in body:
                fields.append("title = ?")
                params.append(body["title"].strip() if isinstance(body["title"], str) else body["title"])
            if "author" in body:
                fields.append("author = ?")
                params.append(body["author"].strip() if isinstance(body["author"], str) else body["author"])
            if "isbn" in body:
                fields.append("isbn = ?")
                params.append(body["isbn"])
            if "published_year" in body:
                fields.append("published_year = ?")
                params.append(body["published_year"])
            if not fields:
                return error_response(self, 400, "No valid fields to update")
            params.append(book_id)
            query = f"UPDATE books SET {', '.join(fields)} WHERE id = ?"
            cur = db.execute(query, params)
            if cur.rowcount == 0:
                db.close()
                return self._not_found()
            book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            send_json(self, 200, row_to_dict(book))
        finally:
            db.close()

    def _delete_book(self, path: str):
        parts = path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            book_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "book_id must be an integer")
        db = get_db()
        try:
            exists = db.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone()
            if not exists:
                db.close()
                return self._not_found()
            active_loans = db.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)).fetchone()[0]
            if active_loans > 0:
                db.close()
                return error_response(self, 409, "Cannot delete book with active loans")
            db.execute("DELETE FROM books WHERE id = ?", (book_id,))
            db.commit()
            send_json(self, 200, {"id": book_id, "message": "Deleted"})
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Members
    # ------------------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "/members" or path.startswith("/members/"):
            return self._handle_members(parsed, path)
        return self._not_found()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/members":
            return self._create_member()
        return self._not_found()

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/members/"):
            return self._update_member(parsed.path)
        return self._not_found()

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/members/"):
            return self._delete_member(parsed.path)
        return self._not_found()

    def _handle_members(self, parsed: urllib.parse.ParseResult, path: str):
        if path != "/members":
            return self._not_found()
        db = get_db()
        try:
            page, per_page = parse_page(urllib.parse.parse_qs(parsed.query).get("page", [0]),
                                       urllib.parse.parse_qs(parsed.query).get("per_page", [0]))
            name = urllib.parse.parse_qs(parsed.query).get("name", [""])[0]
            email = urllib.parse.parse_qs(parsed.query).get("email", [""])[0]
            where = []
            params = []
            if name:
                where.append("name LIKE ?")
                params.append(f"%{name}%")
            if email:
                where.append("email LIKE ?")
                params.append(f"%{email}%")
            where_clause = ("WHERE " + " AND ".join(where)) if where else ""
            total = db.execute(f"SELECT COUNT(*) FROM members {where_clause}", params).fetchone()[0]
            items = db.execute(
                f"SELECT * FROM members {where_clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page]
            ).fetchall()
            send_json(self, 200, {
                "items": [row_to_dict(r) for r in items],
                "page": page,
                "per_page": per_page,
                "total": total
            })
        finally:
            db.close()

    def _create_member(self):
        try:
            body = require_json_body(self)
        except ValueError as exc:
            return error_response(self, 400, str(exc))
        name = body.get("name")
        email = body.get("email")
        phone = body.get("phone")
        errors = {}
        if not isinstance(name, str) or not name.strip():
            errors["name"] = "must be a non-empty string"
        if not isinstance(email, str) or not email.strip():
            errors["email"] = "must be a non-empty string"
        if phone is not None and not isinstance(phone, str):
            errors["phone"] = "must be a string"
        if errors:
            return error_response(self, 400, "Invalid member data", errors)
        db = get_db()
        try:
            cur = db.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (name.strip(), email.strip(), phone)
            )
            member_id = cur.lastrowid
            member = db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            send_json(self, 201, row_to_dict(member))
        except sqlite3.IntegrityError as exc:
            db.close()
            return error_response(self, 409, f"Integrity error: {exc}")
        finally:
            db.close()

    def _update_member(self, path: str):
        parts = path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            member_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "member_id must be an integer")
        try:
            body = require_json_body(self)
        except ValueError as exc:
            return error_response(self, 400, str(exc))
        allowed = {"name", "email", "phone"}
        if not body or set(body.keys()) - allowed:
            return error_response(self, 400, "Only name, email, phone are allowed")
        db = get_db()
        try:
            fields = []
            params = []
            if "name" in body:
                fields.append("name = ?")
                params.append(body["name"].strip() if isinstance(body["name"], str) else body["name"])
            if "email" in body:
                fields.append("email = ?")
                params.append(body["email"].strip() if isinstance(body["email"], str) else body["email"])
            if "phone" in body:
                fields.append("phone = ?")
                params.append(body["phone"])
            if not fields:
                return error_response(self, 400, "No valid fields to update")
            params.append(member_id)
            query = f"UPDATE members SET {', '.join(fields)} WHERE id = ?"
            cur = db.execute(query, params)
            if cur.rowcount == 0:
                db.close()
                return self._not_found()
            member = db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            send_json(self, 200, row_to_dict(member))
        finally:
            db.close()

    def _delete_member(self, path: str):
        parts = path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            member_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "member_id must be an integer")
        db = get_db()
        try:
            exists = db.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone()
            if not exists:
                db.close()
                return self._not_found()
            active_loans = db.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)).fetchone()[0]
            if active_loans > 0:
                db.close()
                return error_response(self, 409, "Cannot delete member with active loans")
            db.execute("DELETE FROM members WHERE id = ?", (member_id,))
            db.commit()
            send_json(self, 200, {"id": member_id, "message": "Deleted"})
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Loans
    # ------------------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "/loans":
            return self._handle_loans(parsed)
        if path.startswith("/loans/"):
            return self._handle_loan(id_path=path)
        return self._not_found()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/members/{id}/loans" or parsed.path.replace("/members/", "/members/", 1) == "/members/{id}/loans":
            # Handle /members/{id}/loans
            if parsed.path.startswith("/members/") and parsed.path.endswith("/loans"):
                return self._borrow_book(parsed.path)
            return self._not_found()
        return self._not_found()

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/loans/"):
            return self._return_loan(parsed.path)
        return self._not_found()

    def _handle_loans(self, parsed: urllib.parse.ParseResult):
        db = get_db()
        try:
            page, per_page = parse_page(urllib.parse.parse_qs(parsed.query).get("page", [0]),
                                       urllib.parse.parse_qs(parsed.query).get("per_page", [0]))
            member_id = urllib.parse.parse_qs(parsed.query).get("member_id", [None])[0]
            where = []
            params = []
            if member_id:
                try:
                    member_id_int = int(member_id)
                except ValueError:
                    return error_response(self, 400, "member_id must be an integer")
                where.append("member_id = ?")
                params.append(member_id_int)
            where_clause = ("WHERE " + " AND ".join(where)) if where else ""
            total = db.execute(f"SELECT COUNT(*) FROM loans {where_clause}", params).fetchone()[0]
            items = db.execute(
                f"SELECT * FROM loans {where_clause} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page]
            ).fetchall()
            send_json(self, 200, {
                "items": [row_to_dict(r) for r in items],
                "page": page,
                "per_page": per_page,
                "total": total
            })
        finally:
            db.close()

    def _handle_loan(self, id_path: str):
        # Simple extraction of ID from /loans/{id}
        parts = id_path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            loan_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "loan_id must be an integer")
        db = get_db()
        try:
            loan = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not loan:
                return self._not_found()
            send_json(self, 200, row_to_dict(loan))
        finally:
            db.close()

    def _borrow_book(self, path: str):
        parts = path.split("/")
        if len(parts) != 4 or parts[2] != "loans":
            return self._not_found()
        try:
            member_id = int(parts[1])
        except ValueError:
            return error_response(self, 400, "member_id must be an integer")
        try:
            body = require_json_body(self)
        except ValueError as exc:
            return error_response(self, 400, str(exc))
        book_id = body.get("book_id")
        due_date_str = body.get("due_date")
        errors = {}
        if not isinstance(book_id, int) or book_id < 1:
            errors["book_id"] = "must be a positive integer"
        if due_date_str is not None and not isinstance(due_date_str, str):
            errors["due_date"] = "must be a string if provided"
        if errors:
            return error_response(self, 400, "Invalid borrow data", errors)
        db = get_db()
        try:
            book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not book:
                return error_response(self, 404, "Book not found")
            member = db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if not member:
                return error_response(self, 404, "Member not found")
            active_loans = db.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)).fetchone()[0]
            if active_loans >= 3:
                return error_response(self, 409, "Member has reached maximum of 3 open loans")
            borrowed_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
            if due_date_str:
                try:
                    # Basic date validation: YYYY-MM-DD
                    datetime.datetime.strptime(due_date_str, "%Y-%m-%d")
                    due_date = due_date_str
                except ValueError:
                    return error_response(self, 400, "due_date must be YYYY-MM-DD")
            else:
                due_date = (datetime.datetime.utcnow() + datetime.timedelta(days=14)).strftime("%Y-%m-%d")
            cur = db.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)",
                (member_id, book_id, borrowed_at, due_date)
            )
            loan_id = cur.lastrowid
            loan = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            send_json(self, 201, row_to_dict(loan))
        finally:
            db.close()

    def _return_loan(self, path: str):
        parts = path.split("/")
        if len(parts) != 3:
            return self._not_found()
        try:
            loan_id = int(parts[2])
        except ValueError:
            return error_response(self, 400, "loan_id must be an integer")
        db = get_db()
        try:
            loan = db.execute("SELECT * FROM loans WHERE id = ? AND returned_at IS NULL", (loan_id,)).fetchone()
            if not loan:
                return self._not_found()
            db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()), loan_id))
            db.commit()
            send_json(self, 200, {"id": loan_id, "message": "Returned"})
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _not_found(self):
        return error_response(self, 404, "Resource not found")

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

def run_server(port: int = 8000) -> None:
    init_db()
    server = ThreadingHTTPServer(("0.0.0.0", port), LibraryHandler)
    print(f"Serving on http://0.0.0.0:{port}")
    server.serve_forever()

# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        global DB_PATH
        DB_PATH = cls.temp_db.name
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        init_db()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        os.unlink(cls.temp_db.name)

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, Any]]:
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self._url(path), data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def setUp(self):
        # Clear tables
        db = get_db()
        db.executescript("DELETE FROM loans; DELETE FROM members; DELETE FROM books;")
        db.commit()
        db.close()

    def test_create_book(self):
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien", "isbn": "1234567890", "published_year": 1937})
        self.assertEqual(status, 201)
        self.assertIn("id", data)
        self.assertEqual(data["title"], "The Hobbit")
        self.assertEqual(data["author"], "J.R.R. Tolkien")

    def test_create_book_validation(self):
        status, data = self._request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author", "published_year": "not_int"})
        self.assertEqual(status, 400)

    def test_get_book(self):
        _, book = self._request("POST", "/books", {"title": "Book1", "author": "Author1"})
        status, data = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Book1")
        status, data = self._request("GET", "/books/999")
        self.assertEqual(status, 404)

    def test_update_book(self):
        _, book = self._request("POST", "/books", {"title": "Old", "author": "Author"})
        status, data = self._request("PUT", f"/books/{book['id']}", {"title": "New"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "New")

    def test_delete_book(self):
        _, book = self._request("POST", "/books", {"title": "ToDelete", "author": "Author"})
        status, data = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_books_list_and_search(self):
        self._request("POST", "/books", {"title": "Alice", "author": "Author"})
        self._request("POST", "/books", {"title": "Bob", "author": "Author"})
        status, data = self._request("GET", "/books?title=Ali")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["title"], "Alice")
        status, data = self._request("GET", "/books?page=1&per_page=1&total=2")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)

    def test_create_member(self):
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertIn("id", data)

    def test_member_validation(self):
        status, data = self._request("POST", "/members", {"name": "", "email": "x"})
        self.assertEqual(status, 400)

    def test_get_member(self):
        _, member = self._request("POST", "/members", {"name": "Jane", "email": "jane@example.com"})
        status, data = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Jane")

    def test_update_member(self):
        _, member = self._request("POST", "/members", {"name": "Old", "email": "old@example.com"})
        status, data = self._request("PUT", f"/members/{member['id']}", {"name": "New"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "New")

    def test_delete_member(self):
        _, member = self._request("POST", "/members", {"name": "ToDelete", "email": "del@example.com"})
        status, data = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_loans_list(self):
        _, book = self._request("POST", "/books", {"title": "LoanBook", "author": "Author"})
        _, member = self._request("POST", "/members", {"name": "Member", "email": "member@example.com"})
        status, data = self._request("GET", "/loans")
        self.assertEqual(status, 200)
        self.assertEqual(data["items"], [])

    def test_borrow_book(self):
        _, book = self._request("POST", "/books", {"title": "BorrowBook", "author": "Author"})
        _, member = self._request("POST", "/members", {"name": "Borrower", "email": "borrower@example.com"})
        status, data = self._request("POST", f"/members/{member['id']}/loans", {"book_id": book["id"]})
        self.assertEqual(status, 201)
        self.assertIn("id", data)
        self.assertIn("due_date", data)
        self.assertEqual(data["member_id"], member["id"])
        self.assertEqual(data["book_id"], book["id"])

    def test_borrow_book_validation(self):
        _, member = self._request("POST", "/members", {"name": "B", "email": "b@example.com"})
        status, data = self._request("POST", f"/members/{member['id']}/loans", {"book_id": 999})
        self.assertEqual(status, 404)
        status, data = self._request("POST", f"/members/{member['id']}/loans", {"book_id": 1, "due_date": "invalid"})
        self.assertEqual(status, 400)

    def test_borrow_limit(self):
        _, book = self._request("POST", "/books", {"title": "LimitBook", "author": "Author"})
        member = self._request("POST", "/members", {"name": "LimitMember", "email": "limit@example.com"})
        member_id = member["id"]
        for i in range(3):
            status, data = self._request("POST", f"/members/{member_id}/loans", {"book_id": book["id"]})
            self.assertEqual(status, 201)
        status, data = self._request("POST", f"/members/{member_id}/loans", {"book_id": book["id"]})
        self.assertEqual(status, 409)

    def test_return_loan(self):
        _, book = self._request("POST", "/books", {"title": "ReturnBook", "author": "Author"})
        _, member = self._request("POST", "/members", {"name": "Returner", "email": "return@example.com"})
        status, loan = self._request("POST", f"/members/{member['id']}/loans", {"book_id": book["id"]})
        loan_id = loan["id"]
        status, data = self._request("PUT", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan_id)
        # Verify returned_at is set
        db = get_db()
        loan_row = db.execute("SELECT returned_at FROM loans WHERE id = ?", (loan_id,)).fetchone()
        db.close()
        self.assertIsNotNone(loan_row["returned_at"])

    def test_return_nonexistent_loan(self):
        status, data = self._request("PUT", "/loans/999")
        self.assertEqual(status, 404)

    def test_invalid_json(self):
        req = urllib.request.Request(self._url("/books"), data=b"not json", headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 400)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        unittest.main(argv=[sys.argv[0]])
    else:
        run_server()
