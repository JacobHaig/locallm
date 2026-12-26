"""Single-file REST API for a small library (books, members, loans).

Uses only the Python standard library: http.server and sqlite3.
Run the bundled unit tests with:  python library_api.py
"""

import json
import os
import re
import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

LOAN_LIMIT: int = 3
LOAN_DAYS: int = 14
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100

BOOK_RE = re.compile(r"/books(/(\d+))?")
MEMBER_RE = re.compile(r"/members(/(\d+))?")
LOAN_RE = re.compile(r"/loans(/(\d+))?")
RETURN_RE = re.compile(r"/loans/(\d+)/return")

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT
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


class HttpError(Exception):
    """Raised to produce a JSON error response with an HTTP status code."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LibraryDB:
    """Thin thread-safe wrapper around a sqlite3 connection."""

    def __init__(self, path: str) -> None:
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock: threading.Lock = threading.Lock()
        with self.conn:
            self.conn.executescript(SCHEMA)

    # -- low level helpers ------------------------------------------------

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        with self.lock:
            return list(self.conn.execute(sql, params))

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> sqlite3.Cursor:
        with self.lock, self.conn:
            return self.conn.execute(sql, params)

    # -- books ------------------------------------------------------------

    def add_book(self, title: str, author: str, isbn: Optional[str]) -> Dict[str, Any]:
        cur = self.execute(
            "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
            (title, author, isbn),
        )
        return self.get_book(int(cur.lastrowid))  # type: ignore[return-value]

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        rows = self.query("SELECT * FROM books WHERE id = ?", (book_id,))
        return dict(rows[0]) if rows else None

    def update_book(self, book_id: int, fields: Dict[str, str]) -> Optional[Dict[str, Any]]:
        with self.lock, self.conn:
            row = self.conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                return None
            sets = ", ".join(f"{k} = ?" for k in fields)
            self.conn.execute(
                f"UPDATE books SET {sets} WHERE id = ?", (*fields.values(), book_id)
            )
            row = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            return dict(row)

    def delete_book(self, book_id: int) -> bool:
        with self.lock, self.conn:
            row = self.conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                return False
            open_loans = self.conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]
            if open_loans:
                raise HttpError(409, "book has open loans and cannot be deleted")
            self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            return True

    def list_books(self, search: str, offset: int, limit: int) -> List[Dict[str, Any]]:
        where, params = "", []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            like = f"%{search}%"
            params = [like, like]
        rows = self.query(
            f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
            tuple(params) + (limit, offset),
        )
        return [dict(r) for r in rows]

    def count_books(self, search: str) -> int:
        where, params = "", []
        if search:
            where = "WHERE title LIKE ? OR author LIKE ?"
            like = f"%{search}%"
            params = [like, like]
        rows = self.query(f"SELECT COUNT(*) AS n FROM books {where}", tuple(params))
        return int(rows[0]["n"])

    # -- members ----------------------------------------------------------

    def add_member(self, name: str, email: Optional[str]) -> Dict[str, Any]:
        cur = self.execute(
            "INSERT INTO members (name, email) VALUES (?, ?)", (name, email)
        )
        return self.get_member(int(cur.lastrowid))  # type: ignore[return-value]

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        rows = self.query("SELECT * FROM members WHERE id = ?", (member_id,))
        return dict(rows[0]) if rows else None

    def update_member(self, member_id: int, fields: Dict[str, str]) -> Optional[Dict[str, Any]]:
        with self.lock, self.conn:
            row = self.conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                return None
            sets = ", ".join(f"{k} = ?" for k in fields)
            self.conn.execute(
                f"UPDATE members SET {sets} WHERE id = ?", (*fields.values(), member_id)
            )
            row = self.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            return dict(row)

    def delete_member(self, member_id: int) -> bool:
        with self.lock, self.conn:
            row = self.conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                return False
            open_loans = self.conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_loans:
                raise HttpError(409, "member has open loans and cannot be deleted")
            self.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            return True

    def list_members(self, offset: int, limit: int) -> List[Dict[str, Any]]:
        rows = self.query(
            "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
        )
        return [dict(r) for r in rows]

    def count_members(self) -> int:
        return int(self.query("SELECT COUNT(*) AS n FROM members")[0]["n"])

    # -- loans ------------------------------------------------------------

    def get_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        rows = self.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        return dict(rows[0]) if rows else None

    def borrow(self, book_id: int, member_id: int) -> Dict[str, Any]:
        with self.lock, self.conn:
            if self.conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone() is None:
                raise HttpError(404, "book not found")
            if self.conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone() is None:
                raise HttpError(404, "member not found")
            if self.conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()[0]:
                raise HttpError(409, "book is already on loan")
            open_count = self.conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()[0]
            if open_count >= LOAN_LIMIT:
                raise HttpError(
                    409, f"member already has {LOAN_LIMIT} open loans and cannot borrow more"
                )
            now = _utc_now()
            due = now + timedelta(days=LOAN_DAYS)
            cur = self.conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date) "
                "VALUES (?, ?, ?, ?)",
                (book_id, member_id, now.isoformat(), due.isoformat()),
            )
            row = self.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (int(cur.lastrowid),)
            ).fetchone()
            return dict(row)

    def return_loan(self, loan_id: int) -> Dict[str, Any]:
        with self.lock, self.conn:
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                raise HttpError(404, "loan not found")
            if row["returned_at"] is not None:
                raise HttpError(409, "loan is already returned")
            self.conn.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?",
                (_utc_now().isoformat(), loan_id),
            )
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            return dict(row)

    def delete_loan(self, loan_id: int) -> bool:
        with self.lock, self.conn:
            row = self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                return False
            if row["returned_at"] is None:
                raise HttpError(409, "only returned loans can be deleted")
            self.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            return True

    def list_loans(
        self, member_id: Optional[int], offset: int, limit: int
    ) -> List[Dict[str, Any]]:
        where, params = "", []
        if member_id is not None:
            where = "WHERE member_id = ?"
            params = [member_id]
        rows = self.query(
            f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
            tuple(params) + (limit, offset),
        )
        return [dict(r) for r in rows]

    def count_loans(self, member_id: Optional[int]) -> int:
        where, params = "", []
        if member_id is not None:
            where = "WHERE member_id = ?"
            params = [member_id]
        return int(self.query(f"SELECT COUNT(*) AS n FROM loans {where}", tuple(params))[0]["n"])


# -- request validation helpers -------------------------------------------------


def _require_str(data: Dict[str, Any], field: str) -> str:
    if field not in data:
        raise HttpError(400, f"missing field '{field}'")
    value = data[field]
    if not isinstance(value, str) or not value.strip():
        raise HttpError(400, f"field '{field}' must be a non-empty string")
    return value.strip()


def _optional_str(data: Dict[str, Any], field: str) -> Optional[str]:
    if field not in data:
        return None
    value = data[field]
    if not isinstance(value, str) or not value.strip():
        raise HttpError(400, f"field '{field}' must be a non-empty string")
    return value.strip()


def _require_int(data: Dict[str, Any], field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise HttpError(400, f"field '{field}' must be an integer")
    return value


# -- HTTP handler ------------------------------------------------------------------


class LibraryHandler(BaseHTTPRequestHandler):
    db: LibraryDB
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A002
        pass

    # -- plumbing ---------------------------------------------------------

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self) -> Dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise HttpError(400, "invalid Content-Length header")
        if length <= 0:
            raise HttpError(400, "request body (JSON object) is required")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HttpError(400, "request body is not valid JSON")
        if not isinstance(data, dict):
            raise HttpError(400, "JSON object expected")
        return data

    def _paging(self, query: Dict[str, List[str]]) -> Tuple[int, int]:
        try:
            offset = int(query.get("offset", ["0"])[0])
            limit = int(query.get("limit", [str(DEFAULT_PAGE_SIZE)])[0])
        except ValueError:
            raise HttpError(400, "offset and limit must be integers")
        if offset < 0:
            raise HttpError(400, "offset must be >= 0")
        if limit < 1 or limit > MAX_PAGE_SIZE:
            raise HttpError(400, f"limit must be between 1 and {MAX_PAGE_SIZE}")
        return offset, limit

    # -- HTTP methods ------------------------------------------------------

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def do_PATCH(self) -> None:
        self._send_json(405, {"error": "method not allowed"})

    def _handle(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        try:
            status, payload = self._route(method, path, query)
        except HttpError as exc:
            status, payload = exc.status, {"error": exc.message}
        self._send_json(status, payload)

    # -- routing -----------------------------------------------------------

    def _route(
        self, method: str, path: str, query: Dict[str, List[str]]
    ) -> Tuple[int, Any]:
        m = BOOK_RE.fullmatch(path)
        if m:
            book_id = m.group(2)
            if book_id is None:
                if method == "GET":
                    return 200, self._list_books(query)
                if method == "POST":
                    return 201, self._create_book()
                raise HttpError(405, "method not allowed")
            bid = int(book_id)  # type: ignore[arg-type]
            if method == "GET":
                return 200, self._get_book(bid)
            if method == "PUT":
                return 200, self._update_book(bid)
            if method == "DELETE":
                return 200, self._delete_book(bid)
            raise HttpError(405, "method not allowed")

        m = MEMBER_RE.fullmatch(path)
        if m:
            member_id = m.group(2)
            if member_id is None:
                if method == "GET":
                    return 200, self._list_members(query)
                if method == "POST":
                    return 201, self._create_member()
                raise HttpError(405, "method not allowed")
            mid = int(member_id)  # type: ignore[arg-type]
            if method == "GET":
                return 200, self._get_member(mid)
            if method == "PUT":
                return 200, self._update_member(mid)
            if method == "DELETE":
                return 200, self._delete_member(mid)
            raise HttpError(405, "method not allowed")

        m = RETURN_RE.fullmatch(path)
        if m:
            if method != "POST":
                raise HttpError(405, "method not allowed")
            return 200, self._return_loan(int(m.group(1)))

        m = LOAN_RE.fullmatch(path)
        if m:
            loan_id = m.group(2)
            if loan_id is None:
                if method == "GET":
                    return 200, self._list_loans(query)
                if method == "POST":
                    return 201, self._borrow()
                raise HttpError(405, "method not allowed")
            lid = int(loan_id)  # type: ignore[arg-type]
            if method == "GET":
                return 200, self._get_loan(lid)
            if method == "DELETE":
                return 200, self._delete_loan(lid)
            raise HttpError(405, "method not allowed")

        raise HttpError(404, "not found")

    # -- books -------------------------------------------------------------

    def _list_books(self, query: Dict[str, List[str]]) -> Dict[str, Any]:
        offset, limit = self._paging(query)
        search = (query.get("q") or [""])[0].strip()
        items = self.db.list_books(search, offset, limit)
        return {
            "total": self.db.count_books(search),
            "offset": offset,
            "limit": limit,
            "items": items,
        }

    def _create_book(self) -> Dict[str, Any]:
        data = self._json_body()
        title = _require_str(data, "title")
        author = _require_str(data, "author")
        isbn = _optional_str(data, "isbn")
        return self.db.add_book(title, author, isbn)

    def _get_book(self, book_id: int) -> Dict[str, Any]:
        book = self.db.get_book(book_id)
        if book is None:
            raise HttpError(404, "book not found")
        return book

    def _update_book(self, book_id: int) -> Dict[str, Any]:
        data = self._json_body()
        fields: Dict[str, str] = {}
        for field in ("title", "author", "isbn"):
            value = _optional_str(data, field)
            if value is not None:
                fields[field] = value
        if not fields:
            raise HttpError(400, "at least one of 'title', 'author', 'isbn' is required")
        book = self.db.update_book(book_id, fields)
        if book is None:
            raise HttpError(404, "book not found")
        return book

    def _delete_book(self, book_id: int) -> Dict[str, Any]:
        if not self.db.delete_book(book_id):
            raise HttpError(404, "book not found")
        return {"deleted": True, "id": book_id}

    # -- members -----------------------------------------------------------

    def _list_members(self, query: Dict[str, List[str]]) -> Dict[str, Any]:
        offset, limit = self._paging(query)
        return {
            "total": self.db.count_members(),
            "offset": offset,
            "limit": limit,
            "items": self.db.list_members(offset, limit),
        }

    def _create_member(self) -> Dict[str, Any]:
        data = self._json_body()
        name = _require_str(data, "name")
        email = _optional_str(data, "email")
        return self.db.add_member(name, email)

    def _get_member(self, member_id: int) -> Dict[str, Any]:
        member = self.db.get_member(member_id)
        if member is None:
            raise HttpError(404, "member not found")
        return member

    def _update_member(self, member_id: int) -> Dict[str, Any]:
        data = self._json_body()
        fields: Dict[str, str] = {}
        for field in ("name", "email"):
            value = _optional_str(data, field)
            if value is not None:
                fields[field] = value
        if not fields:
            raise HttpError(400, "at least one of 'name', 'email' is required")
        member = self.db.update_member(member_id, fields)
        if member is None:
            raise HttpError(404, "member not found")
        return member

    def _delete_member(self, member_id: int) -> Dict[str, Any]:
        if not self.db.delete_member(member_id):
            raise HttpError(404, "member not found")
        return {"deleted": True, "id": member_id}

    # -- loans -------------------------------------------------------------

    def _list_loans(self, query: Dict[str, List[str]]) -> Dict[str, Any]:
        offset, limit = self._paging(query)
        member_id: Optional[int] = None
        if "member_id" in query:
            try:
                member_id = int(query["member_id"][0])
            except ValueError:
                raise HttpError(400, "member_id must be an integer")
        return {
            "total": self.db.count_loans(member_id),
            "offset": offset,
            "limit": limit,
            "items": self.db.list_loans(member_id, offset, limit),
        }

    def _borrow(self) -> Dict[str, Any]:
        data = self._json_body()
        book_id = _require_int(data, "book_id")
        member_id = _require_int(data, "member_id")
        return self.db.borrow(book_id, member_id)

    def _get_loan(self, loan_id: int) -> Dict[str, Any]:
        loan = self.db.get_loan(loan_id)
        if loan is None:
            raise HttpError(404, "loan not found")
        return loan

    def _return_loan(self, loan_id: int) -> Dict[str, Any]:
        return self.db.return_loan(loan_id)

    def _delete_loan(self, loan_id: int) -> Dict[str, Any]:
        if not self.db.delete_loan(loan_id):
            raise HttpError(404, "loan not found")
        return {"deleted": True, "id": loan_id}


def start_server(db: LibraryDB) -> Tuple[ThreadingHTTPServer, threading.Thread]:
    """Start the API on a free port (port 0 => OS picks one)."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)
    server.db = db
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


