from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse
import http.client
import unittest


MAX_OPEN_LOANS: int = 3
DEFAULT_LOAN_DAYS: int = 14
DEFAULT_PAGE: int = 1
DEFAULT_LIMIT: int = 20
MAX_LIMIT: int = 100
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ID_RE: re.Pattern[str] = re.compile(r"^[0-9]+$")


def init_db(db_path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT,
                published_year INTEGER,
                genre TEXT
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
                book_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                borrowed_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_date TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def parse_date_value(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def is_valid_email(value: Any) -> bool:
    return isinstance(value, str) and bool(EMAIL_RE.match(value.strip()))


def validate_book_payload(data: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    title: Any = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return None, "title is required and must be a non-empty string"
    author: Any = data.get("author")
    if not isinstance(author, str) or not author.strip():
        return None, "author is required and must be a non-empty string"
    isbn: Any = data.get("isbn")
    if isbn is not None and (not isinstance(isbn, str) or not isbn.strip()):
        return None, "isbn must be a non-empty string when provided"
    published_year: Any = data.get("published_year")
    if published_year is not None:
        if isinstance(published_year, bool) or not isinstance(published_year, int) or not 0 <= published_year <= 9999:
            return None, "published_year must be an integer between 0 and 9999"
    genre: Any = data.get("genre")
    if genre is not None and (not isinstance(genre, str) or not genre.strip()):
        return None, "genre must be a non-empty string when provided"
    cleaned: dict[str, Any] = {
        "title": title.strip(),
        "author": author.strip(),
        "isbn": isbn.strip() if isinstance(isbn, str) else None,
        "published_year": published_year if isinstance(published_year, int) else None,
        "genre": genre.strip() if isinstance(genre, str) else None,
    }
    return cleaned, None


def validate_member_payload(data: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    name: Any = data.get("name")
    if not isinstance(name, str) or not name.strip():
        return None, "name is required and must be a non-empty string"
    email: Any = data.get("email")
    if not is_valid_email(email):
        return None, "email is required and must be a valid email address"
    phone: Any = data.get("phone")
    if phone is not None and (not isinstance(phone, str) or not phone.strip()):
        return None, "phone must be a non-empty string when provided"
    cleaned: dict[str, Any] = {
        "name": name.strip(),
        "email": email.strip(),
        "phone": phone.strip() if isinstance(phone, str) else None,
    }
    return cleaned, None


class LibraryHandler(BaseHTTPRequestHandler):
    db_path: str = "library.db"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _db(self) -> sqlite3.Connection:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.end_headers()

    def _read_json(self) -> dict[str, Any] | None:
        try:
            length: int = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            self._send_error(400, "Request body is required")
            return None
        raw: bytes = self.rfile.read(length)
        if not raw:
            self._send_error(400, "Request body is required")
            return None
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(parsed, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return parsed

    def _read_optional_json(self) -> dict[str, Any] | None:
        try:
            length: int = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            return {}
        raw: bytes = self.rfile.read(length)
        if not raw:
            return {}
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(parsed, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return parsed

    def _parse_id(self, segment: str) -> int | None:
        if not ID_RE.match(segment):
            self._send_error(404, "Resource not found")
            return None
        value: int = int(segment)
        if value < 1:
            self._send_error(404, "Resource not found")
            return None
        return value

    def _parse_paging(self, query: dict[str, list[str]]) -> tuple[int, int] | None:
        raw_page: str = query.get("page", [str(DEFAULT_PAGE)])[0]
        raw_limit: str = query.get("limit", query.get("per_page", [str(DEFAULT_LIMIT)]))[0]
        try:
            page: int = int(raw_page)
            limit: int = int(raw_limit)
        except ValueError:
            self._send_error(400, "page and limit must be integers")
            return None
        if page < 1:
            self._send_error(400, "page must be at least 1")
            return None
        if limit < 1 or limit > MAX_LIMIT:
            self._send_error(400, "limit must be between 1 and 100")
            return None
        return page, limit

    def _method_not_allowed(self) -> None:
        self._send_error(405, "Method not allowed")

    # ---------- Books ----------

    def _list_books(self, query: dict[str, list[str]]) -> None:
        paging: tuple[int, int] | None = self._parse_paging(query)
        if paging is None:
            return
        page, limit = paging
        clauses: list[str] = []
        params: list[Any] = []
        title_q: str | None = query.get("title", [None])[0]
        author_q: str | None = query.get("author", [None])[0]
        q: str | None = query.get("q", [None])[0]
        if title_q:
            clauses.append("title LIKE ?")
            params.append(f"%{title_q}%")
        if author_q:
            clauses.append("author LIKE ?")
            params.append(f"%{author_q}%")
        if q:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        where: str = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        conn: sqlite3.Connection = self._db()
        try:
            total_row: sqlite3.Row = conn.execute(f"SELECT COUNT(*) AS c FROM books{where}", params).fetchone()
            total: int = int(total_row["c"])
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT id, title, author, isbn, published_year, genre FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
            items: list[dict[str, Any]] = [
                {
                    "id": r["id"],
                    "title": r["title"],
                    "author": r["author"],
                    "isbn": r["isbn"],
                    "published_year": r["published_year"],
                    "genre": r["genre"],
                }
                for r in rows
            ]
            total_pages: int = (total + limit - 1) // limit if limit else 0
            self._send_json(200, {"items": items, "page": page, "limit": limit, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _get_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT id, title, author, isbn, published_year, genre FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(
                200,
                {
                    "id": row["id"],
                    "title": row["title"],
                    "author": row["author"],
                    "isbn": row["isbn"],
                    "published_year": row["published_year"],
                    "genre": row["genre"],
                },
            )
        finally:
            conn.close()

    def _create_book(self) -> None:
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        cleaned, error = validate_book_payload(data)
        if error is not None:
            self._send_error(400, error)
            return
        assert cleaned is not None
        conn: sqlite3.Connection = self._db()
        try:
            cur: sqlite3.Cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, genre) VALUES (?, ?, ?, ?, ?)",
                (cleaned["title"], cleaned["author"], cleaned["isbn"], cleaned["published_year"], cleaned["genre"]),
            )
            conn.commit()
            new_id: int = int(cur.lastrowid)
            row: sqlite3.Row = conn.execute(
                "SELECT id, title, author, isbn, published_year, genre FROM books WHERE id = ?", (new_id,)
            ).fetchone()
            self._send_json(
                201,
                {
                    "id": row["id"],
                    "title": row["title"],
                    "author": row["author"],
                    "isbn": row["isbn"],
                    "published_year": row["published_year"],
                    "genre": row["genre"],
                },
            )
        finally:
            conn.close()

    def _update_book(self, book_id: int) -> None:
        conn_check: sqlite3.Connection = self._db()
        try:
            exists: sqlite3.Row | None = conn_check.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
        finally:
            conn_check.close()
        if exists is None:
            self._send_error(404, "Book not found")
            return
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        cleaned, error = validate_book_payload(data)
        if error is not None:
            self._send_error(400, error)
            return
        assert cleaned is not None
        conn: sqlite3.Connection = self._db()
        try:
            conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ?, genre = ? WHERE id = ?",
                (cleaned["title"], cleaned["author"], cleaned["isbn"], cleaned["published_year"], cleaned["genre"], book_id),
            )
            conn.commit()
            row: sqlite3.Row = conn.execute(
                "SELECT id, title, author, isbn, published_year, genre FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            self._send_json(
                200,
                {
                    "id": row["id"],
                    "title": row["title"],
                    "author": row["author"],
                    "isbn": row["isbn"],
                    "published_year": row["published_year"],
                    "genre": row["genre"],
                },
            )
        finally:
            conn.close()

    def _delete_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            open_loan: sqlite3.Row | None = conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND returned_date IS NULL LIMIT 1", (book_id,)
            ).fetchone()
            if open_loan is not None:
                self._send_error(409, "Book has an open loan and cannot be deleted")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    # ---------- Members ----------

    def _list_members(self, query: dict[str, list[str]]) -> None:
        paging: tuple[int, int] | None = self._parse_paging(query)
        if paging is None:
            return
        page, limit = paging
        clauses: list[str] = []
        params: list[Any] = []
        name_q: str | None = query.get("name", [None])[0]
        email_q: str | None = query.get("email", [None])[0]
        q: str | None = query.get("q", [None])[0]
        if name_q:
            clauses.append("name LIKE ?")
            params.append(f"%{name_q}%")
        if email_q:
            clauses.append("email LIKE ?")
            params.append(f"%{email_q}%")
        if q:
            clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        where: str = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        conn: sqlite3.Connection = self._db()
        try:
            total_row: sqlite3.Row = conn.execute(f"SELECT COUNT(*) AS c FROM members{where}", params).fetchone()
            total: int = int(total_row["c"])
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT id, name, email, phone FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
            items: list[dict[str, Any]] = [
                {"id": r["id"], "name": r["name"], "email": r["email"], "phone": r["phone"]} for r in rows
            ]
            total_pages: int = (total + limit - 1) // limit if limit else 0
            self._send_json(200, {"items": items, "page": page, "limit": limit, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _get_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT id, name, email, phone FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]})
        finally:
            conn.close()

    def _create_member(self) -> None:
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        cleaned, error = validate_member_payload(data)
        if error is not None:
            self._send_error(400, error)
            return
        assert cleaned is not None
        conn: sqlite3.Connection = self._db()
        try:
            try:
                cur: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (cleaned["name"], cleaned["email"], cleaned["phone"]),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "Email already exists")
                return
            new_id: int = int(cur.lastrowid)
            row: sqlite3.Row = conn.execute(
                "SELECT id, name, email, phone FROM members WHERE id = ?", (new_id,)
            ).fetchone()
            self._send_json(201, {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]})
        finally:
            conn.close()

    def _update_member(self, member_id: int) -> None:
        conn_check: sqlite3.Connection = self._db()
        try:
            exists: sqlite3.Row | None = conn_check.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
        finally:
            conn_check.close()
        if exists is None:
            self._send_error(404, "Member not found")
            return
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        cleaned, error = validate_member_payload(data)
        if error is not None:
            self._send_error(400, error)
            return
        assert cleaned is not None
        conn: sqlite3.Connection = self._db()
        try:
            try:
                conn.execute(
                    "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                    (cleaned["name"], cleaned["email"], cleaned["phone"], member_id),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "Email already exists")
                return
            row: sqlite3.Row = conn.execute(
                "SELECT id, name, email, phone FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            self._send_json(200, {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]})
        finally:
            conn.close()

    def _delete_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            open_loan: sqlite3.Row | None = conn.execute(
                "SELECT id FROM loans WHERE member_id = ? AND returned_date IS NULL LIMIT 1", (member_id,)
            ).fetchone()
            if open_loan is not None:
                self._send_error(409, "Member has an open loan and cannot be deleted")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    # ---------- Loans ----------

    def _loan_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_date": row["borrowed_date"],
            "due_date": row["due_date"],
            "returned_date": row["returned_date"],
        }

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        paging: tuple[int, int] | None = self._parse_paging(query)
        if paging is None:
            return
        page, limit = paging
        clauses: list[str] = []
        params: list[Any] = []
        member_raw: str | None = query.get("member_id", [None])[0]
        book_raw: str | None = query.get("book_id", [None])[0]
        status: str | None = query.get("status", [None])[0]
        if member_raw is not None:
            try:
                member_id: int = int(member_raw)
            except ValueError:
                self._send_error(400, "member_id must be an integer")
                return
            if member_id < 1:
                self._send_error(400, "member_id must be at least 1")
                return
            clauses.append("member_id = ?")
            params.append(member_id)
        if book_raw is not None:
            try:
                book_id: int = int(book_raw)
            except ValueError:
                self._send_error(400, "book_id must be an integer")
                return
            if book_id < 1:
                self._send_error(400, "book_id must be at least 1")
                return
            clauses.append("book_id = ?")
            params.append(book_id)
        if status is not None:
            if status == "open":
                clauses.append("returned_date IS NULL")
            elif status == "returned":
                clauses.append("returned_date IS NOT NULL")
            else:
                self._send_error(400, "status must be 'open' or 'returned'")
                return
        where: str = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        conn: sqlite3.Connection = self._db()
        try:
            total_row: sqlite3.Row = conn.execute(f"SELECT COUNT(*) AS c FROM loans{where}", params).fetchone()
            total: int = int(total_row["c"])
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
            items: list[dict[str, Any]] = [self._loan_to_dict(r) for r in rows]
            total_pages: int = (total + limit - 1) // limit if limit else 0
            self._send_json(200, {"items": items, "page": page, "limit": limit, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _get_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _borrow(self) -> None:
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        book_id: Any = data.get("book_id")
        member_id: Any = data.get("member_id")
        if isinstance(book_id, bool) or not isinstance(book_id, int) or book_id < 1:
            self._send_error(400, "book_id is required and must be a positive integer")
            return
        if isinstance(member_id, bool) or not isinstance(member_id, int) or member_id < 1:
            self._send_error(400, "member_id is required and must be a positive integer")
            return
        today: date = date.today()
        due_date: date | None = None
        if "due_date" in data and data["due_date"] is not None:
            due_date = parse_date_value(data["due_date"])
            if due_date is None:
                self._send_error(400, "due_date must be a valid ISO date")
                return
        elif "loan_duration_days" in data and data["loan_duration_days"] is not None:
            duration: Any = data["loan_duration_days"]
            if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= 90:
                self._send_error(400, "loan_duration_days must be an integer between 1 and 90")
                return
            due_date = today + timedelta(days=duration)
        else:
            due_date = today + timedelta(days=DEFAULT_LOAN_DAYS)
        if due_date <= today:
            self._send_error(400, "due_date must be after borrowed_date")
            return
        conn: sqlite3.Connection = self._db()
        try:
            if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                self._send_error(404, "Book not found")
                return
            if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                self._send_error(404, "Member not found")
                return
            if conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND returned_date IS NULL LIMIT 1", (book_id,)
            ).fetchone() is not None:
                self._send_error(409, "Book is already borrowed")
                return
            open_count_row: sqlite3.Row = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_date IS NULL", (member_id,)
            ).fetchone()
            if int(open_count_row["c"]) >= MAX_OPEN_LOANS:
                self._send_error(409, "Member already has the maximum of 3 open loans")
                return
            cur: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_date, due_date, returned_date) VALUES (?, ?, ?, ?, NULL)",
                (book_id, member_id, today.isoformat(), due_date.isoformat()),
            )
            conn.commit()
            new_id: int = int(cur.lastrowid)
            row: sqlite3.Row = conn.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (new_id,),
            ).fetchone()
            self._send_json(201, self._loan_to_dict(row))
        finally:
            conn.close()

    def _return_loan(self, loan_id: int) -> None:
        data: dict[str, Any] | None = self._read_optional_json()
        if data is None:
            return
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["returned_date"] is not None:
                self._send_error(409, "Loan has already been returned")
                return
            borrowed_date: date | None = parse_date_value(row["borrowed_date"])
            returned_date: date = date.today()
            if "returned_date" in data and data["returned_date"] is not None:
                parsed: date | None = parse_date_value(data["returned_date"])
                if parsed is None:
                    self._send_error(400, "returned_date must be a valid ISO date")
                    return
                returned_date = parsed
            if borrowed_date is not None and returned_date < borrowed_date:
                self._send_error(400, "returned_date must not be before borrowed_date")
                return
            conn.execute("UPDATE loans SET returned_date = ? WHERE id = ?", (returned_date.isoformat(), loan_id))
            conn.commit()
            updated: sqlite3.Row = conn.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()
            self._send_json(200, self._loan_to_dict(updated))
        finally:
            conn.close()

    def _update_loan(self, loan_id: int) -> None:
        conn_check: sqlite3.Connection = self._db()
        try:
            existing: sqlite3.Row | None = conn_check.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()
        finally:
            conn_check.close()
        if existing is None:
            self._send_error(404, "Loan not found")
            return
        data: dict[str, Any] | None = self._read_json()
        if data is None:
            return
        allowed: set[str] = {"book_id", "member_id", "borrowed_date", "due_date", "returned_date"}
        if not any(key in data for key in allowed):
            self._send_error(400, "At least one loan field must be provided")
            return
        new_book_id: Any = data.get("book_id", existing["book_id"])
        new_member_id: Any = data.get("member_id", existing["member_id"])
        if isinstance(new_book_id, bool) or not isinstance(new_book_id, int) or new_book_id < 1:
            self._send_error(400, "book_id must be a positive integer")
            return
        if isinstance(new_member_id, bool) or not isinstance(new_member_id, int) or new_member_id < 1:
            self._send_error(400, "member_id must be a positive integer")
            return
        borrowed_date: date | None = None
        if "borrowed_date" in data:
            borrowed_date = parse_date_value(data["borrowed_date"])
            if borrowed_date is None:
                self._send_error(400, "borrowed_date must be a valid ISO date")
                return
        else:
            borrowed_date = parse_date_value(existing["borrowed_date"])
        due_date: date | None = None
        if "due_date" in data:
            due_date = parse_date_value(data["due_date"])
            if due_date is None:
                self._send_error(400, "due_date must be a valid ISO date")
                return
        else:
            due_date = parse_date_value(existing["due_date"])
        if borrowed_date is None or due_date is None or due_date <= borrowed_date:
            self._send_error(400, "due_date must be after borrowed_date")
            return
        returned_date: str | None = existing["returned_date"]
        if "returned_date" in data:
            if data["returned_date"] is None:
                returned_date = None
            else:
                parsed: date | None = parse_date_value(data["returned_date"])
                if parsed is None:
                    self._send_error(400, "returned_date must be a valid ISO date")
                    return
                if parsed < borrowed_date:
                    self._send_error(400, "returned_date must not be before borrowed_date")
                    return
                returned_date = parsed.isoformat()
        conn: sqlite3.Connection = self._db()
        try:
            if conn.execute("SELECT id FROM books WHERE id = ?", (new_book_id,)).fetchone() is None:
                self._send_error(404, "Book not found")
                return
            if conn.execute("SELECT id FROM members WHERE id = ?", (new_member_id,)).fetchone() is None:
                self._send_error(404, "Member not found")
                return
            conn.execute(
                "UPDATE loans SET book_id = ?, member_id = ?, borrowed_date = ?, due_date = ?, returned_date = ? WHERE id = ?",
                (new_book_id, new_member_id, borrowed_date.isoformat(), due_date.isoformat(), returned_date, loan_id),
            )
            conn.commit()
            row: sqlite3.Row = conn.execute(
                "SELECT id, book_id, member_id, borrowed_date, due_date, returned_date FROM loans WHERE id = ?",
                (loan_id,),
            ).fetchone()
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _delete_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._db()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    # ---------- Dispatch ----------

    def do_GET(self) -> None:
        parsed: Any = urlparse(self.path)
        segments: list[str] = [s for s in parsed.path.split("/") if s]
        query: dict[str, list[str]] = parse_qs(parsed.query)
        if len(segments) == 1 and segments[0] == "books":
            self._list_books(query)
        elif len(segments) == 2 and segments[0] == "books":
            book_id: int | None = self._parse_id(segments[1])
            if book_id is not None:
                self._get_book(book_id)
        elif len(segments) == 1 and segments[0] == "members":
            self._list_members(query)
        elif len(segments) == 2 and segments[0] == "members":
            member_id: int | None = self._parse_id(segments[1])
            if member_id is not None:
                self._get_member(member_id)
        elif len(segments) == 1 and segments[0] == "loans":
            self._list_loans(query)
        elif len(segments) == 2 and segments[0] == "loans":
            loan_id: int | None = self._parse_id(segments[1])
            if loan_id is not None:
                self._get_loan(loan_id)
        else:
            self._send_error(404, "Route not found")

    def do_POST(self) -> None:
        parsed: Any = urlparse(self.path)
        segments: list[str] = [s for s in parsed.path.split("/") if s]
        if len(segments) == 1 and segments[0] == "books":
            self._create_book()
        elif len(segments) == 1 and segments[0] == "members":
            self._create_member()
        elif len(segments) == 1 and segments[0] == "loans":
            self._borrow()
        elif len(segments) == 3 and segments[0] == "loans" and segments[2] == "return":
            loan_id: int | None = self._parse_id(segments[1])
            if loan_id is not None:
                self._return_loan(loan_id)
        else:
            self._method_not_allowed()

    def do_PUT(self) -> None:
        parsed: Any = urlparse(self.path)
        segments: list[str] = [s for s in parsed.path.split("/") if s]
        if len(segments) == 2 and segments[0] == "books":
            book_id: int | None = self._parse_id(segments[1])
            if book_id is not None:
                self._update_book(book_id)
        elif len(segments) == 2 and segments[0] == "members":
            member_id: int | None = self._parse_id(segments[1])
            if member_id is not None:
                self._update_member(member_id)
        elif len(segments) == 2 and segments[0] == "loans":
            loan_id: int | None = self._parse_id(segments[1])
            if loan_id is not None:
                self._update_loan(loan_id)
        else:
            self._method_not_allowed()

    def do_DELETE(self) -> None:
        parsed: Any = urlparse(self.path)
        segments: list[str] = [s for s in parsed.path.split("/") if s]
        if len(segments) == 2 and segments[0] == "books":
            book_id: int | None = self._parse_id(segments[1])
            if book_id is not None:
                self._delete_book(book_id)
        elif len(segments) == 2 and segments[0] == "members":
            member_id: int | None = self._parse_id(segments[1])
            if member_id is not None:
                self._delete_member(member_id)
        elif len(segments) == 2 and segments[0] == "loans":
            loan_id: int | None = self._parse_id(segments[1])
            if loan_id is not None:
                self._delete_loan(loan_id)
        else:
            self._method_not_allowed()

    def do_PATCH(self) -> None:
        self._method_not_allowed()

    def do_OPTIONS(self) -> None:
        self._method_not_allowed()


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = "library.db") -> ThreadingHTTPServer:
    init_db(db_path)

    class BoundHandler(LibraryHandler):
        pass

    BoundHandler.db_path = db_path
    return ThreadingHTTPServer((host, port), BoundHandler)


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "library.db") -> None:
    server: ThreadingHTTPServer = create_server(host, port, db_path)
    try:
        print(f"Library API running on http://{host}:{server.server_port} (db: {db_path})")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


