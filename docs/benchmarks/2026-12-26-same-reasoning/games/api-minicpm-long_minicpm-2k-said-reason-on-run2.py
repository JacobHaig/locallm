#!/usr/bin/env python3
"""
Library REST API using only stdlib: http.server and sqlite3.
Run: python library_api.py
Tests: python -m unittest library_api.py
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import unittest
from datetime import datetime, timedelta, date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from socket import getaddrinfo
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    published TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT,
    FOREIGN KEY(member_id) REFERENCES members(id),
    FOREIGN KEY(book_id) REFERENCES books(id)
);
CREATE INDEX IF NOT EXISTS idx_loans_member_active ON loans(member_id, returned_at);
CREATE INDEX IF NOT EXISTS idx_loans_book_active ON loans(book_id, returned_at);
"""


class LibraryDB:
    def __init__(self, path: str = "library.db") -> None:
        self.path = path
        self._lock = threading.Lock()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init(self) -> None:
        with self._lock:
            with self.connect() as conn:
                conn.executescript(SCHEMA)

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> sqlite3.Cursor:
        with self._lock:
            conn = self.connect()
            try:
                cur = conn.execute(sql, params)
                conn.commit()
                return cur
            finally:
                conn.close()

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        with self._lock:
            conn = self.connect()
            try:
                cur = conn.execute(sql, params)
                return cur.fetchall()
            finally:
                conn.close()

    def query_one(self, sql: str, params: Tuple[Any, ...] = ()) -> Optional[sqlite3.Row]:
        with self._lock:
            conn = self.connect()
            try:
                cur = conn.execute(sql, params)
                return cur.fetchone()
            finally:
                conn.close()

    def close(self) -> None:
        pass  # sqlite3 connections are per-request


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    db: LibraryDB = LibraryDB("library.db")

    # ---- utilities -------------------------------------------------------

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if status != HTTPStatus.NO_CONTENT:
            self.wfile.write(body)

    def _send_error(self, status: int, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        self._send_json(status, {"error": message, **(details or {})})

    def _read_json(self) -> Tuple[int, Dict[str, Any]]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return 411, {}  # Length Required
        if length > 1_000_000:
            return 413, {"error": "Payload too large"}
        try:
            raw = self.rfile.read(length)
        except Exception:
            return 400, {"error": "Invalid request body"}
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return 400, {"error": "Invalid JSON"}
        if not isinstance(data, dict):
            return 400, {"error": "JSON body must be an object"}
        return 200, data

    def _parse_page(self) -> Tuple[int, int]:
        qs = parse_qs(urlparse(self.path).query)
        try:
            page = int(qs.get("page", ["1"])[0])
        except ValueError:
            raise ValueError("page must be an integer")
        if page < 1:
            raise ValueError("page must be >= 1")
        try:
            per_page = int(qs.get("per_page", ["20"])[0])
        except ValueError:
            raise ValueError("per_page must be an integer")
        if per_page < 1 or per_page > 100:
            raise ValueError("per_page must be between 1 and 100")
        return page, per_page

    def _paginate(self, total: int, page: int, per_page: int) -> Dict[str, Any]:
        start = (page - 1) * per_page
        return {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max(1, (total + per_page - 1) // per_page),
            "items": total,
        }

    def _now_iso(self) -> str:
        return datetime.now().isoformat(timespec="seconds")

    def _default_due_date(self) -> str:
        return (datetime.now() + timedelta(days=14)).date().isoformat()

    def _validate_date(self, value: Any) -> str:
        if not isinstance(value, str):
            raise ValueError("due_date must be a string")
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            raise ValueError("due_date must be YYYY-MM-DD")
        return value

    # ---- routes ----------------------------------------------------------

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        try:
            if path == "/api/books":
                self._get_books(parsed)
            elif path == "/api/books/":
                self._get_books_one(parsed)
            elif path == "/api/members":
                self._get_members(parsed)
            elif path == "/api/members/":
                self._get_members_one(parsed)
            elif path == "/api/loans":
                self._get_loans(parsed)
            elif path == "/api/loans/":
                self._get_loans_one(parsed)
            elif path == "/api/loans/{id}/return":
                self._post_return(parsed)
            else:
                self._send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/books":
                self._post_book(parsed)
            elif parsed.path == "/api/members":
                self._post_member(parsed)
            elif parsed.path == "/api/loans":
                self._post_loan(parsed)
            elif parsed.path == "/api/loans/{id}/return":
                self._post_return(parsed)
            else:
                self._send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/books/":
                self._put_book(parsed)
            elif parsed.path == "/api/members/":
                self._put_member(parsed)
            elif parsed.path == "/api/loans/":
                self._put_loan(parsed)
            else:
                self._send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/books/":
                self._patch_book(parsed)
            elif parsed.path == "/api/members/":
                self._patch_member(parsed)
            elif parsed.path == "/api/loans/":
                self._patch_loan(parsed)
            else:
                self._send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/books/":
                self._delete_book(parsed)
            elif parsed.path == "/api/members/":
                self._delete_member(parsed)
            elif parsed.path == "/api/loans/":
                self._delete_loan(parsed)
            else:
                self._send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

    # --- Books ---

    def _get_books(self, parsed) -> None:
        page, per_page = self._parse_page()
        title = parsed.query.find("title=")
        author = parsed.query.find("author=")
        sql = "SELECT * FROM books"
        params: Tuple[Any, ...] = ()
        if title != -1:
            idx = parsed.query.find("title=")
            end = parsed.query.find("&", idx)
            title_val = parsed.query[idx + len("title="): end if end != -1 else None]
            if title_val is not None:
                sql += " WHERE title LIKE ?"
                params += (f"%{title_val}%",)
        if author != -1:
            idx = parsed.query.find("author=")
            end = parsed.query.find("&", idx)
            author_val = parsed.query[idx + len("author="): end if end != -1 else None]
            if author_val is not None:
                if "title" in parsed.query:
                    sql += " AND"
                else:
                    sql += " WHERE"
                sql += " author LIKE ?"
                params += (f"%{author_val}%",)
        total = len(self.db.query(sql, params))
        items = self.db.query(sql + " ORDER BY id LIMIT ? OFFSET ?", params + (per_page * (page - 1), per_page))
        result = self._paginate(total, page, per_page)
        result["items"] = [dict(r) for r in items]
        self._send_json(HTTPStatus.OK, result)

    def _get_books_one(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            book_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Book id must be an integer")
            return
        row = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Book not found")
            return
        self._send_json(HTTPStatus.OK, dict(row))

    def _post_book(self, parsed) -> None:
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip():
            self._send_error(HTTPStatus.BAD_REQUEST, "title is required and must be a non-empty string")
            return
        if not isinstance(author, str) or not author.strip():
            self._send_error(HTTPStatus.BAD_REQUEST, "author is required and must be a non-empty string")
            return
        isbn = data.get("isbn")
        published = data.get("published")
        sql = """INSERT INTO books (title, author, isbn, published) VALUES (?, ?, ?, ?)"""
        params: Tuple[Any, ...] = (title.strip(), author.strip(), isbn, published)
        try:
            cur = self.db.execute(sql, params)
            book_id = cur.lastrowid
        except sqlite3.IntegrityError:
            self._send_error(HTTPStatus.CONFLICT, "isbn already exists")
            return
        row = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        self._send_json(HTTPStatus.CREATED, dict(row))

    def _put_book(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            book_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Book id must be an integer")
            return
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip():
            self._send_error(HTTPStatus.BAD_REQUEST, "title is required and must be a non-empty string")
            return
        if not isinstance(author, str) or not author.strip():
            self._send_error(HTTPStatus.BAD_REQUEST, "author is required and must be a non-empty string")
            return
        isbn = data.get("isbn")
        published = data.get("published")
        sql = """UPDATE books SET title = ?, author = ?, isbn = ?, published = ? WHERE id = ?"""
        params: Tuple[Any, ...] = (title.strip(), author.strip(), isbn, published, book_id)
        cur = self.db.execute(sql, params)
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Book not found")
            return
        row = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        self._send_json(HTTPStatus.OK, dict(row))

    def _patch_book(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            book_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Book id must be an integer")
            return
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        fields: Dict[str, Any] = {}
        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip():
                self._send_error(HTTPStatus.BAD_REQUEST, "title must be a non-empty string")
                return
            fields["title"] = data["title"].strip()
        if "author" in data:
            if not isinstance(data["author"], str) or not data["author"].strip():
                self._send_error(HTTPStatus.BAD_REQUEST, "author must be a non-empty string")
                return
            fields["author"] = data["author"].strip()
        if "isbn" in data:
            fields["isbn"] = data["isbn"]
        if "published" in data:
            fields["published"] = data["published"]
        if not fields:
            self._send_error(HTTPStatus.BAD_REQUEST, "No valid fields to update")
            return
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params: Tuple[Any, ...] = tuple(fields.values()) + (book_id,)
        sql = f"UPDATE books SET {set_clause} WHERE id = ?"
        cur = self.db.execute(sql, params)
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Book not found")
            return
        row = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        self._send_json(HTTPStatus.OK, dict(row))

    def _delete_book(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            book_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Book id must be an integer")
            return
        cur = self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Book not found")
            return
        self._send_json(HTTPStatus.OK, {"message": "Book deleted"})

    # --- Members ---

    def _get_members(self, parsed) -> None:
        page, per_page = self._parse_page()
        total = len(self.db.query("SELECT COUNT(*) FROM members"))
        items = self.db.query("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page * (page - 1), per_page))
        result = self._paginate(total, page, per_page)
        result["items"] = [dict(r) for r in items]
        self._send_json(HTTPStatus.OK, result)

    def _get_members_one(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            member_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Member id must be an integer")
            return
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Member not found")
            return
        self._send_json(HTTPStatus.OK, dict(row))

    def _post_member(self, parsed) -> None:
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            self._send_error(HTTPStatus.BAD_REQUEST, "name is required and must be a non-empty string")
            return
        email = data.get("email")
        phone = data.get("phone")
        sql = "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)"
        params: Tuple[Any, ...] = (name.strip(), email, phone)
        try:
            cur = self.db.execute(sql, params)
            member_id = cur.lastrowid
        except sqlite3.IntegrityError:
            self._send_error(HTTPStatus.CONFLICT, "email already exists")
            return
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        self._send_json(HTTPStatus.CREATED, dict(row))

    def _put_member(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            member_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Member id must be an integer")
            return
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        fields: Dict[str, Any] = {}
        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                self._send_error(HTTPStatus.BAD_REQUEST, "name must be a non-empty string")
                return
            fields["name"] = data["name"].strip()
        if "email" in data:
            fields["email"] = data["email"]
        if "phone" in data:
            fields["phone"] = data["phone"]
        if not fields:
            self._send_error(HTTPStatus.BAD_REQUEST, "No valid fields to update")
            return
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params: Tuple[Any, ...] = tuple(fields.values()) + (member_id,)
        sql = f"UPDATE members SET {set_clause} WHERE id = ?"
        cur = self.db.execute(sql, params)
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Member not found")
            return
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        self._send_json(HTTPStatus.OK, dict(row))

    def _patch_member(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            member_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Member id must be an integer")
            return
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        fields: Dict[str, Any] = {}
        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                self._send_error(HTTPStatus.BAD_REQUEST, "name must be a non-empty string")
                return
            fields["name"] = data["name"].strip()
        if "email" in data:
            fields["email"] = data["email"]
        if "phone" in data:
            fields["phone"] = data["phone"]
        if not fields:
            self._send_error(HTTPStatus.BAD_REQUEST, "No valid fields to update")
            return
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        params: Tuple[Any, ...] = tuple(fields.values()) + (member_id,)
        sql = f"UPDATE members SET {set_clause} WHERE id = ?"
        cur = self.db.execute(sql, params)
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Member not found")
            return
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        self._send_json(HTTPStatus.OK, dict(row))

    def _delete_member(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            member_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Member id must be an integer")
            return
        cur = self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Member not found")
            return
        self._send_json(HTTPStatus.OK, {"message": "Member deleted"})

    # --- Loans ---

    def _get_loans(self, parsed) -> None:
        page, per_page = self._parse_page()
        total = len(self.db.query("SELECT COUNT(*) FROM loans"))
        items = self.db.query("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (per_page * (page - 1), per_page))
        result = self._paginate(total, page, per_page)
        result["items"] = [dict(r) for r in items]
        self._send_json(HTTPStatus.OK, result)

    def _get_loans_one(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            loan_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Loan id must be an integer")
            return
        row = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        self._send_json(HTTPStatus.OK, dict(row))

    def _post_loan(self, parsed) -> None:
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        member_id = data.get("member_id")
        book_id = data.get("book_id")
        due_date_raw = data.get("due_date")
        if not isinstance(member_id, int) or member_id < 1:
            self._send_error(HTTPStatus.BAD_REQUEST, "member_id must be a positive integer")
            return
        if not isinstance(book_id, int) or book_id < 1:
            self._send_error(HTTPStatus.BAD_REQUEST, "book_id must be a positive integer")
            return
        due_date = self._validate_date(due_date_raw) if due_date_raw else self._default_due_date()
        member = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        if member is None:
            self._send_error(HTTPStatus.BAD_REQUEST, "member not found")
            return
        book = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        if book is None:
            self._send_error(HTTPStatus.BAD_REQUEST, "book not found")
            return
        open_loans = self.db.query("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,))
        if open_loans[0][0] >= 3:
            self._send_error(HTTPStatus.CONFLICT, "member has reached the maximum of 3 open loans")
            return
        already_loaned = self.db.query("SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,))
        if already_loaned[0][0] > 0:
            self._send_error(HTTPStatus.CONFLICT, "book is already loaned")
            return
        cur = self.db.execute(
            "INSERT INTO loans (member_id, book_id, due_date, returned_at) VALUES (?, ?, ?, NULL)",
            (member_id, book_id, due_date),
        )
        loan_id = cur.lastrowid
        row = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        self._send_json(HTTPStatus.CREATED, dict(row))

    def _put_loan(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            loan_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Loan id must be an integer")
            return
        status, data = self._read_json()
        if status != 200:
            self._send_error(status, data.get("error", "Invalid JSON"))
            return
        if "due_date" in data:
            due_date = self._validate_date(data["due_date"])
            cur = self.db.execute("UPDATE loans SET due_date = ? WHERE id = ?", (due_date, loan_id))
            if cur.rowcount == 0:
                self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
                return
        else:
            cur = self.db.execute("UPDATE loans SET due_date = due_date WHERE id = ?", (loan_id,))
        row = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        self._send_json(HTTPStatus.OK, dict(row))

    def _delete_loan(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            loan_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Loan id must be an integer")
            return
        row = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        returned_at = row["returned_at"]
        if returned_at is None:
            self._send_error(HTTPStatus.CONFLICT, "cannot delete an active loan; use return endpoint")
            return
        cur = self.db.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        self._send_json(HTTPStatus.OK, {"message": "Loan deleted"})

    def _post_return(self, parsed) -> None:
        path_id = parsed.path.split("/")[-1]
        try:
            loan_id = int(path_id)
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Loan id must be an integer")
            return
        row = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if row is None:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        if row["returned_at"] is not None:
            self._send_error(HTTPStatus.CONFLICT, "loan already returned")
            return
        cur = self.db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (self._now_iso(), loan_id))
        if cur.rowcount == 0:
            self._send_error(HTTPStatus.NOT_FOUND, "Loan not found")
            return
        updated = self.db.query_one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        self._send_json(HTTPStatus.OK, dict(updated))

    # --- error handling for 404 on unknown paths ---

    def log_message(self, fmt: str, *args: Any) -> None:
        # Suppress default logging to keep test output clean.
        pass


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

class LibraryServer(HTTPServer):
    def __init__(self, server_address: Tuple[str, int], handler_class: type = LibraryHandler) -> None:
        super().__init__(server_address, handler_class)
        self.db = LibraryDB()
        self.db.init()

    def server_close(self) -> None:
        super().server_close()


def get_free_port() -> int:
    with socketserver.TCPServer(("localhost", 0), lambda *args, **kwargs: None) as s:
        return s.server_address[1]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.port = get_free_port()
        cls.server = LibraryServer(("localhost", cls.port))
        cls.client = urllib.request
        cls.base = f"http://localhost:{cls.port}/api"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _url(self, path: str = "") -> str:
        return f"{self.base}{path}"

    def _request(self, method: str, path: str = "", body: Optional[Dict[str, Any]] = None) -> Tuple[int, bytes]:
        import urllib.request as _ur
        import urllib.error as _ue
        url = self._url(path)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = _ur.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            with _ur.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read()
        except _ue.HTTPError as exc:
            return exc.code, exc.read()

    def setUp(self) -> None:
        # reset db
        self.server.db = LibraryDB(self.server.db.path)
        self.server.db.init()

    # --- helpers ---

    def _create_book(self, **kwargs: Any) -> Dict[str, Any]:
        payload = {"title": "Test Book", "author": "Test Author", **kwargs}
        status, body = self._request("POST", "/books", payload)
        self.assertEqual(status, HTTPStatus.CREATED)
        return json.loads(body)["id"]

    def _create_member(self, **kwargs: Any) -> int:
        payload = {"name": "Test Member", **kwargs}
        status, body = self._request("POST", "/members", payload)
        self.assertEqual(status, HTTPStatus.CREATED)
        return json.loads(body)["id"]

    # --- books ---

    def test_books_list_empty(self):
        status, body = self._request("GET", "/books")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["items"], [])
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["page"], 1)

    def test_books_create_and_read(self):
        book_id = self._create_book(title="Book A", author="Author A")
        status, body = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.OK)
        book = json.loads(body)
        self.assertEqual(book["title"], "Book A")
        self.assertEqual(book["author"], "Author A")

        status, body = self._request("GET", "/books")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["total"], 1)

    def test_books_update(self):
        book_id = self._create_book(title="Old", author="Old")
        payload = {"title": "New", "author": "New"}
        status, body = self._request("PUT", f"/books/{book_id}", payload)
        self.assertEqual(status, HTTPStatus.OK)
        book = json.loads(body)
        self.assertEqual(book["title"], "New")

    def test_books_patch(self):
        book_id = self._create_book(title="Old", author="Old")
        payload = {"title": "Patched"}
        status, body = self._request("PATCH", f"/books/{book_id}", payload)
        self.assertEqual(status, HTTPStatus.OK)
        book = json.loads(body)
        self.assertEqual(book["title"], "Patched")

    def test_books_delete(self):
        book_id = self._create_book()
        status, body = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.OK)
        status, body = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_books_bad_input(self):
        status, body = self._request("POST", "/books", {"title": "", "author": "A"})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        status, body = self._request("POST", "/books", {"title": "A"})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        status, body = self._request("GET", "/books/999")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_books_search_and_paging(self):
        self._create_book(title="Alpha Book", author="A")
        self._create_book(title="Beta Book", author="B")
        status, body = self._request("GET", "/books?title=Alpha")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "Alpha Book")

        status, body = self._request("GET", "/books?page=2&per_page=1")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["pages"], 2)

    # --- members ---

    def test_members_create_and_read(self):
        member_id = self._create_member(name="Alice")
        status, body = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, HTTPStatus.OK)
        member = json.loads(body)
        self.assertEqual(member["name"], "Alice")

    def test_members_update_and_delete(self):
        member_id = self._create_member(name="Bob")
        payload = {"name": "Bobby"}
        status, body = self._request("PUT", f"/members/{member_id}", payload)
        self.assertEqual(status, HTTPStatus.OK)
        member = json.loads(body)
        self.assertEqual(member["name"], "Bobby")

        status, body = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, HTTPStatus.OK)
        status, body = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_members_bad_input(self):
        status, body = self._request("POST", "/members", {"name": ""})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        status, body = self._request("GET", "/members/999")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    # --- loans ---

    def test_loan_create_and_return(self):
        book_id = self._create_book()
        member_id = self._create_member()
        status, body = self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, HTTPStatus.CREATED)
        loan = json.loads(body)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["book_id"], book_id)
        self.assertIsNotNone(loan["due_date"])

        status, body = self._request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, HTTPStatus.OK)
        returned = json.loads(body)
        self.assertIsNotNone(returned["returned_at"])

    def test_loan_limit_three_open(self):
        book_id = self._create_book()
        member_id = self._create_member()
        for i in range(3):
            status, body = self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
            self.assertEqual(status, HTTPStatus.CREATED)
        status, body = self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, HTTPStatus.CONFLICT)

    def test_loan_book_already_loaned(self):
        book_id = self._create_book()
        member_id = self._create_member()
        self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        status, body = self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, HTTPStatus.CONFLICT)

    def test_loan_return_twice(self):
        book_id = self._create_book()
        member_id = self._create_member()
        status, body = self._request("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        loan_id = json.loads(body)["id"]
        status, body = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, HTTPStatus.OK)
        status, body = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, HTTPStatus.CONFLICT)

    def test_loan_bad_input(self):
        status, body = self._request("POST", "/loans", {"member_id": 1, "book_id": 1})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        status, body = self._request("POST", "/loans", {"member_id": 1})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        status, body = self._request("POST", "/loans", {"member_id": 1, "book_id": 1, "due_date": "not-a-date"})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)

    # --- unknown endpoint ---

    def test_unknown_endpoint(self):
        status, body = self._request("GET", "/api/unknown")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)


if __name__ == "__main__":
    import socketserver
    import urllib.request

    # Allow running directly: python library_api.py
    port = get_free_port()
    server = LibraryServer(("localhost", port))
    print(f"Server running on http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()
        server.server_close()
