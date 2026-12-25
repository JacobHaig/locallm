#!/usr/bin/env python3
"""Single-file REST API for a library built on http.server and sqlite3.

Run the file directly to start the server on port 8000.
Run with `python -m unittest` (this file) to execute the test suite.
"""
from __future__ import annotations

import json
import re
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS: int = 3
LOAN_PERIOD_DAYS: int = 14

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER NOT NULL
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
    loan_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT
);
"""


class Database:
    def __init__(self, path: str = ":memory:") -> None:
        self._path = path
        self._lock = threading.Lock()
        conn = self._connect()
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        with self._lock:
            conn = self._connect()
            try:
                return list(conn.execute(sql, params).fetchall())
            finally:
                conn.close()

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> int:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(sql, params)
                conn.commit()
                return cur.lastrowid if cur.lastrowid is not None else cur.rowcount
            finally:
                conn.close()


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


class ValidationError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


def parse_json(body: bytes) -> dict:
    if not body:
        raise ValidationError("Request body is required.")
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationError("Request body must be valid JSON.")
    if not isinstance(data, dict):
        raise ValidationError("JSON body must be an object.")
    return data


def require_str(data: dict, field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"Field '{field}' must be a non-empty string.")
    return value.strip()


def optional_str(data: dict, field: str) -> Optional[str]:
    value = data.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"Field '{field}' must be a string or null.")
    return value.strip() or None


def require_int(data: dict, field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"Field '{field}' must be an integer.")
    return value


def optional_int(data: dict, field: str) -> Optional[int]:
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"Field '{field}' must be an integer or null.")
    return value


def require_year(data: dict) -> int:
    year = require_int(data, "year")
    if year < 0 or year > date.today().year:
        raise ValidationError("Field 'year' must be between 0 and the current year.")
    return year


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_email(data: dict) -> str:
    email = require_str(data, "email")
    if not EMAIL_RE.match(email):
        raise ValidationError("Field 'email' must be a valid email address.")
    return email


def parse_paging(params: dict) -> Tuple[int, int]:
    try:
        page = int(params.get("page", ["1"])[0])
        per_page = int(params.get("per_page", ["20"])[0])
    except ValueError:
        raise ValidationError("Query parameters 'page' and 'per_page' must be integers.")
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 1
    if per_page > 100:
        per_page = 100
    return page, per_page


# ---------------------------------------------------------------------------
# Request handler
# ---------------------------------------------------------------------------


class LibraryHandler(BaseHTTPRequestHandler):
    db: Database  # set on the server instance

    server_version = "LibraryAPI/1.0"

    # -- HTTP plumbing ----------------------------------------------------

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass  # silence logging during tests

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(length) if length > 0 else b""

    # -- Routing ------------------------------------------------------------

    ROUTES: list[Tuple[str, str, str]] = []

    def _route(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        params = parse_qs(parsed.query)
        method = self.command

        segments = [s for s in path.split("/") if s]

        if not segments:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")
            return

        resource = segments[0]
        rest = segments[1:]

        try:
            if resource == "books":
                self._route_books(rest, method, params)
            elif resource == "members":
                self._route_members(rest, method, params)
            elif resource == "loans":
                self._route_loans(rest, method, params)
            else:
                self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")
        except ValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except sqlite3.Error:
            self._send_error_json(
                HTTPStatus.INTERNAL_SERVER_ERROR, "Internal database error."
            )

    def do_GET(self) -> None:  # noqa: N802
        self._route()

    def do_POST(self) -> None:  # noqa: N802
        self._route()

    def do_PUT(self) -> None:  # noqa: N802
        self._route()

    def do_DELETE(self) -> None:  # noqa: N802
        self._route()

    # -- Books --------------------------------------------------------------

    def _route_books(self, rest: list[str], method: str, params: dict) -> None:
        if not rest:
            if method == "GET":
                self._list_books(params)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            return

        book_id = self._parse_id(rest[0])
        if book_id is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")
            return

        if len(rest) == 1:
            if method == "GET":
                self._get_book(book_id)
            elif method == "PUT":
                self._update_book(book_id)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            return

        if len(rest) == 2 and rest[1] == "loans" and method == "GET":
            self._list_book_loans(book_id)
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")

    def _parse_id(self, segment: str) -> Optional[int]:
        if segment.isdigit():
            return int(segment)
        return None

    def _list_books(self, params: dict) -> None:
        page, per_page = parse_paging(params)
        search = params.get("q", [""])[0].strip()
        where = ""
        args: list[Any] = []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            like = f"%{search}%"
            args = [like, like]

        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM books {where}", tuple(args)
        )[0]["c"]

        offset = (page - 1) * per_page
        rows = self.db.query(
            f"SELECT id, title, author, year FROM books {where} "
            "ORDER BY id LIMIT ? OFFSET ?",
            tuple(args) + (per_page, offset),
        )
        self._send_json(
            HTTPStatus.OK,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def _get_book(self, book_id: int) -> None:
        rows = self.db.query(
            "SELECT id, title, author, year FROM books WHERE id = ?", (book_id,)
        )
        if not rows:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Book not found.")
            return
        self._send_json(HTTPStatus.OK, dict(rows[0]))

    def _create_book(self) -> None:
        data = parse_json(self._read_body())
        title = require_str(data, "title")
        author = require_str(data, "author")
        year = require_year(data)
        book_id = self.db.execute(
            "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
            (title, author, year),
        )
        book = self.db.query(
            "SELECT id, title, author, year FROM books WHERE id = ?", (book_id,)
        )[0]
        self._send_json(HTTPStatus.CREATED, dict(book))

    def _update_book(self, book_id: int) -> None:
        if not self.db.query("SELECT id FROM books WHERE id = ?", (book_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Book not found.")
            return
        data = parse_json(self._read_body())
        title = data.get("title")
        author = data.get("author")
        year = data.get("year")
        if title is None and author is None and year is None:
            raise ValidationError(
                "At least one of 'title', 'author' or 'year' must be provided."
            )
        if title is not None and not (isinstance(title, str) and title.strip()):
            raise ValidationError("Field 'title' must be a non-empty string.")
        if author is not None and not (isinstance(author, str) and author.strip()):
            raise ValidationError("Field 'author' must be a non-empty string.")
        if year is not None:
            year = require_year(data)
        if title is not None:
            self.db.execute("UPDATE books SET title = ? WHERE id = ?", (title.strip(), book_id))
        if author is not None:
            self.db.execute("UPDATE books SET author = ? WHERE id = ?", (author.strip(), book_id))
        if year is not None:
            self.db.execute("UPDATE books SET year = ? WHERE id = ?", (year, book_id))
        book = self.db.query(
            "SELECT id, title, author, year FROM books WHERE id = ?", (book_id,)
        )[0]
        self._send_json(HTTPStatus.OK, dict(book))

    def _delete_book(self, book_id: int) -> None:
        if not self.db.query("SELECT id FROM books WHERE id = ?", (book_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Book not found.")
            return
        open_loan = self.db.query(
            "SELECT id FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)
        )
        if open_loan:
            self._send_error_json(
                HTTPStatus.CONFLICT, "Book cannot be deleted while it is on loan."
            )
            return
        self.db.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
        self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self._send_json(HTTPStatus.NO_CONTENT, {})

    def _list_book_loans(self, book_id: int) -> None:
        if not self.db.query("SELECT id FROM books WHERE id = ?", (book_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Book not found.")
            return
        rows = self.db.query(
            "SELECT l.id, l.book_id, l.member_id, l.loan_date, l.due_date, l.return_date "
            "FROM loans l WHERE l.book_id = ? ORDER BY l.id",
            (book_id,),
        )
        self._send_json(HTTPStatus.OK, {"items": [dict(r) for r in rows]})

    # -- Members --------------------------------------------------------------

    def _route_members(self, rest: list[str], method: str, params: dict) -> None:
        if not rest:
            if method == "GET":
                self._list_members(params)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            return

        member_id = self._parse_id(rest[0])
        if member_id is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")
            return

        if len(rest) == 1:
            if method == "GET":
                self._get_member(member_id)
            elif method == "PUT":
                self._update_member(member_id)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            return

        if len(rest) == 2 and rest[1] == "loans" and method == "GET":
            self._list_member_loans(member_id)
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")

    def _list_members(self, params: dict) -> None:
        page, per_page = parse_paging(params)
        search = params.get("q", [""])[0].strip()
        where = ""
        args: list[Any] = []
        if search:
            where = "WHERE name LIKE ? OR email LIKE ?"
            like = f"%{search}%"
            args = [like, like]

        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM members {where}", tuple(args)
        )[0]["c"]

        offset = (page - 1) * per_page
        rows = self.db.query(
            f"SELECT id, name, email FROM members {where} "
            "ORDER BY id LIMIT ? OFFSET ?",
            tuple(args) + (per_page, offset),
        )
        self._send_json(
            HTTPStatus.OK,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def _get_member(self, member_id: int) -> None:
        rows = self.db.query(
            "SELECT id, name, email FROM members WHERE id = ?", (member_id,)
        )
        if not rows:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Member not found.")
            return
        self._send_json(HTTPStatus.OK, dict(rows[0]))

    def _create_member(self) -> None:
        data = parse_json(self._read_body())
        name = require_str(data, "name")
        email = require_email(data)
        try:
            member_id = self.db.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
            )
        except sqlite3.IntegrityError:
            self._send_error_json(HTTPStatus.CONFLICT, "Email already registered.")
            return
        member = self.db.query(
            "SELECT id, name, email FROM members WHERE id = ?", (member_id,)
        )[0]
        self._send_json(HTTPStatus.CREATED, dict(member))

    def _update_member(self, member_id: int) -> None:
        if not self.db.query("SELECT id FROM members WHERE id = ?", (member_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Member not found.")
            return
        data = parse_json(self._read_body())
        name = data.get("name")
        email = data.get("email")
        if name is None and email is None:
            raise ValidationError("At least one of 'name' or 'email' must be provided.")
        if name is not None and not (isinstance(name, str) and name.strip()):
            raise ValidationError("Field 'name' must be a non-empty string.")
        if email is not None:
            email = require_email(data)
        if name is not None:
            self.db.execute("UPDATE members SET name = ? WHERE id = ?", (name.strip(), member_id))
        if email is not None:
            try:
                self.db.execute(
                    "UPDATE members SET email = ? WHERE id = ?", (email, member_id)
                )
            except sqlite3.IntegrityError:
                self._send_error_json(HTTPStatus.CONFLICT, "Email already registered.")
                return
        member = self.db.query(
            "SELECT id, name, email FROM members WHERE id = ?", (member_id,)
        )[0]
        self._send_json(HTTPStatus.OK, dict(member))

    def _delete_member(self, member_id: int) -> None:
        if not self.db.query("SELECT id FROM members WHERE id = ?", (member_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Member not found.")
            return
        open_loan = self.db.query(
            "SELECT id FROM loans WHERE member_id = ? AND return_date IS NULL",
            (member_id,),
        )
        if open_loan:
            self._send_error_json(
                HTTPStatus.CONFLICT,
                "Member cannot be deleted while they have open loans.",
            )
            return
        self.db.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
        self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self._send_json(HTTPStatus.NO_CONTENT, {})

    def _list_member_loans(self, member_id: int) -> None:
        if not self.db.query("SELECT id FROM members WHERE id = ?", (member_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Member not found.")
            return
        rows = self.db.query(
            "SELECT l.id, l.book_id, l.member_id, l.loan_date, l.due_date, l.return_date "
            "FROM loans l WHERE l.member_id = ? ORDER BY l.id",
            (member_id,),
        )
        self._send_json(HTTPStatus.OK, {"items": [dict(r) for r in rows]})

    # -- Loans -----------------------------------------------------------------

    def _route_loans(self, rest: list[str], method: str, params: dict) -> None:
        if not rest:
            if method == "GET":
                self._list_loans(params)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            return

        loan_id = self._parse_id(rest[0])
        if loan_id is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")
            return

        if len(rest) == 1 and method == "GET":
            self._get_loan(loan_id)
            return

        if len(rest) == 2 and rest[1] == "return" and method == "POST":
            self._return_loan(loan_id)
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown endpoint.")

    def _list_loans(self, params: dict) -> None:
        page, per_page = parse_paging(params)
        open_only = params.get("open", ["0"])[0] in ("1", "true", "True")
        member_id = params.get("member_id", [None])[0]
        where_parts: list[str] = []
        args: list[Any] = []
        if open_only:
            where_parts.append("return_date IS NULL")
        if member_id is not None:
            if not member_id.isdigit():
                raise ValidationError("Query parameter 'member_id' must be an integer.")
            where_parts.append("member_id = ?")
            args.append(int(member_id))
        where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

        total = self.db.query(
            f"SELECT COUNT(*) AS c FROM loans {where}", tuple(args)
        )[0]["c"]

        offset = (page - 1) * per_page
        rows = self.db.query(
            f"SELECT id, book_id, member_id, loan_date, due_date, return_date "
            f"FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
            tuple(args) + (per_page, offset),
        )
        self._send_json(
            HTTPStatus.OK,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            },
        )

    def _get_loan(self, loan_id: int) -> None:
        rows = self.db.query(
            "SELECT id, book_id, member_id, loan_date, due_date, return_date "
            "FROM loans WHERE id = ?",
            (loan_id,),
        )
        if not rows:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Loan not found.")
            return
        self._send_json(HTTPStatus.OK, dict(rows[0]))

    def _create_loan(self) -> None:
        data = parse_json(self._read_body())
        book_id = require_int(data, "book_id")
        member_id = require_int(data, "member_id")

        if not self.db.query("SELECT id FROM books WHERE id = ?", (book_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Book not found.")
            return
        if not self.db.query("SELECT id FROM members WHERE id = ?", (member_id,)):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Member not found.")
            return

        already_out = self.db.query(
            "SELECT id FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)
        )
        if already_out:
            self._send_error_json(
                HTTPStatus.CONFLICT, "Book is already on loan and unavailable."
            )
            return

        open_count = self.db.query(
            "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND return_date IS NULL",
            (member_id,),
        )[0]["c"]
        if open_count >= MAX_OPEN_LOANS:
            self._send_error_json(
                HTTPStatus.FORBIDDEN,
                f"Member already has {MAX_OPEN_LOANS} open loans.",
            )
            return

        today = date.today()
        loan_date = today.isoformat()
        due_date = (today + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()
        loan_id = self.db.execute(
            "INSERT INTO loans (book_id, member_id, loan_date, due_date) "
            "VALUES (?, ?, ?, ?)",
            (book_id, member_id, loan_date, due_date),
        )
        loan = self.db.query(
            "SELECT id, book_id, member_id, loan_date, due_date, return_date "
            "FROM loans WHERE id = ?",
            (loan_id,),
        )[0]
        self._send_json(HTTPStatus.CREATED, dict(loan))

    def _return_loan(self, loan_id: int) -> None:
        rows = self.db.query(
            "SELECT id, return_date FROM loans WHERE id = ?", (loan_id,)
        )
        if not rows:
            self._send_error_json(HTTPStatus.NOT_FOUND, "Loan not found.")
            return
        if rows[0]["return_date"] is not None:
            self._send_error_json(
                HTTPStatus.CONFLICT, "Loan has already been returned."
            )
            return
        today = date.today().isoformat()
        self.db.execute(
            "UPDATE loans SET return_date = ? WHERE id = ?", (today, loan_id)
        )
        loan = self.db.query(
            "SELECT id, book_id, member_id, loan_date, due_date, return_date "
            "FROM loans WHERE id = ?",
            (loan_id,),
        )[0]
        self._send_json(HTTPStatus.OK, dict(loan))


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------


def create_server(db_path: str = ":memory:") -> ThreadingHTTPServer:
    db = Database(db_path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)  # type: ignore[arg-type]
    server.db = db  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def main() -> None:
    server = create_server("library.db")
    host, port = server.server_address[:2]
    print(f"Library API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class LibraryAPITestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        self.db: Database = self.server.db  # type: ignore[attr-defined]
        self.db.execute("DELETE FROM loans")
        self.db.execute("DELETE FROM books")
        self.db.execute("DELETE FROM members")
        self.db.execute("DELETE FROM sqlite_sequence WHERE name IN ('books','members','loans')")

    # -- helpers -----------------------------------------------------------

    def _request(
        self, method: str, path: str, body: Optional[dict] = None
    ) -> Tuple[int, Any]:
        import urllib.request
        import urllib.error

        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                payload = json.loads(raw.decode("utf-8")) if raw else {}
                return resp.status, payload
        except urllib.error.HTTPError as err:
            raw = err.read()
            payload = json.loads(raw.decode("utf-8")) if raw else {}
            return err.code, payload

    def _make_book(self, title: str = "Book", author: str = "Author", year: int = 2000) -> int:
        status, book = self._request(
            "POST", "/books", {"title": title, "author": author, "year": year}
        )
        self.assertEqual(status, 201)
        return book["id"]

    def _make_member(self, name: str = "Alice", email: Optional[str] = None) -> int:
        email = email or f"{name.lower()}@example.com"
        status, member = self._request(
            "POST", "/members", {"name": name, "email": email}
        )
        self.assertEqual(status, 201)
        return member["id"]

    # -- books ---------------------------------------------------------------

    def test_books_crud_and_list(self) -> None:
        book_id = self._make_book("Dune", "Herbert", 1965)

        status, book = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(book["title"], "Dune")

        status, page = self._request("GET", "/books?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(page["total"], 1)
        self.assertEqual(len(page["items"]), 1)

        status, updated = self._request(
            "PUT", f"/books/{book_id}", {"title": "Dune (revised)"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Dune (revised)")

        status, deleted = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_books_search(self) -> None:
        self._make_book("Snow Crash", "Stephenson", 1992)
        self._make_book("Neuromancer", "Gibson", 1984)
        self._make_book("Pattern Recognition", "Stephenson", 2001)

        status, result = self._request("GET", "/books?q=stephenson")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 2)

        status, result = self._request("GET", "/books?q=neuromancer")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)

    def test_books_validation(self) -> None:
        status, body = self._request("POST", "/books", {"title": "", "author": "X", "year": 2000})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

        status, body = self._request(
            "POST", "/books", {"title": "X", "author": "X", "year": -5}
        )
        self.assertEqual(status, 400)

        status, body = self._request("POST", "/books", {})
        self.assertEqual(status, 400)

    def test_book_not_found_and_method_not_allowed(self) -> None:
        status, body = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, body = self._request("PUT", "/books/1")
        self.assertEqual(status, 404)
        status, body = self._request("POST", "/books/1/unknown")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book_id = self._make_book()
        member_id = self._make_member()
        status, _ = self._request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        self.assertEqual(status, 201)
        status, body = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 409)

    # -- members ---------------------------------------------------------------

    def test_members_crud(self) -> None:
        member_id = self._make_member("Bob", "bob@example.com")

        status, member = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(member["email"], "bob@example.com")

        status, page = self._request("GET", "/members?page=1&per_page=5")
        self.assertEqual(status, 200)
        self.assertEqual(page["total"], 1)

        status, updated = self._request(
            "PUT", f"/members/{member_id}", {"name": "Bobby"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Bobby")

        status, _ = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)

    def test_member_duplicate_email(self) -> None:
        self._make_member("Carl", "carl@example.com")
        status, body = self._request(
            "POST", "/members", {"name": "Carl2", "email": "carl@example.com"}
        )
        self.assertEqual(status, 409)

    def test_member_validation(self) -> None:
        status, body = self._request("POST", "/members", {"name": "X", "email": "notanemail"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/members", {"email": "a@b.co"})
        self.assertEqual(status, 400)

    def test_delete_member_with_open_loan_conflict(self) -> None:
        book_id = self._make_book()
        member_id = self._make_member()
        self._request("POST", "/loans", {"book_id": book_id, "member_id": member_id})
        status, body = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 409)

    # -- loans ---------------------------------------------------------------

    def test_loan_borrow_and_return(self) -> None:
        book_id = self._make_book()
        member_id = self._make_member()

        status, loan = self._request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        self.assertEqual(status, 201)
        self.assertIsNone(loan["return_date"])
        self.assertIn("due_date", loan)

        loan_id = loan["id"]
        status, fetched = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["book_id"], book_id)

        status, returned = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned["return_date"])

        status, body = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)

    def test_loan_limit_three(self) -> None:
        member_id = self._make_member()
        book_ids = [self._make_book(f"B{i}") for i in range(4)]
        for book_id in book_ids[:3]:
            status, _ = self._request(
                "POST", "/loans", {"book_id": book_id, "member_id": member_id}
            )
            self.assertEqual(status, 201)
        status, body = self._request(
            "POST", "/loans", {"book_id": book_ids[3], "member_id": member_id}
        )
        self.assertEqual(status, 403)

    def test_loan_book_unavailable(self) -> None:
        member_id = self._make_member()
        book_id = self._make_book()
        self._request("POST", "/loans", {"book_id": book_id, "member_id": member_id})
        status, body = self._request(
            "POST", "/loans", {"book_id": book_id, "member_id": member_id}
        )
        self.assertEqual(status, 409)

    def test_loan_not_found(self) -> None:
        status, body = self._request("GET", "/loans/999999")
        self.assertEqual(status, 404)
        status, body = self._request("POST", "/loans/999999/return")
        self.assertEqual(status, 404)

    def test_loan_validation(self) -> None:
        status, body = self._request("POST", "/loans", {"book_id": "x", "member_id": 1})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/loans", {"book_id": 999, "member_id": 1})
        self.assertEqual(status, 404)

    def test_loans_list_with_filters_and_subresources(self) -> None:
        book_id = self._make_book()
        member_id = self._make_member()
        self._request("POST", "/loans", {"book_id": book_id, "member_id": member_id})

        status, result = self._request("GET", "/loans?open=1")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)

        status, result = self._request("GET", f"/members/{member_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"] if "total" in result else len(result["items"]), 1)

        status, result = self._request("GET", f"/books/{book_id}/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 1)

        status, result = self._request("GET", f"/loans?member_id={member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)

    # -- misc ------------------------------------------------------------------

    def test_unknown_endpoint_and_bad_json(self) -> None:
        import urllib.request
        import urllib.error

        status, body = self._request("GET", "/nothing")
        self.assertEqual(status, 404)

        req = urllib.request.Request(
            self.base + "/books", data=b"{not json", method="POST"
        )
        try:
            urllib.request.urlopen(req)
            self.fail("expected HTTPError")
        except urllib.error.HTTPError as err:
            self.assertEqual(err.code, 400)


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]], exit=False)
    else:
        main()
