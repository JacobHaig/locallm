```python
import datetime
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAX_OPEN_LOANS: int = 3
LOAN_DURATION_DAYS: int = 14
EMAIL_PATTERN: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def init_db(db_path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
                published_year INTEGER,
                copies INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                joined_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_email(value: str) -> bool:
    return bool(EMAIL_PATTERN.match(value))


def _parse_datetime(value: object) -> datetime.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.datetime.fromisoformat(value)
    except ValueError:
        return None


class LibraryHandler(BaseHTTPRequestHandler):
    db_path: str = "library.db"

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def _handle(self, method: str) -> None:
        try:
            self._route(method)
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def _send_json(self, status: int, payload: dict[str, Any] | list[Any]) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
        length_header: str | None = self.headers.get("Content-Length")
        if length_header is None:
            return None, "Missing request body"
        try:
            length: int = int(length_header)
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return None, "Missing request body"
        raw: bytes = self.rfile.read(length)
        try:
            text: str = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None, "Invalid JSON"
        try:
            parsed: Any = json.loads(text)
        except json.JSONDecodeError:
            return None, "Invalid JSON"
        if not isinstance(parsed, dict):
            return None, "JSON body must be an object"
        return parsed, None

    def _pagination(self, query: dict[str, list[str]]) -> tuple[int, int, str | None]:
        page_raw: str = query.get("page", ["1"])[0]
        per_page_raw: str = query.get("per_page", ["20"])[0]
        try:
            page: int = int(page_raw)
        except ValueError:
            return 1, 20, "Invalid page parameter"
        try:
            per_page: int = int(per_page_raw)
        except ValueError:
            return 1, 20, "Invalid per_page parameter"
        if page < 1:
            return 1, 20, "page must be >= 1"
        if per_page < 1 or per_page > 100:
            return 1, 20, "per_page must be between 1 and 100"
        return page, per_page, None

    def _parse_id(self, segment: str) -> int | None:
        try:
            value: int = int(segment)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    def _get_db(self) -> sqlite3.Connection:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _book_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "isbn": row["isbn"],
            "published_year": row["published_year"],
            "copies": row["copies"],
        }

    def _member_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "joined_at": row["joined_at"],
        }

    def _loan_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_at": row["borrowed_at"],
            "due_date": row["due_date"],
            "returned_at": row["returned_at"],
        }

    def _route(self, method: str) -> None:
        parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path[:-1]
        segments: list[str] = [part for part in path.split("/") if part]
        query: dict[str, list[str]] = urllib.parse.parse_qs(parsed.query)
        if len(segments) < 2 or segments[0] != "api" or segments[1] not in ("books", "members", "loans"):
            self._send_error(404, "Resource not found")
            return
        resource: str = segments[1]
        if len(segments) == 4:
            if resource == "loans" and segments[3] == "return" and method == "POST":
                loan_id: int | None = self._parse_id(segments[2])
                if loan_id is None:
                    self._send_error(400, "Invalid loan id")
                    return
                self._return_loan(loan_id)
                return
            self._send_error(404, "Resource not found")
            return
        if len(segments) == 2:
            if method == "GET":
                if resource == "books":
                    self._list_books(query)
                elif resource == "members":
                    self._list_members(query)
                else:
                    self._list_loans(query)
                return
            if method == "POST":
                if resource == "books":
                    self._create_book()
                elif resource == "members":
                    self._create_member()
                else:
                    self._create_loan()
                return
            self._send_error(405, "Method not allowed")
            return
        if len(segments) == 3:
            item_id: int | None = self._parse_id(segments[2])
            if item_id is None:
                self._send_error(400, "Invalid id")
                return
            if method == "GET":
                if resource == "books":
                    self._get_book(item_id)
                elif resource == "members":
                    self._get_member(item_id)
                else:
                    self._get_loan(item_id)
                return
            if method in ("PUT", "PATCH"):
                if resource == "books":
                    self._update_book(item_id)
                elif resource == "members":
                    self._update_member(item_id)
                else:
                    self._update_loan(item_id)
                return
            if method == "DELETE":
                if resource == "books":
                    self._delete_book(item_id)
                elif resource == "members":
                    self._delete_member(item_id)
                else:
                    self._delete_loan(item_id)
                return
            self._send_error(405, "Method not allowed")
            return
        self._send_error(404, "Resource not found")

    def _list_books(self, query: dict[str, list[str]]) -> None:
        page: int
        per_page: int
        pagination_error: str | None
        page, per_page, pagination_error = self._pagination(query)
        if pagination_error is not None:
            self._send_error(400, pagination_error)
            return
        title_filter: str | None = query.get("title", [None])[0]
        author_filter: str | None = query.get("author", [None])[0]
        q_filter: str | None = query.get("q", [None])[0]
        search_filter: str | None = query.get("search", [None])[0]
        combined: str | None = q_filter if q_filter is not None else search_filter
        conditions: list[str] = []
        params: list[Any] = []
        if title_filter:
            conditions.append("title LIKE ?")
            params.append(f"%{title_filter}%")
        if author_filter:
            conditions.append("author LIKE ?")
            params.append(f"%{author_filter}%")
        if combined:
            conditions.append("(title LIKE ? OR author LIKE ?)")
            params.append(f"%{combined}%")
            params.append(f"%{combined}%")
        where: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        conn: sqlite3.Connection = self._get_db()
        try:
            total_row: Any = conn.execute(f"SELECT COUNT(*) FROM books{where}", params).fetchone()
            total: int = int(total_row[0])
            offset: int = (page - 1) * per_page
            rows: Any = conn.execute(
                f"SELECT * FROM books{where} ORDER BY id LIMIT ? OFFSET ?",
                (*params, per_page, offset),
            ).fetchall()
            data: list[dict[str, Any]] = [self._book_to_dict(row) for row in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _create_book(self) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        title: Any = data.get("title")
        if not isinstance(title, str) or not title.strip():
            self._send_error(400, "title is required and must be a non-empty string")
            return
        author: Any = data.get("author")
        if not isinstance(author, str) or not author.strip():
            self._send_error(400, "author is required and must be a non-empty string")
            return
        isbn: Any = data.get("isbn")
        if isbn is not None and (not isinstance(isbn, str) or not isbn.strip()):
            self._send_error(400, "isbn must be a non-empty string")
            return
        published_year: Any = data.get("published_year")
        if published_year is not None and (not _is_int(published_year) or published_year < 1000 or published_year > 2100):
            self._send_error(400, "published_year must be an integer between 1000 and 2100")
            return
        copies: Any = data.get("copies", 1)
        if not _is_int(copies) or copies < 1:
            self._send_error(400, "copies must be an integer >= 1")
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, copies) VALUES (?, ?, ?, ?, ?)",
                (title.strip(), author.strip(), isbn.strip() if isinstance(isbn, str) else None, published_year, copies),
            )
            conn.commit()
            book_id: int = int(cursor.lastrowid)
            row: Any = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create book")
                return
            self._send_json(201, self._book_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "ISBN already exists")
        finally:
            conn.close()

    def _get_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            row: Any = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            self._send_json(200, self._book_to_dict(row))
        finally:
            conn.close()

    def _update_book(self, book_id: int) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        if not data:
            self._send_error(400, "No fields to update")
            return
        updates: dict[str, Any] = {}
        if "title" in data:
            value: Any = data["title"]
            if not isinstance(value, str) or not value.strip():
                self._send_error(400, "title must be a non-empty string")
                return
            updates["title"] = value.strip()
        if "author" in data:
            value = data["author"]
            if not isinstance(value, str) or not value.strip():
                self._send_error(400, "author must be a non-empty string")
                return
            updates["author"] = value.strip()
        if "isbn" in data:
            value = data["isbn"]
            if value is not None and (not isinstance(value, str) or not value.strip()):
                self._send_error(400, "isbn must be a non-empty string or null")
                return
            updates["isbn"] = value.strip() if isinstance(value, str) else None
        if "published_year" in data:
            value = data["published_year"]
            if value is not None and (not _is_int(value) or value < 1000 or value > 2100):
                self._send_error(400, "published_year must be an integer between 1000 and 2100 or null")
                return
            updates["published_year"] = value
        if "copies" in data:
            value = data["copies"]
            if not _is_int(value) or value < 1:
                self._send_error(400, "copies must be an integer >= 1")
                return
            updates["copies"] = value
        if not updates:
            self._send_error(400, "No valid fields to update")
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            set_clause: str = ", ".join([f"{key} = ?" for key in updates])
            try:
                conn.execute(f"UPDATE books SET {set_clause} WHERE id = ?", (*list(updates.values()), book_id))
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "ISBN already exists")
                return
            row: Any = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to update book")
                return
            self._send_json(200, self._book_to_dict(row))
        finally:
            conn.close()

    def _delete_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            open_count_row: Any = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            if int(open_count_row[0]) > 0:
                self._send_error(409, "Book has open loans")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
            self._send_json(200, {"id": book_id, "message": "Book deleted"})
        finally:
            conn.close()

    def _list_members(self, query: dict[str, list[str]]) -> None:
        page: int
        per_page: int
        pagination_error: str | None
        page, per_page, pagination_error = self._pagination(query)
        if pagination_error is not None:
            self._send_error(400, pagination_error)
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            total_row: Any = conn.execute("SELECT COUNT(*) FROM members").fetchone()
            total: int = int(total_row[0])
            offset: int = (page - 1) * per_page
            rows: Any = conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, offset)
            ).fetchall()
            data: list[dict[str, Any]] = [self._member_to_dict(row) for row in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _create_member(self) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        name: Any = data.get("name")
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, "name is required and must be a non-empty string")
            return
        email: Any = data.get("email")
        if not isinstance(email, str) or not email.strip():
            self._send_error(400, "email is required and must be a non-empty string")
            return
        if not _is_valid_email(email.strip()):
            self._send_error(400, "email is invalid")
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO members (name, email, joined_at) VALUES (?, ?, ?)",
                (name.strip(), email.strip(), _now_iso()),
            )
            conn.commit()
            member_id: int = int(cursor.lastrowid)
            row: Any = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create member")
                return
            self._send_json(201, self._member_to_dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Email already exists")
        finally:
            conn.close()

    def _get_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            row: Any = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            self._send_json(200, self._member_to_dict(row))
        finally:
            conn.close()

    def _update_member(self, member_id: int) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        if not data:
            self._send_error(400, "No fields to update")
            return
        updates: dict[str, Any] = {}
        if "name" in data:
            value: Any = data["name"]
            if not isinstance(value, str) or not value.strip():
                self._send_error(400, "name must be a non-empty string")
                return
            updates["name"] = value.strip()
        if "email" in data:
            value = data["email"]
            if not isinstance(value, str) or not value.strip():
                self._send_error(400, "email must be a non-empty string")
                return
            if not _is_valid_email(value.strip()):
                self._send_error(400, "email is invalid")
                return
            updates["email"] = value.strip()
        if not updates:
            self._send_error(400, "No valid fields to update")
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            set_clause: str = ", ".join([f"{key} = ?" for key in updates])
            try:
                conn.execute(f"UPDATE members SET {set_clause} WHERE id = ?", (*list(updates.values()), member_id))
                conn.commit()
            except sqlite3.IntegrityError:
                self._send_error(409, "Email already exists")
                return
            row: Any = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to update member")
                return
            self._send_json(200, self._member_to_dict(row))
        finally:
            conn.close()

    def _delete_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            open_count_row: Any = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
            ).fetchone()
            if int(open_count_row[0]) > 0:
                self._send_error(409, "Member has open loans")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
            self._send_json(200, {"id": member_id, "message": "Member deleted"})
        finally:
            conn.close()

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        page: int
        per_page: int
        pagination_error: str | None
        page, per_page, pagination_error = self._pagination(query)
        if pagination_error is not None:
            self._send_error(400, pagination_error)
            return
        conditions: list[str] = []
        params: list[Any] = []
        if "member_id" in query:
            try:
                member_filter: int = int(query["member_id"][0])
            except ValueError:
                self._send_error(400, "Invalid member_id filter")
                return
            if member_filter <= 0:
                self._send_error(400, "Invalid member_id filter")
                return
            conditions.append("member_id = ?")
            params.append(member_filter)
        if "book_id" in query:
            try:
                book_filter: int = int(query["book_id"][0])
            except ValueError:
                self._send_error(400, "Invalid book_id filter")
                return
            if book_filter <= 0:
                self._send_error(400, "Invalid book_id filter")
                return
            conditions.append("book_id = ?")
            params.append(book_filter)
        if "status" in query:
            status: str = query["status"][0]
            if status not in ("open", "returned", "all"):
                self._send_error(400, "Invalid status filter")
                return
            if status == "open":
                conditions.append("returned_at IS NULL")
            elif status == "returned":
                conditions.append("returned_at IS NOT NULL")
        where: str = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        conn: sqlite3.Connection = self._get_db()
        try:
            total_row: Any = conn.execute(f"SELECT COUNT(*) FROM loans{where}", params).fetchone()
            total: int = int(total_row[0])
            offset: int = (page - 1) * per_page
            rows: Any = conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id LIMIT ? OFFSET ?",
                (*params, per_page, offset),
            ).fetchall()
            data: list[dict[str, Any]] = [self._loan_to_dict(row) for row in rows]
            total_pages: int = (total + per_page - 1) // per_page if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "per_page": per_page, "total": total, "total_pages": total_pages})
        finally:
            conn.close()

    def _create_loan(self) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        if "book_id" not in data or "member_id" not in data:
            self._send_error(400, "book_id and member_id are required")
            return
        book_id: Any = data["book_id"]
        member_id: Any = data["member_id"]
        if not _is_int(book_id) or book_id <= 0:
            self._send_error(400, "book_id must be a positive integer")
            return
        if not _is_int(member_id) or member_id <= 0:
            self._send_error(400, "member_id must be a positive integer")
            return
        borrowed_raw: Any = data.get("borrowed_at")
        due_raw: Any = data.get("due_date")
        if borrowed_raw is not None:
            borrowed_dt: datetime.datetime | None = _parse_datetime(borrowed_raw)
            if borrowed_dt is None:
                self._send_error(400, "borrowed_at is invalid")
                return
        else:
            borrowed_dt = datetime.datetime.now(datetime.timezone.utc)
        if due_raw is not None:
            parsed_due: datetime.datetime | None = _parse_datetime(due_raw)
            if parsed_due is None:
                self._send_error(400, "due_date is invalid")
                return
            due_date_str: str = str(due_raw)
        else:
            due_date_str = (borrowed_dt + datetime.timedelta(days=LOAN_DURATION_DAYS)).isoformat()
        conn: sqlite3.Connection = self._get_db()
        try:
            book_row: Any = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book_row is None:
                self._send_error(404, "Book not found")
                return
            member_row: Any = conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone()
            if member_row is None:
                self._send_error(404, "Member not found")
                return
            member_open_row: Any = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
            ).fetchone()
            if int(member_open_row[0]) >= MAX_OPEN_LOANS:
                self._send_error(409, "Member has reached limit of 3 open loans")
                return
            book_open_row: Any = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_at IS NULL", (book_id,)
            ).fetchone()
            if int(book_open_row[0]) >= int(book_row["copies"]):
                self._send_error(409, "Book is not available")
                return
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)",
                (book_id, member_id, borrowed_dt.isoformat(), due_date_str),
            )
            conn.commit()
            loan_id: int = int(cursor.lastrowid)
            row: Any = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to create loan")
                return
            self._send_json(201, self._loan_to_dict(row))
        finally:
            conn.close()

    def _get_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            row: Any = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _update_loan(self, loan_id: int) -> None:
        data: dict[str, Any] | None
        body_error: str | None
        data, body_error = self._read_json_body()
        if data is None:
            self._send_error(400, body_error or "Invalid JSON")
            return
        if not data:
            self._send_error(400, "No fields to update")
            return
        updates: dict[str, Any] = {}
        if "book_id" in data:
            value: Any = data["book_id"]
            if not _is_int(value) or value <= 0:
                self._send_error(400, "book_id must be a positive integer")
                return
            updates["book_id"] = value
        if "member_id" in data:
            value = data["member_id"]
            if not _is_int(value) or value <= 0:
                self._send_error(400, "member_id must be a positive integer")
                return
            updates["member_id"] = value
        if "borrowed_at" in data:
            value = data["borrowed_at"]
            if _parse_datetime(value) is None:
                self._send_error(400, "borrowed_at is invalid")
                return
            updates["borrowed_at"] = str(value)
        if "due_date" in data:
            value = data["due_date"]
            if _parse_datetime(value) is None:
                self._send_error(400, "due_date is invalid")
                return
            updates["due_date"] = str(value)
        if "returned_at" in data:
            value = data["returned_at"]
            if value is not None and _parse_datetime(value) is None:
                self._send_error(400, "returned_at is invalid")
                return
            updates["returned_at"] = value
        if not updates:
            self._send_error(400, "No valid fields to update")
            return
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            if "book_id" in updates:
                if conn.execute("SELECT id FROM books WHERE id = ?", (updates["book_id"],)).fetchone() is None:
                    self._send_error(404, "Book not found")
                    return
            if "member_id" in updates:
                if conn.execute("SELECT id FROM members WHERE id = ?", (updates["member_id"],)).fetchone() is None:
                    self._send_error(404, "Member not found")
                    return
            set_clause: str = ", ".join([f"{key} = ?" for key in updates])
            conn.execute(f"UPDATE loans SET {set_clause} WHERE id = ?", (*list(updates.values()), loan_id))
            conn.commit()
            row: Any = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(500, "Failed to update loan")
                return
            self._send_json(200, self._loan_to_dict(row))
        finally:
            conn.close()

    def _delete_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            existing: Any = conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Loan not found")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
            self._send_json(200, {"id": loan_id, "message": "Loan deleted"})
        finally:
            conn.close()

    def _return_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._get_db()
        try:
            row: Any = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self._send_error(409, "Loan already returned")
                return
            conn.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (_now_iso(), loan_id))
            conn.commit()
            updated: Any = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if updated is None:
                self._send_error(500, "Failed to return loan")
                return
            self._send_json(200, self._loan_to_dict(updated))
        finally:
            conn.close()


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "library.db") -> None:
    init_db(db_path)
    LibraryHandler.db_path = db_path
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryHandler)
    print(f"Server running on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


class LibraryApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    db_path: str
    port: int
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        fd: int
        cls.db_path = ""
        fd, cls.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(cls.db_path)
        init_db(cls.db_path)
        LibraryHandler.db_path = cls.db_path
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), LibraryHandler)
        cls.port = int(cls.server.server_address[1])
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)

    def setUp(self) -> None:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        try:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            conn.commit()
        finally:
            conn.close()

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
        url: str = self.base_url + path
        data: bytes | None = None
        headers: dict[str, str] = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw: bytes = resp.read()
                parsed: Any = json.loads(raw.decode("utf-8")) if raw else None
                return int(resp.status), parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed = json.loads(raw.decode("utf-8")) if raw else None
            except json.JSONDecodeError:
                parsed = None
            return int(exc.code), parsed

    def _request_raw(self, method: str, path: str, raw: bytes) -> tuple[int, Any]:
        url: str = self.base_url + path
        req: urllib.request.Request = urllib.request.Request(
            url, data=raw, headers={"Content-Type": "application/json"}, method=method
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw_body: bytes = resp.read()
                parsed: Any = json.loads(raw_body.decode("utf-8")) if raw_body else None
                return int(resp.status), parsed
        except urllib.error.HTTPError as exc:
            raw_body = exc.read()
            try:
                parsed = json.loads(raw_body.decode("utf-8")) if raw_body else None
            except json.JSONDecodeError:
                parsed = None
            return int(exc.code), parsed

    def _make_book(self, title: str = "Book", author: str = "Author", **extra: Any) -> int:
        payload: dict[str, Any] = {"title": title, "author": author}
        payload.update(extra)
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", payload)
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return int(data["id"])

    def _make_member(self, name: str = "Member", email: str = "member@example.com") -> int:
        status: int
        data: Any
        status, data = self._request("POST", "/api/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return int(data["id"])

    def _borrow(self, book_id: int, member_id: int) -> int:
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return int(data["id"])

    def test_create_book(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172719", "published_year": 1965, "copies": 2})
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Dune")
        self.assertEqual(data["author"], "Frank Herbert")
        self.assertEqual(data["isbn"], "9780441172719")
        self.assertEqual(data["published_year"], 1965)
        self.assertEqual(data["copies"], 2)

    def test_create_book_missing_title(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"author": "Author"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_empty_title(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"title": "   ", "author": "Author"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_invalid_published_year_type(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"title": "T", "author": "A", "published_year": "1965"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_invalid_copies(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"title": "T", "author": "A", "copies": 0})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_duplicate_isbn(self) -> None:
        self._make_book("One", "Author", isbn="12345")
        status: int
        data: Any
        status, data = self._request("POST", "/api/books", {"title": "Two", "author": "Author", "isbn": "12345"})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_get_book(self) -> None:
        book_id: int = self._make_book("Dune", "Frank Herbert")
        status: int
        data: Any
        status, data = self._request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], book_id)
        self.assertEqual(data["title"], "Dune")

    def test_get_book_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("GET", "/api/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_get_book_invalid_id(self) -> None:
        status: int
        data: Any
        status, data = self._request("GET", "/api/books/abc")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_list_books_pagination(self) -> None:
        self._make_book("A", "Author1")
        self._make_book("B", "Author2")
        self._make_book("C", "Author3")
        status: int
        data: Any
        status, data = self._request("GET", "/api/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["per_page"], 2)
        status, data = self._request("GET", "/api/books?page=2&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)

    def test_list_books_search_by_title(self) -> None:
        self._make_book("The Hobbit", "J.R.R. Tolkien")
        self._make_book("Harry Potter", "J.K. Rowling")
        status: int
        data: Any
        status, data = self._request("GET", "/api/books?title=hobbit")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["title"], "The Hobbit")

    def test_list_books_search_by_author(self) -> None:
        self._make_book("The Hobbit", "J.R.R. Tolkien")
        self._make_book("Harry Potter", "J.K. Rowling")
        status: int
        data: Any
        status, data = self._request("GET", "/api/books?author=Rowling")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["author"], "J.K. Rowling")

    def test_list_books_search_q(self) -> None:
        self._make_book("The Hobbit", "J.R.R. Tolkien")
        self._make_book("Harry Potter", "J.K. Rowling")
        status: int
        data: Any
        status, data = self._request("GET", "/api/books?q=Tolkien")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/books?search=Harry")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)

    def test_list_books_invalid_pagination(self) -> None:
        status: int
        data: Any
        status, data = self._request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, data = self._request("GET", "/api/books?per_page=0")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/api/books?per_page=101")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/api/books?page=abc")
        self.assertEqual(status, 400)

    def test_update_book(self) -> None:
        book_id: int = self._make_book("Old", "Author")
        status: int
        data: Any
        status, data = self._request("PUT", f"/api/books/{book_id}", {"title": "New", "copies": 3})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "New")
        self.assertEqual(data["copies"], 3)

    def test_update_book_invalid_field(self) -> None:
        book_id: int = self._make_book("Old", "Author")
        status: int
        data: Any
        status, data = self._request("PUT", f"/api/books/{book_id}", {"title": ""})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_update_book_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("PUT", "/api/books/999999", {"title": "New"})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_delete_book(self) -> None:
        book_id: int = self._make_book("ToDelete", "Author")
        status: int
        data: Any
        status, data = self._request("DELETE", f"/api/books/{book_id}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/api/books/{book_id}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("DELETE", "/api/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_create_member(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        self.assertEqual(data["name"], "Alice")
        self.assertEqual(data["email"], "alice@example.com")
        self.assertIsNotNone(data["joined_at"])

    def test_create_member_missing_name(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/members", {"email": "a@example.com"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_member_invalid_email(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/members", {"name": "Alice", "email": "not-an-email"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_member_duplicate_email(self) -> None:
        self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("POST", "/api/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_get_member(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], member_id)
        self.assertEqual(data["name"], "Alice")

    def test_get_member_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("GET", "/api/members/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_list_members_pagination(self) -> None:
        self._make_member("A", "a@example.com")
        self._make_member("B", "b@example.com")
        self._make_member("C", "c@example.com")
        status: int
        data: Any
        status, data = self._request("GET", "/api/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        status, data = self._request("GET", "/api/members?page=2&per_page=2")
        self.assertEqual(len(data["data"]), 1)

    def test_list_members_invalid_pagination(self) -> None:
        status: int
        data: Any
        status, data = self._request("GET", "/api/members?page=0")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_update_member(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("PUT", f"/api/members/{member_id}", {"name": "Alicia"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alicia")

    def test_update_member_invalid_email(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("PUT", f"/api/members/{member_id}", {"email": "bad"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_update_member_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("PUT", "/api/members/999999", {"name": "New"})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_delete_member(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("DELETE", f"/api/members/{member_id}")
        self.assertEqual(status, 200)
        status, data = self._request("GET", f"/api/members/{member_id}")
        self.assertEqual(status, 404)

    def test_delete_member_not_found(self) -> None:
        status: int
        data: Any
        status, data = self._request("DELETE", "/api/members/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_borrow_loan_success_due_date(self) -> None:
        book_id: int = self._make_book("Dune", "Frank Herbert")
        member_id: int = self._make_member("Alice", "alice@example.com")
        loan_id: int = self._borrow(book_id, member_id)
        status: int
        data: Any
        status, data = self._request("GET", f"/api/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertIsNone(data["returned_at"])
        borrowed: datetime.datetime = datetime.datetime.fromisoformat(data["borrowed_at"])
        due: datetime.datetime = datetime.datetime.fromisoformat(data["due_date"])
        self.assertEqual(due - borrowed, datetime.timedelta(days=14))

    def test_borrow_loan_missing_fields(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_borrow_loan_invalid_type(self) -> None:
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_borrow_loan_unknown_book(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": 999999, "member_id": member_id})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_borrow_loan_unknown_member(self) -> None:
        book_id: int = self._make_book("Dune", "Frank Herbert")
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": 999999})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_borrow_loan_limit_three(self) -> None:
        member_id: int = self._make_member("Alice", "alice@example.com")
        book_ids: list[int] = [self._make_book(f"Book{i}", "Author") for i in range(4)]
        for i in range(3):
            self._borrow(book_ids[i], member_id)
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": book_ids[3], "member_id": member_id})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_loan_book_unavailable(self) -> None:
        book_id: int = self._make_book("Only", "Author", copies=1)
        member1: int = self._make_member("Alice", "alice@example.com")
        member2: int = self._make_member("Bob", "bob@example.com")
        self._borrow(book_id, member1)
        status: int
        data: Any
        status, data = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member2})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_get_loan