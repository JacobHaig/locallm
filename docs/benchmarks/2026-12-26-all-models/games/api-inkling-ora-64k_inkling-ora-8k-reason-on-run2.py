#!/usr/bin/env python3
"""REST API for a library: books, members and loans.

Standard library only: http.server and sqlite3.
Run: python this_file.py  (serves on 127.0.0.1:8000 or PORT env var)
Test: python this_file.py (unittest suite runs when __main__ is executed)
"""

from __future__ import annotations

import contextlib
import json
import os
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qsl
from typing import Any, Iterator, Optional


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class APIError(Exception):
    """Raised inside the service layer; converted into a JSON response."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER,
    total_copies INTEGER NOT NULL DEFAULT 1,
    available_copies INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT
);
"""

DEFAULT_LOAN_DAYS = 14
MAX_OPEN_LOANS = 3


# ---------------------------------------------------------------------------
# Service layer
# ---------------------------------------------------------------------------

class LibraryService:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        with sqlite3.connect(db_path) as conn:
            conn.executescript(SCHEMA)

    @contextlib.contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---- helpers ---------------------------------------------------------

    @staticmethod
    def _book_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "year": row["year"],
            "total_copies": row["total_copies"],
            "available_copies": row["available_copies"],
        }

    @staticmethod
    def _member_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
        }

    @staticmethod
    def _loan_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_at": row["borrowed_at"],
            "due_date": row["due_date"],
            "returned_at": row["returned_at"],
        }

    @staticmethod
    def _parse_paging(page: Any, per_page: Any) -> tuple[int, int]:
        try:
            page_i = int(page)
        except (TypeError, ValueError):
            raise APIError(400, "page must be an integer")
        try:
            per_page_i = int(per_page)
        except (TypeError, ValueError):
            raise APIError(400, "per_page must be an integer")
        if page_i < 1:
            raise APIError(400, "page must be >= 1")
        if per_page_i < 1 or per_page_i > 100:
            raise APIError(400, "per_page must be between 1 and 100")
        return page_i, per_page_i

    @staticmethod
    def _require_str(value: Any, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise APIError(400, f"{field} is required and must be a non-empty string")
        return value.strip()

    @staticmethod
    def _require_int(value: Any, field: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise APIError(400, f"{field} must be an integer")
        return value

    @staticmethod
    def _parse_date(value: Any, field: str) -> date:
        if not isinstance(value, str):
            raise APIError(400, f"{field} must be a date string in YYYY-MM-DD format")
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise APIError(400, f"{field} must be a date string in YYYY-MM-DD format")

    @staticmethod
    def _valid_email(value: Any) -> str:
        if not isinstance(value, str):
            raise APIError(400, "email is required and must be a string")
        value = value.strip()
        if "@" not in value or "." not in value.split("@", 1)[-1] or len(value) > 254:
            raise APIError(400, "email is invalid")
        return value

    # ---- books -----------------------------------------------------------

    def create_book(self, payload: dict) -> dict:
        title = self._require_str(payload.get("title"), "title")
        author = self._require_str(payload.get("author"), "author")
        year = payload.get("year")
        if year is not None:
            if isinstance(year, bool) or not isinstance(year, int):
                raise APIError(400, "year must be an integer")
            if year < 1800 or year > 2100:
                raise APIError(400, "year must be between 1800 and 2100")
        total_copies = payload.get("total_copies", 1)
        if isinstance(total_copies, bool) or not isinstance(total_copies, int) or total_copies < 1:
            raise APIError(400, "total_copies must be an integer >= 1")
        with self._db() as conn:
            cur = conn.execute(
                "INSERT INTO books(title, author, year, total_copies, available_copies) "
                "VALUES (?, ?, ?, ?, ?)",
                (title, author, year, total_copies, total_copies),
            )
            row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        return self._book_dict(row)

    def get_book(self, book_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            raise APIError(404, "book not found")
        return self._book_dict(row)

    def list_books(self, page: Any, per_page: Any, search: Optional[str]) -> dict:
        page_i, per_page_i = self._parse_paging(page, per_page)
        where = ""
        params: list[Any] = []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            like = f"%{search}%"
            params = [like, like]
        with self._db() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0]
            offset = (page_i - 1) * per_page_i
            rows = conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page_i, offset],
            ).fetchall()
        return {
            "page": page_i,
            "per_page": per_page_i,
            "total": total,
            "items": [self._book_dict(r) for r in rows],
        }

    def update_book(self, book_id: int, payload: dict) -> dict:
        allowed = {"title", "author", "year", "total_copies"}
        unknown = set(payload) - allowed
        if unknown:
            raise APIError(400, f"unknown fields: {', '.join(sorted(unknown))}")
        if not payload:
            raise APIError(400, "no fields to update")
        with self._db() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                raise APIError(404, "book not found")
            title = row["title"]
            author = row["author"]
            year = row["year"]
            total_copies = row["total_copies"]
            available = row["available_copies"]
            open_loans = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if "title" in payload:
                title = self._require_str(payload["title"], "title")
            if "author" in payload:
                author = self._require_str(payload["author"], "author")
            if "year" in payload:
                year = payload["year"]
                if year is not None:
                    if isinstance(year, bool) or not isinstance(year, int):
                        raise APIError(400, "year must be an integer")
                    if year < 1800 or year > 2100:
                        raise APIError(400, "year must be between 1800 and 2100")
            if "total_copies" in payload:
                total_copies = self._require_int(payload["total_copies"], "total_copies")
                if total_copies < 1:
                    raise APIError(400, "total_copies must be an integer >= 1")
                if total_copies < open_loans:
                    raise APIError(
                        409,
                        f"total_copies cannot be less than open loans ({open_loans})",
                    )
                available = total_copies - open_loans
            conn.execute(
                "UPDATE books SET title = ?, author = ?, year = ?, total_copies = ?, available_copies = ? WHERE id = ?",
                (title, author, year, total_copies, available, book_id),
            )
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return self._book_dict(row)

    def delete_book(self, book_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                raise APIError(404, "book not found")
            open_loans = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if open_loans:
                raise APIError(409, "cannot delete a book with open loans")
            conn.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        return {"deleted": book_id}

    # ---- members ----------------------------------------------------------

    def create_member(self, payload: dict) -> dict:
        name = self._require_str(payload.get("name"), "name")
        email = self._valid_email(payload.get("email"))
        with self._db() as conn:
            if conn.execute("SELECT 1 FROM members WHERE email = ?", (email,)).fetchone():
                raise APIError(409, "email already registered")
            cur = conn.execute(
                "INSERT INTO members(name, email) VALUES (?, ?)", (name, email)
            )
            row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        return self._member_dict(row)

    def get_member(self, member_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            raise APIError(404, "member not found")
        return self._member_dict(row)

    def list_members(self, page: Any, per_page: Any) -> dict:
        page_i, per_page_i = self._parse_paging(page, per_page)
        with self._db() as conn:
            total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            offset = (page_i - 1) * per_page_i
            rows = conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
                (per_page_i, offset),
            ).fetchall()
        return {
            "page": page_i,
            "per_page": per_page_i,
            "total": total,
            "items": [self._member_dict(r) for r in rows],
        }

    def update_member(self, member_id: int, payload: dict) -> dict:
        allowed = {"name", "email"}
        unknown = set(payload) - allowed
        if unknown:
            raise APIError(400, f"unknown fields: {', '.join(sorted(unknown))}")
        if not payload:
            raise APIError(400, "no fields to update")
        with self._db() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                raise APIError(404, "member not found")
            name = row["name"]
            email = row["email"]
            if "name" in payload:
                name = self._require_str(payload["name"], "name")
            if "email" in payload:
                email = self._valid_email(payload["email"])
                if email != row["email"]:
                    conflict = conn.execute(
                        "SELECT 1 FROM members WHERE email = ? AND id != ?",
                        (email, member_id),
                    ).fetchone()
                    if conflict:
                        raise APIError(409, "email already registered")
            conn.execute(
                "UPDATE members SET name = ?, email = ? WHERE id = ?",
                (name, email, member_id),
            )
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        return self._member_dict(row)

    def delete_member(self, member_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                raise APIError(404, "member not found")
            open_loans = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_loans:
                raise APIError(409, "cannot delete a member with open loans")
            conn.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        return {"deleted": member_id}

    # ---- loans -----------------------------------------------------------

    def create_loan(self, payload: dict) -> dict:
        if not isinstance(payload.get("member_id"), int) or isinstance(payload.get("member_id"), bool):
            raise APIError(400, "member_id must be an integer")
        if not isinstance(payload.get("book_id"), int) or isinstance(payload.get("book_id"), bool):
            raise APIError(400, "book_id must be an integer")
        member_id = payload["member_id"]
        book_id = payload["book_id"]
        today = date.today()
        due_date = self._parse_date(payload.get("due_date", (today + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()), "due_date")
        if due_date < today:
            raise APIError(400, "due_date must not be in the past")
        with self._db() as conn:
            member = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                raise APIError(404, "member not found")
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise APIError(404, "book not found")
            open_loans = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_loans >= MAX_OPEN_LOANS:
                raise APIError(409, f"member has reached the limit of {MAX_OPEN_LOANS} open loans")
            if book["available_copies"] < 1:
                raise APIError(409, "book is not available")
            cur = conn.execute(
                "INSERT INTO loans(book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)",
                (book_id, member_id, today.isoformat(), due_date.isoformat()),
            )
            conn.execute(
                "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
                (book_id,),
            )
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        return self._loan_dict(row)

    def get_loan(self, loan_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            raise APIError(404, "loan not found")
        return self._loan_dict(row)

    def list_loans(self, page: Any, per_page: Any, member_id: Any = None, status: Any = None) -> dict:
        page_i, per_page_i = self._parse_paging(page, per_page)
        where = ""
        params: list[Any] = []
        if member_id is not None:
            if isinstance(member_id, bool) or not isinstance(member_id, int):
                raise APIError(400, "member_id must be an integer")
            where = "WHERE member_id = ?"
            params = [member_id]
        if status is not None:
            if status not in ("open", "returned"):
                raise APIError(400, "status must be 'open' or 'returned'")
            returned_clause = "returned_at IS NOT NULL" if status == "returned" else "returned_at IS NULL"
            where = f"{where} AND {returned_clause}" if where else f"WHERE {returned_clause}"
        with self._db() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0]
            offset = (page_i - 1) * per_page_i
            rows = conn.execute(
                f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page_i, offset],
            ).fetchall()
        return {
            "page": page_i,
            "per_page": per_page_i,
            "total": total,
            "items": [self._loan_dict(r) for r in rows],
        }

    def update_loan(self, loan_id: int, payload: dict) -> dict:
        allowed = {"due_date"}
        unknown = set(payload) - allowed
        if unknown:
            raise APIError(400, f"unknown fields: {', '.join(sorted(unknown))}")
        if "due_date" not in payload:
            raise APIError(400, "due_date is required")
        new_due = self._parse_date(payload["due_date"], "due_date")
        with self._db() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise APIError(404, "loan not found")
            if row["returned_at"] is not None:
                raise APIError(409, "loan is already returned")
            conn.execute("UPDATE loans SET due_date = ? WHERE id = ?", (new_due.isoformat(), loan_id))
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        return self._loan_dict(row)

    def return_loan(self, loan_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise APIError(404, "loan not found")
            if row["returned_at"] is not None:
                raise APIError(409, "loan is already returned")
            today = date.today().isoformat()
            conn.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (today, loan_id))
            conn.execute(
                "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
                (row["book_id"],),
            )
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        return self._loan_dict(row)

    def delete_loan(self, loan_id: int) -> dict:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise APIError(404, "loan not found")
            if row["returned_at"] is None:
                conn.execute(
                    "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
                    (row["book_id"],),
                )
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        return {"deleted": loan_id}


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "LibraryHTTP/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # silence request log
        pass

    # -- plumbing ----------------------------------------------------------

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            raise APIError(400, "request body is required")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise APIError(400, "request body must be valid JSON")
        if not isinstance(data, dict):
            raise APIError(400, "request body must be a JSON object")
        return data

    def _parse_id(self, segment: str) -> int:
        try:
            return int(segment)
        except ValueError:
            raise APIError(400, "invalid id")

    def _service(self) -> LibraryService:
        return self.server.service  # type: ignore[attr-defined]

    def _dispatch(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            segments = [s for s in path.split("/") if s]
            query = dict(parse_qsl(parsed.query))
            if not segments:
                raise APIError(404, "not found")
            if segments == ["api", "health"]:
                self._send_json(200, {"status": "ok"})
                return
            if segments[0] != "api":
                raise APIError(404, "not found")
            resource = segments[1] if len(segments) > 1 else ""
            service = self._service()

            if resource == "books":
                if len(segments) == 2:
                    if method == "GET":
                        self._send_json(200, service.list_books(
                            query.get("page", "1"),
                            query.get("per_page", "10"),
                            query.get("search") or None,
                        ))
                        return
                    if method == "POST":
                        self._send_json(201, service.create_book(self._read_json()))
                        return
                    raise APIError(405, "method not allowed")
                if len(segments) == 3:
                    book_id = self._parse_id(segments[2])
                    if method == "GET":
                        self._send_json(200, service.get_book(book_id))
                        return
                    if method == "PUT":
                        self._send_json(200, service.update_book(book_id, self._read_json()))
                        return
                    if method == "DELETE":
                        self._send_json(200, service.delete_book(book_id))
                        return
                    raise APIError(405, "method not allowed")
                raise APIError(404, "not found")

            if resource == "members":
                if len(segments) == 2:
                    if method == "GET":
                        self._send_json(200, service.list_members(
                            query.get("page", "1"),
                            query.get("per_page", "10"),
                        ))
                        return
                    if method == "POST":
                        self._send_json(201, service.create_member(self._read_json()))
                        return
                    raise APIError(405, "method not allowed")
                if len(segments) == 3:
                    member_id = self._parse_id(segments[2])
                    if method == "GET":
                        self._send_json(200, service.get_member(member_id))
                        return
                    if method == "PUT":
                        self._send_json(200, service.update_member(member_id, self._read_json()))
                        return
                    if method == "DELETE":
                        self._send_json(200, service.delete_member(member_id))
                        return
                    raise APIError(405, "method not allowed")
                raise APIError(404, "not found")

            if resource == "loans":
                if len(segments) == 2:
                    if method == "GET":
                        member_id: Any = None
                        if "member_id" in query:
                            member_id = int(query["member_id"]) if query["member_id"].isdigit() else None
                            if member_id is None:
                                raise APIError(400, "member_id must be an integer")
                        self._send_json(200, service.list_loans(
                            query.get("page", "1"),
                            query.get("per_page", "10"),
                            member_id=member_id,
                            status=query.get("status"),
                        ))
                        return
                    if method == "POST":
                        self._send_json(201, service.create_loan(self._read_json()))
                        return
                    raise APIError(405, "method not allowed")
                if len(segments) == 3:
                    loan_id = self._parse_id(segments[2])
                    if method == "GET":
                        self._send_json(200, service.get_loan(loan_id))
                        return
                    if method == "PUT":
                        self._send_json(200, service.update_loan(loan_id, self._read_json()))
                        return
                    if method == "DELETE":
                        self._send_json(200, service.delete_loan(loan_id))
                        return
                    raise APIError(405, "method not allowed")
                if len(segments) == 4 and segments[3] == "return":
                    loan_id = self._parse_id(segments[2])
                    if method == "POST":
                        self._send_json(200, service.return_loan(loan_id))
                        return
                    raise APIError(405, "method not allowed")
                raise APIError(404, "not found")

            raise APIError(404, "not found")
        except APIError as e:
            self._send_json(e.status, {"error": e.message})
        except Exception:
            self._send_json(500, {"error": "internal server error"})

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")


def build_server(db_path: str, host: str = "127.0.0.1", port: int = 0):
    """Create the HTTP server and service (does not yet serve)."""
    service = LibraryService(db_path)
    server = ThreadingHTTPServer((host, port), Handler)
    server.service = service  # type: ignore[attr-defined]
    return server, service


def main() -> None:
    db_path = os.environ.get("LIBRARY_DB", "library.db")
    port = int(os.environ.get("PORT", "8000"))
    server, _ = build_server(db_path, "127.0.0.1", port)
    print(f"Library API serving on http://127.0.0.1:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class ApiTestCase(unittest.TestCase):
    """Integration tests against a live server on a free port."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.mkdtemp(prefix="library-api-test-")
        cls.db_path = os.path.join(cls.tmpdir, "test.db")
        cls.server, cls.service = build_server(cls.db_path, "127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        try:
            os.remove(cls.db_path)
            os.rmdir(cls.tmpdir)
        except OSError:
            pass

    def request(self, method: str, path: str, body: Optional[dict] = None):
        url = self.base + path
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8")
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {"error": raw}
            return e.code, payload

    # -- health -----------------------------------------------------------

    def test_health(self):
        status, payload = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")

    # -- books --------------------------------------------------------------

    def test_books_create_and_read(self):
        status, payload = self.request("POST", "/api/books", {
            "title": "The Great Gatsby",
            "author": "F. Scott Fitzgerald",
            "year": 1925,
            "total_copies": 3,
        })
        self.assertEqual(status, 201)
        self.assertEqual(payload["title"], "The Great Gatsby")
        self.assertEqual(payload["available_copies"], 3)
        book_id = payload["id"]

        status, payload = self.request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], book_id)
        self.assertEqual(payload["author"], "F. Scott Fitzgerald")

    def test_books_create_validation(self):
        status, payload = self.request("POST", "/api/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

        status, payload = self.request("POST", "/api/books", {"title": "X", "author": "Y", "year": 1000})
        self.assertEqual(status, 400)

    def test_books_list_paging_and_search(self):
        for i in range(5):
            self.request("POST", "/api/books", {"title": f"Book {i}", "author": "Author Alpha"})
        status, payload = self.request("GET", "/api/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["per_page"], 2)
        self.assertEqual(payload["total"], 6)  # 5 + the one from earlier test
        self.assertEqual(len(payload["items"]), 2)

        status, payload = self.request("GET", "/api/books?page=3&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["page"], 3)
        self.assertEqual(len(payload["items"]), 2)  # 6 total

        status, payload = self.request("GET", "/api/books?search=Fitzgerald")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["title"], "The Great Gatsby")

        status, payload = self.request("GET", "/api/books?search=book 1")
        self.assertEqual(status, 200)
        self.assertTrue(all("book 1" in i["title"].lower() for i in payload["items"]))

        status, payload = self.request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)

    def test_books_update_and_delete(self):
        status, payload = self.request("POST", "/api/books", {"title": "Update Me", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = payload["id"]

        status, payload = self.request("PUT", f"/api/books/{book_id}", {"year": 2000, "total_copies": 2})
        self.assertEqual(status, 200)
        self.assertEqual(payload["year"], 2000)
        self.assertEqual(payload["total_copies"], 2)

        status, payload = self.request("PUT", f"/api/books/{book_id}", {"unknown_field": 1})
        self.assertEqual(status, 400)

        status, payload = self.request("DELETE", f"/api/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["deleted"], book_id)

        status, payload = self.request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 404)

    def test_books_not_found_and_invalid_id(self):
        status, _ = self.request("GET", "/api/books/99999")
        self.assertEqual(status, 404)
        status, _ = self.request("GET", "/api/books/notanint")
        self.assertEqual(status, 400)

    # -- members ------------------------------------------------------------

    def test_members_lifecycle(self):
        status, payload = self.request("POST", "/api/members", {
            "name": "Ada Lovelace",
            "email": "ada@example.com",
        })
        self.assertEqual(status, 201)
        member_id = payload["id"]
        self.assertEqual(payload["email"], "ada@example.com")

        status, _ = self.request("POST", "/api/members", {"name": "Dup", "email": "ada@example.com"})
        self.assertEqual(status, 409)

        status, payload = self.request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Ada Lovelace")

        status, payload = self.request("PUT", f"/api/members/{member_id}", {"name": "Ada L."})
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Ada L.")

        status, payload = self.request("GET", "/api/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["page"], 1)
        self.assertTrue(payload["total"] >= 1)

        status, _ = self.request("DELETE", f"/api/members/{member_id}")
        self.assertEqual(status, 200)

        status, _ = self.request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 404)

    def test_members_validation(self):
        status, _ = self.request("POST", "/api/members", {"name": "", "email": "x@y.com"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/members", {"name": "X", "email": "not-an-email"})
        self.assertEqual(status, 400)

    # -- loans --------------------------------------------------------------

    def test_loans_borrow_list_read(self):
        # book with 3 copies
        status, book = self.request("POST", "/api/books", {
            "title": "Library of Alexandria",
            "author": "Unknown",
            "total_copies": 3,
        })
        self.assertEqual(status, 201)
        book_id = book["id"]
        status, member = self.request("POST", "/api/members", {"name": "Grace Hopper", "email": "grace@example.com"})
        self.assertEqual(status, 201)
        member_id = member["id"]

        status, loan = self.request("POST", "/api/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, 201)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["returned_at"], None)
        self.assertTrue(loan["due_date"])

        status, payload = self.request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], loan["id"])

        status, payload = self.request("GET", f"/api/loans?member_id={member_id}&status=open&page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(len(payload["items"]), 1)

        # book availability decreased
        status, payload = self.request("GET", f"/api/books/{book_id}")
        self.assertEqual(payload["available_copies"], 2)

    def test_loans_limit_and_unavailable_book(self):
        status, book = self.request("POST", "/api/books", {"title": "Scarce", "author": "A", "total_copies": 1})
        self.assertEqual(status, 201)
        book_id = book["id"]
        status, member = self.request("POST", "/api/members", {"name": "Limit Tester", "email": "limit@example.com"})
        self.assertEqual(status, 201)
        member_id = member["id"]

        # exhaust the single copy
        status, _ = self.request("POST", "/api/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, 201)
        status, payload = self.request("POST", "/api/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, 409)
        self.assertEqual(payload["error"], "book is not available")

        # limit: 3 open loans per member (use another member to check 3 allowed, 4th blocked)
        status, other = self.request("POST", "/api/members", {"name": "Other", "email": "other@example.com"})
        self.assertEqual(status, 201)
        other_id = other["id"]
        for i in range(3):
            status, _ = self.request("POST", "/api/books", {"title": f"Limit Book {i}", "author": "A", "total_copies": 1})
            self.assertEqual(status, 201)
            book_id2 = _["id"] if False else None
        # simpler: reuse 3 books created above via list
        status, book_list = self.request("GET", "/api/books?search=Limit Book")
        self.assertEqual(status, 200)
        self.assertEqual(book_list["total"], 3)
        for b in book_list["items"]:
            status, _ = self.request("POST", "/api/loans", {"member_id": other_id, "book_id": b["id"]})
            self.assertEqual(status, 201)
        status, payload = self.request("POST", "/api/loans", {"member_id": other_id, "book_id": book_list["items"][0]["id"]})
        self.assertEqual(status, 409)
        self.assertIn("limit", payload["error"])

    def test_loans_update_return_delete(self):
        status, book = self.request("POST", "/api/books", {"title": "Update Loan", "author": "A"})
        self.assertEqual(status, 201)
        status, member = self.request("POST", "/api/members", {"name": "Loan Update", "email": "loanupdate@example.com"})
        self.assertEqual(status, 201)
        status, loan = self.request("POST", "/api/loans", {"member_id": member["id"], "book_id": book["id"]})
        self.assertEqual(status, 201)
        loan_id = loan["id"]

        # invalid due date
        status, _ = self.request("PUT", f"/api/loans/{loan_id}", {"due_date": "not-a-date"})
        self.assertEqual(status, 400)

        # extend due date
        new_due = (date.today() + timedelta(days=30)).isoformat()
        status, payload = self.request("PUT", f"/api/loans/{loan_id}", {"due_date": new_due})
        self.assertEqual(status, 200)
        self.assertEqual(payload["due_date"], new_due)

        # return
        status, payload = self.request("POST", f"/api/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(payload["returned_at"])

        # cannot return twice
        status, payload = self.request("POST", f"/api/loans/{loan_id}/return")
        self.assertEqual(status, 409)

        # delete returned loan
        status, payload = self.request("DELETE", f"/api/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["deleted"], loan_id)

        status, _ = self.request("GET", f"/api/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_loans_validation(self):
        status, _ = self.request("POST", "/api/loans", {"member_id": "abc", "book_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/loans", {"member_id": 99999, "book_id": 1})
        self.assertEqual(status, 404)
        status, _ = self.request("POST", "/api/loans", {"member_id": 1, "book_id": 99999})
        self.assertEqual(status, 404)
        status, _ = self.request("POST", "/api/loans", {"member_id": 1, "book_id": 1, "due_date": "2020-01-01"})
        self.assertEqual(status, 400)

    def test_loans_list_filters(self):
        status, _ = self.request("GET", "/api/loans?page=0")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/api/loans?status=bogus")
        self.assertEqual(status, 400)

    def test_method_not_allowed(self):
        status, _ = self.request("PATCH", "/api/books")
        self.assertEqual(status, 405)

    def test_unknown_path(self):
        status, _ = self.request("GET", "/api/nonexistent")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    main()
    unittest.main(argv=[sys.argv[0]] if False else ["unittest"], verbosity=2)
