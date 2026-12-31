"""Single-file library REST API (books, members, loans) built on http.server + sqlite3.

Run the server with:  python library_api.py
Run the tests with:   python library_api.py   (unittest.main() is invoked when the
module is executed directly and the flag --run-tests is given, or simply import and
run unittest on this file).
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
from datetime import date, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Sequence, Tuple

LOAN_LIMIT = 3
LOAN_DAYS = 14
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_SCHEMA = """
CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER
);
CREATE TABLE members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    returned_at TEXT
);
"""


class ApiError(Exception):
    """Exception carrying an HTTP status code and a JSON error message."""

    def __init__(self, status: HTTPStatus, message: str) -> None:
        super().__init__(message)
        self.status: HTTPStatus = status
        self.message: str = message


class Database:
    """Thread-safe wrapper around a sqlite3 connection."""

    def __init__(self) -> None:
        self._lock: threading.Lock = threading.Lock()
        self._conn: sqlite3.Connection = sqlite3.connect(
            ":memory:", check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._create_schema()

    def _create_schema(self) -> None:
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def query(self, sql: str, params: Sequence[Any] = ()) -> List[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, tuple(params)).fetchall()

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        """Execute a write statement and return the new/affected row id."""
        with self._lock:
            cursor = self._conn.execute(sql, tuple(params))
            row_id = cursor.lastrowid if cursor.lastrowid is not None else cursor.rowcount
            self._conn.commit()
            return int(row_id)

    def reset(self) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM loans")
            self._conn.execute("DELETE FROM books")
            self._conn.execute("DELETE FROM members")
            self._conn.execute(
                "UPDATE sqlite_sequence SET seq = 0 "
                "WHERE name IN ('books', 'members', 'loans')"
            )
            self._conn.commit()


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def clean_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be a non-empty string")
    return value.strip()


def clean_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be an integer")
    return value


def validate_book(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object")
    year: Optional[int] = None
    if payload.get("year") is not None:
        year = clean_int(payload["year"], "year")
        if year <= 0 or year > date.today().year + 1:
            raise ApiError(HTTPStatus.BAD_REQUEST, "'year' must be a positive year")
    return {
        "title": clean_str(payload.get("title"), "title"),
        "author": clean_str(payload.get("author"), "author"),
        "year": year,
    }


def validate_member(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object")
    email = clean_str(payload.get("email"), "email").lower()
    if not EMAIL_RE.match(email):
        raise ApiError(HTTPStatus.BAD_REQUEST, "'email' must be a valid email address")
    return {"name": clean_str(payload.get("name"), "name"), "email": email}


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

_BOOK_ID_RE = re.compile(r"^/books/(\d+)$")
_MEMBER_ID_RE = re.compile(r"^/members/(\d+)$")
_LOAN_ID_RE = re.compile(r"^/loans/(\d+)$")
_LOAN_RETURN_RE = re.compile(r"^/loans/(\d+)/return$")


class LibraryHandler(BaseHTTPRequestHandler):
    db: Database  # bound by the server factory

    # Silence per-request logging (keeps unittest output clean).
    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    # -- plumbing ----------------------------------------------------------

    def _dispatch(self, method: str) -> None:
        parts = urllib.parse.urlsplit(self.path)
        path = parts.path
        if len(path) > 1:
            path = path.rstrip("/") or "/"
        params = urllib.parse.parse_qs(parts.query)
        try:
            payload = self._route(method, path, params)
            self._send_json(HTTPStatus.OK, payload)
        except ApiError as err:
            self._send_json(err.status, {"error": err.message})
        except BrokenPipeError:
            pass

    def _send_json(self, status: HTTPStatus, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status.value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
        except ValueError:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Invalid Content-Length header")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Request body is required")
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be valid JSON")

    @staticmethod
    def _paging(params: Dict[str, List[str]]) -> Tuple[int, int]:
        try:
            page = int(params.get("page", ["1"])[0])
            page_size = int(params.get("page_size", [str(DEFAULT_PAGE_SIZE)])[0])
        except ValueError:
            raise ApiError(HTTPStatus.BAD_REQUEST, "'page' and 'page_size' must be integers")
        if page < 1:
            raise ApiError(HTTPStatus.BAD_REQUEST, "'page' must be >= 1")
        if page_size < 1 or page_size > MAX_PAGE_SIZE:
            raise ApiError(
                HTTPStatus.BAD_REQUEST,
                f"'page_size' must be between 1 and {MAX_PAGE_SIZE}",
            )
        return page, page_size

    @staticmethod
    def _id_from(path: str, regex: re.Pattern) -> int:
        match = regex.match(path)
        if match is None:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Route '{path}' not found")
        return int(match.group(1))

    # -- routing ------------------------------------------------------------

    def _route(self, method: str, path: str, params: Dict[str, List[str]]) -> Any:
        if method == "GET":
            if path == "/books":
                return self._list_books(params)
            if path == "/members":
                return self._list_members(params)
            if path == "/loans":
                return self._list_loans(params)
            match = _BOOK_ID_RE.match(path)
            if match:
                return self._get_book(int(match.group(1)))
            match = _MEMBER_ID_RE.match(path)
            if match:
                return self._get_member(int(match.group(1)))
            match = _LOAN_ID_RE.match(path)
            if match:
                return self._get_loan(int(match.group(1)))
        elif method == "POST":
            if path == "/books":
                return self._create_book()
            if path == "/members":
                return self._create_member()
            if path == "/loans":
                return self._borrow()
        elif method == "PUT":
            match = _BOOK_ID_RE.match(path)
            if match:
                return self._update_book(int(match.group(1)))
            match = _MEMBER_ID_RE.match(path)
            if match:
                return self._update_member(int(match.group(1)))
            match = _LOAN_RETURN_RE.match(path)
            if match:
                return self._return_loan(int(match.group(1)))
        elif method == "DELETE":
            match = _BOOK_ID_RE.match(path)
            if match:
                return self._delete_book(int(match.group(1)))
            match = _MEMBER_ID_RE.match(path)
            if match:
                return self._delete_member(int(match.group(1)))
        raise ApiError(HTTPStatus.NOT_FOUND, f"Route '{path}' ({method}) not found")

    # -- books ---------------------------------------------------------------

    def _get_book(self, book_id: int) -> Dict[str, Any]:
        rows = self.db.query("SELECT * FROM books WHERE id = ?", (book_id,))
        if not rows:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Book {book_id} not found")
        return dict(rows[0])

    def _list_books(self, params: Dict[str, List[str]]) -> Dict[str, Any]:
        page, page_size = self._paging(params)
        where: List[str] = []
        args: List[Any] = []
        title = (params.get("title") or [None])[0]
        author = (params.get("author") or [None])[0]
        if title:
            where.append("title LIKE ?")
            args.append(f"%{title}%")
        if author:
            where.append("author LIKE ?")
            args.append(f"%{author}%")
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        total = self.db.query(f"SELECT COUNT(*) AS n FROM books{clause}", args)[0]["n"]
        rows = self.db.query(
            f"SELECT * FROM books{clause} ORDER BY id LIMIT ? OFFSET ?",
            [*args, page_size, (page - 1) * page_size],
        )
        return self._paged_payload([dict(r) for r in rows], page, page_size, total)

    def _create_book(self) -> Dict[str, Any]:
        data = validate_book(self._read_json())
        book_id = self.db.execute(
            "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
            (data["title"], data["author"], data["year"]),
        )
        return self._get_book(book_id)

    def _update_book(self, book_id: int) -> Dict[str, Any]:
        self._get_book(book_id)
        data = validate_book(self._read_json())
        self.db.execute(
            "UPDATE books SET title = ?, author = ?, year = ? WHERE id = ?",
            (data["title"], data["author"], data["year"], book_id),
        )
        return self._get_book(book_id)

    def _delete_book(self, book_id: int) -> Dict[str, Any]:
        self._get_book(book_id)
        open_loans = self.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE book_id = ? AND returned_at IS NULL",
            (book_id,),
        )[0]["n"]
        if open_loans:
            raise ApiError(HTTPStatus.CONFLICT, "Book has open loans and cannot be deleted")
        self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        return {"deleted": True, "id": book_id}

    # -- members ---------------------------------------------------------------

    def _get_member(self, member_id: int) -> Dict[str, Any]:
        rows = self.db.query("SELECT * FROM members WHERE id = ?", (member_id,))
        if not rows:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Member {member_id} not found")
        return dict(rows[0])

    def _list_members(self, params: Dict[str, List[str]]) -> Dict[str, Any]:
        page, page_size = self._paging(params)
        total = self.db.query("SELECT COUNT(*) AS n FROM members")[0]["n"]
        rows = self.db.query(
            "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
            (page_size, (page - 1) * page_size),
        )
        return self._paged_payload([dict(r) for r in rows], page, page_size, total)

    def _create_member(self) -> Dict[str, Any]:
        data = validate_member(self._read_json())
        try:
            member_id = self.db.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                (data["name"], data["email"]),
            )
        except sqlite3.IntegrityError:
            raise ApiError(HTTPStatus.CONFLICT, "Email address already registered")
        return self._get_member(member_id)

    def _update_member(self, member_id: int) -> Dict[str, Any]:
        self._get_member(member_id)
        data = validate_member(self._read_json())
        try:
            self.db.execute(
                "UPDATE members SET name = ?, email = ? WHERE id = ?",
                (data["name"], data["email"], member_id),
            )
        except sqlite3.IntegrityError:
            raise ApiError(HTTPStatus.CONFLICT, "Email address already registered")
        return self._get_member(member_id)

    def _delete_member(self, member_id: int) -> Dict[str, Any]:
        self._get_member(member_id)
        open_loans = self.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND returned_at IS NULL",
            (member_id,),
        )[0]["n"]
        if open_loans:
            raise ApiError(HTTPStatus.CONFLICT, "Member has open loans and cannot be deleted")
        self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        return {"deleted": True, "id": member_id}

    # -- loans ---------------------------------------------------------------

    def _get_loan(self, loan_id: int) -> Dict[str, Any]:
        rows = self.db.query("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if not rows:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Loan {loan_id} not found")
        return dict(rows[0])

    def _list_loans(self, params: Dict[str, List[str]]) -> Dict[str, Any]:
        page, page_size = self._paging(params)
        where: List[str] = []
        args: List[Any] = []
        for field in ("book_id", "member_id"):
            raw = (params.get(field) or [None])[0]
            if raw is not None:
                try:
                    value = int(raw)
                except ValueError:
                    raise ApiError(HTTPStatus.BAD_REQUEST, f"'{field}' must be an integer")
                where.append(f"{field} = ?")
                args.append(value)
        if (params.get("open") or [""])[0].lower() == "true":
            where.append("returned_at IS NULL")
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        total = self.db.query(f"SELECT COUNT(*) AS n FROM loans{clause}", args)[0]["n"]
        rows = self.db.query(
            f"SELECT * FROM loans{clause} ORDER BY id LIMIT ? OFFSET ?",
            [*args, page_size, (page - 1) * page_size],
        )
        return self._paged_payload([dict(r) for r in rows], page, page_size, total)

    def _borrow(self) -> Dict[str, Any]:
        payload = self._read_json()
        if not isinstance(payload, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "Body must be a JSON object")
        book_id = clean_int(payload.get("book_id"), "book_id")
        member_id = clean_int(payload.get("member_id"), "member_id")
        if self.db.query("SELECT 1 FROM books WHERE id = ?", (book_id,)) == []:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Book {book_id} not found")
        if self.db.query("SELECT 1 FROM members WHERE id = ?", (member_id,)) == []:
            raise ApiError(HTTPStatus.NOT_FOUND, f"Member {member_id} not found")
        on_loan = self.db.query(
            "SELECT 1 FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
        )
        if on_loan:
            raise ApiError(HTTPStatus.CONFLICT, "Book is already on loan")
        open_count = self.db.query(
            "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND returned_at IS NULL",
            (member_id,),
        )[0]["n"]
        if open_count >= LOAN_LIMIT:
            raise ApiError(
                HTTPStatus.CONFLICT,
                f"Member already has {LOAN_LIMIT} open loans",
            )
        today = date.today().isoformat()
        due = (date.today() + timedelta(days=LOAN_DAYS)).isoformat()
        loan_id = self.db.execute(
            "INSERT INTO loans (book_id, member_id, borrowed_at, due_at) "
            "VALUES (?, ?, ?, ?)",
            (book_id, member_id, today, due),
        )
        return self._get_loan(loan_id)

    def _return_loan(self, loan_id: int) -> Dict[str, Any]:
        loan = self._get_loan(loan_id)
        if loan["returned_at"] is not None:
            raise ApiError(HTTPStatus.CONFLICT, "Loan has already been returned")
        self.db.execute(
            "UPDATE loans SET returned_at = ? WHERE id = ?",
            (date.today().isoformat(), loan_id),
        )
        return self._get_loan(loan_id)

    @staticmethod
    def _paged_payload(
        items: List[Dict[str, Any]], page: int, page_size: int, total: int
    ) -> Dict[str, Any]:
        pages = (total + page_size - 1) // page_size if total else 0
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": pages,
        }


def make_server(db: Database, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    handler_class = type("BoundLibraryHandler", (LibraryHandler,), {"db": db})
    return ThreadingHTTPServer((host, port), handler_class)


def main() -> None:
    db = Database()
    server = make_server(db)
    host, port = server.server_address[:2]
    print(f"Serving library API on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.db = Database()
        cls.server = make_server(cls.db, "127.0.0.1", 0)  # free port
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        self.db.reset()

    # -- helpers -----------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        raw: Optional[bytes] = None,
    ) -> Tuple[int, Any]:
        data = raw if raw is not None else (
            json.dumps(body).encode("utf-8") if body is not None else None
        )
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8") or "null")

    def create_book(self, title: str = "Book", author: str = "Author") -> Dict[str, Any]:
        status, data = self.request("POST", "/books", {"title": title, "author": author})
        self.assertEqual(status, 200)
        return data  # type: ignore[return-value]

    def create_member(self, name: str = "Ann", email: str = "ann@example.com") -> Dict[str, Any]:
        status, data = self.request(
            "POST", "/members", {"name": name, "email": email}
        )
        self.assertEqual(status, 200)
        return data  # type: ignore[return-value]

    # -- books ---------------------------------------------------------------

    def test_book_crud(self) -> None:
        status, book = self.request(
            "POST", "/books", {"title": "Dune", "author": "Herbert", "year": 1965}
        )
        self.assertEqual(status, 200)
        self.assertEqual(book["title"], "Dune")
        book_id = book["id"]

        status, fetched = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["author"], "Herbert")

        status, updated = self.request(
            "PUT", f"/books/{book_id}", {"title": "Dune Revised", "author": "Herbert"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Dune Revised")
        self.assertIsNone(updated["year"])

        status, deleted = self.request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(deleted, {"deleted": True, "id": book_id})

        status, _ = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 404)

    def test_book_list_paging(self) -> None:
        for i in range(5):
            self.create_book(title=f"B{i}", author="A")
        status, page1 = self.request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(page1["total"], 5)
        self.assertEqual(page1["pages"], 3)
        self.assertEqual(len(page1["items"]), 2)
        status, page3 = self.request("GET", "/books?page=3&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(page3["items"]), 1)

    def test_book_search_title_and_author(self) -> None:
        self.create_book(title="Python Basics", author="Guido")
        self.create_book(title="Java Basics", author="James")
        self.create_book(title="Advanced Python", author="Guido")
        status, data = self.request("GET", "/books?title=basics")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        status, data = self.request("GET", "/books?author=guido")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        status, data = self.request("GET", "/books?title=python&author=james")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 0)

    def test_book_validation_errors(self) -> None:
        status, body = self.request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, _ = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {"title": 5, "author": "X"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", {"title": "T", "author": "A", "year": "x"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", ["not", "an", "object"])
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books", raw=b"{invalid json")
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/books")
        self.assertEqual(status, 400)

    def test_book_update_and_get_404(self) -> None:
        status, _ = self.request("GET", "/books/999")
        self.assertEqual(status, 404)
        status, _ = self.request("PUT", "/books/999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", "/books/999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        status, body = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    # -- members ---------------------------------------------------------------

    def test_member_crud(self) -> None:
        status, member = self.request(
            "POST", "/members", {"name": "Ann", "email": "Ann@Example.com"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(member["email"], "ann@example.com")
        member_id = member["id"]

        status, fetched = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["name"], "Ann")

        status, updated = self.request(
            "PUT", f"/members/{member_id}", {"name": "Anna", "email": "anna@example.com"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Anna")

        status, listing = self.request("GET", "/members")
        self.assertEqual(status, 200)
        self.assertEqual(listing["total"], 1)

        status, deleted = self.request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(deleted, {"deleted": True, "id": member_id})
        status, _ = self.request("GET", f"/members/{member_id}")
        self.assertEqual(status, 404)

    def test_member_validation_and_conflicts(self) -> None:
        status, _ = self.request("POST", "/members", {"name": "Ann"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/members", {"name": "Ann", "email": "not-an-email"})
        self.assertEqual(status, 400)
        self.create_member(email="dup@example.com")
        status, body = self.request(
            "POST", "/members", {"name": "Bob", "email": "dup@example.com"}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", body)
        status, _ = self.request("GET", "/members/4242")
        self.assertEqual(status, 404)

    # -- loans ---------------------------------------------------------------

    def test_borrow_and_return(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, loan = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)
        self.assertEqual(loan["book_id"], book["id"])
        self.assertIsNone(loan["returned_at"])
        self.assertEqual(
            loan["due_at"], (date.today() + timedelta(days=LOAN_DAYS)).isoformat()
        )

        status, fetched = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], loan["id"])

        status, returned = self.request("PUT", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned["returned_at"])

        status, again = self.request("PUT", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_borrow_validation(self) -> None:
        status, _ = self.request("POST", "/loans", {"member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self.request(
            "POST", "/loans", {"book_id": "x", "member_id": 1}
        )
        self.assertEqual(status, 400)
        member = self.create_member()
        status, _ = self.request(
            "POST", "/loans", {"book_id": 999, "member_id": member["id"]}
        )
        self.assertEqual(status, 404)
        status, _ = self.request(
            "POST", "/loans", {"book_id": 1, "member_id": 999}
        )
        self.assertEqual(status, 404)

    def test_borrow_limit_of_three(self) -> None:
        member = self.create_member()
        books = [self.create_book(title=f"B{i}") for i in range(4)]
        for book in books[:LOAN_LIMIT]:
            status, _ = self.request(
                "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
            self.assertEqual(status, 200)
        status, body = self.request(
            "POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", body)
        # After returning one loan the member can borrow again.
        loans = self.request("GET", "/loans?open=true")[1]
        self.assertEqual(loans["total"], LOAN_LIMIT)
        self.request("PUT", f"/loans/{loans['items'][0]['id']}/return")
        status, _ = self.request(
            "POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 200)

    def test_borrow_book_already_on_loan(self) -> None:
        book = self.create_book()
        m1 = self.create_member(name="A", email="a@example.com")
        m2 = self.create_member(name="B", email="b@example.com")
        status, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": m1["id"]}
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": m2["id"]}
        )
        self.assertEqual(status, 409)

    def test_loan_list_paging_and_filters(self) -> None:
        member = self.create_member()
        books = [self.create_book(title=f"B{i}") for i in range(3)]
        for book in books:
            self.request(
                "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
        status, loans = self.request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(loans["total"], 3)
        status, page = self.request("GET", "/loans?page_size=2&page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(page["items"]), 1)
        status, _ = self.request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/loans/999")
        self.assertEqual(status, 404)

    def test_unknown_routes_and_methods(self) -> None:
        status, body = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, _ = self.request("POST", "/books/1")  # POST on id route not defined
        self.assertEqual(status, 404)
        status, _ = self.request("GET", "/loans/1/return")  # wrong method
        self.assertEqual(status, 404)


if __name__ == "__main__":
    import sys

    if "--run-tests" in sys.argv:
        unittest.main(argv=[sys.argv[0]], exit=False)
    else:
        main()
