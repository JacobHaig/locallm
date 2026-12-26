from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
import threading
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import urllib.error
import urllib.request

MAX_OPEN_LOANS: int = 3
LOAN_DURATION_DAYS: int = 14
_EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_email(value: object) -> bool:
    return isinstance(value, str) and bool(_EMAIL_RE.match(value))


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text: str = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path, timeout=5) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                genre TEXT,
                published_year INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'returned'))
            )
            """
        )
        conn.commit()


def _book_from_row(row: tuple[object, ...]) -> dict[str, object]:
    return {
        "id": row[0],
        "title": row[1],
        "author": row[2],
        "isbn": row[3],
        "genre": row[4],
        "published_year": row[5],
    }


def _member_from_row(row: tuple[object, ...]) -> dict[str, object]:
    return {
        "id": row[0],
        "name": row[1],
        "email": row[2],
        "phone": row[3],
    }


def _loan_from_row(row: tuple[object, ...]) -> dict[str, object]:
    return {
        "id": row[0],
        "book_id": row[1],
        "member_id": row[2],
        "borrowed_at": row[3],
        "due_date": row[4],
        "returned_at": row[5],
        "status": row[6],
    }


class LibraryHandler(BaseHTTPRequestHandler):
    db_path: str = "library.db"

    def log_message(self, format: str, *args: object) -> None:  # type: ignore[override]
        pass

    def _send_json(self, status: int, payload: object) -> None:
        data: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> dict[str, object] | None:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            self._send_error(400, "Missing Content-Length")
            return None
        try:
            length: int = int(length_header)
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            self._send_error(400, "Empty request body")
            return None
        raw: bytes = self.rfile.read(length)
        if not raw:
            self._send_error(400, "Empty request body")
            return None
        try:
            parsed: object = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(parsed, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return parsed

    def _parse_id(self, segment: str) -> int | None:
        try:
            value: int = int(segment)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    def _parse_pagination(self, query: dict[str, list[str]]) -> tuple[int, int] | None:
        try:
            limit: int = int(query.get("limit", ["20"])[0])
            offset: int = int(query.get("offset", ["0"])[0])
        except (ValueError, IndexError):
            self._send_error(400, "Invalid pagination parameters")
            return None
        if limit < 1 or limit > 100 or offset < 0:
            self._send_error(400, "Invalid pagination parameters")
            return None
        return (limit, offset)

    def _fetch_book(self, conn: sqlite3.Connection, book_id: int) -> dict[str, object] | None:
        row: tuple[object, ...] | None = conn.execute(
            "SELECT id, title, author, isbn, genre, published_year FROM books WHERE id = ?",
            (book_id,),
        ).fetchone()
        return _book_from_row(row) if row else None

    def _fetch_member(self, conn: sqlite3.Connection, member_id: int) -> dict[str, object] | None:
        row: tuple[object, ...] | None = conn.execute(
            "SELECT id, name, email, phone FROM members WHERE id = ?",
            (member_id,),
        ).fetchone()
        return _member_from_row(row) if row else None

    def _fetch_loan(self, conn: sqlite3.Connection, loan_id: int) -> dict[str, object] | None:
        row: tuple[object, ...] | None = conn.execute(
            "SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, status FROM loans WHERE id = ?",
            (loan_id,),
        ).fetchone()
        return _loan_from_row(row) if row else None

    # ---- Books ----

    def _list_books(self, query: dict[str, list[str]]) -> None:
        pagination: tuple[int, int] | None = self._parse_pagination(query)
        if pagination is None:
            return
        limit, offset = pagination
        search: str | None = query.get("search", query.get("q", [None]))[0] if query.get("search") or query.get("q") else None
        if search is not None and not isinstance(search, str):
            self._send_error(400, "Invalid search parameter")
            return
        if search is not None and search == "":
            search = None
        where: str = ""
        params: list[object] = []
        if search:
            escaped: str = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern: str = f"%{escaped}%"
            where = "WHERE (title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')"
            params = [pattern, pattern]
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            total: int = conn.execute(
                f"SELECT COUNT(*) FROM books {where}", params
            ).fetchone()[0]
            rows: list[tuple[object, ...]] = conn.execute(
                f"SELECT id, title, author, isbn, genre, published_year FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
        self._send_json(200, {"items": [_book_from_row(r) for r in rows], "total": total, "limit": limit, "offset": offset})

    def _create_book(self) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        if not _is_nonempty_str(body.get("title")):
            self._send_error(400, "title is required and must be a non-empty string")
            return
        if not _is_nonempty_str(body.get("author")):
            self._send_error(400, "author is required and must be a non-empty string")
            return
        isbn: object = body.get("isbn")
        if isbn is not None and not _is_nonempty_str(isbn):
            self._send_error(400, "isbn must be a non-empty string")
            return
        genre: object = body.get("genre")
        if genre is not None and not _is_nonempty_str(genre):
            self._send_error(400, "genre must be a non-empty string")
            return
        published_year: object = body.get("published_year")
        if published_year is not None and (not _is_int(published_year) or published_year < 1000 or published_year > 2100):
            self._send_error(400, "published_year must be an integer between 1000 and 2100")
            return
        try:
            with sqlite3.connect(self.db_path, timeout=5) as conn:
                conn.execute("PRAGMA foreign_keys = ON")
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO books (title, author, isbn, genre, published_year) VALUES (?, ?, ?, ?, ?)",
                    (body["title"], body["author"], isbn if isbn is not None else None, genre if genre is not None else None, published_year if published_year is not None else None),
                )
                book_id: int = cursor.lastrowid
                conn.commit()
                book: dict[str, object] | None = self._fetch_book(conn, book_id)
        except sqlite3.IntegrityError:
            self._send_error(409, "isbn already exists")
            return
        if book is None:
            self._send_error(500, "Failed to create book")
            return
        self._send_json(201, book)

    def _get_book(self, book_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            book: dict[str, object] | None = self._fetch_book(conn, book_id)
        if book is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, book)

    def _update_book(self, book_id: int) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            existing: dict[str, object] | None = self._fetch_book(conn, book_id)
            if existing is None:
                self._send_error(404, "Book not found")
                return
            updates: dict[str, object] = {}
            if "title" in body:
                if not _is_nonempty_str(body["title"]):
                    self._send_error(400, "title must be a non-empty string")
                    return
                updates["title"] = body["title"]
            if "author" in body:
                if not _is_nonempty_str(body["author"]):
                    self._send_error(400, "author must be a non-empty string")
                    return
                updates["author"] = body["author"]
            if "isbn" in body:
                if body["isbn"] is not None and not _is_nonempty_str(body["isbn"]):
                    self._send_error(400, "isbn must be a non-empty string")
                    return
                updates["isbn"] = body["isbn"]
            if "genre" in body:
                if body["genre"] is not None and not _is_nonempty_str(body["genre"]):
                    self._send_error(400, "genre must be a non-empty string")
                    return
                updates["genre"] = body["genre"]
            if "published_year" in body:
                if body["published_year"] is not None and (not _is_int(body["published_year"]) or body["published_year"] < 1000 or body["published_year"] > 2100):
                    self._send_error(400, "published_year must be an integer between 1000 and 2100")
                    return
                updates["published_year"] = body["published_year"]
            if not updates:
                self._send_error(400, "No valid fields to update")
                return
            try:
                set_clause: str = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE books SET {set_clause} WHERE id = ?", [*updates.values(), book_id])
                conn.commit()
                book: dict[str, object] | None = self._fetch_book(conn, book_id)
            except sqlite3.IntegrityError:
                self._send_error(409, "isbn already exists")
                return
        if book is None:
            self._send_error(500, "Failed to update book")
            return
        self._send_json(200, book)

    def _delete_book(self, book_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            if self._fetch_book(conn, book_id) is None:
                self._send_error(404, "Book not found")
                return
            open_count: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            ).fetchone()[0]
            if open_count > 0:
                self._send_error(409, "Book has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        self._send_no_content()

    # ---- Members ----

    def _list_members(self, query: dict[str, list[str]]) -> None:
        pagination: tuple[int, int] | None = self._parse_pagination(query)
        if pagination is None:
            return
        limit, offset = pagination
        search: str | None = query.get("search", query.get("q", [None]))[0] if query.get("search") or query.get("q") else None
        if search is not None and search == "":
            search = None
        where: str = ""
        params: list[object] = []
        if search:
            escaped: str = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern: str = f"%{escaped}%"
            where = "WHERE (name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\')"
            params = [pattern, pattern]
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            total: int = conn.execute(f"SELECT COUNT(*) FROM members {where}", params).fetchone()[0]
            rows: list[tuple[object, ...]] = conn.execute(
                f"SELECT id, name, email, phone FROM members {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
        self._send_json(200, {"items": [_member_from_row(r) for r in rows], "total": total, "limit": limit, "offset": offset})

    def _create_member(self) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        if not _is_nonempty_str(body.get("name")):
            self._send_error(400, "name is required and must be a non-empty string")
            return
        if not _is_valid_email(body.get("email")):
            self._send_error(400, "email is required and must be a valid email address")
            return
        phone: object = body.get("phone")
        if phone is not None and not _is_nonempty_str(phone):
            self._send_error(400, "phone must be a non-empty string")
            return
        try:
            with sqlite3.connect(self.db_path, timeout=5) as conn:
                conn.execute("PRAGMA foreign_keys = ON")
                cursor: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (body["name"], body["email"], phone if phone is not None else None),
                )
                member_id: int = cursor.lastrowid
                conn.commit()
                member: dict[str, object] | None = self._fetch_member(conn, member_id)
        except sqlite3.IntegrityError:
            self._send_error(409, "email already exists")
            return
        if member is None:
            self._send_error(500, "Failed to create member")
            return
        self._send_json(201, member)

    def _get_member(self, member_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            member: dict[str, object] | None = self._fetch_member(conn, member_id)
        if member is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, member)

    def _update_member(self, member_id: int) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            existing: dict[str, object] | None = self._fetch_member(conn, member_id)
            if existing is None:
                self._send_error(404, "Member not found")
                return
            updates: dict[str, object] = {}
            if "name" in body:
                if not _is_nonempty_str(body["name"]):
                    self._send_error(400, "name must be a non-empty string")
                    return
                updates["name"] = body["name"]
            if "email" in body:
                if not _is_valid_email(body["email"]):
                    self._send_error(400, "email must be a valid email address")
                    return
                if conn.execute("SELECT COUNT(*) FROM members WHERE email = ? AND id != ?", (body["email"], member_id)).fetchone()[0] > 0:
                    self._send_error(409, "email already exists")
                    return
                updates["email"] = body["email"]
            if "phone" in body:
                if body["phone"] is not None and not _is_nonempty_str(body["phone"]):
                    self._send_error(400, "phone must be a non-empty string")
                    return
                updates["phone"] = body["phone"]
            if not updates:
                self._send_error(400, "No valid fields to update")
                return
            try:
                set_clause: str = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE members SET {set_clause} WHERE id = ?", [*updates.values(), member_id])
                conn.commit()
                member: dict[str, object] | None = self._fetch_member(conn, member_id)
            except sqlite3.IntegrityError:
                self._send_error(409, "email already exists")
                return
        if member is None:
            self._send_error(500, "Failed to update member")
            return
        self._send_json(200, member)

    def _delete_member(self, member_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            if self._fetch_member(conn, member_id) is None:
                self._send_error(404, "Member not found")
                return
            open_count: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            ).fetchone()[0]
            if open_count > 0:
                self._send_error(409, "Member has open loans and cannot be deleted")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
        self._send_no_content()

    # ---- Loans ----

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        pagination: tuple[int, int] | None = self._parse_pagination(query)
        if pagination is None:
            return
        limit, offset = pagination
        conditions: list[str] = []
        params: list[object] = []
        if "member_id" in query:
            try:
                member_id: int = int(query["member_id"][0])
            except (ValueError, IndexError):
                self._send_error(400, "Invalid member_id parameter")
                return
            if member_id <= 0:
                self._send_error(400, "Invalid member_id parameter")
                return
            conditions.append("member_id = ?")
            params.append(member_id)
        if "book_id" in query:
            try:
                book_id: int = int(query["book_id"][0])
            except (ValueError, IndexError):
                self._send_error(400, "Invalid book_id parameter")
                return
            if book_id <= 0:
                self._send_error(400, "Invalid book_id parameter")
                return
            conditions.append("book_id = ?")
            params.append(book_id)
        if "status" in query:
            status: str = query["status"][0]
            if status not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
            conditions.append("status = ?")
            params.append(status)
        where: str = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            total: int = conn.execute(f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0]
            rows: list[tuple[object, ...]] = conn.execute(
                f"SELECT id, book_id, member_id, borrowed_at, due_date, returned_at, status FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
        self._send_json(200, {"items": [_loan_from_row(r) for r in rows], "total": total, "limit": limit, "offset": offset})

    def _create_loan(self) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        book_id: object = body.get("book_id")
        member_id: object = body.get("member_id")
        if not _is_int(book_id) or book_id <= 0:
            self._send_error(400, "book_id is required and must be a positive integer")
            return
        if not _is_int(member_id) or member_id <= 0:
            self._send_error(400, "member_id is required and must be a positive integer")
            return
        now: datetime = datetime.now(timezone.utc)
        borrowed_at: str = now.isoformat()
        due_date: str = (now + timedelta(days=LOAN_DURATION_DAYS)).isoformat()
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            if self._fetch_book(conn, book_id) is None:
                self._send_error(404, "Book not found")
                return
            if self._fetch_member(conn, member_id) is None:
                self._send_error(404, "Member not found")
                return
            open_member: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            ).fetchone()[0]
            if open_member >= MAX_OPEN_LOANS:
                self._send_error(409, "Member has reached the limit of three open loans")
                return
            open_book: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            ).fetchone()[0]
            if open_book > 0:
                self._send_error(409, "Book is already borrowed")
                return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status) VALUES (?, ?, ?, ?, ?, ?)",
                (book_id, member_id, borrowed_at, due_date, None, "open"),
            )
            loan_id: int = cursor.lastrowid
            conn.commit()
            loan: dict[str, object] | None = self._fetch_loan(conn, loan_id)
        if loan is None:
            self._send_error(500, "Failed to create loan")
            return
        self._send_json(201, loan)

    def _get_loan(self, loan_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            loan: dict[str, object] | None = self._fetch_loan(conn, loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, loan)

    def _update_loan(self, loan_id: int) -> None:
        body: dict[str, object] | None = self._read_json()
        if body is None:
            return
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            existing: dict[str, object] | None = self._fetch_loan(conn, loan_id)
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            updates: dict[str, object] = {}
            if "due_date" in body:
                parsed: datetime | None = _parse_datetime(body["due_date"])
                if parsed is None:
                    self._send_error(400, "due_date must be a valid ISO date or datetime")
                    return
                updates["due_date"] = parsed.isoformat()
            if "status" in body:
                if body["status"] not in ("open", "returned"):
                    self._send_error(400, "status must be 'open' or 'returned'")
                    return
                updates["status"] = body["status"]
                if body["status"] == "returned" and existing["status"] == "open":
                    updates["returned_at"] = _now_iso()
                elif body["status"] == "open" and existing["status"] == "returned":
                    updates["returned_at"] = None
            if not updates:
                self._send_error(400, "No valid fields to update")
                return
            set_clause: str = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE loans SET {set_clause} WHERE id = ?", [*updates.values(), loan_id])
            conn.commit()
            loan: dict[str, object] | None = self._fetch_loan(conn, loan_id)
        if loan is None:
            self._send_error(500, "Failed to update loan")
            return
        self._send_json(200, loan)

    def _delete_loan(self, loan_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            if self._fetch_loan(conn, loan_id) is None:
                self._send_error(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
        self._send_no_content()

    def _return_loan(self, loan_id: int) -> None:
        with sqlite3.connect(self.db_path, timeout=5) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            loan: dict[str, object] | None = self._fetch_loan(conn, loan_id)
            if loan is None:
                self._send_error(404, "Loan not found")
                return
            if loan["status"] != "open":
                self._send_error(409, "Loan has already been returned")
                return
            conn.execute(
                "UPDATE loans SET status = 'returned', returned_at = ? WHERE id = ?",
                (_now_iso(), loan_id),
            )
            conn.commit()
            updated: dict[str, object] | None = self._fetch_loan(conn, loan_id)
        if updated is None:
            self._send_error(500, "Failed to return loan")
            return
        self._send_json(200, updated)

    # ---- Routing ----

    def do_GET(self) -> None:
        parsed: object = urlparse(self.path)
        parts: list[str] = [p for p in parsed.path.split("/") if p]
        query: dict[str, list[str]] = parse_qs(parsed.query)
        if not parts:
            self._send_json(200, {"status": "ok"})
            return
        if parts[0] == "books":
            if len(parts) == 1:
                self._list_books(query)
                return
            if len(parts) == 2:
                book_id: int | None = self._parse_id(parts[1])
                if book_id is None:
                    self._send_error(400, "Invalid book id")
                    return
                self._get_book(book_id)
                return
            self._send_error(404, "Not found")
            return
        if parts[0] == "members":
            if len(parts) == 1:
                self._list_members(query)
                return
            if len(parts) == 2:
                member_id: int | None = self._parse_id(parts[1])
                if member_id is None:
                    self._send_error(400, "Invalid member id")
                    return
                self._get_member(member_id)
                return
            self._send_error(404, "Not found")
            return
        if parts[0] == "loans":
            if len(parts) == 1:
                self._list_loans(query)
                return
            if len(parts) == 2:
                loan_id: int | None = self._parse_id(parts[1])
                if loan_id is None:
                    self._send_error(400, "Invalid loan id")
                    return
                self._get_loan(loan_id)
                return
            self._send_error(404, "Not found")
            return
        self._send_error(404, "Not found")

    def do_POST(self) -> None:
        parsed: object = urlparse(self.path)
        parts: list[str] = [p for p in parsed.path.split("/") if p]
        if parts == ["books"]:
            self._create_book()
            return
        if parts == ["members"]:
            self._create_member()
            return
        if parts == ["loans"]:
            self._create_loan()
            return
        if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            loan_id: int | None = self._parse_id(parts[1])
            if loan_id is None:
                self._send_error(400, "Invalid loan id")
                return
            self._return_loan(loan_id)
            return
        self._send_error(404, "Not found")

    def do_PUT(self) -> None:
        parsed: object = urlparse(self.path)
        parts: list[str] = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            book_id: int | None = self._parse_id(parts[1])
            if book_id is None:
                self._send_error(400, "Invalid book id")
                return
            self._update_book(book_id)
            return
        if len(parts) == 2 and parts[0] == "members":
            member_id: int | None = self._parse_id(parts[1])
            if member_id is None:
                self._send_error(400, "Invalid member id")
                return
            self._update_member(member_id)
            return
        if len(parts) == 2 and parts[0] == "loans":
            loan_id: int | None = self._parse_id(parts[1])
            if loan_id is None:
                self._send_error(400, "Invalid loan id")
                return
            self._update_loan(loan_id)
            return
        self._send_error(404, "Not found")

    def do_DELETE(self) -> None:
        parsed: object = urlparse(self.path)
        parts: list[str] = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            book_id: int | None = self._parse_id(parts[1])
            if book_id is None:
                self._send_error(400, "Invalid book id")
                return
            self._delete_book(book_id)
            return
        if len(parts) == 2 and parts[0] == "members":
            member_id: int | None = self._parse_id(parts[1])
            if member_id is None:
                self._send_error(400, "Invalid member id")
                return
            self._delete_member(member_id)
            return
        if len(parts) == 2 and parts[0] == "loans":
            loan_id: int | None = self._parse_id(parts[1])
            if loan_id is None:
                self._send_error(400, "Invalid loan id")
                return
            self._delete_loan(loan_id)
            return
        self._send_error(404, "Not found")

    def do_PATCH(self) -> None:
        self._send_error(405, "Method not allowed")

    def do_HEAD(self) -> None:  # type: ignore[override]
        self._send_error(405, "Method not allowed")


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db(db_path)

    class Handler(LibraryHandler):
        db_path: str = db_path

    return ThreadingHTTPServer((host, port), Handler)


class LibraryApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base_url: str
    db_path: str

    @classmethod
    def setUpClass(cls) -> None:
        fd: int
        path: str
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cls.db_path = path
        cls.server = create_server(path, "127.0.0.1", 0)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)

    def _request(self, method: str, path: str, payload: object | None = None) -> tuple[int, object | None]:
        url: str = self.base_url + path
        data: bytes | None = None
        headers: dict[str, str] = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req) as response:
                body: bytes = response.read()
                if not body:
                    return (response.status, None)
                return (response.status, json.loads(body.decode("utf-8")))
        except urllib.error.HTTPError as e:
            body = e.read()
            if not body:
                return (e.code, None)
            try:
                return (e.code, json.loads(body.decode("utf-8")))
            except json.JSONDecodeError:
                return (e.code, None)

    def _request_raw(self, method: str, path: str, raw: bytes) -> tuple[int, object | None]:
        url: str = self.base_url + path
        req: urllib.request.Request = urllib.request.Request(url, data=raw, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as response:
                body: bytes = response.read()
                if not body:
                    return (response.status, None)
                return (response.status, json.loads(body.decode("utf-8")))
        except urllib.error.HTTPError as e:
            body = e.read()
            if not body:
                return (e.code, None)
            try:
                return (e.code, json.loads(body.decode("utf-8")))
            except json.JSONDecodeError:
                return (e.code, None)

    def _create_book(self, title: str | None = None, author: str | None = None) -> dict[str, object]:
        suffix: str = uuid.uuid4().hex[:8]
        payload: dict[str, object] = {
            "title": title or f"Book {suffix}",
            "author": author or f"Author {suffix}",
            "isbn": f"ISBN-{suffix}",
            "genre": "Fiction",
            "published_year": 2020,
        }
        status, data = self._request("POST", "/books", payload)
        assert status == 201, f"create book failed: {status} {data}"
        assert isinstance(data, dict)
        return data

    def _create_member(self, name: str | None = None) -> dict[str, object]:
        suffix: str = uuid.uuid4().hex[:8]
        payload: dict[str, object] = {
            "name": name or f"Member {suffix}",
            "email": f"member-{suffix}@example.com",
            "phone": "1234567890",
        }
        status, data = self._request("POST", "/members", payload)
        assert status == 201, f"create member failed: {status} {data}"
        assert isinstance(data, dict)
        return data

    def _borrow(self, book: dict[str, object], member: dict[str, object]) -> dict[str, object]:
        status, data = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        assert status == 201, f"borrow failed: {status} {data}"
        assert isinstance(data, dict)
        return data

    def test_root(self) -> None:
        status, data = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(data, {"status": "ok"})

    def test_create_and_get_book(self) -> None:
        book: dict[str, object] = self._create_book()
        status, data = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], book["id"])
        self.assertEqual(data["title"], book["title"])
        self.assertEqual(data["author"], book["author"])

    def test_create_book_duplicate_isbn(self) -> None:
        book: dict[str, object] = self._create_book()
        status, data = self._request("POST", "/books", {"title": "Other", "author": "Other", "isbn": book["isbn"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_list_books_paging_and_search(self) -> None:
        b1: dict[str, object] = self._create_book("Unique Title XYZ", "Unique Author XYZ")
        self._create_book("Second Book", "Second Author")
        self._create_book("Third Book", "Third Author")
        status, data = self._request("GET", "/books?limit=2&offset=0")
        self.assertEqual(status, 200)
        self.assertEqual(data["limit"], 2)
        self.assertEqual(len(data["items"]), 2)
        self.assertGreaterEqual(data["total"], 3)
        status, data = self._request("GET", "/books?search=Unique%20Title%20XYZ")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == b1["id"] for item in data["items"]))
        status, data = self._request("GET", "/books?search=Unique%20Author%20XYZ")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == b1["id"] for item in data["items"]))

    def test_update_book(self) -> None:
        book: dict[str, object] = self._create_book()
        status, data = self._request("PUT", f"/books/{book['id']}", {"title": "Updated Title", "author": "Updated Author"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated Title")
        self.assertEqual(data["author"], "Updated Author")

    def test_delete_book(self) -> None:
        book: dict[str, object] = self._create_book()
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, data = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_create_and_get_member(self) -> None:
        member: dict[str, object] = self._create_member()
        status, data = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], member["id"])
        self.assertEqual(data["email"], member["email"])

    def test_create_member_duplicate_email(self) -> None:
        member: dict[str, object] = self._create_member()
        status, data = self._request("POST", "/members", {"name": "Other", "email": member["email"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_list_members_paging_and_search(self) -> None:
        member: dict[str, object] = self._create_member("Unique Member XYZ")
        self._create_member("Second Member")
        status, data = self._request("GET", "/members?limit=2&offset=0")
        self.assertEqual(status, 200)
        self.assertEqual(data["limit"], 2)
        self.assertEqual(len(data["items"]), 2)
        status, data = self._request("GET", "/members?search=Unique%20Member%20XYZ")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == member["id"] for item in data["items"]))

    def test_update_member(self) -> None:
        member: dict[str, object] = self._create_member()
        status, data = self._request("PUT", f"/members/{member['id']}", {"name": "Updated Name"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Updated Name")

    def test_delete_member(self) -> None:
        member: dict[str, object] = self._create_member()
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_borrow_and_return(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        loan: dict[str, object] = self._borrow(book, member)
        self.assertEqual(loan["status"], "open")
        self.assertIsNone(loan["returned_at"])
        borrowed: datetime = datetime.fromisoformat(loan["borrowed_at"])
        due: datetime = datetime.fromisoformat(loan["due_date"])
        self.assertEqual((due - borrowed).days, 14)
        status, data = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan["id"])
        status, data = self._request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "returned")
        self.assertIsNotNone(data["returned_at"])

    def test_return_already_returned(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        loan: dict[str, object] = self._borrow(book, member)
        status, _ = self._request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, data = self._request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_limit_three(self) -> None:
        member: dict[str, object] = self._create_member()
        books: list[dict[str, object]] = [self._create_book() for _ in range(4)]
        for book in books[:3]:
            self._borrow(book, member)
        status, data = self._request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_already_borrowed_book(self) -> None:
        book: dict[str, object] = self._create_book()
        m1: dict[str, object] = self._create_member()
        m2: dict[str, object] = self._create_member()
        self._borrow(book, m1)
        status, data = self._request("POST", "/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_borrow_nonexistent(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        status, _ = self._request("POST", "/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": 999999})
        self.assertEqual(status, 404)

    def test_list_loans_and_filters(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        loan: dict[str, object] = self._borrow(book, member)
        status, data = self._request("GET", "/loans?limit=2&offset=0")
        self.assertEqual(status, 200)
        self.assertEqual(data["limit"], 2)
        status, data = self._request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == loan["id"] for item in data["items"]))
        status, data = self._request("GET", f"/loans?book_id={book['id']}&status=open")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == loan["id"] for item in data["items"]))
        status, _ = self._request("GET", "/loans?status=invalid")
        self.assertEqual(status, 400)

    def test_update_loan(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        loan: dict[str, object] = self._borrow(book, member)
        status, data = self._request("PUT", f"/loans/{loan['id']}", {"due_date": "2030-01-01T00:00:00+00:00"})
        self.assertEqual(status, 200)
        self.assertTrue(data["due_date"].startswith("2030-01-01"))

    def test_delete_loan(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        loan: dict[str, object] = self._borrow(book, member)
        status, _ = self._request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _ = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        self._borrow(book, member)
        status, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    def test_delete_member_with_open_loan(self) -> None:
        book: dict[str, object] = self._create_book()
        member: dict[str, object] = self._create_member()
        self._borrow(book, member)
        status, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_validation_errors(self) -> None:
        status, data = self._request("POST", "/books", {"author": "Only Author"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, data = self._request("POST", "/books", {"title": "", "author": "A"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/members", {"name": "N", "email": "invalid-email"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/loans", {"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/books?limit=0")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/books?limit=abc")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/books?offset=-1")
        self.assertEqual(status, 400)

    def test_malformed_json(self) -> None:
        status, data = self._request_raw("POST", "/books", b"{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_not_found(self) -> None:
        status, data = self._request("GET", "/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)
        status, _ = self._request("GET", "/members/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/loans/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _ = self._request("PUT", "/books/999999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/loans/999999")
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/loans/999999/return")
        self.assertEqual(status, 404)

    def test_invalid_method(self) -> None:
        status, data = self._request("PATCH", "/books", {"title": "X"})
        self.assertEqual(status, 405)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
