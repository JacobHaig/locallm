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

DB_PATH = ":memory:"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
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
                email TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
            """
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json(handler: BaseHTTPRequestHandler) -> Optional[Dict[str, Any]]:
    length = int(handler.headers.get("Content-Length", 0) or 0)
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def error_response(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    json_response(handler, status, {"error": message})


def row_to_book(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "title": row["title"], "author": row["author"], "isbn": row["isbn"]}


def row_to_member(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


def row_to_loan(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "member_id": row["member_id"],
        "book_id": row["book_id"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
    }


def validate_book_payload(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    title = data.get("title") if isinstance(data.get("title"), str) else None
    author = data.get("author") if isinstance(data.get("author"), str) else None
    isbn = data.get("isbn")

    if not partial or "title" in data:
        if not title or not title.strip():
            return "title is required and must be a non-empty string"
    if not partial or "author" in data:
        if not author or not author.strip():
            return "author is required and must be a non-empty string"
    if isbn is not None and not isinstance(isbn, str):
        return "isbn must be a string"
    return None


def validate_member_payload(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    name = data.get("name") if isinstance(data.get("name"), str) else None
    email = data.get("email")

    if not partial or "name" in data:
        if not name or not name.strip():
            return "name is required and must be a non-empty string"
    if not partial or "email" in data:
        if email is not None and (not isinstance(email, str) or not email.strip()):
            return "email must be a non-empty string"
    return None


def parse_page(headers: Dict[str, str]) -> Tuple[int, int]:
    try:
        page = int(headers.get("X-Page", "1"))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(headers.get("X-Per-Page", "10"))
    except (TypeError, ValueError):
        per_page = 10
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 10
    return page, per_page


# ---------------------------------------------------------------------------
# Resource ID helpers
# ---------------------------------------------------------------------------

def next_id(cur: sqlite3.Cursor, table: str, col: str) -> int:
    cur.execute(f"SELECT COALESCE(MAX({col}), 0) AS m FROM {table}")
    return cur.fetchone()["m"] + 1


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    # -- lifecycle ---------------------------------------------------------
    def log_message(self, fmt: str, *args: Any) -> None:
        pass  # keep output quiet during tests

    # -- routing -----------------------------------------------------------
    def do_GET(self):  # noqa: N802
        parsed = self._parse_path()
        path = parsed["path"]
        if path.startswith("/books"):
            self._handle_books(parsed)
        elif path.startswith("/members"):
            self._handle_members(parsed)
        elif path.startswith("/loans"):
            self._handle_loans(parsed)
        elif path.startswith("/loans/"):
            self._handle_loan_by_id(parsed)
        else:
            json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        parsed = self._parse_path()
        path = parsed["path"]
        if path == "/books":
            self._create_book()
        elif path == "/members":
            self._create_member()
        elif path == "/loans":
            self._create_loan()
        else:
            json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_PUT(self):  # noqa: N802
        parsed = self._parse_path()
        path = parsed["path"]
        if path.startswith("/books/"):
            self._update_book(parsed)
        elif path.startswith("/members/"):
            self._update_member(parsed)
        else:
            json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_DELETE(self):  # noqa: N802
        parsed = self._parse_path()
        path = parsed["path"]
        if path.startswith("/books/"):
            self._delete_book(parsed)
        elif path.startswith("/members/"):
            self._delete_member(parsed)
        elif path.startswith("/loans/"):
            self._delete_loan(parsed)
        else:
            json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})

    # -- path parsing ------------------------------------------------------
    def _parse_path(self) -> Dict[str, Any]:
        parts = [p for p in self.path.split("?")[0].strip("/").split("/") if p]
        return {"path": "/" + "/".join(parts), "parts": parts}

    # -- books -------------------------------------------------------------
    def _handle_books(self, parsed: Dict[str, Any]) -> None:
        query = parsed["parts"]
        if len(query) != 1:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "invalid path"})
            return
        page, per_page = parse_page(self.headers)
        where: Dict[str, str] = {}
        params: List[str] = []
        title = self.headers.get("X-Title")
        author = self.headers.get("X-Author")
        if title:
            where["title"] = "title = ?"
            params.append(title)
        if author:
            where["author"] = "author = ?"
            params.append(author)
        where_sql = ("WHERE " + " AND ".join(where.keys())) if where else ""
        with get_conn() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM books {where_sql}", params
            ).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM books {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        items = [row_to_book(r) for r in rows]
        json_response(
            self,
            HTTPStatus.OK,
            {"items": items, "page": page, "per_page": per_page, "total": total},
        )

    def _create_book(self) -> None:
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_book_payload(data, partial=False)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        title = data["title"].strip()
        author = data["author"].strip()
        isbn = data.get("isbn")
        with get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                    (title, author, isbn),
                )
                bid = cur.lastrowid
            except sqlite3.IntegrityError:
                json_response(self, HTTPStatus.CONFLICT, {"error": "isbn already exists"})
                return
        json_response(self, HTTPStatus.CREATED, row_to_book(get_book(conn, bid)))

    def _update_book(self, parsed: Dict[str, Any]) -> None:
        bid = self._extract_id(parsed)
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_book_payload(data, partial=True)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        title = data.get("title")
        author = data.get("author")
        isbn = data.get("isbn")
        with get_conn() as conn:
            existing = get_book(conn, bid)
            if not existing:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            if title is not None:
                conn.execute("UPDATE books SET title = ? WHERE id = ?", (title.strip(), bid))
            if author is not None:
                conn.execute("UPDATE books SET author = ? WHERE id = ?", (author.strip(), bid))
            if isbn is not None:
                conn.execute("UPDATE books SET isbn = ? WHERE id = ?", (isbn, bid))
        json_response(self, HTTPStatus.OK, row_to_book(get_book(conn, bid)))

    def _delete_book(self, parsed: Dict[str, Any]) -> None:
        bid = self._extract_id(parsed)
        with get_conn() as conn:
            if get_book(conn, bid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            conn.execute("DELETE FROM books WHERE id = ?", (bid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})

    # -- members -----------------------------------------------------------
    def _handle_members(self, parsed: Dict[str, Any]) -> None:
        query = parsed["parts"]
        if len(query) != 1:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "invalid path"})
            return
        page, per_page = parse_page(self.headers)
        where: Dict[str, str] = {}
        params: List[str] = []
        name = self.headers.get("X-Name")
        email = self.headers.get("X-Email")
        if name:
            where["name"] = "name = ?"
            params.append(name)
        if email:
            where["email"] = "email = ?"
            params.append(email)
        where_sql = ("WHERE " + " AND ".join(where.keys())) if where else ""
        with get_conn() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM members {where_sql}", params
            ).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM members {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        items = [row_to_member(r) for r in rows]
        json_response(
            self,
            HTTPStatus.OK,
            {"items": items, "page": page, "per_page": per_page, "total": total},
        )

    def _create_member(self) -> None:
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_member_payload(data, partial=False)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        name = data["name"].strip()
        email = data.get("email")
        with get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO members (name, email) VALUES (?, ?)",
                    (name, email),
                )
                mid = cur.lastrowid
            except sqlite3.IntegrityError:
                json_response(self, HTTPStatus.CONFLICT, {"error": "email already exists"})
                return
        json_response(self, HTTPStatus.CREATED, row_to_member(get_member(conn, mid)))

    def _update_member(self, parsed: Dict[str, Any]) -> None:
        mid = self._extract_id(parsed)
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_member_payload(data, partial=True)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_conn() as conn:
            existing = get_member(conn, mid)
            if not existing:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            if data.get("name") is not None:
                conn.execute("UPDATE members SET name = ? WHERE id = ?", (data["name"].strip(), mid))
            if data.get("email") is not None:
                conn.execute("UPDATE members SET email = ? WHERE id = ?", (data["email"], mid))
        json_response(self, HTTPStatus.OK, row_to_member(get_member(conn, mid)))

    def _delete_member(self, parsed: Dict[str, Any]) -> None:
        mid = self._extract_id(parsed)
        with get_conn() as conn:
            if get_member(conn, mid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            conn.execute("DELETE FROM members WHERE id = ?", (mid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})

    # -- loans -------------------------------------------------------------
    def _handle_loans(self, parsed: Dict[str, Any]) -> None:
        query = parsed["parts"]
        if len(query) != 1:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "invalid path"})
            return
        page, per_page = parse_page(self.headers)
        where: Dict[str, str] = {}
        params: List[str] = []
        member_id = self.headers.get("X-Member-Id")
        book_id = self.headers.get("X-Book-Id")
        if member_id:
            where["member_id"] = "member_id = ?"
            params.append(int(member_id))
        if book_id:
            where["book_id"] = "book_id = ?"
            params.append(int(book_id))
        where_sql = ("WHERE " + " AND ".join(where.keys())) if where else ""
        with get_conn() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM loans {where_sql}", params
            ).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM loans {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        items = [row_to_loan(r) for r in rows]
        json_response(
            self,
            HTTPStatus.OK,
            {"items": items, "page": page, "per_page": per_page, "total": total},
        )

    def _handle_loan_by_id(self, parsed: Dict[str, Any]) -> None:
        lid = self._extract_id(parsed)
        with get_conn() as conn:
            row = get_loan(conn, lid)
            if row is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "loan not found"})
                return
            json_response(self, HTTPStatus.OK, row_to_loan(row))

    def _create_loan(self) -> None:
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        member_id = data.get("member_id")
        book_id = data.get("book_id")
        if not isinstance(member_id, int) or member_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "member_id must be a positive integer")
            return
        if not isinstance(book_id, int) or book_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "book_id must be a positive integer")
            return
        with get_conn() as conn:
            member = get_member(conn, member_id)
            if not member:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            book = get_book(conn, book_id)
            if not book:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            open_count = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()["c"]
            if open_count >= 3:
                json_response(self, HTTPStatus.BAD_REQUEST, {"error": "member has too many open loans (max 3)"})
                return
            existing = conn.execute(
                "SELECT id FROM loans WHERE member_id = ? AND book_id = ? AND returned_at IS NULL",
                (member_id, book_id),
            ).fetchone()
            if existing:
                json_response(self, HTTPStatus.CONFLICT, {"error": "member already has an open loan of this book"})
                return
            from datetime import datetime, timedelta, timezone
            now = datetime.now(timezone.utc)
            due = now + timedelta(days=14)
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)",
                (member_id, book_id, now.strftime("%Y-%m-%dT%H:%M:%S%z"), due.strftime("%Y-%m-%dT%H:%M:%S%z")),
            )
            lid = cur.lastrowid
        json_response(self, HTTPStatus.CREATED, row_to_loan(get_loan(conn, lid)))

    def _delete_loan(self, parsed: Dict[str, Any]) -> None:
        lid = self._extract_id(parsed)
        with get_conn() as conn:
            row = get_loan(conn, lid)
            if not row:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "loan not found"})
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (lid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})

    # -- borrow / return ---------------------------------------------------
    def do_POST(self):  # noqa: N802 (override for borrow/return)
        parsed = self._parse_path()
        path = parsed["path"]
        if path == "/loans/borrow":
            self._do_borrow(parsed)
        elif path == "/loans/return":
            self._do_return(parsed)
        else:
            super().do_POST()

    def _do_borrow(self, parsed: Dict[str, Any]) -> None:
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        member_id = data.get("member_id")
        book_id = data.get("book_id")
        if not isinstance(member_id, int) or member_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "member_id must be a positive integer")
            return
        if not isinstance(book_id, int) or book_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "book_id must be a positive integer")
            return
        with get_conn() as conn:
            member = get_member(conn, member_id)
            if not member:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            book = get_book(conn, book_id)
            if not book:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            open_count = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()["c"]
            if open_count >= 3:
                json_response(self, HTTPStatus.BAD_REQUEST, {"error": "member has too many open loans (max 3)"})
                return
            existing = conn.execute(
                "SELECT id FROM loans WHERE member_id = ? AND book_id = ? AND returned_at IS NULL",
                (member_id, book_id),
            ).fetchone()
            if existing:
                json_response(self, HTTPStatus.CONFLICT, {"error": "member already has an open loan of this book"})
                return
            from datetime import datetime, timedelta, timezone
            now = datetime.now(timezone.utc)
            due = now + timedelta(days=14)
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)",
                (member_id, book_id, now.strftime("%Y-%m-%dT%H:%M:%S%z"), due.strftime("%Y-%m-%dT%H:%M:%S%z")),
            )
            lid = cur.lastrowid
        json_response(self, HTTPStatus.CREATED, row_to_loan(get_loan(conn, lid)))

    def _do_return(self, parsed: Dict[str, Any]) -> None:
        lid = self._extract_id(parsed)
        with get_conn() as conn:
            row = get_loan(conn, lid)
            if not row:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "loan not found"})
                return
            if row["returned_at"] is not None:
                json_response(self, HTTPStatus.BAD_REQUEST, {"error": "loan already returned"})
                return
            conn.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?",
                (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z"), lid),
            )
        json_response(self, HTTPStatus.OK, row_to_loan(get_loan(conn, lid)))

    # -- internal helpers --------------------------------------------------
    def _extract_id(self, parsed: Dict[str, Any]) -> int:
        parts = parsed["parts"]
        if len(parts) != 2 or not parts[1].isdigit():
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "invalid id"})
            return -1
        return int(parts[1])

    # -- CRUD for books/members/loans --------------------------------------
    def _create_book(self) -> None:  # noqa: F811 (redefined above for routing clarity)
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_book_payload(data, partial=False)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        title = data["title"].strip()
        author = data["author"].strip()
        isbn = data.get("isbn")
        with get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                    (title, author, isbn),
                )
                bid = cur.lastrowid
            except sqlite3.IntegrityError:
                json_response(self, HTTPStatus.CONFLICT, {"error": "isbn already exists"})
                return
        json_response(self, HTTPStatus.CREATED, row_to_book(get_book(conn, bid)))

    def _update_book(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        bid = self._extract_id(parsed)
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_book_payload(data, partial=True)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_conn() as conn:
            if get_book(conn, bid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            if data.get("title") is not None:
                conn.execute("UPDATE books SET title = ? WHERE id = ?", (data["title"].strip(), bid))
            if data.get("author") is not None:
                conn.execute("UPDATE books SET author = ? WHERE id = ?", (data["author"].strip(), bid))
            if data.get("isbn") is not None:
                conn.execute("UPDATE books SET isbn = ? WHERE id = ?", (data["isbn"], bid))
        json_response(self, HTTPStatus.OK, row_to_book(get_book(conn, bid)))

    def _delete_book(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        bid = self._extract_id(parsed)
        with get_conn() as conn:
            if get_book(conn, bid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            conn.execute("DELETE FROM books WHERE id = ?", (bid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})

    def _create_member(self) -> None:  # noqa: F811
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_member_payload(data, partial=False)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        name = data["name"].strip()
        email = data.get("email")
        with get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO members (name, email) VALUES (?, ?)",
                    (name, email),
                )
                mid = cur.lastrowid
            except sqlite3.IntegrityError:
                json_response(self, HTTPStatus.CONFLICT, {"error": "email already exists"})
                return
        json_response(self, HTTPStatus.CREATED, row_to_member(get_member(conn, mid)))

    def _update_member(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        mid = self._extract_id(parsed)
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        err = validate_member_payload(data, partial=True)
        if err:
            error_response(self, HTTPStatus.BAD_REQUEST, err)
            return
        with get_conn() as conn:
            if get_member(conn, mid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            if data.get("name") is not None:
                conn.execute("UPDATE members SET name = ? WHERE id = ?", (data["name"].strip(), mid))
            if data.get("email") is not None:
                conn.execute("UPDATE members SET email = ? WHERE id = ?", (data["email"], mid))
        json_response(self, HTTPStatus.OK, row_to_member(get_member(conn, mid)))

    def _delete_member(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        mid = self._extract_id(parsed)
        with get_conn() as conn:
            if get_member(conn, mid) is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            conn.execute("DELETE FROM members WHERE id = ?", (mid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})

    def _create_loan(self) -> None:  # noqa: F811
        data = read_json(self)
        if data is None:
            error_response(self, HTTPStatus.BAD_REQUEST, "invalid JSON")
            return
        member_id = data.get("member_id")
        book_id = data.get("book_id")
        if not isinstance(member_id, int) or member_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "member_id must be a positive integer")
            return
        if not isinstance(book_id, int) or book_id < 1:
            error_response(self, HTTPStatus.BAD_REQUEST, "book_id must be a positive integer")
            return
        with get_conn() as conn:
            member = get_member(conn, member_id)
            if not member:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "member not found"})
                return
            book = get_book(conn, book_id)
            if not book:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "book not found"})
                return
            open_count = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()["c"]
            if open_count >= 3:
                json_response(self, HTTPStatus.BAD_REQUEST, {"error": "member has too many open loans (max 3)"})
                return
            existing = conn.execute(
                "SELECT id FROM loans WHERE member_id = ? AND book_id = ? AND returned_at IS NULL",
                (member_id, book_id),
            ).fetchone()
            if existing:
                json_response(self, HTTPStatus.CONFLICT, {"error": "member already has an open loan of this book"})
                return
            from datetime import datetime, timedelta, timezone
            now = datetime.now(timezone.utc)
            due = now + timedelta(days=14)
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)",
                (member_id, book_id, now.strftime("%Y-%m-%dT%H:%M:%S%z"), due.strftime("%Y-%m-%dT%H:%M:%S%z")),
            )
            lid = cur.lastrowid
        json_response(self, HTTPStatus.CREATED, row_to_loan(get_loan(conn, lid)))

    def _handle_loans(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        query = parsed["parts"]
        if len(query) != 1:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "invalid path"})
            return
        page, per_page = parse_page(self.headers)
        where: Dict[str, str] = {}
        params: List[str] = []
        member_id = self.headers.get("X-Member-Id")
        book_id = self.headers.get("X-Book-Id")
        if member_id:
            where["member_id"] = "member_id = ?"
            params.append(int(member_id))
        if book_id:
            where["book_id"] = "book_id = ?"
            params.append(int(book_id))
        where_sql = ("WHERE " + " AND ".join(where.keys())) if where else ""
        with get_conn() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM loans {where_sql}", params
            ).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM loans {where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        items = [row_to_loan(r) for r in rows]
        json_response(
            self,
            HTTPStatus.OK,
            {"items": items, "page": page, "per_page": per_page, "total": total},
        )

    def _handle_loan_by_id(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        lid = self._extract_id(parsed)
        with get_conn() as conn:
            row = get_loan(conn, lid)
            if row is None:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "loan not found"})
                return
            json_response(self, HTTPStatus.OK, row_to_loan(row))

    def _delete_loan(self, parsed: Dict[str, Any]) -> None:  # noqa: F811
        lid = self._extract_id(parsed)
        with get_conn() as conn:
            row = get_loan(conn, lid)
            if not row:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "loan not found"})
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (lid,))
        json_response(self, HTTPStatus.NO_CONTENT, {})


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def get_book(conn: sqlite3.Connection, book_id: int) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def get_member(conn: sqlite3.Connection, member_id: int) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()


def get_loan(conn: sqlite3.Connection, loan_id: int) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

def make_server() -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = make_server()
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.client = urllib.request

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()

    def _req(self, method: str, path: str, data: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None) -> Tuple[int, bytes]:
        import urllib.request as _ur
        url = self.base + path
        body = None
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)
        if data is not None:
            body = json.dumps(data).encode("utf-8")
        req = _ur.Request(url, data=body, headers=req_headers, method=method)
        with _ur.urlopen(req) as resp:
            return resp.status, resp.read()

    def test_create_book(self):
        status, body = self._req("POST", "/books", {"title": "Dune", "author": "Herbert", "isbn": "9780441172719"})
        self.assertEqual(status, HTTPStatus.CREATED)
        data = json.loads(body)
        self.assertEqual(data["title"], "Dune")
        self.assertEqual(data["author"], "Herbert")
        self.assertEqual(data["isbn"], "9780441172719")
        self.assertIn("id", data)

    def test_create_book_missing_fields(self):
        status, body = self._req("POST", "/books", {"title": "Only"})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        self.assertIn("error", json.loads(body))

    def test_create_book_invalid_json(self):
        import urllib.request as _ur
        url = self.base + "/books"
        req = _ur.Request(url, data=b"{not json", headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(_ur.HTTPError) as cm:
            with _ur.urlopen(req) as _:
                pass
        self.assertEqual(cm.exception.code, HTTPStatus.BAD_REQUEST)

    def test_list_books(self):
        status, body = self._req("GET", "/books")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["total"] >= 1, True)
        self.assertIn("items", data)

    def test_search_books(self):
        status, body = self._req("GET", "/books", headers={"X-Title": "Dune"})
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        for item in data["items"]:
            self.assertIn("Dune", item["title"])

    def test_get_book(self):
        status, body = self._req("POST", "/books", {"title": "1984", "author": "Orwell"})
        book_id = json.loads(body)["id"]
        status, body = self._req("GET", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(json.loads(body)["title"], "1984")

    def test_get_book_not_found(self):
        status, body = self._req("GET", "/books/999999")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_update_book(self):
        status, body = self._req("POST", "/books", {"title": "Old", "author": "A"})
        book_id = json.loads(body)["id"]
        status, body = self._req("PUT", f"/books/{book_id}", {"title": "New"})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(json.loads(body)["title"], "New")

    def test_update_book_not_found(self):
        status, body = self._req("PUT", "/books/999999", {"title": "X"})
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_delete_book(self):
        status, body = self._req("POST", "/books", {"title": "ToDelete", "author": "X"})
        book_id = json.loads(body)["id"]
        status, body = self._req("DELETE", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.NO_CONTENT)
        status, body = self._req("GET", f"/books/{book_id}")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_create_member(self):
        status, body = self._req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, HTTPStatus.CREATED)
        member_id = json.loads(body)["id"]
        self.assertEqual(json.loads(body)["name"], "Alice")

    def test_create_member_duplicate_email(self):
        self._req("POST", "/members", {"name": "Bob", "email": "alice@example.com"})
        status, body = self._req("POST", "/members", {"name": "Bob2", "email": "alice@example.com"})
        self.assertEqual(status, HTTPStatus.CONFLICT)

    def test_list_members(self):
        status, body = self._req("GET", "/members")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertIn("items", data)

    def test_create_loan(self):
        b = self._req("POST", "/books", {"title": "Loanable", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "Member", "email": "m@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, HTTPStatus.CREATED)
        loan = json.loads(body)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["book_id"], book_id)
        self.assertIsNotNone(loan["due_date"])

    def test_borrow_loop(self):
        b = self._req("POST", "/books", {"title": "Borrowable", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "Member2", "email": "m2@example.com"})
        member_id = json.loads(m[1])["id"]
        for i in range(3):
            status, body = self._req("POST", "/loans/borrow", {"member_id": member_id, "book_id": book_id})
            self.assertEqual(status, HTTPStatus.CREATED, f"borrow {i} failed: {body}")
        # 4th should fail
        status, body = self._req("POST", "/loans/borrow", {"member_id": member_id, "book_id": book_id})
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)

    def test_return_loan(self):
        b = self._req("POST", "/books", {"title": "Returnable", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "Member3", "email": "m3@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        loan_id = json.loads(body)["id"]
        status, body = self._req("POST", f"/loans/return/{loan_id}")
        self.assertEqual(status, HTTPStatus.OK)
        loan = json.loads(body)
        self.assertIsNotNone(loan["returned_at"])

    def test_return_already_returned(self):
        b = self._req("POST", "/books", {"title": "R2", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "Member4", "email": "m4@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        loan_id = json.loads(body)["id"]
        self._req("POST", f"/loans/return/{loan_id}")
        status, body = self._req("POST", f"/loans/return/{loan_id}")
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)

    def test_loan_not_found(self):
        status, body = self._req("POST", "/loans/return/999999")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)

    def test_paging(self):
        status, body = self._req("GET", "/books", headers={"X-Page": "1", "X-Per-Page": "5"})
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertEqual(data["per_page"], 5)
        self.assertLessEqual(len(data["items"]), 5)

    def test_loans_list(self):
        status, body = self._req("GET", "/loans")
        self.assertEqual(status, HTTPStatus.OK)
        data = json.loads(body)
        self.assertIn("items", data)

    def test_delete_loan(self):
        b = self._req("POST", "/books", {"title": "DelLoan", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "Member5", "email": "m5@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        loan_id = json.loads(body)["id"]
        status, body = self._req("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, HTTPStatus.NO_CONTENT)

    def test_invalid_id(self):
        status, body = self._req("DELETE", "/books/notanumber")
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)

    def test_member_update(self):
        m = self._req("POST", "/members", {"name": "Orig", "email": "o@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("PUT", f"/members/{member_id}", {"email": "new@example.com"})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(json.loads(body)["email"], "new@example.com")

    def test_member_partial_update(self):
        m = self._req("POST", "/members", {"name": "Orig2", "email": "e2@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("PUT", f"/members/{member_id}", {"name": "Renamed"})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(json.loads(body)["name"], "Renamed")

    def test_book_partial_update(self):
        b = self._req("POST", "/books", {"title": "Full", "author": "A", "isbn": "123"})
        book_id = json.loads(b[1])["id"]
        status, body = self._req("PUT", f"/books/{book_id}", {"author": "B"})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(json.loads(body)["author"], "B")

    def test_delete_member_cascade(self):
        b = self._req("POST", "/books", {"title": "Cascade", "author": "A"})
        book_id = json.loads(b[1])["id"]
        m = self._req("POST", "/members", {"name": "ToDeleteMember", "email": "del@example.com"})
        member_id = json.loads(m[1])["id"]
        status, body = self._req("POST", "/loans", {"member_id": member_id, "book_id": book_id})
        loan_id = json.loads(body)["id"]
        status, body = self._req("DELETE", f"/members/{member_id}")
        self.assertEqual(status, HTTPStatus.NO_CONTENT)
        status, body = self._req("GET", f"/loans/{loan_id}")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)


if __name__ == "__main__":
    import urllib.request  # noqa: E402 (used in tests)
    unittest.main()
