"""Single-file REST API for a library, built with only the Python standard library.

Endpoints
---------
GET    /books?limit=&offset=&q=   list books (paging + title/author search)
POST   /books                     create a book
GET    /books/<id>                read a book
PUT    /books/<id>                update a book
DELETE /books/<id>                delete a book (409 if it has open loans)
GET    /members                   list members (paging)
POST   /members                   create a member
GET    /members/<id>              read a member
PUT    /members/<id>              update a member
DELETE /members/<id>              delete a member (409 if it has open loans)
GET    /loans?limit=&offset=&member_id=   list loans (paging)
POST   /loans                     borrow a book (max 3 open loans per member)
GET    /loans/<id>                read a loan
PUT    /loans/<id>/return         return a book

Run the test suite with:  python library_api.py
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

LOAN_DAYS = 14
MAX_OPEN_LOANS = 3
DEFAULT_PAGE_LIMIT = 20
MAX_PAGE_LIMIT = 200

_BOOKS_RE = re.compile(r"^/books/(\d+)$")
_MEMBERS_RE = re.compile(r"^/members/(\d+)$")
_LOANS_RE = re.compile(r"^/loans/(\d+)$")
_LOAN_RETURN_RE = re.compile(r"^/loans/(\d+)/return$")


class LibraryError(Exception):
    """Error carrying the HTTP status code that should be returned."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def _clean_str(value: Any, field: str) -> Tuple[str, str]:
    """Return (cleaned_value, error) for a required non-empty string field."""
    if not isinstance(value, str) or not value.strip():
        return "", f"'{field}' must be a non-empty string"
    return value.strip(), ""


def _clean_optional_str(value: Any, field: str) -> Tuple[Optional[str], str]:
    if value is None:
        return None, ""
    if not isinstance(value, str) or not value.strip():
        return None, f"'{field}' must be a non-empty string"
    return value.strip(), ""


def _clean_id(value: Any, field: str) -> Tuple[int, str]:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return 0, f"'{field}' must be a positive integer"
    return value, ""