# -- tests ------------------------------------------------------------------------


class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        fd, cls.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cls.db = LibraryDB(cls.db_path)
        cls.server, cls.thread = start_server(cls.db)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        cls.server.server_close()
        os.unlink(cls.db_path)

    # -- helper -----------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        raw: Optional[bytes] = None,
    ) -> Tuple[int, Any]:
        if raw is not None:
            data = raw
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
        else:
            data = None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urlopen(req) as resp:
                payload = resp.read()
                return resp.status, json.loads(payload) if payload else None
        except HTTPError as err:
            payload = err.read()
            return err.code, json.loads(payload) if payload else None

    def make_book(self, title: str = "Python Basics", author: str = "Alice A.") -> Dict[str, Any]:
        status, book = self.request("POST", "/books", {"title": title, "author": author})
        self.assertEqual(status, 201)
        return book  # type: ignore[return-value]

    def make_member(self, name: str = "Bob B.") -> Dict[str, Any]:
        status, member = self.request("POST", "/members", {"name": name})
        self.assertEqual(status, 201)
        return member  # type: ignore[return-value]

    # -- books ------------------------------------------------------------

    def test_book_crud(self) -> None:
        status, book = self.request(
            "POST", "/books", {"title": "Clean Code", "author": "Robert C. Martin"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(book["title"], "Clean Code")
        book_id = book["id"]

        status, fetched = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["author"], "Robert C. Martin")

        status, updated = self.request("PUT", f"/books/{book_id}", {"title": "Clean Code 2nd Ed."})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Clean Code 2nd Ed.")

        status, deleted = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])

        status, body = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_book_list_paging_and_search(self) -> None:
        self.make_book("Python Basics", "Alice A.")
        self.make_book("Java Basics", "Bob B.")
        self.make_book("Go Programming", "Carol C.")

        status, page = self.request("GET", "/books?offset=1&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(page["total"], 3)
        self.assertEqual(page["offset"], 1)
        self.assertEqual(page["limit"], 2)
        self.assertEqual(len(page["items"]), 2)

        status, results = self.request("GET", "/books?q=basics")
        self.assertEqual(status, 200)
        self.assertEqual(results["total"], 2)

        status, by_author = self.request("GET", "/books?q=carol")
        self.assertEqual(status, 200)
        self.assertEqual(by_author["total"], 1)
        self.assertEqual(by_author["items"][0]["title"], "Go Programming")

        status, empty = self.request("GET", "/books?q=nonexistent")
        self.assertEqual(status, 200)
        self.assertEqual(empty["items"], [])

    def test_book_validation_and_bad_requests(self) -> None:
        status, body = self.request("POST", "/books", {"author": "no title"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

        status, body = self.request("POST", "/books", {"title": 5, "author": "x"})
        self.assertEqual(status, 400)

        status, body = self.request("POST", "/books", raw=b"{not json")
        self.assertEqual(status, 400)

        status, body = self.request("POST", "/books", raw=b"[1, 2]")
        self.assertEqual(status, 400)

        status, body = self.request("GET", "/books?limit=0")
        self.assertEqual(status, 400)

        status, body = self.request("GET", "/books?offset=abc")
        self.assertEqual(status, 400)

        status, body = self.request("GET", "/books/99999")
        self.assertEqual(status, 404)

        status, body = self.request("PATCH", "/books")
        self.assertEqual(status, 405)

        status, body = self.request("GET", "/unknown")
        self.assertEqual(status, 404)

    # -- members ----------------------------------------------------------

    def test_member_crud(self) -> None:
        status, member = self.request(
            "POST", "/members", {"name": "Dave D.", "email": "dave@example.com"}
        )
        self.assertEqual(status, 201)
        member_id = member["id"]

        status, fetched = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["email"], "dave@example.com")

        status, listed = self.request("GET", "/members?limit=10&offset=0")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(listed["total"], 1)

        status, updated = self.request("PUT", f"/members/{member_id}", {"name": "David D."})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "David D.")

        status, deleted = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])

        status, body = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

        status, body = self.request("POST", "/members", {"email": "no-name@example.com"})
        self.assertEqual(status, 400)

        status, body = self.request("PUT", "/members/99999", {"name": "Ghost"})
        self.assertEqual(status, 404)

    # -- loans ------------------------------------------------------------

    def test_borrow_and_return_flow(self) -> None:
        book = self.make_book(title="Refactoring", author="Martin Fowler")
        member = self.make_member(name="Eve E.")

        status, loan = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 201)
        loan_id = loan["id"]
        self.assertIsNone(loan["returned_at"])

        borrowed_at = datetime.fromisoformat(loan["borrowed_at"])
        due = datetime.fromisoformat(loan["due_date"])
        now = datetime.now(timezone.utc)
        self.assertLess(abs((borrowed_at - now).total_seconds()), 60)
        self.assertLess(abs((due - now - timedelta(days=LOAN_DAYS)).total_seconds()), 60)

        status, fetched = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], loan_id)

        status, listing = self.request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(listing["total"], 1)

        status, body = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(body["returned_at"])

        status, body = self.request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 409)
        self.assertIn("error", body)

        status, body = self.request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        status, body = self.request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 404)

    def test_borrow_errors(self) -> None:
        book = self.make_book(title="The POSIX Reader", author="Rob P.")
        member = self.make_member(name="Frank F.")

        status, body = self.request("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)

        status, body = self.request("POST", "/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)

        status, body = self.request("POST", "/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)

        status, body = self.request("POST", "/loans", {"book_id": "1", "member_id": member["id"]})
        self.assertEqual(status, 400)

        status, loan = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 201)

        # Same book cannot be borrowed twice.
        other = self.make_member(name="Gina G.")
        status, body = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": other["id"]}
        )
        self.assertEqual(status, 409)

        # Cannot delete an open loan.
        status, body = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 409)

        # Cannot delete a book or member with open loans.
        status, body = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, body = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

        status, body = self.request("GET", "/loans/99999")
        self.assertEqual(status, 404)
        status, body = self.request("POST", "/loans/99999/return")
        self.assertEqual(status, 404)
        status, body = self.request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)

    def test_loan_limit_of_three(self) -> None:
        member = self.make_member(name="Hank H.")
        books = [self.make_book(title=f"Book {i}", author=f"Author {i}") for i in range(4)]

        loan_ids = []
        for book in books[:3]:
            status, loan = self.request(
                "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
            self.assertEqual(status, 201)
            loan_ids.append(loan["id"])

        status, body = self.request(
            "POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", body)

        # Return one loan, then the fourth borrow succeeds.
        status, _ = self.request("POST", f"/loans/{loan_ids[0]}/return")
        self.assertEqual(status, 200)
        status, loan = self.request(
            "POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 201)
        status, listing = self.request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(listing["total"], 4)


if __name__ == "__main__":
    unittest.main()
