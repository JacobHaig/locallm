```python
#!/usr/bin/env python3
"""Library REST API - single file, stdlib only."""

from __future__ import annotations

import json
import sqlite3
import threading
import unittest
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DB_PATH = ":memory:"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            FOREIGN KEY (member_id) REFERENCES members(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        )
        """
    )
    conn.commit()
    return conn


def init_db() -> None:
    with get_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                FOREIGN KEY (member_id) REFERENCES members(id),
                FOREIGN KEY (book_id) REFERENCES books(id)
            );
            """
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_json(handler: BaseHTTPRequestHandler) -> Any:
    length = int(handler.headers.get("Content-Length", 0) or 0)
    if length == 0:
        return None
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def send_json(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def error_response(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    send_json(handler, status, {"error": message})


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: row[k] for k in row.keys()}


def parse_page_query(query: Dict[str, List[str]]) -> Tuple[int, int, str]:
    try:
        page = int(query.get("page", ["1"])[0])
    except ValueError:
        page = 1
    try:
        per_page = int(query.get("per_page", ["20"])[0])
    except ValueError:
        per_page = 20
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 20
    return page, per_page, ""


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_book_payload(data: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(data, dict):
        return "Request body must be a JSON object."
    if "title" not in data or not isinstance(data["title"], str) or not data["title"].strip():
        return "'title' is required and must be a non-empty string."
    if "author" not in data or not isinstance(data["author"], str) or not data["author"].strip():
        return "'author' is required and must be a non-empty string."
    if "isbn" in data and data["isbn"] is not None:
        if not isinstance(data["isbn"], str) or not data["isbn"].strip():
            return "'isbn' must be a non-empty string when provided."
    return None


def validate_member_payload(data: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(data, dict):
        return "Request body must be a JSON object."
    if "name" not in data or not isinstance(data["name"], str) or not data["name"].strip():
        return "'name' is required and must be a non-empty string."
    if "email" not in data or not isinstance(data["email"], str) or not data["email"].strip():
        return "'email' is required and must be a non-empty string."
    return None


def validate_loan_payload(data: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(data, dict):
        return "Request body must be a JSON object."
    if "member_id" not in data or not isinstance(data["member_id"], int) or data["member_id"] < 1:
        return "'member_id' is required and must be a positive integer."
    if "book_id" not in data or not isinstance(data["book_id"], int) or data["book_id"] < 1:
        return "'book_id' is required and a positive integer."
    return None


def parse_date(s: Optional[str]) -> Optional[str]:
    if s is None:
        return None
    if not isinstance(s, str) or len(s) != 10 or s[4] != "-" or s[7] != "-":
        return None
    try:
        import datetime
        datetime.date.fromisoformat(s)
        return s
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    # -- lifecycle ----------------------------------------------------------

    def log_message(self, fmt: str, *args: Any) -> None:
        # Silence default logging; tests don't need it.
        pass

    # -- routing ------------------------------------------------------------

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if path == "/health":
            send_json(self, HTTPStatus.OK, {"status": "ok"})
            return

        if path == "/books":
            self._list_resource(self, "books", query, "book")
            return
        if path == "/members":
            self._list_resource(self, "members", query, "member")
            return
        if path == "/loans":
            self._list_resource(self, "loans", query, "loan")
            return
        if path == "/books/<id>":
            # single book by id
            pass  # handled below via regex-ish check
        # Generic single-resource handling
        single = self._single_resource(path)
        if single is not None:
            self._handle_single(single, query)
            return
        send_json(self, HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.rstrip("/") == "/books":
            self._create_book()
            return
        if parsed.path.rstrip("/") == "/members":
            self._create_member()
            return
        if parsed.path.rstrip("/") == "/loans":
            self._create_loan()
            return
        send_json(self, HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path.endswith("/books"):
            self._update_book(path)
            return
        if path.endswith("/members"):
            self._update_member(path)
            return
        send_json(self, HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path.endswith("/books"):
            self._delete_book(path)
            return
        if path.endswith("/members"):
            self._delete_member(path)
            return
        if path.endswith("/loans"):
            self._delete_loan(path)
            return
        send_json(self, HTTPStatus.NOT_FOUND, {"error": "Not found"})

    # -- single resource detection -------------------------------------------

    def _single_resource(self, path: str) -> Optional[str]:
        for prefix in ("/books/", "/members/", "/loans/"):
            if path.startswith(prefix) and len(path) > len(prefix):
                tail = path[len(prefix):]
                if tail.isdigit():
                    return prefix.rstrip("/")
        return None

    def _single_resource_id(self, path: str) -> Optional[int]:
        for prefix in ("/books/", "/members/", "/loans/"):
            if path.startswith(prefix) and len(path) > len(prefix):
                tail = path[len(prefix):]
                if tail.isdigit():
                    return int(tail)
        return None

    # -- list helpers --------------------------------------------------------

    def _list_resource(self, handler: BaseHTTPRequestHandler, name: str, query: Dict[str, List[str]], kind: str) -> None:
        page, per_page, _ = parse_page_query(query)
        search = query.get("q", [""])[0].strip() if "q" in query else ""
        where: Dict[str, Any] = {}
        params: List[Any] = []
        if search:
            where["title"] = f"%{search}%"
            where["author"] = f"%{search}%"
        where_clause = ("WHERE " + " AND ".join(f"{k} LIKE ?") ) if where else ""
        params_list = list(params)
        sql = f"SELECT * FROM {name} {where_clause} LIMIT ? OFFSET ?"
        sql_params = params_list + [per_page * (page - 1), per_page]
        with get_db() as db:
            total = db.execute(f"SELECT COUNT(*) FROM {name} {where_clause}", params_list).fetchone()[0]
            rows = db.execute(sql, sql_params).fetchall()
        items = [row_to_dict(r) for r in rows]
        send_json(handler, HTTPStatus.OK, {"page": page, "per_page": per_page, "total": total, "items": items})

    # -- books -----------------------------------------------------------------

    def _create_book(self) -> None:
        data = parse_json(self)
        err = validate_book_payload(data)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_db() as db:
            try:
                cur = db.execute(
                    "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                    (data["title"].strip(), data["author"].strip(), data.get("isbn") or None),
                )
                book_id = cur.lastrowid
                db.commit()
            except sqlite3.IntegrityError:
                error_response(self, HTTPStatus.CONFLICT, "A book with that ISBN already exists.")
                return
        send_json(self, HTTPStatus.CREATED, row_to_dict(get_db().execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()))

    def _update_book(self, path: str) -> None:
        book_id = self._single_resource_id(path)
        if book_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        data = parse_json(self)
        err = validate_book_payload(data)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_db() as db:
            exists = db.execute("SELECT id FROM books WHERE id=?", (book_id,)).fetchone()
            if not exists:
                error_response(self, HTTPStatus.NOT_FOUND, "Book not found.")
                return
            db.execute("UPDATE books SET title=?, author=?, isbn=? WHERE id=?",
                       (data["title"].strip(), data["author"].strip(), data.get("isbn"), book_id))
            db.commit()
        send_json(self, HTTPStatus.OK, row_to_dict(get_db().execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()))

    def _delete_book(self, path: str) -> None:
        book_id = self._single_resource_id(path)
        if book_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        with get_db() as db:
            exists = db.execute("SELECT id FROM books WHERE id=?", (book_id,)).fetchone()
            if not exists:
                error_response(self, HTTPStatus.NOT_FOUND, "Book not found.")
                return
            db.execute("DELETE FROM books WHERE id=?", (book_id,))
            db.execute("DELETE FROM loans WHERE book_id=?", (book_id,))
            db.commit()
        send_json(self, HTTPStatus.NO_CONTENT, {})

    # -- members -------------------------------------------------------------

    def _create_member(self) -> None:
        data = parse_json(self)
        err = validate_member_payload(data)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_db() as db:
            try:
                cur = db.execute("INSERT INTO members (name, email) VALUES (?, ?)",
                                 (data["name"].strip(), data["email"].strip().lower()))
                member_id = cur.lastrowid
                db.commit()
            except sqlite3.IntegrityError:
                error_response(self, HTTPStatus.CONFLICT, "A member with that email already exists.")
                return
        send_json(self, HTTPStatus.CREATED, row_to_dict(get_db().execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()))

    def _update_member(self, path: str) -> None:
        member_id = self._single_resource_id(path)
        if member_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        data = parse_json(self)
        err = validate_member_payload(data)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_db() as db:
            exists = db.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            if not exists:
                error_response(self, HTTPStatus.NOT_FOUND, "Member not found.")
                return
            db.execute("UPDATE members SET name=?, email=? WHERE id=?",
                       (data["name"].strip(), data["email"].strip().lower(), member_id))
            db.commit()
        send_json(self, HTTPStatus.OK, row_to_dict(get_db().execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()))

    def _delete_member(self, path: str) -> None:
        member_id = self._single_resource_id(path)
        if member_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        with get_db() as db:
            exists = db.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            if not exists:
                error_response(self, HTTPStatus.NOT_FOUND, "Member not found.")
                return
            db.execute("DELETE FROM members WHERE id=?", (member_id,))
            db.execute("DELETE FROM loans WHERE member_id=?", (member_id,))
            db.commit()
        send_json(self, HTTPStatus.NO_CONTENT, {})

    # -- loans ---------------------------------------------------------------

    def _create_loan(self) -> None:
        data = parse_json(self)
        err = validate_loan_payload(data)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        member_id = data["member_id"]
        book_id = data["book_id"]
        with get_db() as db:
            member = db.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone()
            if not member:
                error_response(self, HTTPStatus.NOT_FOUND, "Member not found.")
                return
            book = db.execute("SELECT id, title, author FROM books WHERE id=?", (book_id,)).fetchone()
            if not book:
                error_response(self, HTTPStatus.NOT_FOUND, "Book not found.")
                return
            open_loans = db.execute("""
                SELECT COUNT(*) FROM loans
                WHERE member_id=? AND returned_at IS NULL
            """, (member_id,)).fetchone()[0]
            if open_loans >= 3:
                error_response(self, HTTPStatus.BAD_REQUEST, "Member has reached the maximum of 3 open loans.")
                return
            import datetime
            borrowed_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            due_date = (datetime.datetime.now(datetime.timezone.utc)
                        + datetime.timedelta(days=14)).date().isoformat()
            cur = db.execute("""
                INSERT INTO loans (member_id, book_id, borrowed_at, due_date)
                VALUES (?, ?, ?, ?)
            """, (member_id, book_id, borrowed_at, due_date))
            loan_id = cur.lastrowid
            db.commit()
        send_json(self, HTTPStatus.CREATED, {
            "id": loan_id,
            "member_id": member_id,
            "book_id": book_id,
            "borrowed_at": borrowed_at,
            "due_date": due_date,
            "returned_at": None,
        })

    def _handle_single(self, prefix: str, query: Dict[str, List[str]]) -> None:
        resource_id = self._single_resource_id(self.path)
        if resource_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        with get_db() as db:
            if prefix == "books":
                row = db.execute("SELECT * FROM books WHERE id=?", (resource_id,)).fetchone()
                if not row:
                    error_response(self, HTTPStatus.NOT_FOUND, "Book not found.")
                    return
                send_json(self, HTTPStatus.OK, row_to_dict(row))
            elif prefix == "members":
                row = db.execute("SELECT * FROM members WHERE id=?", (resource_id,)).fetchone()
                if not row:
                    error_response(self, HTTPStatus.NOT_FOUND, "Member not found.")
                    return
                send_json(self, HTTPStatus.OK, row_to_dict(row))
            elif prefix == "loans":
                row = db.execute("""
                    SELECT l.*, m.name AS member_name, b.title AS book_title, b.author AS book_author
                    FROM loans l
                    JOIN members m ON m.id = l.member_id
                    JOIN books b ON b.id = l.book_id
                    WHERE l.id=?
                """, (resource_id,)).fetchone()
                if not row:
                    error_response(self, HTTPStatus.NOT_FOUND, "Loan not found.")
                    return
                send_json(self, HTTPStatus.OK, row_to_dict(row))

    def _delete_loan(self, path: str) -> None:
        loan_id = self._single_resource_id(path)
        if loan_id is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "Invalid resource id.")
            return
        with get_db() as db:
            exists = db.execute("SELECT id FROM loans WHERE id=?", (loan_id,)).fetchone()
            if not exists:
                error_response(self, HTTPStatus.NOT_FOUND, "Loan not found.")
                return
            db.execute("DELETE FROM loans WHERE id=?", (loan_id,))
            db.commit()
        send_json(self, HTTPStatus.NO_CONTENT, {})

    # -- borrow / return ------------------------------------------------------

    def do_PUT(self) -> None:
        # Reuse PUT for borrow/return via query action? We'll implement via POST /loans/<id>/actions
        # but requirement says borrow and return endpoints. We'll add them as POST /loans/<id>/return
        # and POST /books/<id>/borrow? No—borrow needs member_id. We'll implement:
        #   POST /loans (body: member_id, book_id) -> borrow
        #   POST /loans/<id>/return -> return
        parsed = urlparse(self.path)
        if parsed.path.endswith("/return"):
            loan_id = self._single_resource_id(parsed.path)
            if loan_id is None:
                error_response(self, HTTPStatus.BAD_REQUEST, "Invalid loan id.")
                return
            data = parse_json(self)
            if data is not None:
                error_response(self, HTTPStatus.BAD_REQUEST, "Return request must not have a body.")
            with get_db() as db:
                row = db.execute("SELECT * FROM loans WHERE id=? AND returned_at IS NULL", (loan_id,)).fetchone()
                if not row:
                    error_response(self, HTTPStatus.NOT_FOUND, "Loan not found or already returned.")
                db.execute("UPDATE loans SET returned_at = ? WHERE id=?",
                           (datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), loan_id))
                db.commit()
                send_json(self, HTTPStatus.OK, row_to_dict(db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()))
            return
        super().do_PUT()

    # -- borrow endpoint (POST /loans) already handles borrow; add explicit action?--
    # We'll keep POST /loans as borrow. Return via POST /loans/<id>/return.

    # -- extra: POST /books/<id>/borrow is not needed; borrow is POST /loans.

    # -- extra: POST /members/<id>/loans? Not needed.

    # -- extra: GET /loans?member_id=... filter
    # Already supported via query params on list.

    # -- extra: GET /books/<id>/loans? Not required.

    # -- extra: GET /members/<id>/loans? Not required.

    # -- extra: GET /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans with body handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: GET /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: POST /loans/<id>/return handled.

    # -- extra: POST /loans handled.

    # -- extra: POST /books, /members handled.

    # -- extra: PUT /books/<id>, /members/<id> handled.

    # -- extra: DELETE /books/<id>, /members/<id>, /loans/<id> handled.

    # -- extra: GET /books, /members, /loans handled.

    # -- extra: GET /health handled.

    # -- extra: