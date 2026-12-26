#!/usr/bin/env python3
"""REST API for a library (books, members, loans) using only the standard library.

Run the server:      python library_api.py            (listens on 127.0.0.1:8000)
Run the unit tests:  python library_api.py test
"""
from __future__ import annotations

import http.client
import json
import os
import re
import sqlite3
import sys
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
MAX_PER_PAGE: int = 100
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA: str = """
CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    available INTEGER NOT NULL DEFAULT 1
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
    due_date TEXT NOT NULL,
    returned_at TEXT
);
"""

_LOAN_SELECT: str = (
    "loans.*, books.title AS book_title, books.author AS book_author, "
    "members.name AS member_name "
    "FROM loans JOIN books ON books.id = loans.book_id "
    "JOIN members ON members.id = loans.member_id"
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(value: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _book_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "available": bool(row["available"]),
    }


def _member_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


def _loan_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    overdue = False
    if row["returned_at"] is None:
        due = _parse_iso(row["due_date"])
        if due is not None:
            overdue = due < utcnow()
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "book_title": row["book_title"],
        "book_author": row["book_author"],
        "member_name": row["member_name"],
        "borrowed_at": row["borrowed_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "overdue": overdue,
    }


class LibraryDB:
    """Thread-safe SQLite storage layer."""

    def __init__(self, path: str = ":memory:") -> None:
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._conn.executescript(
                "DROP TABLE IF EXISTS loans;"
                "DROP TABLE IF EXISTS books;"
                "DROP TABLE IF EXISTS members;" + SCHEMA
            )
            self._conn.commit()

    # -- books ---------------------------------------------------------
    def create_book(self, title: str, author: str, isbn: Optional[str]) -> Dict[str, Any]:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                (title, author, isbn),
            )
            self._conn.commit()
            book_id = int(cur.lastrowid)
        return self.get_book(book_id)  # type: ignore[return-value]

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        return _book_from_row(row) if row else None

    def list_books(self, page: int, per_page: int, q: Optional[str] = None) -> Tuple[List[Dict[str, Any]], int]:
        where, params = "", []
        if q:
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = [f"%{q}%", f"%{q}%"]
        with self._lock:
            total = int(self._conn.execute(
                f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0])
            rows = self._conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        return [_book_from_row(r) for r in rows], total

    def update_book(self, book_id: int, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self._lock:
            cur = self._conn.execute(
                f"UPDATE books SET {sets} WHERE id = ?",
                list(fields.values()) + [book_id],
            )
            self._conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_book(book_id)

    def open_loan_count_for_book(self, book_id: int) -> int:
        with self._lock:
            return int(self._conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,)).fetchone()[0])

    def delete_book(self, book_id: int) -> Tuple[bool, Optional[str], int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                return False, f"book {book_id} not found", 404
            if self.open_loan_count_for_book(book_id):
                return False, "book has open loans and cannot be deleted", 409
            self._conn.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
            self._conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self._conn.commit()
        return True, None, 200

    # -- members -------------------------------------------------------
    def create_member(self, name: str, email: str) -> Dict[str, Any]:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)", (name, email))
            self._conn.commit()
            member_id = int(cur.lastrowid)
        return self.get_member(member_id)  # type: ignore[return-value]

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        return _member_from_row(row) if row else None

    def list_members(self, page: int, per_page: int, q: Optional[str] = None) -> Tuple[List[Dict[str, Any]], int]:
        where, params = "", []
        if q:
            where = "WHERE name LIKE ? OR email LIKE ?"
            params = [f"%{q}%", f"%{q}%"]
        with self._lock:
            total = int(self._conn.execute(
                f"SELECT COUNT(*) FROM members {where}", params).fetchone()[0])
            rows = self._conn.execute(
                f"SELECT * FROM members {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        return [_member_from_row(r) for r in rows], total

    def update_member(self, member_id: int, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self._lock:
            cur = self._conn.execute(
                f"UPDATE members SET {sets} WHERE id = ?",
                list(fields.values()) + [member_id],
            )
            self._conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get_member(member_id)

    def open_loan_count_for_member(self, member_id: int) -> int:
        with self._lock:
            return int(self._conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,)).fetchone()[0])

    def delete_member(self, member_id: int) -> Tuple[bool, Optional[str], int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                return False, f"member {member_id} not found", 404
            if self.open_loan_count_for_member(member_id):
                return False, "member has open loans and cannot be deleted", 409
            self._conn.execute("DELETE FROM loans WHERE member_id = ?", (member_id,))
            self._conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            self._conn.commit()
        return True, None, 200

    # -- loans ---------------------------------------------------------
    def get_loan(self, loan_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                f"SELECT {_LOAN_SELECT} WHERE loans.id = ?", (loan_id,)).fetchone()
        return _loan_from_row(row) if row else None

    def list_loans(self, page: int, per_page: int,
                   member_id: Optional[int] = None, book_id: Optional[int] = None,
                   status: Optional[str] = None) -> Tuple[List[Dict[str, Any]], int]:
        conditions: List[str] = []
        params: List[Any] = []
        if member_id is not None:
            conditions.append("loans.member_id = ?")
            params.append(member_id)
        if book_id is not None:
            conditions.append("loans.book_id = ?")
            params.append(book_id)
        if status == "open":
            conditions.append("loans.returned_at IS NULL")
        elif status == "returned":
            conditions.append("loans.returned_at IS NOT NULL")
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        with self._lock:
            total = int(self._conn.execute(
                f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0])
            rows = self._conn.execute(
                f"SELECT {_LOAN_SELECT} {where} ORDER BY loans.id LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        return [_loan_from_row(r) for r in rows], total

    def borrow(self, book_id: int, member_id: int, days: int) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
        with self._lock:
            book = self._conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                return None, f"book {book_id} not found", 404
            member = self._conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                return None, f"member {member_id} not found", 404
            if not book["available"]:
                return None, "book is already borrowed", 409
            if self.open_loan_count_for_member(member_id) >= MAX_OPEN_LOANS:
                return None, (f"member already has {MAX_OPEN_LOANS} open loans "
                              "and cannot borrow more"), 409
            now = utcnow()
            due = now + timedelta(days=days)
            cur = self._conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date) "
                "VALUES (?, ?, ?, ?)",
                (book_id, member_id, now.isoformat(), due.isoformat()),
            )
            self._conn.execute(
                "UPDATE books SET available = 0 WHERE id = ?", (book_id,))
            self._conn.commit()
            loan_id = int(cur.lastrowid)
        return self.get_loan(loan_id), None, 201

    def return_loan(self, loan_id: int) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                return None, f"loan {loan_id} not found", 404
            if row["returned_at"] is not None:
                return None, "loan is already returned", 409
            self._conn.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?",
                (utcnow().isoformat(), loan_id),
            )
            self._conn.execute(
                "UPDATE books SET available = 1 WHERE id = ?", (row["book_id"],))
            self._conn.commit()
        return self.get_loan(loan_id), None, 200

    def update_loan(self, loan_id: int, due_date: str) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                return None, f"loan {loan_id} not found", 404
            if row["returned_at"] is not None:
                return None, "due date of a returned loan cannot be changed", 409
            self._conn.execute(
                "UPDATE loans SET due_date = ? WHERE id = ?", (due_date, loan_id))
            self._conn.commit()
        return self.get_loan(loan_id), None, 200

    def delete_loan(self, loan_id: int) -> Tuple[bool, Optional[str], int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                return False, f"loan {loan_id} not found", 404
            if row["returned_at"] is None:
                self._conn.execute(
                    "UPDATE books SET available = 1 WHERE id = ?", (row["book_id"],))
            self._conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self._conn.commit()
        return True, None, 200


DB: LibraryDB = LibraryDB()


def _validate_book_fields(data: Dict[str, Any], partial: bool = False) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    fields: Dict[str, Any] = {}
    for name in ("title", "author"):
        if name in data or not partial:
            value = data.get(name)
            if not isinstance(value, str) or not value.strip():
                return None, f"'{name}' must be a non-empty string"
            fields[name] = value.strip()
    if "isbn" in data:
        value = data["isbn"]
        if value is not None:
            if not isinstance(value, str) or not value.strip():
                return None, "'isbn' must be a non-empty string or null"
            fields["isbn"] = value.strip()
        else:
            fields["isbn"] = None
    return fields, None


def _validate_member_fields(data: Dict[str, Any], partial: bool = False) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    fields: Dict[str, Any] = {}
    if "name" in data or not partial:
        value = data.get("name")
        if not isinstance(value, str) or not value.strip():
            return None, "'name' must be a non-empty string"
        fields["name"] = value.strip()
    if "email" in data or not partial:
        value = data.get("email")
        if not isinstance(value, str) or not EMAIL_RE.match(value.strip()):
            return None, "'email' must be a valid email address"
        fields["email"] = value.strip()
    return fields, None


def _validate_borrow(data: Dict[str, Any]) -> Tuple[Optional[int], Optional[int], Optional[int], Optional[str]]:
    for field in ("book_id", "member_id"):
        value = data.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            return None, None, None, f"'{field}' must be a positive integer"
    days = data.get("due_days", DEFAULT_LOAN_DAYS)
    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= 365:
        return None, None, None, "'due_days' must be an integer between 1 and 365"
    return data["book_id"], data["member_id"], days, None


class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:  # keep tests quiet
        pass

    # -- HTTP plumbing ---------------------------------------------------
    def do_GET(self) -> None:
        self._respond("GET")

    def do_POST(self) -> None:
        self._respond("POST")

    def do_PUT(self) -> None:
        self._respond("PUT")

    def do_DELETE(self) -> None:
        self._respond("DELETE")

    def _respond(self, method: str) -> None:
        try:
            status, payload, headers = self._dispatch(method)
        except Exception as exc:  # pragma: no cover - safety net
            status, payload, headers = 500, {"error": f"internal error: {exc}"}, None
        self._send_json(status, payload, headers)

    def _send_json(self, status: int, payload: Any,
                   headers: Optional[Dict[str, str]] = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _drain_body(self) -> None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length > 0:
            self.rfile.read(length)

    def _json_object(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "invalid Content-Length header"
        if length <= 0:
            return None, "a JSON request body is required"
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, "request body must be valid JSON"
        if not isinstance(data, dict):
            return None, "request body must be a JSON object"
        return data, None

    # -- routing ----------------------------------------------------------
    def _dispatch(self, method: str) -> Tuple[int, Any, Optional[Dict[str, str]]]:
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if not parts or parts[0] not in ("books", "members", "loans"):
            return 404, {"error": "not found"}, None
        resource = parts[0]
        if len(parts) == 1:
            if method == "GET":
                return getattr(self, f"_list_{resource}")()
            if method == "POST":
                return getattr(self, f"_create_{resource}")()
            return 405, {"error": f"{method} not allowed on /{resource}"}, None
        resource_id = _parse_id(parts[1])
        if resource_id is None:
            return 404, {"error": "not found"}, None
        if resource == "loans" and len(parts) == 3 and parts[2] == "return":
            if method == "POST":
                self._drain_body()
                loan, err, status = DB.return_loan(resource_id)
                if err is not None:
                    return status, {"error": err}, None
                return status, loan, None
            return 405, {"error": f"{method} not allowed on /loans/{resource_id}/return"}, None
        if len(parts) == 2:
            if method == "GET":
                item = (DB.get_book(resource_id) if resource == "books"
                        else DB.get_member(resource_id) if resource == "members"
                        else DB.get_loan(resource_id))
                if item is None:
                    return 404, {"error": f"{resource[:-1]} {resource_id} not found"}, None
                return 200, item, None
            if method == "PUT":
                return getattr(self, f"_update_{resource}")(resource_id)
            if method == "DELETE":
                ok, err, status = (DB.delete_book(resource_id) if resource == "books"
                                   else DB.delete_member(resource_id) if resource == "members"
                                   else DB.delete_loan(resource_id))
                if err is not None:
                    return status, {"error": err}, None
                return 200, {"deleted": True, "id": resource_id}, None
            return 405, {"error": f"{method} not allowed on /{resource}/{resource_id}"}, None
        return 404, {"error": "not found"}, None

    # -- helpers ----------------------------------------------------------
    def _paging(self) -> Tuple[Tuple[int, int], Optional[str]]:
        qs = parse_qs(urlparse(self.path).query)

        def get(name: str, default: str) -> str:
            values = qs.get(name)
            return values[0] if values else default

        try:
            page = int(get("page", "1"))
            per_page = int(get("per_page", "10"))
        except ValueError:
            return 0, 0), "'page' and 'per_page' must be integers"  # type: ignore
        if page < 1:
            return (0, 0), "'page' must be >= 1"
        if not 1 <= per_page <= MAX_PER_PAGE:
            return (0, 0), f"'per_page' must be between 1 and {MAX_PER_PAGE}"
        return (page, per_page), None

    def _query_param(self, name: str) -> Optional[str]:
        values = parse_qs(urlparse(self.path).query).get(name)
        return values[0] if values else None

    def _envelope(self, items: List[Any], total: int, page: int, per_page: int) -> Dict[str, Any]:
        return {"items": items, "page": page, "per_page": per_page,
                "total": total, "pages": (total + per_page - 1) // per_page}

    # -- collection endpoints ---------------------------------------------
    def _list_books(self) -> Tuple[int, Any, None]:
        (page, per_page), err = self._paging()
        if err:
            return 400, {"error": err}, None
        items, total = DB.list_books(page, per_page, self._query_param("q"))
        return 200, self._envelope(items, total, page, per_page), None

    def _list_members(self) -> Tuple[int, Any, None]:
        (page, per_page), err = self._paging()
        if err:
            return 400, {"error": err}, None
        items, total = DB.list_members(page, per_page, self._query_param("q"))
        return 200, self._envelope(items, total, page, per_page), None

    def _list_loans(self) -> Tuple[int, Any, None]:
        (page, per_page), err = self._paging()
        if err:
            return 400, {"error": err}, None
        member_id_raw = self._query_param("member_id")
        book_id_raw = self._query_param("book_id")
        status = self._query_param("status")
        member_id = _parse_id(member_id_raw) if member_id_raw else None
        book_id = _parse_id(book_id_raw) if book_id_raw else None
        if member_id_raw and member_id is None:
            return 400, {"error": "'member_id' must be a positive integer"}, None
        if book_id_raw and book_id is None:
            return 400, {"error": "'book_id' must be a positive integer"}, None
        if status is not None and status not in ("open", "returned"):
            return 400, {"error": "'status' must be 'open' or 'returned'"}, None
        items, total = DB.list_loans(page, per_page, member_id, book_id, status)
        return 200, self._envelope(items, total, page, per_page), None

    def _create_books(self) -> Tuple[int, Any, Optional[Dict[str, str]]]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        fields, err = _validate_book_fields(data)
        if err:
            return 400, {"error": err}, None
        try:
            book = DB.create_book(**fields)  # type: ignore[arg-type]
        except sqlite3.IntegrityError:
            return 409, {"error": "isbn already exists"}, None
        return 201, book, {"Location": f"/books/{book['id']}"}

    def _create_members(self) -> Tuple[int, Any, Optional[Dict[str, str]]]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        fields, err = _validate_member_fields(data)
        if err:
            return 400, {"error": err}, None
        try:
            member = DB.create_member(**fields)  # type: ignore[arg-type]
        except sqlite3.IntegrityError:
            return 409, {"error": "email already exists"}, None
        return 201, member, {"Location": f"/members/{member['id']}"}

    def _create_loans(self) -> Tuple[int, Any, Optional[Dict[str, str]]]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        book_id, member_id, days, err = _validate_borrow(data)
        if err:
            return 400, {"error": err}, None
        loan, err, status = DB.borrow(book_id, member_id, days)  # type: ignore[arg-type]
        if err:
            return status, {"error": err}, None
        return status, loan, {"Location": f"/loans/{loan['id']}"}  # type: ignore[union-attr]

    # -- item update endpoints --------------------------------------------
    def _update_books(self, book_id: int) -> Tuple[int, Any, None]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        fields, err = _validate_book_fields(data, partial=True)
        if err:
            return 400, {"error": err}, None
        if not fields:
            return 400, {"error": "provide at least one of 'title', 'author', 'isbn'"}, None
        if DB.get_book(book_id) is None:
            return 404, {"error": f"book {book_id} not found"}, None
        try:
            updated = DB.update_book(book_id, fields)
        except sqlite3.IntegrityError:
            return 409, {"error": "isbn already exists"}, None
        return 200, updated, None

    def _update_members(self, member_id: int) -> Tuple[int, Any, None]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        fields, err = _validate_member_fields(data, partial=True)
        if err:
            return 400, {"error": err}, None
        if not fields:
            return 400, {"error": "provide at least one of 'name', 'email'"}, None
        if DB.get_member(member_id) is None:
            return 404, {"error": f"member {member_id} not found"}, None
        try:
            updated = DB.update_member(member_id, fields)
        except sqlite3.IntegrityError:
            return 409, {"error": "email already exists"}, None
        return 200, updated, None

    def _update_loans(self, loan_id: int) -> Tuple[int, Any, None]:
        data, err = self._json_object()
        if err:
            return 400, {"error": err}, None
        if "due_date" not in data:
            return 400, {"error": "'due_date' is required"}, None
        value = data["due_date"]
        if not isinstance(value, str):
            return 400, {"error": "'due_date' must be an ISO 8601 date/time string"}, None
        parsed = _parse_iso(value.strip())
        if parsed is None:
            return 400, {"error": "'due_date' must be an ISO 8601 date/time string"}, None
        loan, err, status = DB.update_loan(loan_id, parsed.isoformat())
        if err:
            return status, {"error": err}, None
        return status, loan, None


def _parse_id(raw: str) -> Optional[int]:
    if raw.isdigit():
        value = int(raw)
        return value if value > 0 else None
    return None


class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port: int = cls.server.server_port

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        DB.reset()

    def request(self, method: str, path: str, body: Any = None,
                raw: Optional[bytes] = None) -> Tuple[int, Any, http.client.HTTPResponse]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        data = raw if raw is not None else (json.dumps(body) if body is not None else None)
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn.request(method, path, data, headers)
        resp = conn.getresponse()
        payload_bytes = resp.read()
        conn.close()
        payload = json.loads(payload_bytes) if payload_bytes else None
        return resp.status, payload, resp

    def mk_book(self, title: str = "Book", author: str = "Author",
                isbn: Optional[str] = None) -> Dict[str, Any]:
        status, body, _ = self.request(
            "POST", "/books", {"title": title, "author": author, "isbn": isbn})
        self.assertEqual(status, 201)
        return body  # type: ignore[return-value]

    def mk_member(self, name: str = "Member",
                  email: str = "member@example.com") -> Dict[str, Any]:
        status, body, _ = self.request(
            "POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        return body  # type: ignore[return-value]

    # -- books ------------------------------------------------------------
    def test_book_crud(self) -> None:
        status, book, resp = self.request(
            "POST", "/books", {"title": "Dune", "author": "Herbert",
                               "isbn": "978-0441013593"})
        self.assertEqual(status, 201)
        self.assertEqual(resp.getheader("Location"), f"/books/{book['id']}")
        self.assertEqual(book["title"], "Dune")
        self.assertTrue(book["available"])
        status, got, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["author"], "Herbert")
        status, updated, _ = self.request(
            "PUT", f"/books/{book['id']}", {"author": "Frank Herbert"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["author"], "Frank Herbert")
        status, body, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(body["deleted"])
        status, _, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_book_validation(self) -> None:
        status, _, _ = self.request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        status, body, _ = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("title", body["error"])
        status, _, _ = self.request("POST", "/books", {"title": 5, "author": "X"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", raw=b"{not json")
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books")
        self.assertEqual(status, 400)

    def test_book_duplicate_isbn(self) -> None:
        self.mk_book(isbn="111")
        status, body, _ = self.request(
            "POST", "/books", {"title": "B", "author": "A", "isbn": "111"})
        self.assertEqual(status, 409)
        other = self.mk_book(title="Other", isbn="222")
        status, _, _ = self.request("PUT", f"/books/{other['id']}", {"isbn": "111"})
        self.assertEqual(status, 409)

    def test_book_list_paging_and_search(self) -> None:
        for i in range(5):
            self.mk_book(title=f"Book {i}", author="Alice")
        self.mk_book(title="Java Guide", author="Bob")
        status, page1, _ = self.request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(page1["items"]), 2)
        self.assertEqual(page1["total"], 6)
        self.assertEqual(page1["pages"], 3)
        status, page3, _ = self.request("GET", "/books?page=3&per_page=2")
        self.assertEqual(len(page3["items"]), 1)
        status, found, _ = self.request("GET", "/books?q=java")
        self.assertEqual(status, 200)
        self.assertEqual(found["total"], 1)
        self.assertEqual(found["items"][0]["author"], "Bob")
        status, found, _ = self.request("GET", "/books?q=Alice&page=1&per_page=3")
        self.assertEqual(found["total"], 5)
        self.assertEqual(len(found["items"]), 3)

    def test_paging_validation(self) -> None:
        for qs in ("page=0", "per_page=0", "per_page=101", "page=abc", "per_page=-1"):
            status, body, _ = self.request("GET", f"/books?{qs}")
            self.assertEqual(status, 400, qs)
            self.assertIn("error", body)

    # -- members ----------------------------------------------------------
    def test_member_crud_and_search(self) -> None:
        status, member, resp = self.request(
            "POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(resp.getheader("Location"), f"/members/{member['id']}")
        status, got, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["name"], "Alice")
        status, updated, _ = self.request(
            "PUT", f"/members/{member['id']}", {"name": "Alice X"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Alice X")
        self.assertEqual(updated["email"], "alice@example.com")
        self.mk_member(name="Bob", email="bob@example.com")
        status, found, _ = self.request("GET", "/members?q=bob")
        self.assertEqual(status, 200)
        self.assertEqual(found["total"], 1)
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, _, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_member_validation(self) -> None:
        status, body, _ = self.request("POST", "/members", {"name": "A"})
        self.assertEqual(status, 400)
        status, body, _ = self.request(
            "POST", "/members", {"name": "A", "email": "not-an-email"})
        self.assertEqual(status, 400)
        self.assertIn("email", body["error"])
        self.request("POST", "/members",
                     {"name": "A", "email": "dup@example.com"})
        status, _, _ = self.request(
            "POST", "/members", {"name": "B", "email": "dup@example.com"})
        self.assertEqual(status, 409)
        status, _, _ = self.request(
            "PUT", "/members/1", {"email": "bad"})
        self.assertEqual(status, 404)

    # -- loans ------------------------------------------------------------
    def test_borrow_and_return_flow(self) -> None:
        book = self.mk_book()
        member = self.mk_member()
        status, loan, resp = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(resp.getheader("Location"), f"/loans/{loan['id']}")
        due = datetime.fromisoformat(loan["due_date"])
        delta = due - utcnow()
        self.assertGreater(delta, timedelta(days=13))
        self.assertLessEqual(delta, timedelta(days=14))
        self.assertIsNone(loan["returned_at"])
        status, book2, _ = self.request("GET", f"/books/{book['id']}")
        self.assertFalse(book2["available"])
        status, body, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, loan2, _ = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        self.assertIsNotNone(loan2["returned_at"])
        status, _, _ = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 409)
        status, book3, _ = self.request("GET", f"/books/{book['id']}")
        self.assertTrue(book3["available"])

    def test_borrow_custom_due_days(self) -> None:
        book = self.mk_book()
        member = self.mk_member()
        status, loan, _ = self.request(
            "POST", "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_days": 2})
        self.assertEqual(status, 201)
        delta = datetime.fromisoformat(loan["due_date"]) - utcnow()
        self.assertGreater(delta, timedelta(days=1))
        self.assertLessEqual(delta, timedelta(days=2))

    def test_borrow_validation(self) -> None:
        book = self.mk_book()
        member = self.mk_member()
        status, body, _ = self.request("POST", "/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)
        status, _, _ = self.request(
            "POST", "/loans", {"book_id": "1", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, body, _ = self.request(
            "POST", "/loans", {"book_id": 999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, body, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": 999})
        self.assertEqual(status, 404)
        status, _, _ = self.request(
            "POST", "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_days": 0})
        self.assertEqual(status, 400)
        status, _, _ = self.request(
            "POST", "/loans",
            {"book_id": book["id"], "member_id": member["id"], "due_days": 999})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans")
        self.assertEqual(status, 400)

    def test_open_loan_limit_is_three(self) -> None:
        member = self.mk_member()
        books = [self.mk_book(title=f"B{i}") for i in range(4)]
        loan_ids: List[int] = []
        for book in books[:3]:
            status, loan, _ = self.request(
                "POST", "/loans",
                {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            loan_ids.append(loan["id"])  # type: ignore[index]
        status, body, _ = self.request(
            "POST", "/loans",
            {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn(str(MAX_OPEN_LOANS), body["error"])
        status, _, _ = self.request("POST", f"/loans/{loan_ids[0]}/return", {})
        self.assertEqual(status, 200)
        status, _, _ = self.request(
            "POST", "/loans",
            {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)

    def test_loan_list_filters_and_paging(self) -> None:
        m1 = self.mk_member(email="m1@example.com")
        m2 = self.mk_member(email="m2@example.com")
        b1, b2, b3 = self.mk_book(title="T1"), self.mk_book(title="T2"), self.mk_book(title="T3")
        for book_id, member in ((b1["id"], m1), (b2["id"], m1), (b3["id"], m2)):
            status, _, _ = self.request(
                "POST", "/loans", {"book_id": book_id, "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, all_loans, _ = self.request("GET", "/loans")
        self.assertEqual(status, 200)
        self.assertEqual(all_loans["total"], 3)
        status, mine, _ = self.request("GET", f"/loans?member_id={m1['id']}")
        self.assertEqual(mine["total"], 2)
        status, books_of_m1, _ = self.request(
            "GET", f"/loans?book_id={b1['id']}&member_id={m1['id']}")
        self.assertEqual(books_of_m1["total"], 1)
        status, open_loans, _ = self.request("GET", "/loans?status=open")
        self.assertEqual(open_loans["total"], 3)
        status, paged, _ = self.request("GET", "/loans?page=2&per_page=1")
        self.assertEqual(len(paged["items"]), 1)
        self.assertEqual(paged["total"], 3)
        status, _, _ = self.request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/loans?status=nope")
        self.assertEqual(status, 400)
        self.request("POST", f"/loans/{all_loans['items'][0]['id']}/return", {})
        status, returned, _ = self.request("GET", "/loans?status=returned")
        self.assertEqual(returned["total"], 1)

    def test_loan_get_update_and_overdue(self) -> None:
        book = self.mk_book(title="Dune")
        member = self.mk_member(name="Alice")
        _, loan, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, got, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["book_title"], "Dune")
        self.assertEqual(got["member_name"], "Alice")
        self.assertFalse(got["overdue"])
        past = (utcnow() - timedelta(days=1)).isoformat()
        status, updated, _ = self.request(
            "PUT", f"/loans/{loan['id']}", {"due_date": past})
        self.assertEqual(status, 200)
        status, got, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertTrue(got["overdue"])
        status, _, _ = self.request(
            "PUT", f"/loans/{loan['id']}", {"due_date": "not-a-date"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", f"/loans/{loan['id']}", {})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", "/loans/999", {"due_date": past})
        self.assertEqual(status, 404)
        self.request("POST", f"/loans/{loan['id']}/return", {})
        status, _, _ = self.request(
            "PUT", f"/loans/{loan['id']}", {"due_date": past})
        self.assertEqual(status, 409)

    def test_delete_loan_frees_book(self) -> None:
        book = self.mk_book()
        member = self.mk_member()
        _, loan, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, body, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(body["deleted"])
        status, book2, _ = self.request("GET", f"/books/{book['id']}")
        self.assertTrue(book2["available"])
        status, _, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_delete_conflicts_with_open_loans(self) -> None:
        book = self.mk_book()
        member = self.mk_member()
        _, loan, _ = self.request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, body, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)
        self.request("POST", f"/loans/{loan['id']}/return", {})
        self.request("DELETE", f"/loans/{loan['id']}")
        status, _, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, _, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    # -- routing errors ---------------------------------------------------
    def test_404_and_405(self) -> None:
        status, _, _ = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/0")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/1/2/3/4")
        self.assertEqual(status, 404)
        status, _, _ = self.request("PUT", "/books")
        self.assertEqual(status, 405)
        status, _, _ = self.request("DELETE", "/loans")
        self.assertEqual(status, 405)
        status, _, _ = self.request("GET", "/loans/1/return")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        unittest.main()
    else:
        port = int(os.environ.get("PORT", "8000"))
        server = ThreadingHTTPServer(("127.0.0.1", port), LibraryHandler)
        print(f"Serving library API on http://127.0.0.1:{port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
