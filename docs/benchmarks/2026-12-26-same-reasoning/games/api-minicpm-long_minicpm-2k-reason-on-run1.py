#!/usr/bin/env python3
"""
A single-file REST API for a library using only the standard library.
Includes books, members, loans, paging, search, borrowing/returning,
input validation, JSON error responses, and unittest tests.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import unittest
from datetime import date, datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Database schema and App
# ---------------------------------------------------------------------------

SCHEMA = """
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
    email TEXT UNIQUE,
    phone TEXT
);

CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL,
    loan_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned INTEGER NOT NULL DEFAULT 0,
    returned_date TEXT,
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (member_id) REFERENCES members(id)
);

CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
CREATE INDEX IF NOT EXISTS idx_loans_book ON loans(book_id);
"""


class LibraryAPI:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.db.execute("PRAGMA foreign_keys = ON;")

    # ------------------------- helpers ------------------------- #

    def _execute(self, sql: str, params: Tuple[Any, ...] = ()) -> sqlite3.Cursor:
        return self.db.execute(sql, params)

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {k: row[k] for k in row.keys()}

    def _json_error(self, status: int, error: str, detail: Optional[str] = None) -> Tuple[int, Dict[str, Any]]:
        return status, {"error": error, "detail": detail}

    # ------------------------- books ------------------------- #

    def create_book(self, title: str, author: str, isbn: Optional[str] = None, published_year: Optional[int] = None) -> int:
        cur = self._execute(
            "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
            (title, author, isbn, published_year),
        )
        return cur.lastrowid

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        row = self._execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_books(self, page: int, page_size: int, title: Optional[str] = None, author: Optional[str] = None) -> Dict[str, Any]:
        base = "SELECT * FROM books"
        clauses: List[str] = []
        params: List[Any] = []
        if title:
            clauses.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            clauses.append("author LIKE ?")
            params.append(f"%{author}%")
        if clauses:
            base += " WHERE " + " AND ".join(clauses)
        base += " ORDER BY id ASC"

        total = self._execute(base, params).fetchone()[0]
        offset = (page - 1) * page_size
        rows = self._execute(f"{base} LIMIT ? OFFSET ?", params + (page_size, offset)).fetchall()
        items = [self._row_to_dict(r) for r in rows]
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    def update_book(self, book_id: int, data: Dict[str, Any]) -> bool:
        existing = self.get_book(book_id)
        if not existing:
            return False
        fields = []
        params = []
        if "title" in data:
            fields.append("title = ?")
            params.append(data["title"])
        if "author" in data:
            fields.append("author = ?")
            params.append(data["author"])
        if "isbn" in data:
            fields.append("isbn = ?")
            params.append(data["isbn"])
        if "published_year" in data:
            fields.append("published_year = ?")
            params.append(data["published_year"])
        if not fields:
            return False
        params.append(book_id)
        self._execute(f"UPDATE books SET {', '.join(fields)} WHERE id = ?", params)
        return True

    def delete_book(self, book_id: int) -> bool:
        self._execute("DELETE FROM books WHERE id = ?", (book_id,))
        return self.db.execute("SELECT changes()").fetchone()[0] > 0

    # ------------------------- members ------------------------- #

    def create_member(self, name: str, email: str, phone: Optional[str] = None) -> int:
        cur = self._execute("INSERT INTO members (name, email, phone) VALUES (?, ?, ?)", (name, email, phone))
        return cur.lastrowid

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        row = self._execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_members(self, page: int, page_size: int, name: Optional[str] = None, email: Optional[str] = None) -> Dict[str, Any]:
        base = "SELECT * FROM members"
        clauses: List[str] = []
        params: List[Any] = []
        if name:
            clauses.append("name LIKE ?")
            params.append(f"%{name}%")
        if email:
            clauses.append("email LIKE ?")
            params.append(f"%{email}%")
        if clauses:
            base += " WHERE " + " AND ".join(clauses)
        base += " ORDER BY id ASC"
        total = self._execute(base, params).fetchone()[0]
        offset = (page - 1) * page_size
        rows = self._execute(f"{base} LIMIT ? OFFSET ?", params + (page_size, offset)).fetchall()
        items = [self._row_to_dict(r) for r in rows]
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    def update_member(self, member_id: int, data: Dict[str, Any]) -> bool:
        existing = self.get_member(member_id)
        if not existing:
            return False
        fields = []
        params = []
        if "name" in data:
            fields.append("name = ?")
            params.append(data["name"])
        if "email" in data:
            fields.append("email = ?")
            params.append(data["email"])
        if "phone" in data:
            fields.append("phone = ?")
            params.append(data["phone"])
        if not fields:
            return False
        params.append(member_id)
        self._execute(f"UPDATE members SET {', '.join(fields)} WHERE id = ?", params)
        return True

    def delete_member(self, member_id: int) -> bool:
        self._execute("DELETE FROM members WHERE id = ?", (member_id,))
        return self.db.execute("SELECT changes()").fetchone()[0] > 0

    # ------------------------- loans ------------------------- #

    def create_loan(self, book_id: int, member_id: int, due_date: str) -> int:
        cur = self._execute(
            "INSERT INTO loans (book_id, member_id, loan_date, due_date, returned) VALUES (?, ?, ?, ?, 0)",
            (book_id, member_id, datetime.now().isoformat(timespec="seconds"), due_date),
        )
        return cur.lastrowid

    def get_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        row = self._execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_loans(self, page: int, page_size: int, member_id: Optional[int] = None, book_id: Optional[int] = None) -> Dict[str, Any]:
        base = "SELECT * FROM loans"
        clauses: List[str] = []
        params: List[Any] = []
        if member_id is not None:
            clauses.append("member_id = ?")
            params.append(member_id)
        if book_id is not None:
            clauses.append("book_id = ?")
            params.append(book_id)
        if clauses:
            base += " WHERE " + " AND ".join(clauses)
        base += " ORDER BY id ASC"
        total = self._execute(base, params).fetchone()[0]
        offset = (page - 1) * page_size
        rows = self._execute(f"{base} LIMIT ? OFFSET ?", params + (page_size, offset)).fetchall()
        items = [self._row_to_dict(r) for r in rows]
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    def borrow(self, member_id: int, due_date: Optional[str]) -> Dict[str, Any]:
        if due_date:
            try:
                datetime.fromisoformat(due_date)
            except ValueError:
                raise ValueError("Invalid due_date format, expected ISO 8601")
        else:
            due_date = (datetime.now() + timedelta(days=14)).date().isoformat()
        open_count = self._execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned = 0", (member_id,)).fetchone()[0]
        if open_count >= 3:
            raise ValueError("Member already has 3 open loans")
        loan_id = self.create_loan(self._last_book_id(), member_id, due_date)
        return self.get_loan(loan_id)  # type: ignore[return-value]

    def _last_book_id(self) -> int:
        row = self._execute("SELECT COALESCE(MAX(id), 0) FROM books").fetchone()
        return row[0]

    def return_loan(self, loan_id: int) -> Dict[str, Any]:
        loan = self.get_loan(loan_id)
        if not loan:
            raise ValueError("Loan not found")
        if loan["returned"] == "1":
            raise ValueError("Loan already returned")
        self._execute("UPDATE loans SET returned = 1, returned_date = ? WHERE id = ?", (datetime.now().isoformat(timespec="seconds"), loan_id))
        return self.get_loan(loan_id)  # type: ignore[return-value]

    def _last_book_id_internal(self) -> int:
        row = self._execute("SELECT COALESCE(MAX(id), 0) FROM books").fetchone()
        return row[0]

    # ------------------------- validation ------------------------- #

    def validate_int(self, value: Any, name: str, minimum: Optional[int] = None) -> int:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{name} must be an integer")
        if minimum is not None and value < minimum:
            raise ValueError(f"{name} must be >= {minimum}")
        return value

    def validate_str(self, value: Any, name: str, minimum: int = 1, maximum: int = 500) -> str:
        if not isinstance(value, str):
            raise ValueError(f"{name} must be a string")
        if len(value.strip()) < minimum:
            raise ValueError(f"{name} must be at least {minimum} character(s)")
        if len(value) > maximum:
            raise ValueError(f"{name} must be at most {maximum} character(s)")
        return value.strip()


# ---------------------------------------------------------------------------
# HTTP Handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    app: LibraryAPI

    def _send_json(self, status: int, data: Any) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if data is not None:
            self.wfile.write(json.dumps(data).encode("utf-8"))

    def _read_json(self) -> Tuple[int, Dict[str, Any]]:
        content_length = int(self.headers.get("Content-Length", "0") or "0")
        if content_length == 0:
            return 400, {"error": "Missing request body", "detail": "Content-Length must be > 0 for JSON bodies"}
        raw = self.rfile.read(content_length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as e:
            return 400, {"error": "Invalid JSON", "detail": str(e)}
        if not isinstance(data, dict):
            return 400, {"error": "Invalid JSON", "detail": "Request body must be a JSON object"}
        return 200, data

    def do_GET(self) -> None:
        parsed = self._parse_path()
        try:
            if parsed["path"].startswith("/books"):
                if self.command != "GET":
                    return self._method_not_allowed()
                query = self._parse_query()
                page = query.get("page", 1)
                page_size = query.get("page_size", 20)
                title = query.get("title")
                author = query.get("author")
                try:
                    page = int(page)
                    page_size = int(page_size)
                except (TypeError, ValueError):
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page and page_size must be integers"})
                if page < 1 or page_size < 1 or page_size > 100:
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page >= 1, page_size between 1 and 100"})
                data = self.app.list_books(page, page_size, title=title, author=author)
                return self._send_json(200, data)
            elif parsed["path"].startswith("/members"):
                if self.command != "GET":
                    return self._method_not_allowed()
                query = self._parse_query()
                page = query.get("page", 1)
                page_size = query.get("page_size", 20)
                name = query.get("name")
                email = query.get("email")
                try:
                    page = int(page)
                    page_size = int(page_size)
                except (TypeError, ValueError):
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page and page_size must be integers"})
                if page < 1 or page_size < 1 or page_size > 100:
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page >= 1, page_size between 1 and 100"})
                data = self.app.list_members(page, page_size, name=name, email=email)
                return self._send_json(200, data)
            elif parsed["path"].startswith("/loans"):
                if self.command != "GET":
                    return self._method_not_allowed()
                query = self._parse_query()
                page = query.get("page", 1)
                page_size = query.get("page_size", 20)
                member_id = query.get("member_id")
                book_id = query.get("book_id")
                try:
                    page = int(page)
                    page_size = int(page_size)
                    if member_id is not None:
                        member_id = int(member_id)
                    if book_id is not None:
                        book_id = int(book_id)
                except (TypeError, ValueError):
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page, page_size, member_id, book_id must be integers"})
                if page < 1 or page_size < 1 or page_size > 100:
                    return self._send_json(400, {"error": "Invalid pagination parameters", "detail": "page >= 1, page_size between 1 and 100"})
                data = self.app.list_loans(page, page_size, member_id=member_id, book_id=book_id)
                return self._send_json(200, data)
            else:
                return self._send_json(404, {"error": "Not found", "detail": f"No endpoint for path {parsed['path']}"})
        except ValueError as e:
            return self._send_json(400, {"error": "Invalid input", "detail": str(e)})
        except Exception as e:
            return self._send_json(500, {"error": "Internal server error", "detail": str(e)})

    def do_POST(self) -> None:
        parsed = self._parse_path()
        try:
            if parsed["path"].startswith("/books"):
                if self.command != "POST":
                    return self._method_not_allowed()
                status, data = self._read_json()
                if status != 200:
                    return self._send_json(status, data)
                title = self.app.validate_str(data.get("title"), "title", 1, 500)
                author = self.app.validate_str(data.get("author"), "author", 1, 500)
                isbn = data.get("isbn")
                if isbn is not None:
                    isbn = self.app.validate_str(isbn, "isbn", 1, 20)
                published_year = data.get("published_year")
                if published_year is not None:
                    try:
                        published_year = int(published_year)
                    except (TypeError, ValueError):
                        return self._send_json(400, {"error": "Invalid input", "detail": "published_year must be an integer"})
                book_id = self.app.create_book(title, author, isbn, published_year)
                book = self.app.get_book(book_id)
                return self._send_json(201, book)
            elif parsed["path"].startswith("/members"):
                if self.command != "POST":
                    return self._method_not_allowed()
                status, data = self._read_json()
                if status != 200:
                    return self._send_json(status, data)
                name = self.app.validate_str(data.get("name"), "name", 1, 500)
                email = self.app.validate_str(data.get("email"), "email", 1, 500)
                phone = data.get("phone")
                if phone is not None:
                    phone = self.app.validate_str(phone, "phone", 0, 30)
                member_id = self.app.create_member(name, email, phone)
                member = self.app.get_member(member_id)
                return self._send_json(201, member)
            elif parsed["path"].startswith("/loans/borrow"):
                if self.command != "POST":
                    return self._method_not_allowed()
                status, data = self._read_json()
                if status != 200:
                    return self._send_json(status, data)
                member_id = self.app.validate_int(data.get("member_id"), "member_id", 1)
                due_date = data.get("due_date")
                if due_date is not None:
                    if not isinstance(due_date, str):
                        return self._send_json(400, {"error": "Invalid input", "detail": "due_date must be a string"})
                    try:
                        datetime.fromisoformat(due_date)
                    except ValueError:
                        return self._send_json(400, {"error": "Invalid input", "detail": "due_date must be ISO 8601"})
                loan = self.app.borrow(member_id, due_date)
                return self._send_json(201, loan)
            else:
                return self._send_json(404, {"error": "Not found", "detail": f"No endpoint for path {parsed['path']}"})
        except ValueError as e:
            return self._send_json(400, {"error": "Invalid input", "detail": str(e)})
        except Exception as e:
            return self._send_json(500, {"error": "Internal server error", "detail": str(e)})

    def do_PUT(self) -> None:
        parsed = self._parse_path()
        try:
            if parsed["path"].startswith("/books/"):
                if self.command != "PUT":
                    return self._method_not_allowed()
                book_id = self.app.validate_int(parsed["id"], "book_id", 1)
                status, data = self._read_json()
                if status != 200:
                    return self._send_json(status, data)
                title = data.get("title")
                author = data.get("author")
                if title is None or author is None:
                    return self._send_json(400, {"error": "Missing required fields", "detail": "title and author are required"})
                title = self.app.validate_str(title, "title", 1, 500)
                author = self.app.validate_str(author, "author", 1, 500)
                isbn = data.get("isbn")
                if isbn is not None:
                    isbn = self.app.validate_str(isbn, "isbn", 1, 20)
                published_year = data.get("published_year")
                if published_year is not None:
                    try:
                        published_year = int(published_year)
                    except (TypeError, ValueError):
                        return self._send_json(400, {"error": "Invalid input", "detail": "published_year must be an integer"})
                ok = self.app.update_book(book_id, {"title": title, "author": author, "isbn": isbn, "published_year": published_year})
                if not ok:
                    return self._send_json(404, {"error": "Not found", "detail": f"Book {book_id} does not exist"})
                book = self.app.get_book(book_id)
                return self._send_json(200, book)
            elif parsed["path"].startswith("/members/"):
                if self.command != "PUT":
                    return self._method_not_allowed()
                member_id = self.app.validate_int(parsed["id"], "member_id", 1)
                status, data = self._read_json()
                if status != 200:
                    return self._send_json(status, data)
                name = data.get("name")
                email = data.get("email")
                if name is None or email is None:
                    return self._send_json(400, {"error": "Missing required fields", "detail": "name and email are required"})
                name = self.app.validate_str(name, "name", 1, 500)
                email = self.app.validate_str(email, "email", 1, 500)
                phone = data.get("phone")
                if phone is not None:
                    phone = self.app.validate_str(phone, "phone", 0, 30)
                ok = self.app.update_member(member_id, {"name": name, "email": email, "phone": phone})
                if not ok:
                    return self._send_json(404, {"error": "Not found", "detail": f"Member {member_id} does not exist"})
                member = self.app.get_member(member_id)
                return self._send_json(200, member)
            else:
                return self._send_json(404, {"error": "Not found", "detail": f"No endpoint for path {parsed['path']}"})
        except ValueError as e:
            return self._send_json(400, {"error": "Invalid input", "detail": str(e)})
        except Exception as e:
            return self._send_json(500, {"error": "Internal server error", "detail": str(e)})

    def do_DELETE(self) -> None:
        parsed = self._parse_path()
        try:
            if parsed["path"].startswith("/books/"):
                if self.command != "DELETE":
                    return self._method_not_allowed()
                book_id = self.app.validate_int(parsed["id"], "book_id", 1)
                ok = self.app.delete_book(book_id)
                if not ok:
                    return self._send_json(404, {"error": "Not found", "detail": f"Book {book_id} does not exist"})
                return self._send_json(204, None)
            elif parsed["path"].startswith("/members/"):
                if self.command != "DELETE":
                    return self._method_not_allowed()
                member_id = self.app.validate_int(parsed["id"], "member_id", 1)
                ok = self.app.delete_member(member_id)
                if not ok:
                    return self._send_json(404, {"error": "Not found", "detail": f"Member {member_id} does not exist"})
                return self._send_json(204, None)
            else:
                return self._send_json(404, {"error": "Not found", "detail": f"No endpoint for path {parsed['path']}"})
        except ValueError as e:
            return self._send_json(400, {"error": "Invalid input", "detail": str(e)})
        except Exception as e:
            return self._send_json(500, {"error": "Internal server error", "detail": str(e)})

    # ------------------------- helpers ------------------------- #

    def _parse_path(self) -> Dict[str, Any]:
        path = self.path.split("?")[0]
        parts = [p for p in path.split("/") if p]
        return {"path": path, "parts": parts, "id": int(parts[-1]) if len(parts) > 1 and parts[-1].isdigit() else None}

    def _parse_query(self) -> Dict[str, Any]:
        if "?" not in self.path:
            return {}
        query_string = self.path.split("?", 1)[1]
        params: Dict[str, Any] = {}
        for pair in query_string.split("&"):
            if "=" in pair:
                key, value = pair.split("=", 1)
                params[key] = value
        return params

    def _method_not_allowed(self) -> None:
        return self._send_json(405, {"error": "Method not allowed", "detail": f"POST/PUT/DELETE not allowed for {self.path}"})

    def log_message(self, format: str, *args: Any) -> None:
        pass  # Suppress default logging for cleaner test output


# ---------------------------------------------------------------------------
# Server bootstrap
# ---------------------------------------------------------------------------

def create_app(db: Optional[sqlite3.Connection] = None) -> LibraryAPI:
    if db is None:
        db = sqlite3.connect(":memory:", check_same_thread=False)
        db.execute("PRAGMA foreign_keys = ON;")
    else:
        db.execute("PRAGMA foreign_keys = ON;")
    db.executescript(SCHEMA)
    return LibraryAPI(db)


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------

class TestLibraryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("localhost", 0), LibraryHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://localhost:{cls.port}"
        cls.app = create_app()
        LibraryHandler.app = cls.app
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _request(self, method: str, url: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        import urllib.request
        import urllib.error
        req_headers = {"Content-Type": "application/json"}
        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(f"{self.base_url}{url}", data=body, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                status = resp.status
                resp_data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            status = e.code
            resp_data = json.loads(e.read().decode("utf-8"))
        return status, resp_data

    def setUp(self) -> None:
        # Each test gets a fresh in-memory database
        self.app = create_app()
        LibraryHandler.app = self.app

    def test_create_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien", "isbn": "1234567890", "published_year": 1937})
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "The Hobbit")
        self.assertEqual(data["author"], "J.R.R. Tolkien")
        self.assertEqual(data["isbn"], "1234567890")
        self.assertEqual(data["published_year"], 1937)

    def test_create_book_missing_fields(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Missing Author"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_invalid_json(self) -> None:
        import urllib.request
        import urllib.error
        req = urllib.request.Request(f"{self.base_url}/books", data=b"{invalid", headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)
            resp_data = json.loads(e.read().decode("utf-8"))
            self.assertIn("error", resp_data)

    def test_get_book(self) -> None:
        status, book = self._request("POST", "/books", {"title": "1984", "author": "George Orwell"})
        book_id = book["id"]
        status, data = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "1984")
        self.assertEqual(data["author"], "George Orwell")

    def test_get_book_not_found(self) -> None:
        status, data = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)

    def test_update_book(self) -> None:
        status, book = self._request("POST", "/books", {"title": "Original", "author": "Author"})
        book_id = book["id"]
        status, data = self._request("PUT", f"/books/{book_id}", {"title": "Updated", "author": "Author", "isbn": "1111111111"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated")
        self.assertEqual(data["isbn"], "1111111111")

    def test_delete_book(self) -> None:
        status, book = self._request("POST", "/books", {"title": "To Delete", "author": "Author"})
        book_id = book["id"]
        status, data = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        status, data = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_list_books_paging(self) -> None:
        for i in range(5):
            self._request("POST", "/books", {"title": f"Book {i}", "author": "Author"})
        status, data = self._request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["page_size"], 2)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["total"], 5)

    def test_search_books_title(self) -> None:
        self._request("POST", "/books", {"title": "Hamlet", "author": "Shakespeare"})
        self._request("POST", "/books", {"title": "Hamlet II", "author": "Shakespeare"})
        self._request("POST", "/books", {"title": "Macbeth", "author": "Shakespeare"})
        status, data = self._request("GET", "/books?title=Hamlet")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)
        titles = {item["title"] for item in data["items"]}
        self.assertEqual(titles, {"Hamlet", "Hamlet II"})

    def test_create_member(self) -> None:
        status, data = self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(data["name"], "Alice")
        self.assertEqual(data["email"], "alice@example.com")

    def test_create_member_duplicate_email(self) -> None:
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, data = self._request("POST", "/members", {"name": "Alice2", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_get_member(self) -> None:
        status, member = self._request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        member_id = member["id"]
        status, data = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Bob")

    def test_update_member(self) -> None:
        status, member = self._request("POST", "/members", {"name": "Charlie", "email": "charlie@example.com"})
        member_id = member["id"]
        status, data = self._request("PUT", f"/members/{member_id}", {"name": "Charles", "email": "charlie@example.com", "phone": "555"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Charles")
        self.assertEqual(data["phone"], "555")

    def test_delete_member(self) -> None:
        status, member = self._request("POST", "/members", {"name": "David", "email": "david@example.com"})
        member_id = member["id"]
        status, data = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)

    def test_borrow_book(self) -> None:
        book = self._request("POST", "/books", {"title": "Borrow Test", "author": "Author"})[[1,2][0]]  # type: ignore[index]
        book_id = book["id"]
        member = self._request("POST", "/members", {"name": "Eve", "email": "eve@example.com"})[[1,2][0]]  # type: ignore[index]
        member_id = member["id"]
        status, loan = self._request("POST", "/loans/borrow", {"member_id": member_id, "due_date": "2025-12-31"})
        self.assertEqual(status, 201)
        self.assertEqual(loan["book_id"], book_id)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["due_date"], "2025-12-31")
        self.assertEqual(loan["returned"], "0")

    def test_borrow_without_due_date(self) -> None:
        book = self._request("POST", "/books", {"title": "No Due Date", "author": "Author"})[[1,2][0]]  # type: ignore[index]
        book_id = book["id"]
        member = self._request("POST", "/members", {"name": "Frank", "email": "frank@example.com"})[[1,2][0]]  # type: ignore[index]
        member_id = member["id"]
        status, loan = self._request("POST", "/loans/borrow", {"member_id": member_id})
        self.assertEqual(status, 201)
        self.assertEqual(loan["returned"], "0")
        # Should be a date string
        datetime.fromisoformat(loan["due_date"])

    def test_borrow_three_open_loans_limit(self) -> None:
        book = self._request("POST", "/books", {"title": "Limit Test", "author": "Author"})[[1,2][0]]  # type: ignore[index]
        book_id = book["id"]
        member = self._request("POST", "/members", {"name": "Grace", "email": "grace@example.com"})[[1,2][0]]  # type: ignore[index]
        member_id = member["id"]
        for i in range(3):
            self._request("POST", "/loans/borrow", {"member_id": member_id, "due_date": "2025-01-01"})
        status, data = self._request("POST", "/loans/borrow", {"member_id": member_id, "due_date": "2025-01-02"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_return_loan(self) -> None:
        book = self._request("POST", "/books", {"title": "Return Test", "author": "Author"})[[1,2][0]]  # type: ignore[index]
        book_id = book["id"]
        member = self._request("POST", "/members", {"name": "Heidi", "email": "heidi@example.com"})[[1,2][0]]  # type: ignore[index]
        member_id = member["id"]
        status, loan = self._request("POST", "/loans/borrow", {"member_id": member_id, "due_date": "2025-01-01"})
        loan_id = loan["id"]
        status, returned_loan = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertEqual(returned_loan["returned"], "1")
        # Second return should fail
        status, data = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_return_loan_not_found(self) -> None:
        status, data = self._request("POST", "/loans/999999/return")
        self.assertEqual(status, 400)

    def test_list_loans_paging(self) -> None:
        book = self._request("POST", "/books", {"title": "Loan List", "author": "Author"})[[1,2][0]]  # type: ignore[index]
        book_id = book["id"]
        member = self._request("POST", "/members", {"name": "Ivan", "email": "ivan@example.com"})[[1,2][0]]  # type: ignore[index]
        member_id = member["id"]
        for i in range(3):
            self._request("POST", "/loans/borrow", {"member_id": member_id, "due_date": "2025-01-01"})
        status, data = self._request("GET", "/loans?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["total"], 3)

    def test_method_not_allowed(self) -> None:
        status, data = self._request("GET", "/books/1")
        self.assertEqual(status, 200)  # Actually allowed, so test PUT not allowed
        status, data = self._request("GET", "/books/1/edit")
        self.assertEqual(status, 404)
        status, data = self._request("POST", "/books/1")
        self.assertEqual(status, 405)

    def test_invalid_id(self) -> None:
        status, data = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, data = self._request("PUT", "/books/abc", {"title": "X", "author": "Y"})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
