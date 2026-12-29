import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

DB_PATH: str = "library.db"
DEFAULT_LOAN_DAYS: int = 14
MAX_OPEN_LOANS: int = 3
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE: re.Pattern[str] = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE: re.Pattern[str] = re.compile(r"^\d+$")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_iso_date(value: str) -> date:
    if not DATE_RE.match(value):
        raise ValueError(f"Invalid date format: {value} (expected YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Invalid date: {value}") from None


def init_db(db_path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT,
                year INTEGER
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_date TEXT
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def reset_db(db_path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(
            """
            DROP TABLE IF EXISTS loans;
            DROP TABLE IF EXISTS members;
            DROP TABLE IF EXISTS books;
            """
        )
        conn.commit()
    finally:
        conn.close()
    init_db(db_path)


def _validate_book_data(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    title: Any = data.get("title")
    if title is None:
        raise ValueError("title is required")
    if not isinstance(title, str):
        raise ValueError("title must be a string")
    title = title.strip()
    if not title:
        raise ValueError("title must not be empty")
    if len(title) > 255:
        raise ValueError("title must be at most 255 characters")
    author: Any = data.get("author")
    if author is None:
        raise ValueError("author is required")
    if not isinstance(author, str):
        raise ValueError("author must be a string")
    author = author.strip()
    if not author:
        raise ValueError("author must not be empty")
    if len(author) > 255:
        raise ValueError("author must be at most 255 characters")
    isbn: Any = data.get("isbn", None)
    if isbn is not None:
        if not isinstance(isbn, str):
            raise ValueError("isbn must be a string")
        isbn = isbn.strip()
        if not isbn:
            isbn = None
        elif len(isbn) > 32:
            raise ValueError("isbn must be at most 32 characters")
    year: Any = data.get("year", None)
    if year is not None:
        if not _is_int(year):
            raise ValueError("year must be an integer")
        if not (1000 <= year <= 2100):
            raise ValueError("year must be between 1000 and 2100")
    return {"title": title, "author": author, "isbn": isbn, "year": year}


def _validate_member_data(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    name: Any = data.get("name")
    if name is None:
        raise ValueError("name is required")
    if not isinstance(name, str):
        raise ValueError("name must be a string")
    name = name.strip()
    if not name:
        raise ValueError("name must not be empty")
    if len(name) > 255:
        raise ValueError("name must be at most 255 characters")
    email: Any = data.get("email")
    if email is None:
        raise ValueError("email is required")
    if not isinstance(email, str):
        raise ValueError("email must be a string")
    email = email.strip()
    if not email:
        raise ValueError("email must not be empty")
    if not EMAIL_RE.match(email):
        raise ValueError("email is invalid")
    phone: Any = data.get("phone", None)
    if phone is not None:
        if not isinstance(phone, str):
            raise ValueError("phone must be a string")
        phone = phone.strip()
        if not phone:
            phone = None
        elif len(phone) > 32:
            raise ValueError("phone must be at most 32 characters")
    return {"name": name, "email": email, "phone": phone}


def _validate_loan_create(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    book_id: Any = data.get("book_id")
    if book_id is None:
        raise ValueError("book_id is required")
    if not _is_int(book_id):
        raise ValueError("book_id must be an integer")
    if book_id <= 0:
        raise ValueError("book_id must be positive")
    member_id: Any = data.get("member_id")
    if member_id is None:
        raise ValueError("member_id is required")
    if not _is_int(member_id):
        raise ValueError("member_id must be an integer")
    if member_id <= 0:
        raise ValueError("member_id must be positive")
    borrowed_raw: Any = data.get("borrowed_date", None)
    if borrowed_raw is None:
        borrowed: date = date.today()
    else:
        if not isinstance(borrowed_raw, str):
            raise ValueError("borrowed_date must be a string")
        borrowed = _parse_iso_date(borrowed_raw)
    due_raw: Any = data.get("due_date", None)
    if due_raw is None:
        due: date = borrowed + timedelta(days=DEFAULT_LOAN_DAYS)
    else:
        if not isinstance(due_raw, str):
            raise ValueError("due_date must be a string")
        due = _parse_iso_date(due_raw)
    if due < borrowed:
        raise ValueError("due_date must not be before borrowed_date")
    return {
        "book_id": book_id,
        "member_id": member_id,
        "borrowed_date": borrowed.isoformat(),
        "due_date": due.isoformat(),
    }


def _parse_pagination(query: dict[str, list[str]]) -> tuple[int, int]:
    page_raw: str = query.get("page", ["1"])[0]
    per_page_raw: str = query.get("per_page", ["10"])[0]
    try:
        page: int = int(page_raw)
    except (TypeError, ValueError):
        raise ValueError("page must be an integer") from None
    try:
        per_page: int = int(per_page_raw)
    except (TypeError, ValueError):
        raise ValueError("per_page must be an integer") from None
    if page < 1:
        raise ValueError("page must be at least 1")
    if not (1 <= per_page <= 100):
        raise ValueError("per_page must be between 1 and 100")
    return page, per_page


def _parse_int_filter(query: dict[str, list[str]], name: str) -> int | None:
    if name not in query:
        return None
    try:
        value: int = int(query[name][0])
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer") from None
    if value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


class LibraryRequestHandler(BaseHTTPRequestHandler):
    db_path: str = DB_PATH
    server_version: str = "Library/1.0"
    protocol_version: str = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return None

    def _connect(self) -> sqlite3.Connection:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @staticmethod
    def _book_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "isbn": row["isbn"],
            "year": row["year"],
        }

    @staticmethod
    def _member_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
        }

    @staticmethod
    def _loan_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_date": row["borrowed_date"],
            "due_date": row["due_date"],
            "returned_date": row["returned_date"],
        }

    def _send_json(self, status: int, payload: dict[str, Any] | list[Any] | None) -> None:
        body: bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json_body(self) -> dict[str, Any] | None:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            self._send_error(400, "Missing request body")
            return None
        try:
            length: int = int(length_header)
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            self._send_error(400, "Request body is required")
            return None
        raw: bytes = self.rfile.read(length)
        try:
            text: str = raw.decode("utf-8")
        except UnicodeDecodeError:
            self._send_error(400, "Request body must be valid UTF-8")
            return None
        try:
            data: Any = json.loads(text)
        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(data, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return data

    def _read_optional_json_body(self) -> dict[str, Any] | None:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            return {}
        try:
            length: int = int(length_header)
        except ValueError:
            self._send_error(400, "Invalid Content-Length")
            return None
        if length <= 0:
            return {}
        raw: bytes = self.rfile.read(length)
        if not raw.strip():
            return {}
        try:
            text: str = raw.decode("utf-8")
        except UnicodeDecodeError:
            self._send_error(400, "Request body must be valid UTF-8")
            return None
        try:
            data: Any = json.loads(text)
        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
            return None
        if not isinstance(data, dict):
            self._send_error(400, "JSON body must be an object")
            return None
        return data

    def _parse_id(self, segment: str) -> int | None:
        if not ID_RE.match(segment):
            self._send_error(400, "Invalid id")
            return None
        return int(segment)

    def _dispatch(self, method: str) -> None:
        parsed: Any = urlparse(self.path)
        path: str = parsed.path.rstrip("/") or "/"
        query: dict[str, list[str]] = parse_qs(parsed.query)
        if path == "/":
            if method == "GET":
                self._send_json(200, {"status": "ok", "service": "library"})
            else:
                self._send_error(405, "Method not allowed")
            return
        if path == "/books":
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error(405, "Method not allowed")
            return
        if path.startswith("/books/"):
            parts: list[str] = path.split("/")
            if len(parts) != 3:
                self._send_error(404, "Route not found")
                return
            book_id: int | None = self._parse_id(parts[2])
            if book_id is None:
                return
            if method == "GET":
                self._get_book(book_id)
            elif method == "PUT":
                self._update_book(book_id)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_error(405, "Method not allowed")
            return
        if path == "/members":
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error(405, "Method not allowed")
            return
        if path.startswith("/members/"):
            parts = path.split("/")
            if len(parts) != 3:
                self._send_error(404, "Route not found")
                return
            member_id: int | None = self._parse_id(parts[2])
            if member_id is None:
                return
            if method == "GET":
                self._get_member(member_id)
            elif method == "PUT":
                self._update_member(member_id)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._send_error(405, "Method not allowed")
            return
        if path == "/loans":
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error(405, "Method not allowed")
            return
        if path.startswith("/loans/"):
            parts = path.split("/")
            if len(parts) == 3:
                loan_id: int | None = self._parse_id(parts[2])
                if loan_id is None:
                    return
                if method == "GET":
                    self._get_loan(loan_id)
                elif method == "PUT":
                    self._update_loan(loan_id)
                elif method == "DELETE":
                    self._delete_loan(loan_id)
                else:
                    self._send_error(405, "Method not allowed")
                return
            if len(parts) == 4 and parts[3] == "return":
                loan_id = self._parse_id(parts[2])
                if loan_id is None:
                    return
                if method == "POST":
                    self._return_loan(loan_id)
                else:
                    self._send_error(405, "Method not allowed")
                return
            self._send_error(404, "Route not found")
            return
        self._send_error(404, "Route not found")

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_HEAD(self) -> None:
        self._dispatch("HEAD")

    def do_OPTIONS(self) -> None:
        self._dispatch("OPTIONS")

    def _create_book(self) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        try:
            cleaned: dict[str, Any] = _validate_book_data(data)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conn: sqlite3.Connection = self._connect()
        try:
            if cleaned["isbn"] is not None:
                row: sqlite3.Row | None = conn.execute(
                    "SELECT id FROM books WHERE isbn = ?", (cleaned["isbn"],)
                ).fetchone()
                if row is not None:
                    self._send_error(409, "ISBN already exists")
                    return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
                (cleaned["title"], cleaned["author"], cleaned["isbn"], cleaned["year"]),
            )
            conn.commit()
            book_id: int = int(cursor.lastrowid)
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            assert row is not None
            self._send_json(201, self._book_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Duplicate ISBN")
        finally:
            conn.close()

    def _list_books(self, query: dict[str, list[str]]) -> None:
        try:
            page: int
            per_page: int
            page, per_page = _parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conditions: list[str] = []
        params: list[Any] = []
        if "search" in query and query["search"]:
            term: str = query["search"][0].strip()
            if term:
                conditions.append("(title LIKE ? OR author LIKE ?)")
                params.extend([f"%{term}%", f"%{term}%"])
        if "title" in query and query["title"]:
            term = query["title"][0].strip()
            if term:
                conditions.append("title LIKE ?")
                params.append(f"%{term}%")
        if "author" in query and query["author"]:
            term = query["author"][0].strip()
            if term:
                conditions.append("author LIKE ?")
                params.append(f"%{term}%")
        where_sql: str = " WHERE " + " AND ".join(conditions) if conditions else ""
        conn: sqlite3.Connection = self._connect()
        try:
            count_row: sqlite3.Row | None = conn.execute(
                f"SELECT COUNT(*) AS c FROM books{where_sql}", tuple(params)
            ).fetchone()
            total: int = int(count_row["c"]) if count_row is not None else 0
            offset: int = (page - 1) * per_page
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params) + (per_page, offset),
            ).fetchall()
            items: list[dict[str, Any]] = [self._book_to_dict(r) for r in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(
                200,
                {
                    "items": items,
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": total_pages,
                },
            )
        finally:
            conn.close()

    def _get_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(200, self._book_to_dict(row))
        finally:
            conn.close()

    def _update_book(self, book_id: int) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            try:
                cleaned: dict[str, Any] = _validate_book_data(data)
            except ValueError as exc:
                self._send_error(400, str(exc))
                return
            if cleaned["isbn"] is not None:
                dup: sqlite3.Row | None = conn.execute(
                    "SELECT id FROM books WHERE isbn = ? AND id != ?", (cleaned["isbn"], book_id)
                ).fetchone()
                if dup is not None:
                    self._send_error(409, "ISBN already exists")
                    return
            conn.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, year = ? WHERE id = ?",
                (cleaned["title"], cleaned["author"], cleaned["isbn"], cleaned["year"], book_id),
            )
            conn.commit()
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            assert row is not None
            self._send_json(200, self._book_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Duplicate ISBN")
        finally:
            conn.close()

    def _delete_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            count_row: sqlite3.Row | None = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_date IS NULL",
                (book_id,),
            ).fetchone()
            if count_row is not None and int(count_row["c"]) > 0:
                self._send_error(409, "Book has open loans")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    def _create_member(self) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        try:
            cleaned: dict[str, Any] = _validate_member_data(data)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT id FROM members WHERE email = ?", (cleaned["email"],)
            ).fetchone()
            if row is not None:
                self._send_error(409, "Email already exists")
                return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (cleaned["name"], cleaned["email"], cleaned["phone"]),
            )
            conn.commit()
            member_id: int = int(cursor.lastrowid)
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            assert row is not None
            self._send_json(201, self._member_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Duplicate email")
        finally:
            conn.close()

    def _list_members(self, query: dict[str, list[str]]) -> None:
        try:
            page: int
            per_page: int
            page, per_page = _parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conditions: list[str] = []
        params: list[Any] = []
        if "search" in query and query["search"]:
            term: str = query["search"][0].strip()
            if term:
                conditions.append("(name LIKE ? OR email LIKE ?)")
                params.extend([f"%{term}%", f"%{term}%"])
        if "name" in query and query["name"]:
            term = query["name"][0].strip()
            if term:
                conditions.append("name LIKE ?")
                params.append(f"%{term}%")
        if "email" in query and query["email"]:
            term = query["email"][0].strip()
            if term:
                conditions.append("email LIKE ?")
                params.append(f"%{term}%")
        where_sql: str = " WHERE " + " AND ".join(conditions) if conditions else ""
        conn: sqlite3.Connection = self._connect()
        try:
            count_row: sqlite3.Row | None = conn.execute(
                f"SELECT COUNT(*) AS c FROM members{where_sql}", tuple(params)
            ).fetchone()
            total: int = int(count_row["c"]) if count_row is not None else 0
            offset: int = (page - 1) * per_page
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT * FROM members{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params) + (per_page, offset),
            ).fetchall()
            items: list[dict[str, Any]] = [self._member_to_dict(r) for r in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(
                200,
                {
                    "items": items,
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": total_pages,
                },
            )
        finally:
            conn.close()

    def _get_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, self._member_to_dict(row))
        finally:
            conn.close()

    def _update_member(self, member_id: int) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            try:
                cleaned: dict[str, Any] = _validate_member_data(data)
            except ValueError as exc:
                self._send_error(400, str(exc))
                return
            dup: sqlite3.Row | None = conn.execute(
                "SELECT id FROM members WHERE email = ? AND id != ?", (cleaned["email"], member_id)
            ).fetchone()
            if dup is not None:
                self._send_error(409, "Email already exists")
                return
            conn.execute(
                "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                (cleaned["name"], cleaned["email"], cleaned["phone"], member_id),
            )
            conn.commit()
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            assert row is not None
            self._send_json(200, self._member_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Duplicate email")
        finally:
            conn.close()

    def _delete_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            count_row: sqlite3.Row | None = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_date IS NULL",
                (member_id,),
            ).fetchone()
            if count_row is not None and int(count_row["c"]) > 0:
                self._send_error(409, "Member has open loans")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    def _create_loan(self) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        try:
            cleaned: dict[str, Any] = _validate_loan_create(data)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        conn: sqlite3.Connection = self._connect()
        try:
            book: sqlite3.Row | None = conn.execute(
                "SELECT id FROM books WHERE id = ?", (cleaned["book_id"],)
            ).fetchone()
            if book is None:
                self._send_error(404, "Book not found")
                return
            member: sqlite3.Row | None = conn.execute(
                "SELECT id FROM members WHERE id = ?", (cleaned["member_id"],)
            ).fetchone()
            if member is None:
                self._send_error(404, "Member not found")
                return
            count_row: sqlite3.Row | None = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_date IS NULL",
                (cleaned["member_id"],),
            ).fetchone()
            open_count: int = int(count_row["c"]) if count_row is not None else 0
            if open_count >= MAX_OPEN_LOANS:
                self._send_error(409, "Member has reached the limit of 3 open loans")
                return
            book_loan: sqlite3.Row | None = conn.execute(
                "SELECT id FROM loans WHERE book_id = ? AND returned_date IS NULL",
                (cleaned["book_id"],),
            ).fetchone()
            if book_loan is not None:
                self._send_error(409, "Book is already on loan")
                return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_date, due_date, returned_date) VALUES (?, ?, ?, ?, NULL)",
                (cleaned["book_id"], cleaned["member_id"], cleaned["borrowed_date"], cleaned["due_date"]),
            )
            conn.commit()
            loan_id: int = int(cursor.lastrowid)
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            assert row is not None
            self._send_json(201, self._loan_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Loan could not be created")
        finally:
            conn.close()

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        try:
            page: int
            per_page: int
            page, per_page = _parse_pagination(query)
            member_filter: int | None = _parse_int_filter(query, "member_id")
            book_filter: int | None = _parse_int_filter(query, "book_id")
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        status_value: str | None = None
        if "status" in query:
            status_value = query["status"][0].strip().lower()
            if status_value not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
        conditions: list[str] = []
        params: list[Any] = []
        if member_filter is not None:
            conditions.append("member_id = ?")
            params.append(member_filter)
        if book_filter is not None:
            conditions.append("book_id = ?")
            params.append(book_filter)
        if status_value == "open":
            conditions.append("returned_date IS NULL")
        elif status_value == "returned":
            conditions.append("returned_date IS NOT NULL")
        where_sql: str = " WHERE " + " AND ".join(conditions) if conditions else ""
        conn: sqlite3.Connection = self._connect()
        try:
            count_row: sqlite3.Row | None = conn.execute(
                f"SELECT COUNT(*) AS c FROM loans{where_sql}", tuple(params)
            ).fetchone()
            total: int = int(count_row["c"]) if count_row is not None else 0
            offset: int = (page - 1) * per_page
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params) + (per_page, offset),
            ).fetchall()
            items: list[dict[str, Any]] = [self._loan_to_dict(r) for r in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(
                200,
                {
                    "items": items,
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": total_pages,
                },
            )
        finally:
            conn.close()

    def _get_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _update_loan(self, loan_id: int) -> None:
        data: dict[str, Any] | None = self._read_json_body()
        if data is None:
            return
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            if "borrowed_date" not in data and "due_date" not in data:
                self._send_error(400, "borrowed_date or due_date is required")
                return
            borrowed_str: str = str(existing["borrowed_date"])
            due_str: str = str(existing["due_date"])
            if "borrowed_date" in data:
                if not isinstance(data["borrowed_date"], str):
                    self._send_error(400, "borrowed_date must be a string")
                    return
                try:
                    borrowed_str = _parse_iso_date(data["borrowed_date"]).isoformat()
                except ValueError as exc:
                    self._send_error(400, str(exc))
                    return
            if "due_date" in data:
                if not isinstance(data["due_date"], str):
                    self._send_error(400, "due_date must be a string")
                    return
                try:
                    due_str = _parse_iso_date(data["due_date"]).isoformat()
                except ValueError as exc:
                    self._send_error(400, str(exc))
                    return
            try:
                if _parse_iso_date(due_str) < _parse_iso_date(borrowed_str):
                    self._send_error(400, "due_date must not be before borrowed_date")
                    return
            except ValueError as exc:
                self._send_error(400, str(exc))
                return
            conn.execute(
                "UPDATE loans SET borrowed_date = ?, due_date = ? WHERE id = ?",
                (borrowed_str, due_str, loan_id),
            )
            conn.commit()
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            assert row is not None
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _delete_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT id FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
            self._send_no_content()
        finally:
            conn.close()

    def _return_loan(self, loan_id: int) -> None:
        data: dict[str, Any] | None = self._read_optional_json_body()
        if data is None:
            return
        conn: sqlite3.Connection = self._connect()
        try:
            existing: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            if existing["returned_date"] is not None:
                self._send_error(409, "Loan already returned")
                return
            returned_raw: Any = data.get("returned_date", None)
            if returned_raw is None:
                returned_str: str = date.today().isoformat()
            else:
                if not isinstance(returned_raw, str):
                    self._send_error(400, "returned_date must be a string")
                    return
                try:
                    returned_str = _parse_iso_date(returned_raw).isoformat()
                except ValueError as exc:
                    self._send_error(400, str(exc))
                    return
            try:
                if _parse_iso_date(returned_str) < _parse_iso_date(str(existing["borrowed_date"])):
                    self._send_error(400, "returned_date must not be before borrowed_date")
                    return
            except ValueError as exc:
                self._send_error(400, str(exc))
                return
            conn.execute(
                "UPDATE loans SET returned_date = ? WHERE id = ?", (returned_str, loan_id)
            )
            conn.commit()
            row: sqlite3.Row | None = conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            assert row is not None
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    global DB_PATH
    DB_PATH = db_path
    LibraryRequestHandler.db_path = db_path
    init_db(db_path)
    return ThreadingHTTPServer((host, port), LibraryRequestHandler)


def main() -> None:
    db_path: str = os.environ.get("LIBRARY_DB", "library.db")
    server: ThreadingHTTPServer = create_server(db_path, host="127.0.0.1", port=8000)
    print(f"Library API running on http://127.0.0.1:8000 (db: {db_path})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    port: int
    db_path: str
    _temp_dir: str

    @classmethod
    def setUpClass(cls) -> None:
        cls._temp_dir = tempfile.mkdtemp()
        cls.db_path = os.path.join(cls._temp_dir, "library_test.db")
        cls.server = create_server(cls.db_path)
        cls.port = cls.server.server_address[1]
        thread: threading.Thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls._temp_dir, ignore_errors=True)

    def setUp(self) -> None:
        reset_db(self.__class__.db_path)

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None, raw_body: bytes | None = None) -> tuple[int, Any]:
        url: str = f"http://127.0.0.1:{self.port}{path}"
        data: bytes | None = None
        headers: dict[str, str] = {}
        if raw_body is not None:
            data = raw_body
            headers["Content-Type"] = "application/json"
        elif payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request: urllib.request.Request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request) as response:
                body: bytes = response.read()
                if not body:
                    return response.status, None
                try:
                    return response.status, json.loads(body.decode("utf-8"))
                except json.JSONDecodeError:
                    return response.status, body.decode("utf-8")
        except urllib.error.HTTPError as exc:
            body = exc.read()
            if not body:
                return exc.code, None
            try:
                return exc.code, json.loads(body.decode("utf-8"))
            except json.JSONDecodeError:
                return exc.code, body.decode("utf-8")

    def _create_book(self, title: str = "Dune", author: str = "Frank Herbert", **extra: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "author": author}
        payload.update(extra)
        status: int
        result: Any
        status, result = self._request("POST", "/books", payload)
        self.assertEqual(status, 201, result)
        return result

    def _create_member(self, name: str = "Alice", email: str = "alice@example.com", **extra: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {"name": name, "email": email}
        payload.update(extra)
        status: int
        result: Any
        status, result = self._request("POST", "/members", payload)
        self.assertEqual(status, 201, result)
        return result

    def test_root(self) -> None:
        status: int
        result: Any
        status, result = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "ok")

    def test_unknown_route_404(self) -> None:
        status: int
        result: Any
        status, result = self._request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", result)

    def test_method_not_allowed(self) -> None:
        status: int
        result: Any
        status, result = self._request("PATCH", "/books")
        self.assertEqual(status, 405)
        self.assertIn("error", result)

    def test_create_book_success(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "978-1", "year": 1965})
        self.assertEqual(status, 201)
        self.assertEqual(result["title"], "Dune")
        self.assertEqual(result["author"], "Frank Herbert")
        self.assertEqual(result["isbn"], "978-1")
        self.assertEqual(result["year"], 1965)
        self.assertIn("id", result)

    def test_create_book_missing_title(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_create_book_invalid_type(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/books", {"title": 123, "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_create_book_invalid_year(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/books", {"title": "T", "author": "A", "year": "1965"})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/books", raw_body=b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="DUP-1")
        status: int
        result: Any
        status, result = self._request("POST", "/books", {"title": "Other", "author": "Someone", "isbn": "DUP-1"})
        self.assertEqual(status, 409)
        self.assertIn("error", result)

    def test_get_book_success(self) -> None:
        book: dict[str, Any] = self._create_book()
        status: int
        result: Any
        status, result = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(result["id"], book["id"])

    def test_get_book_not_found(self) -> None:
        status: int
        result: Any
        status, result = self._request("GET", "/books/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", result)

    def test_get_book_invalid_id(self) -> None:
        status: int
        result: Any
        status, result = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_pagination(self) -> None:
        for i in range(5):
            self._create_book(title=f"Book {i}", author=f"Author {i}")
        status: int
        result: Any
        status, result = self._request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["total"], 5)
        self.assertEqual(result["page"], 1)
        self.assertEqual(result["per_page"], 2)
        status, result = self._request("GET", "/books?page=3&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 1)

    def test_list_books_search_title(self) -> None:
        self._create_book(title="The Hobbit", author="J.R.R. Tolkien")
        self._create_book(title="Dune", author="Frank Herbert")
        status: int
        result: Any
        status, result = self._request("GET", "/books?search=hobbit")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["title"], "The Hobbit")

    def test_list_books_search_author(self) -> None:
        self._create_book(title="Dune", author="Frank Herbert")
        self._create_book(title="The Hobbit", author="J.R.R. Tolkien")
        status: int
        result: Any
        status, result = self._request("GET", "/books?search=Herbert")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["author"], "Frank Herbert")

    def test_list_books_filter_title_and_author(self) -> None:
        self._create_book(title="Dune", author="Frank Herbert")
        self._create_book(title="Dune Messiah", author="Frank Herbert")
        self._create_book(title="Other", author="Other")
        status: int
        result: Any
        status, result = self._request("GET", "/books?title=Dune&author=Herbert")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 2)
        status, result = self._request("GET", "/books?title=Messiah")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)

    def test_list_books_invalid_pagination(self) -> None:
        status: int
        result: Any
        status, result = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, result = self._request("GET", "/books?per_page=101")
        self.assertEqual(status, 400)
        status, result = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400)

    def test_update_book_success(self) -> None:
        book: dict[str, Any] = self._create_book(isbn="U-1", year=1965)
        status: int
        result: Any
        status, result = self._request("PUT", f"/books/{book['id']}", {"title": "Dune Updated", "author": "Frank Herbert", "isbn": "U-1", "year": 1966})
        self.assertEqual(status, 200)
        self.assertEqual(result["title"], "Dune Updated")
        self.assertEqual(result["year"], 1966)

    def test_update_book_not_found(self) -> None:
        status: int
        result: Any
        status, result = self._request("PUT", "/books/99999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)

    def test_update_book_invalid(self) -> None:
        book: dict[str, Any] = self._create_book()
        status: int
        result: Any
        status, result = self._request("PUT", f"/books/{book['id']}", {"title": "", "author": "A"})
        self.assertEqual(status, 400)

    def test_update_book_duplicate_isbn(self) -> None:
        self._create_book(isbn="A-1")
        other: dict[str, Any] = self._create_book(title="Other", isbn="B-1")
        status: int
        result: Any
        status, result = self._request("PUT", f"/books/{other['id']}", {"title": "Other", "author": "X", "isbn": "A-1"})
        self.assertEqual(status, 409)

    def test_delete_book_success(self) -> None:
        book: dict[str, Any] = self._create_book()
        status: int
        result: Any
        status, result = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        self.assertIsNone(result)
        status, result = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status: int
        result: Any
        status, result = self._request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, result = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    def test_create_member_success(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(result["name"], "Alice")
        self.assertEqual(result["email"], "alice@example.com")

    def test_create_member_invalid_email(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/members", {"name": "Alice", "email": "not-an-email"})
        self.assertEqual(status, 400)

    def test_create_member_missing_name(self) -> None:
        status: int
        result: Any
        status, result = self._request("POST", "/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self._create_member(email="dup@example.com")
        status: int
        result: Any
        status, result = self._request("POST", "/members", {"name": "Bob", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_member_success_and_not_found(self) -> None:
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(result["id"], member["id"])
        status, result = self._request("GET", "/members/99999")
        self.assertEqual(status, 404)

    def test_list_members_pagination_and_search(self) -> None:
        self._create_member(name="Alice", email="alice@example.com")
        self._create_member(name="Bob", email="bob@example.com")
        self._create_member(name="Carol", email="carol@example.com")
        status: int
        result: Any
        status, result = self._request("GET", "/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["total"], 3)
        status, result = self._request("GET", "/members?search=alice")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        status, result = self._request("GET", "/members?search=bob@example")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        status, result = self._request("GET", "/members?page=abc")
        self.assertEqual(status, 400)

    def test_update_member_success_and_not_found(self) -> None:
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("PUT", f"/members/{member['id']}", {"name": "Alice Updated", "email": "alice2@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(result["name"], "Alice Updated")
        status, result = self._request("PUT", "/members/99999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, result = self._request("PUT", f"/members/{member['id']}", {"name": "X", "email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member_success_not_found_and_open_loan(self) -> None:
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, result = self._request("DELETE", "/members/99999")
        self.assertEqual(status, 404)
        book: dict[str, Any] = self._create_book()
        member2: dict[str, Any] = self._create_member(name="Bob", email="bob@example.com")
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member2["id"]})
        self.assertEqual(status, 201)
        status, result = self._request("DELETE", f"/members/{member2['id']}")
        self.assertEqual(status, 409)

    def test_borrow_loan_success_default_due(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-01"})
        self.assertEqual(status, 201)
        self.assertEqual(result["borrowed_date"], "2024-01-01")
        self.assertEqual(result["due_date"], "2024-01-15")
        self.assertIsNone(result["returned_date"])

    def test_borrow_loan_custom_due(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-01", "due_date": "2024-02-01"})
        self.assertEqual(status, 201)
        self.assertEqual(result["due_date"], "2024-02-01")

    def test_borrow_loan_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)
        member: dict[str, Any] = self._create_member()
        status, result = self._request("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)

    def test_borrow_loan_validation(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)
        status, result = self._request("POST", "/loans", {"book_id": str(book["id"]), "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "01/01/2024"})
        self.assertEqual(status, 400)
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-10", "due_date": "2024-01-01"})
        self.assertEqual(status, 400)

    def test_borrow_loan_already_on_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        other: dict[str, Any] = self._create_member(name="Bob", email="bob@example.com")
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": other["id"]})
        self.assertEqual(status, 409)

    def test_borrow_loan_limit_three(self) -> None:
        member: dict[str, Any] = self._create_member()
        books: list[dict[str, Any]] = []
        for i in range(4):
            books.append(self._create_book(title=f"Book {i}", author=f"A{i}"))
        for i in range(3):
            status: int
            result: Any
            status, result = self._request("POST", "/loans", {"book_id": books[i]["id"], "member_id": member["id"]})
            self.assertEqual(status, 201, result)
        status, result = self._request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)

    def test_get_and_list_loans(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        loan_id: int = result["id"]
        status, result = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(result["id"], loan_id)
        status, result = self._request("GET", "/loans/99999")
        self.assertEqual(status, 404)
        status, result = self._request("GET", f"/loans?member_id={member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        status, result = self._request("GET", f"/loans?book_id={book['id']}&status=open")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        status, result = self._request("GET", "/loans?status=bad")
        self.assertEqual(status, 400)
        status, result = self._request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)

    def test_list_loans_pagination(self) -> None:
        member: dict[str, Any] = self._create_member()
        for i in range(3):
            book: dict[str, Any] = self._create_book(title=f"B{i}", author=f"A{i}")
            status: int
            result: Any
            status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, result = self._request("GET", "/loans?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["total"], 3)

    def test_update_loan_success(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-01", "due_date": "2024-01-15"})
        self.assertEqual(status, 201)
        loan_id: int = result["id"]
        status, result = self._request("PUT", f"/loans/{loan_id}", {"due_date": "2024-02-01"})
        self.assertEqual(status, 200)
        self.assertEqual(result["due_date"], "2024-02-01")
        status, result = self._request("PUT", f"/loans/{loan_id}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        status, result = self._request("PUT", "/loans/99999", {"due_date": "2024-02-01"})
        self.assertEqual(status, 404)

    def test_return_loan_success_and_errors(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-01", "due_date": "2024-01-15"})
        self.assertEqual(status, 201)
        loan_id: int = result["id"]
        status, result = self._request("POST", f"/loans/{loan_id}/return", {"returned_date": "2024-01-10"})
        self.assertEqual(status, 200)
        self.assertEqual(result["returned_date"], "2024-01-10")
        status, result = self._request("POST", f"/loans/{loan_id}/return", {})
        self.assertEqual(status, 409)
        status, result = self._request("POST", "/loans/99999/return", {})
        self.assertEqual(status, 404)
        status, result = self._request("GET", "/loans?status=returned")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)

    def test_return_loan_default_date_and_invalid(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "borrowed_date": "2024-01-01"})
        self.assertEqual(status, 201)
        loan_id: int = result["id"]
        status, result = self._request("POST", f"/loans/{loan_id}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(result["returned_date"])
        book2: dict[str, Any] = self._create_book(title="Second", author="Author2")
        status, result = self._request("POST", "/loans", {"book_id": book2["id"], "member_id": member["id"], "borrowed_date": "2024-01-05"})
        self.assertEqual(status, 201)
        loan2_id: int = result["id"]
        status, result = self._request("POST", f"/loans/{loan2_id}/return", {"returned_date": "2024-01-01"})
        self.assertEqual(status, 400)

    def test_delete_loan_success_and_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status: int
        result: Any
        status, result = self._request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        loan_id: int = result["id"]
        status, result = self._request("DELETE", f"/loans/{loan_id}")
        self.assertEqual(status, 204)
        status, result = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 404)
        status, result = self._request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        main()
    else:
        unittest.main(verbosity=2)
