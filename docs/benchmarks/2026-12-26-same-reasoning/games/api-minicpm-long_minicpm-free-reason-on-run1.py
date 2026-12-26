```python
import http.server
import socketserver
import sqlite3
import json
import os
import tempfile
import threading
import time
import datetime
import unittest
import urllib.request
import urllib.error
import urllib.parse
from typing import Any, Dict, List, Optional

DB_PATH = "library.db"


def init_db(path: str = DB_PATH) -> None:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT UNIQUE,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        due_date TEXT NOT NULL,
        borrowed_at TEXT NOT NULL,
        returned_at TEXT,
        FOREIGN KEY(member_id) REFERENCES members(id),
        FOREIGN KEY(book_id) REFERENCES books(id)
    );
    """)
    conn.commit()
    conn.close()


def send_json(handler, status: int, data: Dict[str, Any]) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.end_headers()
    handler.wfile.write(json.dumps(data).encode("utf-8"))


def send_error_json(handler, status: int, message: str) -> None:
    send_json(handler, status, {"error": message})


class LibraryHandler(http.server.BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"

    def log_message(self, format, *args):
        pass

    def _get_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/books":
            self.list_books(query)
        elif path.startswith("/books/"):
            parts = path.strip("/").split("/")
            if len(parts) == 2:
                try:
                    book_id = int(parts[1])
                    self.get_book(book_id)
                except ValueError:
                    self._send_error_json(400, "Invalid book id")
            else:
                self._send_error_json(404, "Not found")
        elif path == "/members":
            self.list_members(query)
        elif path.startswith("/members/"):
            parts = path.strip("/").split("/")
            if len(parts) == 2:
                try:
                    member_id = int(parts[1])
                    self.get_member(member_id)
                except ValueError:
                    self._send_error_json(400, "Invalid member id")
            else:
                self._send_error_json(404, "Not found")
        elif path == "/loans":
            self.list_loans(query)
        elif path.startswith("/loans/"):
            parts = path.strip("/").split("/")
            if len(parts) == 2:
                try:
                    loan_id = int(parts[1])
                    self.get_loan(loan_id)
                except ValueError:
                    self._send_error_json(400, "Invalid loan id")
            else:
                self._send_error_json(404, "Not found")
        else:
            self._send_error_json(404, "Not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/books"):
            self.create_book()
        elif path.startswith("/members"):
            self.create_member()
        elif path == "/loans":
            self.borrow_book()
        elif path.startswith("/loans/") and path.endswith("/return"):
            parts = path.strip("/").split("/")
            if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                try:
                    loan_id = int(parts[1])
                    self.return_loan(loan_id)
                except ValueError:
                    self._send_error_json(400, "Invalid loan id")
            else:
                self._send_error_json(404, "Not found")
        else:
            self._send_error_json(404, "Not found")

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/books"):
            self.update_book()
        elif path.startswith("/members"):
            self.update_member()
        else:
            self._send_error_json(404, "Not found")

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/books"):
            self.delete_book()
        elif path.startswith("/members"):
            self.delete_member()
        else:
            self._send_error_json(404, "Not found")

    def list_books(self, query: Dict[str, List[str]]):
        conn = self._get_db()
        try:
            conditions = []
            params = []
            if "title" in query and query["title"]:
                title = query["title"][0]
                if not isinstance(title, str) or not title.strip():
                    self._send_error_json(400, "title must be a non-empty string")
                    return
                conditions.append("title LIKE ?")
                params.append(f"%{title}%")
            if "author" in query and query["author"]:
                author = query["author"][0]
                if not isinstance(author, str) or not author.strip():
                    self._send_error_json(400, "author must be a non-empty string")
                    return
                conditions.append("author LIKE ?")
                params.append(f"%{author}%")
            where_clause = (" WHERE " + " AND ".join(conditions)) if conditions else ""

            try:
                page = int(query.get("page", ["1"])[0]) if query.get("page") else 1
                per_page = int(query.get("per_page", ["10"])[0]) if query.get("per_page") else 10
            except ValueError:
                self._send_error_json(400, "page and per_page must be integers")
                return
            if page < 1 or per_page < 1 or per_page > 100:
                self._send_error_json(400, "page must be >= 1, per_page must be 1-100")
                return
            offset = (page - 1) * per_page

            total = conn.execute(f"SELECT COUNT(*) as c FROM books{where_clause}", params).fetchone()['c']
            sql = f"SELECT * FROM books{where_clause} ORDER BY id DESC LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
            items = [dict(row) for row in conn.execute(sql, params).fetchall()]
            send_json(self, 200, {"items": items, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def list_members(self, query: Dict[str, List[str]]):
        conn = self._get_db()
        try:
            try:
                page = int(query.get("page", ["1"])[0]) if query.get("page") else 1
                per_page = int(query.get("per_page", ["10"])[0]) if query.get("per_page") else 10
            except ValueError:
                self._send_error_json(400, "page and per_page must be integers")
                return
            if page < 1 or per_page < 1 or per_page > 100:
                self._send_error_json(400, "page must be >= 1, per_page must be 1-100")
                return
            offset = (page - 1) * per_page
            total = conn.execute("SELECT COUNT(*) as c FROM members").fetchone()['c']
            sql = "SELECT * FROM members ORDER BY id DESC LIMIT ? OFFSET ?"
            items = [dict(row) for row in conn.execute(sql, [per_page, offset]).fetchall()]
            send_json(self, 200, {"items": items, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def list_loans(self, query: Dict[str, List[str]]):
        conn = self._get_db()
        try:
            try:
                page = int(query.get("page", ["1"])[0]) if query.get("page") else 1
                per_page = int(query.get("per_page", ["10"])[0]) if query.get("per_page") else 10
            except ValueError:
                self._send_error_json(400, "page and per_page must be integers")
                return
            if page < 1 or per_page < 1 or per_page > 100:
                self._send_error_json(400, "page must be >= 1, per_page must be 1-100")
                return
            offset = (page - 1) * per_page
            total = conn.execute("SELECT COUNT(*) as c FROM loans").fetchone()['c']
            sql = "SELECT * FROM loans ORDER BY id DESC LIMIT ? OFFSET ?"
            items = [dict(row) for row in conn.execute(sql, [per_page, offset]).fetchall()]
            send_json(self, 200, {"items": items, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def get_book(self, book_id: int):
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            if row is None:
                self._send_error_json(404, "Book not found")
                return
            send_json(self, 200, dict(row))
        finally:
            conn.close()

    def get_member(self, member_id: int):
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM members WHERE id = ?", [member_id]).fetchone()
            if row is None:
                self._send_error_json(404, "Member not found")
                return
            send_json(self, 200, dict(row))
        finally:
            conn.close()

    def get_loan(self, loan_id: int):
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            if row is None:
                self._send_error_json(404, "Loan not found")
                return
            send_json(self, 200, dict(row))
        finally:
            conn.close()

    def create_book(self):
        conn = self._get_db()
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                self._send_error_json(400, "Request body required")
                return
            try:
                data = json.loads(self.rfile.read(content_length).decode("utf-8"))
            except Exception:
                self._send_error_json(400, "Invalid JSON")
                return
            if not isinstance(data, dict):
                self._send_error_json(400, "JSON must be an object")
                return
            title = data.get("title")
            author = data.get("author")
            isbn = data.get("isbn")
            if not isinstance(title, str) or not title.strip():
                self._send_error_json(400, "title is required and must be a non-empty string")
                return
            if not isinstance(author, str) or not author.strip():
                self._send_error_json(400, "author is required and must be a non-empty string")
                return
            if isbn is not None and not isinstance(isbn, str):
                self._send_error_json(400, "isbn must be a string if provided")
            created_at = datetime.datetime.utcnow().isoformat()
            cur = conn.execute("INSERT INTO books (title, author, isbn, created_at) VALUES (?, ?, ?, ?)",
                               [title.strip(), author.strip(), isbn, created_at])
            conn.commit()
            book_id = cur.lastrowid
            row = conn.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            send_json(self, 201, dict(row))
        finally:
            conn.close()

    def update_book(self):
        conn = self._get_db()
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                self._send_error_json(400, "Request body required")
                return
            try:
                data = json.loads(self.rfile.read(content_length).decode("utf-8"))
            except Exception:
                self._send_error_json(400, "Invalid JSON")
                return
            if not isinstance(data, dict):
                self._send_error_json(400, "JSON must be an object")
                return
            book_id = int(self.path.split("/")[-1])
            row = conn.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            if row is None:
                self._send_error_json(404, "Book not found")
                return
            title = data.get("title")
            author = data.get("author")
            if title is not None and (not isinstance(title, str) or not title.strip()):
                self._send_error_json(400, "title must be a non-empty string if provided")
                return
            if author is not None and (not isinstance(author, str) or not author.strip()):
                self._send_error_json(400, "author must be a non-empty string if provided")
                return
            if "title" not in data and "author" not in data:
                self._send_error_json(400, "At least one of title or author must be provided")
                return
            fields = []
            params = []
            if "title" in data:
                fields.append("title = ?")
                params.append(data["title"].strip())
            if "author" in data:
                fields.append("author = ?")
                params.append(data["author"].strip())
            if "isbn" in data:
                fields.append("isbn = ?")
                params.append(data["isbn"])
            params.append(book_id)
            conn.execute(f"UPDATE books SET {', '.join(fields)} WHERE id = ?", params)
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            send_json(self, 200, dict(row))
        finally:
            conn.close()

    def delete_book(self):
        conn = self._get_db()
        try:
            book_id = int(self.path.split("/")[-1])
            row = conn.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            if row is None:
                self._send_error_json(404, "Book not found")
                return
            conn.execute("DELETE FROM books WHERE id = ?", [book_id])
            conn.commit()
            self.send_response(204)
            self.end_headers()
        finally:
            conn.close()

    def create_member(self):
        conn = self._get_db()
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                self._send_error_json(400, "Request body required")
                return
            try:
                data = json.loads(self.rfile.read(content_length).decode("utf-8"))
            except Exception:
                self._send_error_json(400, "Invalid JSON")
                return
            if not isinstance(data, dict):
                self._send_error_json(400, "JSON must be an object")
                return
            name = data.get("name")
            email = data.get("email")
            if not isinstance(name, str) or not name.strip():
                self._send_error_json(400, "name is required and must be a non-empty string")
                return
            if email is not None and not isinstance(email, str):
                self._send_error_json(400, "email must be a string if provided")
            created_at = datetime.datetime.utcnow().isoformat()
            cur = conn.execute("INSERT INTO members (name, email, created_at) VALUES (?, ?, ?)",
                               [name.strip(), email, created_at])
            conn.commit()
            member_id = cur.lastrowid
