"""Single-file REST API for a library (books, members, loans).

Uses only the Python standard library (http.server + sqlite3).

Endpoints
---------
GET    /books                list books (paging, optional title/author filters)
POST   /books                create a book
GET    /books/<id>           read a book
PUT    /books/<id>           update a book
DELETE /books/<id>           delete a book
GET    /members              list members (paging)
POST   /members              create a member
GET    /members/<id>         read a member
PUT    /members/<id>         update a member
DELETE /members/<id>         delete a member
GET    /loans                list loans (paging, filters: member_id, book_id, open)
POST   /loans                borrow a book (max 3 open loans per member)
GET    /loans/<id>           read a loan
PUT    /loans/<id>           update a loan (extend due date)
PUT    /loans/<id>/return    return a book
DELETE /loans/<id>           delete a loan record
GET    /search               search books by title and/or author (paging)

Run the server:      python library_api.py
Run the tests:       python library_api.py --test
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

MAX_OPEN_LOANS: int = 3
LOAN_PERIOD_DAYS: int = 14
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS books (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    title  TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn   TEXT
);
CREATE TABLE IF NOT EXISTS members (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES books(id),
    member_id   INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    returned_at TEXT
);
"""


class ApiError(Exception):
    """Raised inside handlers to produce a JSON error response."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def parse_iso_date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise ApiError(400, f"'{field}' must be a date string (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, f"'{field}' must be a valid ISO date (YYYY-MM-DD)")


def parse_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(400, f"'{field}' must be an integer")
    return value


BOOK_LIST_RE = re.compile(r"^/books/?$")
BOOK_ID_RE = re.compile(r"^/books/(\d+)/?$")
MEMBER_LIST_RE = re.compile(r"^/members/?$")
MEMBER_ID_RE = re.compile(r"^/members/(\d+)/?$")
LOAN_LIST_RE = re.compile(r"^/loans/?$")
LOAN_ID_RE = re.compile(r"^/loans/(\d+)/?$")
LOAN_RETURN_RE = re.compile(r"^/loans/(\d+)/return/?$")
SEARCH_RE = re.compile(r"^/search/?$")


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"

    # -- plumbing ---------------------------------------------------------

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass  # keep test output quiet

    @property
    def db_path(self) -> str:
        return self.server.db_path  # type: ignore[attr-defined]

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> Dict[str, Any]:
        length = self.headers.get("Content-Length")
        if length is None:
            raise ApiError(400, "request body is required")
        raw = self.rfile.read(int(length))
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "request body must be valid JSON")
        if not isinstance(data, dict):
            raise ApiError(400, "request body must be a JSON object")
        return data

    # -- paging / search helpers -------------------------------------------

    def _pagination(self, query: Dict[str, List[str]]) -> Tuple[int, int]:
        def bounded(name: str, default: int, low: int, high: int) -> int:
            raw = query.get(name)
            if not raw:
                return default
            try:
                value = int(raw[0])
            except ValueError:
                raise ApiError(400, f"'{name}' must be an integer")
            if not low <= value <= high:
                raise ApiError(400, f"'{name}' must be between {low} and {high}")
            return value

        return (
            bounded("page", 1, 1, 10**9),
            bounded("page_size", DEFAULT_PAGE_SIZE, 1, MAX_PAGE_SIZE),
        )

    def _paginate(
        self,
        conn: sqlite3.Connection,
        base_sql: str,
        params: List[Any],
        query: Dict[str, List[str]],
    ) -> Dict[str, Any]:
        page, page_size = self._pagination(query)
        total: int = conn.execute(
            f"SELECT COUNT(*) FROM ({base_sql})", params
        ).fetchone()[0]
        rows = conn.execute(
            f"{base_sql} ORDER BY id LIMIT ? OFFSET ?",
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
        return {
            "items": [dict(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    # -- validation ---------------------------------------------------------

    def _validate_book(self, data: Dict[str, Any]) -> Dict[str, Any]:
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip():
            raise ApiError(400, "'title' must be a non-empty string")
        if not isinstance(author, str) or not author.strip():
            raise ApiError(400, "'author' must be a non-empty string")
        isbn = data.get("isbn")
        if isbn is not None and not isinstance(isbn, str):
            raise ApiError(400, "'isbn' must be a string or null")
        return {"title": title.strip(), "author": author.strip(), "isbn": isbn}

    def _validate_member(self, data: Dict[str, Any]) -> Dict[str, Any]:
        name = data.get("name")
        email = data.get("email")
        if not isinstance(name, str) or not name.strip():
            raise ApiError(400, "'name' must be a non-empty string")
        if not isinstance(email, str) or not EMAIL_RE.match(email):
            raise ApiError(400, "'email' must be a valid email address")
        return {"name": name.strip(), "email": email.strip()}

    # -- books ---------------------------------------------------------------

    def _get_book(self, book_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, f"book {book_id} not found")
        return dict(row)

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        where, params = [], []
        title = (query.get("title") or [""])[0]
        author = (query.get("author") or [""])[0]
        if title:
            where.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            where.append("author LIKE ?")
            params.append(f"%{author}%")
        sql = "SELECT * FROM books"
        if where:
            sql += " WHERE " + " AND ".join(where)
        self._send_json(200, self._paginate(conn_result(self._connect, sql, params), sql, params, query))

    def _create_book(self) -> None:
        data = self._read_body()
        book = self._validate_book(data)
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                (book["title"], book["author"], book["isbn"]),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM books WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        self._send_json(201, dict(row))

    def _update_book(self, book_id: int) -> None:
        existing = self._get_book(book_id)
        data = self._read_body()
        updated = dict(existing)
        if "title" in data or "author" in data:
            validated = self._validate_book({**existing, **{k: data[k] for k in ("title", "author") if k in data}})
            updated.update(validated)
        if "isbn" in data:
            if data["isbn"] is not None and not isinstance(data["isbn"], str):
                raise ApiError(400, "'isbn' must be a string or null")
            updated["isbn"] = data["isbn"]
        with self._connect() as conn:
            conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ? WHERE id = ?",
                (updated["title"], updated["author"], updated["isbn"], book_id),
            )
            conn.commit()
        self._send_json(200, self._get_book(book_id))

    def _delete_book(self, book_id: int) -> None:
        self._get_book(book_id)
        with self._connect() as conn:
            open_loan = conn.execute(
                "SELECT 1 FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()
            if open_loan:
                raise ApiError(409, "book has an open loan")
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        self._send_json(200, {"deleted": True, "id": book_id})

    # -- members --------------------------------------------------------------

    def _get_member(self, member_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, f"member {member_id} not found")
        return dict(row)

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        sql = "SELECT * FROM members"
        self._send_json(200, self._paginate(self._connect(), sql, [], query))

    def _create_member(self) -> None:
        data = self._read_body()
        member = self._validate_member(data)
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    "INSERT INTO members (name, email) VALUES (?, ?)",
                    (member["name"], member["email"]),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT * FROM members WHERE id = ?", (cur.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError:
            raise ApiError(400, "email already exists")
        self._send_json(201, dict(row))

    def _update_member(self, member_id: int) -> None:
        existing = self._get_member(member_id)
        data = self._read_body()
        merged = {**existing, **{k: data[k] for k in ("name", "email") if k in data}}
        member = self._validate_member(merged)
        try:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE members SET name = ?, email = ? WHERE id = ?",
                    (member["name"], member["email"], member_id),
                )
                conn.commit()
        except sqlite3.IntegrityError:
            raise ApiError(400, "email already exists")
        self._send_json(200, self._get_member(member_id))

    def _delete_member(self, member_id: int) -> None:
        self._get_member(member_id)
        with self._connect() as conn:
            open_loan = conn.execute(
                "SELECT 1 FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()
            if open_loan:
                raise ApiError(409, "member has an open loan")
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
        self._send_json(200, {"deleted": True, "id": member_id})

    # -- loans ------------------------------------------------------------------

    LOAN_SELECT = (
        "SELECT loans.*, books.title AS book_title, books.author AS book_author, "
        "members.name AS member_name "
        "FROM loans "
        "JOIN books ON books.id = loans.book_id "
        "JOIN members ON members.id = loans.member_id"
    )

    def _get_loan(self, loan_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                f"{self.LOAN_SELECT} WHERE loans.id = ?", (loan_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, f"loan {loan_id} not found")
        return dict(row)

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        where, params = [], []
        for field in ("member_id", "book_id"):
            raw = (query.get(field) or [""])[0]
            if raw:
                try:
                    value = int(raw)
                except ValueError:
                    raise ApiError(400, f"'{field}' must be an integer")
                where.append(f"loans.{field} = ?")
                params.append(value)
        if (query.get("open") or [""])[0] == "true":
            where.append("loans.returned_at IS NULL")
        sql = self.LOAN_SELECT
        if where:
            sql += " WHERE " + " AND ".join(where)
        self._send_json(200, self._paginate(self._connect(), sql, params, query))

    def _borrow(self) -> None:
        data = self._read_body()
        book_id = parse_int(data.get("book_id"), "book_id")
        member_id = parse_int(data.get("member_id"), "member_id")
        due = date.today() + timedelta(days=LOAN_PERIOD_DAYS)
        if "due_date" in data:
            due = parse_iso_date(data["due_date"], "due_date")
        with self._connect() as conn:
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise ApiError(404, f"book {book_id} not found")
            member = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if member is None:
                raise ApiError(404, f"member {member_id} not found")
            already = conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()
            if already:
                raise ApiError(409, "book is already on loan")
            open_count: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_count >= MAX_OPEN_LOANS:
                raise ApiError(
                    409,
                    f"member already has {MAX_OPEN_LOANS} open loans",
                )
            cur = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date) "
                "VALUES (?, ?, ?, ?)",
                (book_id, member_id, now_iso(), due.isoformat()),
            )
            conn.commit()
            loan_id = cur.lastrowid
        self._send_json(201, self._get_loan(int(loan_id)))

    def _update_loan(self, loan_id: int) -> None:
        loan = self._get_loan(loan_id)
        if loan["returned_at"] is not None:
            raise ApiError(409, "loan is already returned")
        data = self._read_body()
        if "due_date" not in data:
            raise ApiError(400, "'due_date' is required")
        due = parse_iso_date(data["due_date"], "due_date")
        with self._connect() as conn:
            conn.execute(
                "UPDATE loans SET due_date = ? WHERE id = ?",
                (due.isoformat(), loan_id),
            )
            conn.commit()
        self._send_json(200, self._get_loan(loan_id))

    def _return_loan(self, loan_id: int) -> None:
        loan = self._get_loan(loan_id)
        if loan["returned_at"] is not None:
            raise ApiError(409, "loan is already returned")
        with self._connect() as conn:
            conn.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?",
                (now_iso(), loan_id),
            )
            conn.commit()
        self._send_json(200, self._get_loan(loan_id))

    def _delete_loan(self, loan_id: int) -> None:
        self._get_loan(loan_id)
        with self._connect() as conn:
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
        self._send_json(200, {"deleted": True, "id": loan_id})

    # -- search -----------------------------------------------------------------

    def _search(self, query: Dict[str, List[str]]) -> None:
        title = (query.get("title") or [""])[0]
        author = (query.get("author") or [""])[0]
        if not title and not author:
            raise ApiError(400, "at least one of 'title' or 'author' is required")
        where, params = [], []
        if title:
            where.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            where.append("author LIKE ?")
            params.append(f"%{author}%")
        sql = "SELECT * FROM books WHERE " + " AND ".join(where)
        self._send_json(200, self._paginate(self._connect(), sql, params, query))

    # -- dispatch -------------------------------------------------------------------

    def _dispatch(self, method: str) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path, query = parsed.path, urllib.parse.parse_qs(parsed.query)
        try:
            if method == "GET":
                self._dispatch_get(path, query)
            elif method == "POST":
                self._dispatch_post(path)
            elif method == "PUT":
                self._dispatch_put(path)
            elif method == "DELETE":
                self._dispatch_delete(path)
            else:
                raise ApiError(405, f"method {method} not allowed")
        except ApiError as exc:
            self._send_json(exc.status, {"error": exc.message})

    def _dispatch_get(self, path: str, query: Dict[str, List[str]]) -> None:
        if BOOK_LIST_RE.fullmatch(path):
            self._list_books(query)
        elif (m := BOOK_ID_RE.fullmatch(path)):
            self._send_json(200, self._get_book(int(m.group(1))))
        elif MEMBER_LIST_RE.fullmatch(path):
            self._list_members(query)
        elif (m := MEMBER_ID_RE.fullmatch(path)):
            self._send_json(200, self._get_member(int(m.group(1))))
        elif LOAN_LIST_RE.fullmatch(path):
            self._list_loans(query)
        elif (m := LOAN_ID_RE.fullmatch(path)):
            self._send_json(200, self._get_loan(int(m.group(1))))
        elif SEARCH_RE.fullmatch(path):
            self._search(query)
        else:
            raise ApiError(404, "resource not found")

    def _dispatch_post(self, path: str) -> None:
        if path in ("/books", "/books/"):
            self._create_book()
        elif path in ("/members", "/members/"):
            self._create_member()
        elif path in ("/loans", "/loans/"):
            self._borrow()
        else:
            raise ApiError(404, "resource not found")

    def _dispatch_put(self, path: str) -> None:
        if (m := BOOK_ID_RE.fullmatch(path)):
            self._update_book(int(m.group(1)))
        elif (m := MEMBER_ID_RE.fullmatch(path)):
            self._update_member(int(m.group(1)))
        elif (m := LOAN_RETURN_RE.fullmatch(path)):
            self._return_loan(int(m.group(1)))
        elif (m := LOAN_ID_RE.fullmatch(path)):
            self._update_loan(int(m.group(1)))
        else:
            raise ApiError(404, "resource not found")

    def _dispatch_delete(self, path: str) -> None:
        if (m := BOOK_ID_RE.fullmatch(path)):
            self._delete_book(int(m.group(1)))
        elif (m := MEMBER_ID_RE.fullmatch(path)):
            self._delete_member(int(m.group(1)))
        elif (m := LOAN_ID_RE.fullmatch(path)):
            self._delete_loan(int(m.group(1)))
        else:
            raise ApiError(404, "resource not found")

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")


def conn_result(
    conn: sqlite3.Connection, sql: str, params: List[Any]
) -> sqlite3.Connection:
    # Helper kept for symmetry: _paginate only uses the connection handle,
    # queries are executed inside it.
    return conn


def create_server(db_path: str, port: int = 0) -> ThreadingHTTPServer:
    init_db(db_path)
    server = ThreadingHTTPServer(("127.0.0.1", port), LibraryHandler)
    server.db_path = db_path  # type: ignore[attr-defined]
    return server


def main() -> None:
    server = create_server("library.db", 8000)
    print("Library API serving on http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


class LibraryAPITests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.server = create_server(self.db_path, 0)
        self.port: int = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )
        self.thread.start()
        self.addCleanup(self._cleanup)

    def _cleanup(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def _request(
        self, method: str, path: str, body: Optional[Dict[str, Any]] = None
    ) -> Tuple[int, Dict[str, Any]]:
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                payload = resp.read()
                return resp.status, json.loads(payload) if payload else {}
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            return exc.code, json.loads(payload) if payload else {}

    # helpers ---------------------------------------------------------------

    def _create_book(self, title: str = "Book", author: str = "Author") -> Dict[str, Any]:
        status, data = self._request(
            "POST", "/books", {"title": title, "author": author}
        )
        self.assertEqual(status, 201)
        return data

    def _create_member(self, name: str = "Ann", email: Optional[str] = None) -> Dict[str, Any]:
        status, data = self._request(
            "POST",
            "/members",
            {"name": name, "email": email or f"{name.lower()}@example.com"},
        )
        self.assertEqual(status, 201)
        return data

    # tests ------------------------------------------------------------------

    def test_book_crud_flow(self) -> None:
        status, data = self._request(
            "POST",
            "/books",
            {"title": "Dune", "author": "Herbert", "isbn": "978-0441013593"},
        )
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Dune")
        book_id = data["id"]

        status, data = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["author"], "Herbert")

        status, data = self._request(
            "PUT", f"/books/{book_id}", {"title": "Dune (rev)", "author": "Herbert"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Dune (rev)")

        status, data = self._request("GET", "/books")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(len(data["items"]), 1)

        status, data = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertTrue(data["deleted"])

        status, data = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_book_validation_errors(self) -> None:
        status, data = self._request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("title", data["error"])

        status, data = self._request("POST", "/books", {"title": " ", "author": "X"})
        self.assertEqual(status, 400)

        status, data = self._request("POST", "/books", {"title": "T", "author": 5})
        self.assertEqual(status, 400)

        status, data = self._request("POST", "/books", {"title": "T", "author": "A", "isbn": 42})
        self.assertEqual(status, 400)

    def test_invalid_json_body(self) -> None:
        url = f"http://127.0.0.1:{self.port}/books"
        req = urllib.request.Request(
            url, data=b"{not json", method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)

    def test_member_crud_flow(self) -> None:
        member = self._create_member("Bob", "bob@example.com")
        self.assertEqual(member["email"], "bob@example.com")
        member_id = member["id"]

        status, data = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Bob")

        status, data = self._request(
            "PUT", f"/members/{member_id}", {"name": "Bobby", "email": "bobby@example.com"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Bobby")

        status, data = self._request("GET", "/members")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

        status, data = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_duplicate_email(self) -> None:
        self._create_member("Bob", "bob@example.com")
        status, data = self._request(
            "POST", "/members", {"name": "Other", "email": "bob@example.com"}
        )
        self.assertEqual(status, 400)
        self.assertIn("email", data["error"])

    def test_member_validation(self) -> None:
        status, data = self._request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/members", {"name": "A", "email": "not-an-email"})
        self.assertEqual(status, 400)

    def test_pagination(self) -> None:
        for i in range(5):
            self._create_book(f"Book {i}", "Author")
        status, data = self._request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 5)
        self.assertEqual(len(data["items"]), 2)
        status, data = self._request("GET", "/books?page=3&page_size=2")
        self.assertEqual(len(data["items"]), 1)
        status, data = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400)

    def test_search_by_title_and_author(self) -> None:
        self._create_book("Python Cookbook", "Beazley")
        self._create_book("Python Basics", "Smith")
        self._create_book("Java Guide", "Smith")

        status, data = self._request("GET", "/search?title=python")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)

        status, data = self._request("GET", "/search?author=smith")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)

        status, data = self._request("GET", "/search?title=python&author=beazley")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "Python Cookbook")

        status, data = self._request("GET", "/search")
        self.assertEqual(status, 400)

    def test_loan_borrow_and_return(self) -> None:
        book = self._create_book("Dune", "Herbert")
        member = self._create_member("Ann")
        expected_due = (date.today() + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()

        status, loan = self._request(
            "POST",
            "/loans",
            {"book_id": book["id"], "member_id": member["id"]},
        )
        self.assertEqual(status, 201)
        self.assertEqual(loan["due_date"], expected_due)
        self.assertIsNone(loan["returned_at"])
        self.assertEqual(loan["book_title"], "Dune")
        self.assertEqual(loan["member_name"], "Ann")
        loan_id = loan["id"]

        status, loan = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(loan["id"], loan_id)

        status, loans = self._request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(loans["total"], 1)

        status, loans = self._request("GET", "/loans?open=true")
        self.assertEqual(loans["total"], 1)

        status, loan = self._request("PUT", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(loan["returned_at"])

        status, loans = self._request("GET", "/loans?open=true")
        self.assertEqual(loans["total"], 0)

    def test_loan_limit_three_open(self) -> None:
        member = self._create_member("Ann")
        books = [self._create_book(f"B{i}", "A") for i in range(4)]
        for i in range(3):
            status, _ = self._request(
                "POST",
                "/loans",
                {"book_id": books[i]["id"], "member_id": member["id"]},
            )
            self.assertEqual(status, 201)
        status, data = self._request(
            "POST",
            "/loans",
            {"book_id": books[3]["id"], "member_id": member["id"]},
        )
        self.assertEqual(status, 409)
        self.assertIn("open loans", data["error"])

    def test_book_already_on_loan(self) -> None:
        book = self._create_book("Dune", "Herbert")
        m1 = self._create_member("Ann", "ann@example.com")
        m2 = self._create_member("Bob", "bob@example.com")
        status, _ = self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": m1["id"]}
        )
        self.assertEqual(status, 201)
        status, data = self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": m2["id"]}
        )
        self.assertEqual(status, 409)
        self.assertIn("already on loan", data["error"])

    def test_loan_validation(self) -> None:
        status, data = self._request("POST", "/loans", {"member_id": 1})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/loans", {"book_id": "x", "member_id": 1})
        self.assertEqual(status, 400)
        status, data = self._request(
            "POST", "/loans", {"book_id": 999, "member_id": 1}
        )
        self.assertEqual(status, 404)
        status, data = self._request("POST", "/loans", {"book_id": 1, "member_id": 999})
        self.assertEqual(status, 404)

        book = self._create_book()
        member = self._create_member()
        status, data = self._request(
            "POST",
            "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"},
        )
        self.assertEqual(status, 400)
        custom_due = (date.today() + timedelta(days=2)).isoformat()
        status, loan = self._request(
            "POST",
            "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_date": custom_due},
        )
        self.assertEqual(status, 201)
        self.assertEqual(loan["due_date"], custom_due)

    def test_update_loan_due_date(self) -> None:
        book = self._create_book()
        member = self._create_member()
        _, loan = self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        new_due = (date.today() + timedelta(days=30)).isoformat()
        status, updated = self._request(
            "PUT", f"/loans/{loan['id']}", {"due_date": new_due}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["due_date"], new_due)

        status, data = self._request("PUT", f"/loans/{loan['id']}", {})
        self.assertEqual(status, 400)

        self._request("PUT", f"/loans/{loan['id']}/return")
        status, data = self._request(
            "PUT", f"/loans/{loan['id']}", {"due_date": new_due}
        )
        self.assertEqual(status, 409)
        status, data = self._request("PUT", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_loan_delete_and_missing(self) -> None:
        status, data = self._request("GET", "/loans/123")
        self.assertEqual(status, 404)
        book = self._create_book()
        member = self._create_member()
        _, loan = self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        status, data = self._request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_delete_conflicts_with_open_loans(self) -> None:
        book = self._create_book()
        member = self._create_member()
        self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        status, data = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, data = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_unknown_route(self) -> None:
        status, data = self._request("GET", "/nope")
        self.assertEqual(status, 404)
        status, data = self._request("POST", "/nope", {"a": 1})
        self.assertEqual(status, 404)
        status, data = self._request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        unittest.main()
    else:
        main()