class LibraryDB:
    """Thread-safe wrapper around the sqlite3 storage."""

    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    title     TEXT NOT NULL,
                    author    TEXT NOT NULL,
                    available INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS members (
                    id    INTEGER PRIMARY KEY AUTOINCREMENT,
                    name  TEXT NOT NULL,
                    email TEXT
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
            )

    # ---- serialization -------------------------------------------------

    @staticmethod
    def _book_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "available": bool(row["available"]),
        }

    @staticmethod
    def _member_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {"id": row["id"], "name": row["name"], "email": row["email"]}

    @staticmethod
    def _loan_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_at": row["borrowed_at"],
            "due_date": row["due_date"],
            "returned_at": row["returned_at"],
        }

    # ---- books ----------------------------------------------------------

    def create_book(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        title, err = _clean_str(data.get("title"), "title")
        if err:
            raise ValueError(err)
        author, err = _clean_str(data.get("author"), "author")
        if err:
            raise ValueError(err)
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT INTO books (title, author) VALUES (?, ?)", (title, author)
            )
            return self._get_book(cur.lastrowid)

    def _get_book(self, book_id: int) -> Dict[str, Any]:
        row = self._conn.execute(
            "SELECT * FROM books WHERE id = ?", (book_id,)
        ).fetchone()
        if row is None:
            raise LibraryError("book not found", 404)
        return self._book_to_dict(row)

    def list_books(
        self, limit: int, offset: int, query: Optional[str]
    ) -> Dict[str, Any]:
        where = ""
        params: List[Any] = []
        if query:
            where = "WHERE title LIKE ? OR author LIKE ?"
            like = f"%{query}%"
            params = [like, like]
        with self._lock:
            total = self._conn.execute(
                f"SELECT COUNT(*) FROM books {where}", params
            ).fetchone()[0]
            rows = self._conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
        return {
            "items": [self._book_to_dict(r) for r in rows],
            "limit": limit,
            "offset": offset,
            "total": total,
        }

    def update_book(self, book_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        fields: List[str] = []
        params: List[Any] = []
        if "title" in data:
            title, err = _clean_str(data["title"], "title")
            if err:
                raise ValueError(err)
            fields.append("title = ?")
            params.append(title)
        if "author" in data:
            author, err = _clean_str(data["author"], "author")
            if err:
                raise ValueError(err)
            fields.append("author = ?")
            params.append(author)
        if "available" in data:
            available = data["available"]
            if not isinstance(available, bool):
                raise ValueError("'available' must be a boolean")
            fields.append("available = ?")
            params.append(1 if available else 0)
        if not fields:
            raise ValueError("no valid fields to update")
        with self._lock, self._conn:
            exists = self._conn.execute(
                "SELECT 1 FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if exists is None:
                raise LibraryError("book not found", 404)
            self._conn.execute(
                f"UPDATE books SET {', '.join(fields)} WHERE id = ?",
                params + [book_id],
            )
            return self._get_book(book_id)

    def delete_book(self, book_id: int) -> None:
        with self._lock, self._conn:
            exists = self._conn.execute(
                "SELECT 1 FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if exists is None:
                raise LibraryError("book not found", 404)
            open_loans = self._conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if open_loans:
                raise LibraryError("book has open loans", 409)
            self._conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    # ---- members ---------------------------------------------------------

    def create_member(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        name, err = _clean_str(data.get("name"), "name")
        if err:
            raise ValueError(err)
        email, err = _clean_optional_str(data.get("email"), "email")
        if err:
            raise ValueError(err)
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
            )
            return self._get_member(cur.lastrowid)

    def _get_member(self, member_id: int) -> Dict[str, Any]:
        row = self._conn.execute(
            "SELECT * FROM members WHERE id = ?", (member_id,)
        ).fetchone()
        if row is None:
            raise LibraryError("member not found", 404)
        return self._member_to_dict(row)

    def list_members(self, limit: int, offset: int) -> Dict[str, Any]:
        with self._lock:
            total = self._conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            rows = self._conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return {
            "items": [self._member_to_dict(r) for r in rows],
            "limit": limit,
            "offset": offset,
            "total": total,
        }

    def update_member(self, member_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        fields: List[str] = []
        params: List[Any] = []
        if "name" in data:
            name, err = _clean_str(data["name"], "name")
            if err:
                raise ValueError(err)
            fields.append("name = ?")
            params.append(name)
        if "email" in data:
            email, err = _clean_optional_str(data["email"], "email")
            if err:
                raise ValueError(err)
            fields.append("email = ?")
            params.append(email)
        if not fields:
            raise ValueError("no valid fields to update")
        with self._lock, self._conn:
            exists = self._conn.execute(
                "SELECT 1 FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if exists is None:
                raise LibraryError("member not found", 404)
            self._conn.execute(
                f"UPDATE members SET {', '.join(fields)} WHERE id = ?",
                params + [member_id],
            )
            return self._get_member(member_id)

    def delete_member(self, member_id: int) -> None:
        with self._lock, self._conn:
            exists = self._conn.execute(
                "SELECT 1 FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if exists is None:
                raise LibraryError("member not found", 404)
            open_loans = self._conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_loans:
                raise LibraryError("member has open loans", 409)
            self._conn.execute("DELETE FROM members WHERE id = ?", (member_id,))

    # ---- loans -----------------------------------------------------------

    def borrow(self, book_id: int, member_id: int) -> Dict[str, Any]:
        bid, err = _clean_id(book_id, "book_id")
        if err:
            raise ValueError(err)
        mid, err = _clean_id(member_id, "member_id")
        if err:
            raise ValueError(err)
        with self._lock, self._conn:
            book = self._conn.execute(
                "SELECT * FROM books WHERE id = ?", (bid,)
            ).fetchone()
            if book is None:
                raise LibraryError("book not found", 404)
            member = self._conn.execute(
                "SELECT * FROM members WHERE id = ?", (mid,)
            ).fetchone()
            if member is None:
                raise LibraryError("member not found", 404)
            if not book["available"]:
                raise LibraryError("book is not available", 409)
            open_count = self._conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (mid,),
            ).fetchone()[0]
            if open_count >= MAX_OPEN_LOANS:
                raise LibraryError(
                    f"member already has {MAX_OPEN_LOANS} open loans", 409
                )
            now = datetime.now().isoformat(timespec="seconds")
            due = (date.today() + timedelta(days=LOAN_DAYS)).isoformat()
            cur = self._conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date) "
                "VALUES (?, ?, ?, ?)",
                (bid, mid, now, due),
            )
            self._conn.execute(
                "UPDATE books SET available = 0 WHERE id = ?", (bid,)
            )
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return self._loan_to_dict(row)

    def get_loan(self, loan_id: int) -> Dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if row is None:
                raise LibraryError("loan not found", 404)
            return self._loan_to_dict(row)

    def list_loans(
        self, limit: int, offset: int, member_id: Optional[int]
    ) -> Dict[str, Any]:
        where = ""
        params: List[Any] = []
        if member_id is not None:
            where = "WHERE member_id = ?"
            params = [member_id]
        with self._lock:
            total = self._conn.execute(
                f"SELECT COUNT(*) FROM loans {where}", params
            ).fetchone()[0]
            rows = self._conn.execute(
                f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
        return {
            "items": [self._loan_to_dict(r) for r in rows],
            "limit": limit,
            "offset": offset,
            "total": total,
        }

    def return_loan(self, loan_id: int) -> Dict[str, Any]:
        with self._lock, self._conn:
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if row is None:
                raise LibraryError("loan not found", 404)
            if row["returned_at"] is not None:
                raise LibraryError("loan already returned", 409)
            now = datetime.now().isoformat(timespec="seconds")
            self._conn.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?", (now, loan_id)
            )
            self._conn.execute(
                "UPDATE books SET available = 1 WHERE id = ?", (row["book_id"],)
            )
            updated = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            return self._loan_to_dict(updated)


class LibraryHandler(BaseHTTPRequestHandler):
    db: LibraryDB = None  # type: ignore[assignment]

    # Silence per-request logging during tests.
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    # ---- helpers ---------------------------------------------------------

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json(self) -> Any:
        """Parse the request body as JSON; send 400 and return None on error."""
        length_header = self.headers.get("Content-Length") or "0"
        try:
            length = int(length_header)
        except ValueError:
            self._send_error_json(400, "invalid Content-Length header")
            return None
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            self._send_error_json(400, "request body is required")
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_error_json(400, "request body must be valid JSON")
            return None

    def _page_params(self) -> Tuple[Optional[Tuple[int, int]], Optional[str]]:
        """Return ((limit, offset), search_query) or None with a 400 sent."""
        parsed = urllib.parse.urlsplit(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        def int_param(name: str, default: int) -> Optional[int]:
            values = qs.get(name)
            if not values:
                return default
            try:
                value = int(values[0])
            except ValueError:
                self._send_error_json(400, f"'{name}' must be an integer")
                return None
            if value < 0 or (name == "limit" and value > MAX_PAGE_LIMIT):
                self._send_error_json(
                    400,
                    f"'{name}' must be between 0 and {MAX_PAGE_LIMIT if name == 'limit' else 'a large number'}",
                )
                return None
            return value

        limit = int_param("limit", DEFAULT_PAGE_LIMIT)
        if limit is None:
            return None, None
        offset = int_param("offset", 0)
        if offset is None:
            return None, None

        query: Optional[str] = None
        q_values = qs.get("q")
        if q_values:
            query = q_values[0]
            if len(query) > 200:
                self._send_error_json(400, "'q' is too long")
                return None, None
        return (limit, offset), query

    def _handle_db_call(self, func, *args: Any) -> None:
        try:
            result = func(*args)
        except ValueError as exc:
            self._send_error_json(400, str(exc))
            return
        except LibraryError as exc:
            self._send_error_json(exc.status, exc.message)
            return
        if result is None:
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self._send_json(200, result)

    # ---- HTTP verbs ------------------------------------------------------

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/books":
            paging, query = self._page_params()
            if paging is None:
                return
            self._handle_db_call(
                self.db.list_books, paging[0], paging[1], query
            )
            return
        match = _BOOKS_RE.match(path)
        if match:
            self._handle_db_call(self.db._get_book, int(match.group(1)))
            return

        if path == "/members":
            paging, _ = self._page_params()
            if paging is None:
                return
            self._handle_db_call(self.db.list_members, paging[0], paging[1])
            return
        match = _MEMBERS_RE.match(path)
        if match:
            self._handle_db_call(self.db._get_member, int(match.group(1)))
            return

        if path == "/loans":
            paging, _ = self._page_params()
            if paging is None:
                return
            member_id: Optional[int] = None
            qs = urllib.parse.parse_qs(parsed.query)
            raw_member = qs.get("member_id")
            if raw_member:
                member_id, err = _clean_id(int_or_none(raw_member[0]), "member_id")
                if err:
                    self._send_error_json(400, err)
                    return
            self._handle_db_call(self.db.list_loans, paging[0], paging[1], member_id)
            return
        match = _LOANS_RE.match(path)
        if match:
            self._handle_db_call(self.db.get_loan, int(match.group(1)))
            return

        self._send_error_json(404, "not found")

    def do_POST(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        data = self._read_json()
        if data is None:
            return

        if path == "/books":
            try:
                book = self.db.create_book(data)
            except ValueError as exc:
                self._send_error_json(400, str(exc))
                return
            self._send_json(201, book)
            return
        if path == "/members":
            try:
                member = self.db.create_member(data)
            except ValueError as exc:
                self._send_error_json(400, str(exc))
                return
            self._send_json(201, member)
            return
        if path == "/loans":
            if not isinstance(data, dict):
                self._send_error_json(400, "JSON object expected")
                return
            self._handle_db_call(
                self.db.borrow, data.get("book_id"), data.get("member_id")
            )
            return
        self._send_error_json(404, "not found")

    def do_PUT(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        data = self._read_json()
        if data is None:
            return

        match = _BOOKS_RE.match(path)
        if match:
            self._handle_db_call(self.db.update_book, int(match.group(1)), data)
            return
        match = _MEMBERS_RE.match(path)
        if match:
            self._handle_db_call(self.db.update_member, int(match.group(1)), data)
            return
        match = _LOAN_RETURN_RE.match(path)
        if match:
            self._handle_db_call(self.db.return_loan, int(match.group(1)))
            return
        self._send_error_json(404, "not found")

    def do_DELETE(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"

        match = _BOOKS_RE.match(path)
        if match:
            self._handle_db_call(self.db.delete_book, int(match.group(1)))
            return
        match = _MEMBERS_RE.match(path)
        if match:
            self._handle_db_call(self.db.delete_member, int(match.group(1)))
            return
        self._send_error_json(404, "not found")


def int_or_none(value: str) -> Optional[int]:
    try:
        return int(value)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def _request(
    method: str, url: str, body: Any = None
) -> Tuple[int, Optional[Any]]:
    """Issue a request and return (status, parsed JSON body or None).

    ``body`` may be a dict (sent as JSON) or a raw string (sent verbatim).
    """
    data: Optional[bytes] = None
    headers: Dict[str, str] = {}
    if body is not None:
        if isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, json.loads(raw) if raw else None


class TestLibraryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.db = LibraryDB(":memory:")

        class Handler(LibraryHandler):
            db = cls.db

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = (
            f"http://127.0.0.1:{cls.server.server_port}"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    # ---- helpers ---------------------------------------------------------

    def req(
        self, method: str, path: str, body: Any = None
    ) -> Tuple[int, Optional[Any]]:
        return _request(self.base_url + path, method=method, body=body)  # type: ignore[arg-type]

    def create_book(self, title: str = "Book", author: str = "Author") -> Dict[str, Any]:
        status, body = self.req(
            "POST", "/books", {"title": title, "author": author}
        )
        self.assertEqual(status, 201)
        assert body is not None
        return body

    def create_member(self, name: str = "Alice") -> Dict[str, Any]:
        status, body = self.req("POST", "/members", {"name": name})
        self.assertEqual(status, 201)
        assert body is not None
        return body

    # ---- books -----------------------------------------------------------

    def test_book_crud(self) -> None:
        status, body = self.req(
            "POST", "/books", {"title": "Dune", "author": "Herbert"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Dune")
        self.assertTrue(body["available"])
        book_id = body["id"]

        status, body = self.req("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Dune")

        status, body = self.req(
            "PUT", f"/books/{book_id}", {"author": "Frank Herbert"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["author"], "Frank Herbert")

        status, body = self.req("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 204)
        self.assertIsNone(body)

        status, body = self.req("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_book_list_paging_and_search(self) -> None:
        for i in range(5):
            self.create_book(title=f"Title {i}", author="Same Author")
        self.create_book(title="Unrelated", author="Other")

        status, body = self.req("GET", "/books?limit=2&offset=0")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["limit"], 2)
        self.assertEqual(body["offset"], 0)
        self.assertEqual(body["total"], 6)

        status, body = self.req("GET", "/books?limit=100&offset=5")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

        status, body = self.req("GET", "/books?q=Same+Author")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 5)

        status, body = self.req("GET", "/books?q=Title+3")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["title"], "Title 3")

        status, body = self.req("GET", "/books?q=Unrelated")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)

    def test_book_validation(self) -> None:
        status, body = self.req("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

        status, body = self.req("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/books", {"title": 123, "author": "X"})
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/books", "not json")
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/books")
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/books", [1, 2, 3])
        self.assertEqual(status, 400)

        book = self.create_book()
        status, body = self.req("PUT", f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)

        status, body = self.req("PUT", f"/books/{book['id']}", {})
        self.assertEqual(status, 400)

        status, body = self.req("GET", "/books?limit=abc")
        self.assertEqual(status, 400)

        status, body = self.req("GET", "/books?offset=-1")
        self.assertEqual(status, 400)

    def test_book_not_found(self) -> None:
        status, body = self.req("GET", "/books/99999")
        self.assertEqual(status, 404)
        status, body = self.req("PUT", "/books/99999", {"title": "X"})
        self.assertEqual(status, 404)
        status, body = self.req("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.req(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        status, body = self.req("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        self.assertIn("open loans", body["error"])

    # ---- members ---------------------------------------------------------

    def test_member_crud(self) -> None:
        status, body = self.req(
            "POST", "/members", {"name": "Bob", "email": "bob@example.com"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Bob")
        self.assertEqual(body["email"], "bob@example.com")
        member_id = body["id"]

        status, body = self.req("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Bob")

        status, body = self.req("PUT", f"/members/{member_id}", {"name": "Bobby"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Bobby")

        status, body = self.req("GET", "/members?limit=10&offset=0")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(body["total"], 1)

        status, body = self.req("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 204)

        status, body = self.req("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_validation_and_not_found(self) -> None:
        status, body = self.req("POST", "/members", {"name": ""})
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/members", {"name": "X", "email": 5})
        self.assertEqual(status, 400)

        status, body = self.req("GET", "/members/99999")
        self.assertEqual(status, 404)

        status, body = self.req("PUT", "/members/99999", {"name": "X"})
        self.assertEqual(status, 404)

        status, body = self.req("DELETE", "/members/99999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.req(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        status, body = self.req("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # ---- loans -----------------------------------------------------------

    def test_borrow_and_return(self) -> None:
        book = self.create_book()
        member = self.create_member()

        status, loan = self.req(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        self.assertEqual(loan["book_id"], book["id"])
        self.assertEqual(loan["member_id"], member["id"])
        self.assertIsNone(loan["returned_at"])
        self.assertIsNotNone(loan["due_date"])
        self.assertEqual(
            loan["due_date"], (date.today() + timedelta(days=LOAN_DAYS)).isoformat()
        )

        # Book is now unavailable.
        status, body = self.req("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertFalse(body["available"])

        status, loan2 = self.req("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(loan2["id"], loan["id"])

        status, loan3 = self.req("PUT", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(loan3["returned_at"])

        # Book is available again.
        status, body = self.req("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(body["available"])

        # Returning twice fails.
        status, body = self.req("PUT", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_borrow_errors(self) -> None:
        book = self.create_book()
        member = self.create_member()

        status, body = self.req("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)

        status, body = self.req("POST", "/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)

        status, body = self.req("POST", "/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)

        status, body = self.req("POST", "/loans", "bad json")
        self.assertEqual(status, 400)

        # Borrow the same book twice -> conflict.
        status, _ = self.req(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        other = self.create_member("Other")
        status, body = self.req(
            "POST", "/loans", {"book_id": book["id"], "member_id": other["id"]}
        )
        self.assertEqual(status, 409)

    def test_member_loan_limit(self) -> None:
        member = self.create_member("Limited")
        for i in range(MAX_OPEN_LOANS):
            book = self.create_book(title=f"B{i}", author="A")
            status, _ = self.req(
                "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
            self.assertEqual(status, 200)

        extra_book = self.create_book(title="Extra", author="A")
        status, body = self.req(
            "POST", "/loans", {"book_id": extra_book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 409)
        self.assertIn("3 open loans", body["error"])

        # Return one and borrowing works again.
        status, body = self.req("GET", f"/loans?member_id={member['id']}&limit=100")
        self.assertEqual(status, 200)
        open_loan = body["items"][0]
        status, _ = self.req("PUT", f"/loans/{open_loan['id']}/return")
        self.assertEqual(status, 200)

        status, _ = self.req(
            "POST", "/loans", {"book_id": extra_book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)

    def test_loans_list_and_paging(self) -> None:
        member = self.create_member("Lister")
        for i in range(3):
            book = self.create_book(title=f"LB{i}", author="LA")
            status, _ = self.req(
                "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
            self.assertEqual(status, 200)

        status, body = self.req("GET", "/loans?limit=2&offset=0&member_id=" + str(member["id"]))
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["total"], 3)

        status, body = self.req("GET", f"/loans?member_id={member['id']}&offset=2&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

        status, body = self.req("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)

    def test_loan_not_found(self) -> None:
        status, body = self.req("GET", "/loans/99999")
        self.assertEqual(status, 404)
        status, body = self.req("PUT", "/loans/99999/return")
        self.assertEqual(status, 404)

    # ---- routing ---------------------------------------------------------

    def test_unknown_route(self) -> None:
        status, body = self.req("GET", "/nope")
        self.assertEqual(status, 404)
        status, body = self.req("POST", "/nope", {})
        self.assertEqual(status, 404)
        status, body = self.req("PUT", "/nope", {})
        self.assertEqual(status, 404)
        status, body = self.req("DELETE", "/nope")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