class TestLibraryAPI(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    port: int
    db_path: str

    @classmethod
    def setUpClass(cls) -> None:
        tmp_dir: str = tempfile.mkdtemp()
        cls.db_path = os.path.join(tmp_dir, "test_library.db")
        cls.server = create_server("127.0.0.1", 0, cls.db_path)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        for _ in range(50):
            try:
                status, _, _ = cls._request_static("GET", "/books")
                if status == 200:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            raise RuntimeError("Server did not start")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    @classmethod
    def _request_static(cls, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any] | None, str]:
        conn: http.client.HTTPConnection = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=5)
        payload: str | None = None
        headers: dict[str, str] = {}
        if body is not None:
            payload = json.dumps(body)
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload, headers=headers)
        resp: http.client.HTTPResponse = conn.getresponse()
        raw: str = resp.read().decode("utf-8")
        status: int = resp.status
        conn.close()
        data: dict[str, Any] | None = None
        if raw:
            try:
                parsed: Any = json.loads(raw)
                if isinstance(parsed, dict):
                    data = parsed
            except Exception:
                data = None
        return status, data, raw

    def setUp(self) -> None:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        try:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            try:
                conn.execute("DELETE FROM sqlite_sequence")
            except Exception:
                pass
            conn.commit()
        finally:
            conn.close()

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any] | None, str]:
        return self.__class__._request_static(method, path, body)

    def _raw_request(self, method: str, path: str, raw_body: str) -> tuple[int, dict[str, Any] | None, str]:
        conn: http.client.HTTPConnection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, body=raw_body, headers={"Content-Type": "application/json"})
        resp: http.client.HTTPResponse = conn.getresponse()
        raw: str = resp.read().decode("utf-8")
        status: int = resp.status
        conn.close()
        data: dict[str, Any] | None = None
        if raw:
            try:
                parsed: Any = json.loads(raw)
                if isinstance(parsed, dict):
                    data = parsed
            except Exception:
                data = None
        return status, data, raw

    def _create_book(self, title: str = "Dune", author: str = "Frank Herbert") -> dict[str, Any]:
        status, data, _ = self._request("POST", "/books", {"title": title, "author": author})
        self.assertEqual(status, 201)
        assert data is not None
        return data

    def _create_member(self, name: str = "Alice", email: str = "alice@example.com") -> dict[str, Any]:
        status, data, _ = self._request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        assert data is not None
        return data

    def _borrow(self, book_id: int, member_id: int, **extra: Any) -> dict[str, Any]:
        body: dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        body.update(extra)
        status, data, _ = self._request("POST", "/loans", body)
        self.assertEqual(status, 201)
        assert data is not None
        return data

    # Books tests
    def test_create_book_success(self) -> None:
        book: dict[str, Any] = self._create_book("The Hobbit", "J.R.R. Tolkien")
        self.assertEqual(book["title"], "The Hobbit")
        self.assertEqual(book["author"], "J.R.R. Tolkien")
        self.assertIn("id", book)

    def test_create_book_missing_title_400(self) -> None:
        status, data, _ = self._request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_create_book_invalid_published_year_400(self) -> None:
        status, data, _ = self._request("POST", "/books", {"title": "X", "author": "Y", "published_year": "bad"})
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_create_book_invalid_json_400(self) -> None:
        status, data, _ = self._raw_request("POST", "/books", "{bad json")
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_list_books_paging(self) -> None:
        for i in range(3):
            self._create_book(f"Book {i}", f"Author {i}")
        status, data, _ = self._request("GET", "/books?page=1&limit=2")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["items"]), 2)
        status2, data2, _ = self._request("GET", "/books?page=2&limit=2")
        self.assertEqual(status2, 200)
        assert data2 is not None
        self.assertEqual(len(data2["items"]), 1)

    def test_list_books_invalid_paging_400(self) -> None:
        status, data, _ = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_search_books_by_title(self) -> None:
        self._create_book("Alpha", "Author One")
        self._create_book("Beta", "Author Two")
        status, data, _ = self._request("GET", "/books?title=Alpha")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["title"], "Alpha")

    def test_search_books_by_author(self) -> None:
        self._create_book("One", "Alice Author")
        self._create_book("Two", "Bob Author")
        status, data, _ = self._request("GET", "/books?author=Alice")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["author"], "Alice Author")

    def test_search_books_by_q(self) -> None:
        self._create_book("Gamma", "Author X")
        self._create_book("Delta", "Author Y")
        status, data, _ = self._request("GET", "/books?q=Gamma")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 1)

    def test_get_book_and_404(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, data, _ = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["id"], book["id"])
        status2, data2, _ = self._request("GET", "/books/9999")
        self.assertEqual(status2, 404)
        assert data2 is not None
        self.assertIn("error", data2)

    def test_update_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, data, _ = self._request("PUT", f"/books/{book['id']}", {"title": "Dune Messiah", "author": "Frank Herbert"})
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["title"], "Dune Messiah")

    def test_update_book_404_and_invalid(self) -> None:
        status, _, _ = self._request("PUT", "/books/9999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        book: dict[str, Any] = self._create_book()
        status2, data2, _ = self._request("PUT", f"/books/{book['id']}", {"title": "", "author": "Y"})
        self.assertEqual(status2, 400)
        assert data2 is not None
        self.assertIn("error", data2)

    def test_delete_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, _, raw = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        self.assertEqual(raw, "")
        status2, _, _ = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status2, 404)
        status3, _, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status3, 404)

    def test_delete_book_with_open_loan_409(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        self._borrow(book["id"], member["id"])
        status, _, _ = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    # Members tests
    def test_create_member_success(self) -> None:
        member: dict[str, Any] = self._create_member()
        self.assertEqual(member["name"], "Alice")
        self.assertEqual(member["email"], "alice@example.com")

    def test_create_member_invalid_email_400(self) -> None:
        status, data, _ = self._request("POST", "/members", {"name": "Bob", "email": "bad-email"})
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_create_member_missing_name_400(self) -> None:
        status, _, _ = self._request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email_409(self) -> None:
        self._create_member()
        status, _, _ = self._request("POST", "/members", {"name": "Other", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_list_members_paging_and_search(self) -> None:
        self._create_member("Alice", "alice@example.com")
        self._create_member("Bob", "bob@example.com")
        self._create_member("Carol", "carol@example.com")
        status, data, _ = self._request("GET", "/members?page=1&limit=2")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["items"]), 2)
        status2, data2, _ = self._request("GET", "/members?name=Bob")
        self.assertEqual(status2, 200)
        assert data2 is not None
        self.assertEqual(data2["total"], 1)
        status3, data3, _ = self._request("GET", "/members?email=carol@example.com")
        self.assertEqual(status3, 200)
        assert data3 is not None
        self.assertEqual(data3["total"], 1)

    def test_get_member_and_404(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, data, _ = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["id"], member["id"])
        status2, _, _ = self._request("GET", "/members/9999")
        self.assertEqual(status2, 404)

    def test_update_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, data, _ = self._request("PUT", f"/members/{member['id']}", {"name": "Alice Updated", "email": "alice2@example.com"})
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["name"], "Alice Updated")
        self.assertEqual(data["email"], "alice2@example.com")

    def test_update_member_duplicate_email_409(self) -> None:
        self._create_member("Alice", "alice@example.com")
        other: dict[str, Any] = self._create_member("Bob", "bob@example.com")
        status, _, _ = self._request("PUT", f"/members/{other['id']}", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_update_member_invalid_and_404(self) -> None:
        status, _, _ = self._request("PUT", "/members/9999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        member: dict[str, Any] = self._create_member()
        status2, _, _ = self._request("PUT", f"/members/{member['id']}", {"name": "X", "email": "invalid"})
        self.assertEqual(status2, 400)

    def test_delete_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, _, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status2, _, _ = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status2, 404)

    def test_delete_member_with_open_loan_409(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        self._borrow(book["id"], member["id"])
        status, _, _ = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # Loans tests
    def test_borrow_success(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        self.assertEqual(loan["book_id"], book["id"])
        self.assertEqual(loan["member_id"], member["id"])
        self.assertIsNone(loan["returned_date"])
        self.assertTrue(loan["due_date"] > loan["borrowed_date"])

    def test_borrow_missing_fields_400(self) -> None:
        status, data, _ = self._request("POST", "/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        assert data is not None
        self.assertIn("error", data)

    def test_borrow_invalid_types_400(self) -> None:
        status, _, _ = self._request("POST", "/loans", {"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)

    def test_borrow_nonexistent_404(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, _, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": 9999})
        self.assertEqual(status, 404)
        member: dict[str, Any] = self._create_member()
        status2, _, _ = self._request("POST", "/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status2, 404)

    def test_borrow_already_borrowed_409(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        other: dict[str, Any] = self._create_member("Other", "other@example.com")
        self._borrow(book["id"], member["id"])
        status, _, _ = self._request("POST", "/loans", {"book_id": book["id"], "member_id": other["id"]})
        self.assertEqual(status, 409)

    def test_borrow_limit_three(self) -> None:
        member: dict[str, Any] = self._create_member()
        books: list[dict[str, Any]] = [self._create_book(f"Book {i}", f"Author {i}") for i in range(4)]
        for i in range(3):
            self._borrow(books[i]["id"], member["id"])
        status, data, _ = self._request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        assert data is not None
        self.assertIn("error", data)

    def test_borrow_invalid_due_date_400(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _, _ = self._request(
            "POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "not-a-date"}
        )
        self.assertEqual(status, 400)

    def test_return_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, data, _ = self._request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        assert data is not None
        self.assertIsNotNone(data["returned_date"])

    def test_return_twice_409(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _, _ = self._request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        status2, _, _ = self._request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status2, 409)

    def test_return_404(self) -> None:
        status, _, _ = self._request("POST", "/loans/9999/return", {})
        self.assertEqual(status, 404)

    def test_list_loans_paging_and_filter(self) -> None:
        member: dict[str, Any] = self._create_member()
        other: dict[str, Any] = self._create_member("Other", "other@example.com")
        b1: dict[str, Any] = self._create_book("B1", "A1")
        b2: dict[str, Any] = self._create_book("B2", "A2")
        self._borrow(b1["id"], member["id"])
        self._borrow(b2["id"], other["id"])
        status, data, _ = self._request("GET", "/loans?page=1&limit=1")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["total"], 2)
        self.assertEqual(len(data["items"]), 1)
        status2, data2, _ = self._request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status2, 200)
        assert data2 is not None
        self.assertEqual(data2["total"], 1)
        status3, data3, _ = self._request("GET", "/loans?status=open")
        self.assertEqual(status3, 200)
        assert data3 is not None
        self.assertEqual(data3["total"], 2)

    def test_list_loans_invalid_status_400(self) -> None:
        status, _, _ = self._request("GET", "/loans?status=unknown")
        self.assertEqual(status, 400)

    def test_get_loan_and_404(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, data, _ = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["id"], loan["id"])
        status2, _, _ = self._request("GET", "/loans/9999")
        self.assertEqual(status2, 404)

    def test_update_loan_due_date(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        new_due: str = (date.today() + timedelta(days=30)).isoformat()
        status, data, _ = self._request("PUT", f"/loans/{loan['id']}", {"due_date": new_due})
        self.assertEqual(status, 200)
        assert data is not None
        self.assertEqual(data["due_date"], new_due)

    def test_update_loan_invalid_due_date_400(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _, _ = self._request("PUT", f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)

    def test_update_loan_404(self) -> None:
        status, _, _ = self._request("PUT", "/loans/9999", {"due_date": (date.today() + timedelta(days=10)).isoformat()})
        self.assertEqual(status, 404)

    def test_delete_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _, _ = self._request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status2, _, _ = self._request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status2, 404)
        status3, _, _ = self._request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status3, 404)

    def test_unknown_route_404(self) -> None:
        status, data, _ = self._request("GET", "/unknown")
        self.assertEqual(status, 404)
        assert data is not None
        self.assertIn("error", data)

    def test_method_not_allowed_405(self) -> None:
        status, data, _ = self._request("PATCH", "/books", {"title": "X", "author": "Y"})
        self.assertEqual(status, 405)
        assert data is not None
        self.assertIn("error", data)
        status2, _, _ = self._request("PUT", "/books", {"title": "X", "author": "Y"})
        self.assertEqual(status2, 405)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        run_server()
    else:
        unittest.main()
