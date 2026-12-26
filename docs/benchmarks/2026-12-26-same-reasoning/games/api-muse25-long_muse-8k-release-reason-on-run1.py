from __future__ import annotations

import json
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

LOAN_LIMIT: int = 3
DEFAULT_LOAN_DAYS: int = 14
MAX_PER_PAGE: int = 100
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _today() -> date:
    return date.today()


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _parse_pagination(query: dict[str, list[str]]) -> tuple[int, int, int, str | None]:
    page: int = 1
    per_page: int = 20
    offset: int = 0
    try:
        if "page" in query:
            page = int(query["page"][0])
        if "per_page" in query:
            per_page = int(query["per_page"][0])
        elif "limit" in query:
            per_page = int(query["limit"][0])
        if "offset" in query:
            offset = int(query["offset"][0])
            if offset < 0:
                return 1, 20, 0, "Invalid pagination parameters"
            page = (offset // per_page) + 1 if per_page > 0 else 1
        else:
            if page < 1:
                return 1, 20, 0, "Invalid pagination parameters"
            offset = (page - 1) * per_page
    except (ValueError, TypeError):
        return 1, 20, 0, "Invalid pagination parameters"
    if page < 1 or per_page < 1 or per_page > MAX_PER_PAGE:
        return 1, 20, 0, "Invalid pagination parameters"
    return page, per_page, offset, None


def _get_param(query: dict[str, list[str]], name: str) -> str | None:
    values: list[str] = query.get(name, [])
    if not values:
        return None
    return values[0]


def validate_book_payload(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], str | None]:
    cleaned: dict[str, Any] = {}
    if not partial:
        if "title" not in data or "author" not in data:
            return {}, "Missing required fields: title and author"
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return {}, "title must be a non-empty string"
        cleaned["title"] = data["title"].strip()
    if "author" in data:
        if not isinstance(data["author"], str) or not data["author"].strip():
            return {}, "author must be a non-empty string"
        cleaned["author"] = data["author"].strip()
    if "isbn" in data:
        if data["isbn"] is not None:
            if not isinstance(data["isbn"], str) or not data["isbn"].strip():
                return {}, "isbn must be a non-empty string"
            cleaned["isbn"] = data["isbn"].strip()
        else:
            cleaned["isbn"] = None
    if "published_year" in data:
        if data["published_year"] is not None:
            if not _is_int(data["published_year"]):
                return {}, "published_year must be an integer"
            if data["published_year"] < 1000 or data["published_year"] > 2100:
                return {}, "published_year must be between 1000 and 2100"
            cleaned["published_year"] = data["published_year"]
        else:
            cleaned["published_year"] = None
    if "description" in data:
        if data["description"] is not None and not isinstance(data["description"], str):
            return {}, "description must be a string"
        cleaned["description"] = data["description"]
    if partial and not cleaned:
        return {}, "No fields to update"
    return cleaned, None


def validate_member_payload(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], str | None]:
    cleaned: dict[str, Any] = {}
    if not partial and ("name" not in data or "email" not in data):
        return {}, "Missing required fields: name and email"
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return {}, "name must be a non-empty string"
        cleaned["name"] = data["name"].strip()
    if "email" in data:
        if not isinstance(data["email"], str) or not data["email"].strip():
            return {}, "email must be a non-empty string"
        if not EMAIL_RE.match(data["email"].strip()):
            return {}, "email must be a valid email address"
        cleaned["email"] = data["email"].strip()
    if "phone" in data:
        if data["phone"] is not None and not isinstance(data["phone"], str):
            return {}, "phone must be a string"
        cleaned["phone"] = data["phone"]
    if partial and not cleaned:
        return {}, "No fields to update"
    return cleaned, None


def validate_loan_payload(data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    if "book_id" not in data or "member_id" not in data:
        return {}, "Missing required fields: book_id and member_id"
    if not _is_int(data["book_id"]) or data["book_id"] <= 0:
        return {}, "book_id must be a positive integer"
    if not _is_int(data["member_id"]) or data["member_id"] <= 0:
        return {}, "member_id must be a positive integer"
    cleaned: dict[str, Any] = {"book_id": data["book_id"], "member_id": data["member_id"]}
    if "due_date" in data and data["due_date"] is not None:
        parsed: date | None = _parse_date(data["due_date"])
        if parsed is None:
            return {}, "due_date must be a date in YYYY-MM-DD format"
        if parsed <= _today():
            return {}, "due_date must be in the future"
        cleaned["due_date"] = parsed.isoformat()
    if "loan_days" in data and data["loan_days"] is not None:
        if not _is_int(data["loan_days"]) or data["loan_days"] < 1 or data["loan_days"] > 90:
            return {}, "loan_days must be an integer between 1 and 90"
        cleaned["loan_days"] = data["loan_days"]
    return cleaned, None


def validate_loan_update_payload(data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    if not data:
        return {}, "No fields to update"
    if "due_date" not in data:
        return {}, "Only due_date can be updated"
    parsed: date | None = _parse_date(data["due_date"])
    if parsed is None:
        return {}, "due_date must be a date in YYYY-MM-DD format"
    if parsed <= _today():
        return {}, "due_date must be in the future"
    return {"due_date": parsed.isoformat()}, None


def validate_return_payload(data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    cleaned: dict[str, Any] = {}
    if "return_date" in data and data["return_date"] is not None:
        parsed: date | None = _parse_date(data["return_date"])
        if parsed is None:
            return {}, "return_date must be a date in YYYY-MM-DD format"
        cleaned["return_date"] = parsed.isoformat()
    return cleaned, None


class Database:
    def __init__(self, path: str = ":memory:") -> None:
        self.path: str = path
        self.lock: threading.RLock = threading.RLock()
        self.conn: sqlite3.Connection = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self.lock:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT UNIQUE,
                    published_year INTEGER,
                    description TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    loan_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    return_date TEXT,
                    status TEXT NOT NULL DEFAULT 'borrowed',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (book_id) REFERENCES books(id),
                    FOREIGN KEY (member_id) REFERENCES members(id)
                );
                """
            )
            self.conn.commit()

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    def clear(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM loans")
            self.conn.execute("DELETE FROM books")
            self.conn.execute("DELETE FROM members")
            self.conn.execute(
                "DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')"
            )
            self.conn.commit()

    def create_book(
        self,
        title: str,
        author: str,
        isbn: str | None = None,
        published_year: int | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        created_at: str = datetime.now(timezone.utc).isoformat()
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "INSERT INTO books (title, author, isbn, published_year, description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (title, author, isbn, published_year, description, created_at),
            )
            self.conn.commit()
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM books WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row) if row is not None else {}

    def get_book(self, book_id: int) -> dict[str, Any] | None:
        with self.lock:
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def list_books(
        self,
        search: str | None = None,
        title: str | None = None,
        author: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        clauses: list[str] = []
        params: list[Any] = []
        if search:
            clauses.append("(title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')")
            pattern: str = f"%{_escape_like(search)}%"
            params.extend([pattern, pattern])
        if title:
            clauses.append("title LIKE ? ESCAPE '\\'")
            params.append(f"%{_escape_like(title)}%")
        if author:
            clauses.append("author LIKE ? ESCAPE '\\'")
            params.append(f"%{_escape_like(author)}%")
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row: sqlite3.Row | None = self.conn.execute(
                f"SELECT COUNT(*) AS c FROM books{where}", params
            ).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            rows: list[sqlite3.Row] = self.conn.execute(
                f"SELECT * FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            return [dict(r) for r in rows], total

    def update_book(self, book_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        if self.get_book(book_id) is None:
            return None
        set_parts: list[str] = [f"{key} = ?" for key in fields]
        params: list[Any] = list(fields.values()) + [book_id]
        with self.lock:
            self.conn.execute(
                f"UPDATE books SET {', '.join(set_parts)} WHERE id = ?", params
            )
            self.conn.commit()
            return self.get_book(book_id)

    def delete_book(self, book_id: int) -> bool:
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "DELETE FROM books WHERE id = ?", (book_id,)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def has_open_loan_for_book(self, book_id: int) -> bool:
        with self.lock:
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'borrowed'",
                (book_id,),
            ).fetchone()
            return bool(row is not None and int(row["c"]) > 0)

    def create_member(
        self, name: str, email: str, phone: str | None = None
    ) -> dict[str, Any]:
        created_at: str = datetime.now(timezone.utc).isoformat()
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "INSERT INTO members (name, email, phone, created_at) VALUES (?, ?, ?, ?)",
                (name, email, phone, created_at),
            )
            self.conn.commit()
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM members WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row) if row is not None else {}

    def get_member(self, member_id: int) -> dict[str, Any] | None:
        with self.lock:
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def list_members(
        self, search: str | None = None, limit: int = 20, offset: int = 0
    ) -> tuple[list[dict[str, Any]], int]:
        clauses: list[str] = []
        params: list[Any] = []
        if search:
            clauses.append("(name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\')")
            pattern: str = f"%{_escape_like(search)}%"
            params.extend([pattern, pattern])
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row: sqlite3.Row | None = self.conn.execute(
                f"SELECT COUNT(*) AS c FROM members{where}", params
            ).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            rows: list[sqlite3.Row] = self.conn.execute(
                f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            return [dict(r) for r in rows], total

    def update_member(
        self, member_id: int, fields: dict[str, Any]
    ) -> dict[str, Any] | None:
        if self.get_member(member_id) is None:
            return None
        set_parts: list[str] = [f"{key} = ?" for key in fields]
        params: list[Any] = list(fields.values()) + [member_id]
        with self.lock:
            self.conn.execute(
                f"UPDATE members SET {', '.join(set_parts)} WHERE id = ?", params
            )
            self.conn.commit()
            return self.get_member(member_id)

    def delete_member(self, member_id: int) -> bool:
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "DELETE FROM members WHERE id = ?", (member_id,)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def has_open_loan_for_member(self, member_id: int) -> bool:
        return self.count_open_loans_for_member(member_id) > 0

    def count_open_loans_for_member(self, member_id: int) -> int:
        with self.lock:
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'borrowed'",
                (member_id,),
            ).fetchone()
            return int(row["c"]) if row is not None else 0

    def create_loan(
        self, book_id: int, member_id: int, loan_date: str, due_date: str
    ) -> dict[str, Any]:
        created_at: str = datetime.now(timezone.utc).isoformat()
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "INSERT INTO loans (book_id, member_id, loan_date, due_date, return_date, status, created_at) VALUES (?, ?, ?, ?, NULL, 'borrowed', ?)",
                (book_id, member_id, loan_date, due_date, created_at),
            )
            self.conn.commit()
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row) if row is not None else {}

    def get_loan(self, loan_id: int) -> dict[str, Any] | None:
        with self.lock:
            row: sqlite3.Row | None = self.conn.execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def list_loans(
        self,
        member_id: int | None = None,
        book_id: int | None = None,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        clauses: list[str] = []
        params: list[Any] = []
        if member_id is not None:
            clauses.append("member_id = ?")
            params.append(member_id)
        if book_id is not None:
            clauses.append("book_id = ?")
            params.append(book_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            total_row: sqlite3.Row | None = self.conn.execute(
                f"SELECT COUNT(*) AS c FROM loans{where}", params
            ).fetchone()
            total: int = int(total_row["c"]) if total_row is not None else 0
            rows: list[sqlite3.Row] = self.conn.execute(
                f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            return [dict(r) for r in rows], total

    def update_loan_due_date(
        self, loan_id: int, due_date: str
    ) -> dict[str, Any] | None:
        if self.get_loan(loan_id) is None:
            return None
        with self.lock:
            self.conn.execute(
                "UPDATE loans SET due_date = ? WHERE id = ?", (due_date, loan_id)
            )
            self.conn.commit()
            return self.get_loan(loan_id)

    def return_loan(self, loan_id: int, return_date: str) -> dict[str, Any] | None:
        if self.get_loan(loan_id) is None:
            return None
        with self.lock:
            self.conn.execute(
                "UPDATE loans SET return_date = ?, status = 'returned' WHERE id = ?",
                (return_date, loan_id),
            )
            self.conn.commit()
            return self.get_loan(loan_id)

    def delete_loan(self, loan_id: int) -> bool:
        with self.lock:
            cur: sqlite3.Cursor = self.conn.execute(
                "DELETE FROM loans WHERE id = ?", (loan_id,)
            )
            self.conn.commit()
            return cur.rowcount > 0


class LibraryHTTPServer(ThreadingHTTPServer):
    daemon_threads: bool = True
    db: Database

    def __init__(self, server_address: tuple[str, int], db: Database) -> None:
        super().__init__(server_address, LibraryRequestHandler)
        self.db: Database = db


class LibraryRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def do_HEAD(self) -> None:
        self._dispatch("HEAD")

    def do_OPTIONS(self) -> None:
        self._dispatch("OPTIONS")

    def _dispatch(self, method: str) -> None:
        try:
            self._route(method)
        except BrokenPipeError:
            pass
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def _send_json(self, status: int, payload: dict[str, Any] | list[Any] | None) -> None:
        body: bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
        try:
            length: int = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return {}, None
        raw: bytes = self.rfile.read(length)
        if not raw:
            return {}, None
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None, "Invalid JSON body"
        if not isinstance(parsed, dict):
            return None, "JSON body must be an object"
        return parsed, None

    def _parse_id(self, segment: str, resource: str) -> int | None:
        try:
            value: int = int(segment)
        except ValueError:
            self._send_error(400, f"Invalid {resource} id")
            return None
        if value <= 0:
            self._send_error(400, f"Invalid {resource} id")
            return None
        return value

    def _route(self, method: str) -> None:
        parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        segments: list[str] = [seg for seg in parsed.path.split("/") if seg]
        query: dict[str, list[str]] = urllib.parse.parse_qs(parsed.query)

        if segments == ["health"]:
            if method != "GET":
                self._send_error(405, "Method not allowed")
                return
            self._send_json(200, {"status": "ok"})
            return

        if segments == ["books"]:
            if method == "GET":
                self._list_books(query)
            elif method == "POST":
                self._create_book()
            else:
                self._send_error(405, "Method not allowed")
            return

        if len(segments) == 2 and segments[0] == "books":
            book_id: int | None = self._parse_id(segments[1], "book")
            if book_id is None:
                return
            if method == "GET":
                self._get_book(book_id)
            elif method in ("PUT", "PATCH"):
                self._update_book(book_id, method)
            elif method == "DELETE":
                self._delete_book(book_id)
            else:
                self._send_error(405, "Method not allowed")
            return

        if segments == ["members"]:
            if method == "GET":
                self._list_members(query)
            elif method == "POST":
                self._create_member()
            else:
                self._send_error(405, "Method not allowed")
            return

        if len(segments) == 2 and segments[0] == "members":
            member_id: int | None = self._parse_id(segments[1], "member")
            if member_id is None:
                return
            if method == "GET":
                self._get_member(member_id)
            elif method in ("PUT", "PATCH"):
                self._update_member(member_id, method)
            elif method == "DELETE":
                self._delete_member(member_id)
            else:
                self._send_error(405, "Method not allowed")
            return

        if segments == ["loans"]:
            if method == "GET":
                self._list_loans(query)
            elif method == "POST":
                self._create_loan()
            else:
                self._send_error(405, "Method not allowed")
            return

        if len(segments) == 3 and segments[0] == "loans" and segments[2] == "return":
            loan_id: int | None = self._parse_id(segments[1], "loan")
            if loan_id is None:
                return
            if method != "POST":
                self._send_error(405, "Method not allowed")
                return
            self._return_loan(loan_id)
            return

        if len(segments) == 2 and segments[0] == "loans":
            loan_id2: int | None = self._parse_id(segments[1], "loan")
            if loan_id2 is None:
                return
            if method == "GET":
                self._get_loan(loan_id2)
            elif method in ("PUT", "PATCH"):
                self._update_loan(loan_id2)
            elif method == "DELETE":
                self._delete_loan(loan_id2)
            else:
                self._send_error(405, "Method not allowed")
            return

        self._send_error(404, "Not found")

    def _list_books(self, query: dict[str, list[str]]) -> None:
        page, per_page, offset, err = _parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        search: str | None = _get_param(query, "q") or _get_param(query, "search")
        title: str | None = _get_param(query, "title")
        author: str | None = _get_param(query, "author")
        items, total = self.server.db.list_books(search, title, author, per_page, offset)
        pages: int = (total + per_page - 1) // per_page if per_page else 0
        self._send_json(
            200,
            {
                "items": items,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": pages,
            },
        )

    def _create_book(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_book_payload(data, partial=False)
        if err:
            self._send_error(400, err)
            return
        try:
            book: dict[str, Any] = self.server.db.create_book(
                title=cleaned["title"],
                author=cleaned["author"],
                isbn=cleaned.get("isbn"),
                published_year=cleaned.get("published_year"),
                description=cleaned.get("description"),
            )
        except sqlite3.IntegrityError:
            self._send_error(409, "Book with this isbn already exists")
            return
        self._send_json(201, book)

    def _get_book(self, book_id: int) -> None:
        book: dict[str, Any] | None = self.server.db.get_book(book_id)
        if book is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, book)

    def _update_book(self, book_id: int, method: str) -> None:
        if self.server.db.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_book_payload(data, partial=(method == "PATCH"))
        if err:
            self._send_error(400, err)
            return
        if method == "PUT":
            for required in ("title", "author"):
                if required not in cleaned:
                    self._send_error(400, "Missing required fields: title and author")
                    return
        try:
            updated: dict[str, Any] | None = self.server.db.update_book(book_id, cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "Book with this isbn already exists")
            return
        if updated is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, updated)

    def _delete_book(self, book_id: int) -> None:
        if self.server.db.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        if self.server.db.has_open_loan_for_book(book_id):
            self._send_error(409, "Book has open loans")
            return
        if not self.server.db.delete_book(book_id):
            self._send_error(404, "Book not found")
            return
        self._send_json(200, {"message": "Book deleted", "id": book_id})

    def _list_members(self, query: dict[str, list[str]]) -> None:
        page, per_page, offset, err = _parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        search: str | None = _get_param(query, "q") or _get_param(query, "search")
        items, total = self.server.db.list_members(search, per_page, offset)
        pages: int = (total + per_page - 1) // per_page if per_page else 0
        self._send_json(
            200,
            {
                "items": items,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": pages,
            },
        )

    def _create_member(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_member_payload(data, partial=False)
        if err:
            self._send_error(400, err)
            return
        try:
            member: dict[str, Any] = self.server.db.create_member(
                name=cleaned["name"],
                email=cleaned["email"],
                phone=cleaned.get("phone"),
            )
        except sqlite3.IntegrityError:
            self._send_error(409, "Member with this email already exists")
            return
        self._send_json(201, member)

    def _get_member(self, member_id: int) -> None:
        member: dict[str, Any] | None = self.server.db.get_member(member_id)
        if member is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, member)

    def _update_member(self, member_id: int, method: str) -> None:
        if self.server.db.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_member_payload(data, partial=(method == "PATCH"))
        if err:
            self._send_error(400, err)
            return
        if method == "PUT":
            for required in ("name", "email"):
                if required not in cleaned:
                    self._send_error(400, "Missing required fields: name and email")
                    return
        try:
            updated: dict[str, Any] | None = self.server.db.update_member(member_id, cleaned)
        except sqlite3.IntegrityError:
            self._send_error(409, "Member with this email already exists")
            return
        if updated is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, updated)

    def _delete_member(self, member_id: int) -> None:
        if self.server.db.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        if self.server.db.has_open_loan_for_member(member_id):
            self._send_error(409, "Member has open loans")
            return
        if not self.server.db.delete_member(member_id):
            self._send_error(404, "Member not found")
            return
        self._send_json(200, {"message": "Member deleted", "id": member_id})

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        page, per_page, offset, err = _parse_pagination(query)
        if err:
            self._send_error(400, err)
            return
        member_id: int | None = None
        book_id: int | None = None
        if "member_id" in query:
            try:
                member_id = int(query["member_id"][0])
            except ValueError:
                self._send_error(400, "Invalid member_id")
                return
        if "book_id" in query:
            try:
                book_id = int(query["book_id"][0])
            except ValueError:
                self._send_error(400, "Invalid book_id")
                return
        status: str | None = _get_param(query, "status")
        if status and status not in ("borrowed", "returned"):
            self._send_error(400, "Invalid status")
            return
        items, total = self.server.db.list_loans(member_id, book_id, status, per_page, offset)
        pages: int = (total + per_page - 1) // per_page if per_page else 0
        self._send_json(
            200,
            {
                "items": items,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": pages,
            },
        )

    def _create_loan(self) -> None:
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_loan_payload(data)
        if err:
            self._send_error(400, err)
            return
        book_id: int = cleaned["book_id"]
        member_id: int = cleaned["member_id"]
        if self.server.db.get_book(book_id) is None:
            self._send_error(404, "Book not found")
            return
        if self.server.db.get_member(member_id) is None:
            self._send_error(404, "Member not found")
            return
        if self.server.db.has_open_loan_for_book(book_id):
            self._send_error(409, "Book is already on loan")
            return
        if self.server.db.count_open_loans_for_member(member_id) >= LOAN_LIMIT:
            self._send_error(409, "Member has reached the loan limit of 3 open loans")
            return
        loan_date: date = _today()
        if "due_date" in cleaned:
            due_date: str = cleaned["due_date"]
        else:
            days: int = cleaned.get("loan_days", DEFAULT_LOAN_DAYS)
            due_date = (loan_date + timedelta(days=days)).isoformat()
        loan: dict[str, Any] = self.server.db.create_loan(
            book_id=book_id,
            member_id=member_id,
            loan_date=loan_date.isoformat(),
            due_date=due_date,
        )
        self._send_json(201, loan)

    def _get_loan(self, loan_id: int) -> None:
        loan: dict[str, Any] | None = self.server.db.get_loan(loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, loan)

    def _update_loan(self, loan_id: int) -> None:
        loan: dict[str, Any] | None = self.server.db.get_loan(loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        if loan["status"] == "returned":
            self._send_error(409, "Cannot update a returned loan")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_loan_update_payload(data)
        if err:
            self._send_error(400, err)
            return
        updated: dict[str, Any] | None = self.server.db.update_loan_due_date(
            loan_id, cleaned["due_date"]
        )
        if updated is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, updated)

    def _delete_loan(self, loan_id: int) -> None:
        if self.server.db.get_loan(loan_id) is None:
            self._send_error(404, "Loan not found")
            return
        if not self.server.db.delete_loan(loan_id):
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, {"message": "Loan deleted", "id": loan_id})

    def _return_loan(self, loan_id: int) -> None:
        loan: dict[str, Any] | None = self.server.db.get_loan(loan_id)
        if loan is None:
            self._send_error(404, "Loan not found")
            return
        if loan["status"] == "returned":
            self._send_error(409, "Loan already returned")
            return
        data, err = self._read_json_body()
        if err or data is None:
            self._send_error(400, err or "Invalid JSON body")
            return
        cleaned, err = validate_return_payload(data)
        if err:
            self._send_error(400, err)
            return
        return_date: str = cleaned.get("return_date", _today().isoformat())
        if _parse_date(return_date) is None or return_date < loan["loan_date"]:
            self._send_error(400, "return_date must be on or after loan_date")
            return
        updated: dict[str, Any] | None = self.server.db.return_loan(loan_id, return_date)
        if updated is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, updated)


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> tuple[LibraryHTTPServer, Database]:
    db: Database = Database(db_path)
    server: LibraryHTTPServer = LibraryHTTPServer((host, port), db)
    return server, db


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = ":memory:") -> None:
    server, _db = create_server(host, port, db_path)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        _db.close()


class LibraryAPITest(unittest.TestCase):
    server: LibraryHTTPServer
    db: Database
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server, cls.db = create_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.db.close()

    def setUp(self) -> None:
        self.db.clear()

    def _request(
        self, method: str, path: str, body: Any = None, raw_body: bytes | None = None
    ) -> tuple[int, Any]:
        url: str = self.base_url + path
        data: bytes | None = None
        headers: dict[str, str] = {}
        if raw_body is not None:
            data = raw_body
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
        if data is not None:
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(
            url, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req) as resp:
                text: str = resp.read().decode("utf-8")
                return resp.status, json.loads(text) if text else None
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8")
            try:
                parsed: Any = json.loads(text) if text else None
            except ValueError:
                parsed = text
            return exc.code, parsed

    def _get(self, path: str) -> tuple[int, Any]:
        return self._request("GET", path)

    def _post(self, path: str, body: Any = None) -> tuple[int, Any]:
        return self._request("POST", path, body=body)

    def _put(self, path: str, body: Any = None) -> tuple[int, Any]:
        return self._request("PUT", path, body=body)

    def _patch(self, path: str, body: Any = None) -> tuple[int, Any]:
        return self._request("PATCH", path, body=body)

    def _delete(self, path: str) -> tuple[int, Any]:
        return self._request("DELETE", path)

    def _create_book(self, title: str = "Book", author: str = "Author") -> dict[str, Any]:
        status, payload = self._post("/books", {"title": title, "author": author})
        self.assertEqual(status, 201)
        return payload

    def _create_member(self, name: str = "Alice", email: str = "alice@example.com") -> dict[str, Any]:
        status, payload = self._post("/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        return payload

    def test_health(self) -> None:
        status, payload = self._get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")

    def test_unknown_route(self) -> None:
        status, payload = self._get("/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_create_book(self) -> None:
        status, payload = self._post(
            "/books",
            {"title": "Python", "author": "Guido", "isbn": "111", "published_year": 2020},
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["title"], "Python")
        self.assertEqual(payload["author"], "Guido")
        self.assertIn("id", payload)

    def test_create_book_missing_title(self) -> None:
        status, payload = self._post("/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_create_book_invalid_year(self) -> None:
        status, _ = self._post("/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, _ = self._post("/books", {"title": "T", "author": "A", "published_year": 900})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json(self) -> None:
        status, payload = self._request("POST", "/books", raw_body=b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_create_book_duplicate_isbn(self) -> None:
        self._create_book("One", "A")
        status, _ = self._post("/books", {"title": "Two", "author": "B", "isbn": "dup"})
        self.assertEqual(status, 201)
        status, _ = self._post("/books", {"title": "Three", "author": "C", "isbn": "dup"})
        self.assertEqual(status, 409)

    def test_get_book(self) -> None:
        book: dict[str, Any] = self._create_book("GetMe", "Author")
        status, payload = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "GetMe")

    def test_get_book_not_found(self) -> None:
        status, _ = self._get("/books/9999")
        self.assertEqual(status, 404)

    def test_list_books_pagination(self) -> None:
        for i in range(5):
            self._create_book(f"Book{i}", "Author")
        status, payload = self._get("/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 5)
        self.assertEqual(len(payload["items"]), 2)
        self.assertEqual(payload["page"], 1)
        status, payload = self._get("/books?page=3&per_page=2")
        self.assertEqual(len(payload["items"]), 1)

    def test_list_books_search_title_and_author(self) -> None:
        self._create_book("Python Guide", "Guido")
        self._create_book("Java Guide", "James")
        status, payload = self._get("/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 1)
        status, payload = self._get("/books?author=James")
        self.assertEqual(payload["total"], 1)
        status, payload = self._get("/books?title=Guide")
        self.assertEqual(payload["total"], 2)
        status, payload = self._get("/books?search=Guido")
        self.assertEqual(payload["total"], 1)

    def test_list_books_invalid_pagination(self) -> None:
        status, _ = self._get("/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._get("/books?per_page=abc")
        self.assertEqual(status, 400)

    def test_update_book_put(self) -> None:
        book: dict[str, Any] = self._create_book("Old", "Author")
        status, payload = self._put(
            f"/books/{book['id']}", {"title": "New", "author": "NewAuthor"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "New")

    def test_update_book_patch(self) -> None:
        book: dict[str, Any] = self._create_book("Old", "Author")
        status, payload = self._patch(f"/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["title"], "Patched")
        self.assertEqual(payload["author"], "Author")

    def test_update_book_not_found_and_invalid(self) -> None:
        status, _ = self._put("/books/9999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)
        book: dict[str, Any] = self._create_book("T", "A")
        status, _ = self._patch(f"/books/{book['id']}", {"title": ""})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book: dict[str, Any] = self._create_book("Del", "A")
        status, _ = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 200)
        status, _ = self._get(f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status, _ = self._delete("/books/9999")
        self.assertEqual(status, 404)

    def test_create_member(self) -> None:
        status, payload = self._post(
            "/members", {"name": "Bob", "email": "bob@example.com", "phone": "123"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["name"], "Bob")

    def test_create_member_invalid_email(self) -> None:
        status, _ = self._post("/members", {"name": "Bob", "email": "bad"})
        self.assertEqual(status, 400)
        status, _ = self._post("/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self._create_member("A", "dup@example.com")
        status, _ = self._post("/members", {"name": "B", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_member_and_not_found(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, payload = self._get(f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["email"], "alice@example.com")
        status, _ = self._get("/members/9999")
        self.assertEqual(status, 404)

    def test_list_members_pagination_and_search(self) -> None:
        self._create_member("Alice", "alice@example.com")
        self._create_member("Bob", "bob@example.com")
        self._create_member("Carol", "carol@example.com")
        status, payload = self._get("/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["items"]), 2)
        status, payload = self._get("/members?q=Alice")
        self.assertEqual(payload["total"], 1)
        status, _ = self._get("/members?page=-1")
        self.assertEqual(status, 400)

    def test_update_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, payload = self._put(
            f"/members/{member['id']}",
            {"name": "Alice2", "email": "alice2@example.com"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["name"], "Alice2")
        status, payload = self._patch(f"/members/{member['id']}", {"phone": "555"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["phone"], "555")
        status, _ = self._put("/members/9999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        status, _ = self._patch(f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, _ = self._get(f"/members/{member['id']}")
        self.assertEqual(status, 404)
        status, _ = self._delete("/members/9999")
        self.assertEqual(status, 404)

    def test_borrow_and_due_date(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, payload = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["status"], "borrowed")
        expected: str = (date.today() + timedelta(days=DEFAULT_LOAN_DAYS)).isoformat()
        self.assertEqual(payload["due_date"], expected)
        self.assertIsNone(payload["return_date"])

    def test_borrow_custom_due_date_and_loan_days(self) -> None:
        book: dict[str, Any] = self._create_book("A", "Auth")
        member: dict[str, Any] = self._create_member()
        status, payload = self._post(
            "/loans",
            {"book_id": book["id"], "member_id": member["id"], "loan_days": 7},
        )
        self.assertEqual(status, 201)
        self.assertEqual(
            payload["due_date"], (date.today() + timedelta(days=7)).isoformat()
        )
        book2: dict[str, Any] = self._create_book("B", "Auth")
        member2: dict[str, Any] = self._create_member("Bob", "bob@example.com")
        due: str = (date.today() + timedelta(days=30)).isoformat()
        status, payload = self._post(
            "/loans", {"book_id": book2["id"], "member_id": member2["id"], "due_date": due}
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["due_date"], due)

    def test_borrow_invalid(self) -> None:
        status, _ = self._post("/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post("/loans", {"book_id": "x", "member_id": 1})
        self.assertEqual(status, 400)
        status, _ = self._post(
            "/loans", {"book_id": 1, "member_id": 1, "due_date": "2020-01-01"}
        )
        self.assertEqual(status, 400)

    def test_borrow_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        status, _ = self._post("/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._post("/loans", {"book_id": book["id"], "member_id": 9999})
        self.assertEqual(status, 404)

    def test_borrow_same_book_twice(self) -> None:
        book: dict[str, Any] = self._create_book()
        m1: dict[str, Any] = self._create_member("A", "a@example.com")
        m2: dict[str, Any] = self._create_member("B", "b@example.com")
        status, _ = self._post("/loans", {"book_id": book["id"], "member_id": m1["id"]})
        self.assertEqual(status, 201)
        status, _ = self._post("/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_borrow_limit_three(self) -> None:
        member: dict[str, Any] = self._create_member()
        books: list[dict[str, Any]] = [self._create_book(f"B{i}", "A") for i in range(4)]
        for book in books[:3]:
            status, _ = self._post(
                "/loans", {"book_id": book["id"], "member_id": member["id"]}
            )
            self.assertEqual(status, 201)
        status, payload = self._post(
            "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", payload)

    def test_return_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        status, payload = self._post(f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "returned")
        self.assertEqual(payload["return_date"], date.today().isoformat())

    def test_return_already_returned_and_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self._post(f"/loans/{loan['id']}/return", {})
        status, _ = self._post(f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 409)
        status, _ = self._post("/loans/9999/return", {})
        self.assertEqual(status, 404)

    def test_get_loan_and_list_loans(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        status, payload = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["id"], loan["id"])
        status, _ = self._get("/loans/9999")
        self.assertEqual(status, 404)
        status, payload = self._get("/loans")
        self.assertEqual(payload["total"], 1)
        status, payload = self._get(f"/loans?member_id={member['id']}")
        self.assertEqual(payload["total"], 1)
        status, payload = self._get(f"/loans?book_id={book['id']}&status=borrowed")
        self.assertEqual(payload["total"], 1)
        status, payload = self._get("/loans?page=1&per_page=1")
        self.assertEqual(len(payload["items"]), 1)

    def test_update_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        due: str = (date.today() + timedelta(days=20)).isoformat()
        status, payload = self._put(f"/loans/{loan['id']}", {"due_date": due})
        self.assertEqual(status, 200)
        self.assertEqual(payload["due_date"], due)
        status, _ = self._patch(f"/loans/{loan['id']}", {"due_date": "2020-01-01"})
        self.assertEqual(status, 400)
        status, _ = self._put("/loans/9999", {"due_date": due})
        self.assertEqual(status, 404)

    def test_update_returned_loan_conflict(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        self._post(f"/loans/{loan['id']}/return", {})
        due: str = (date.today() + timedelta(days=20)).isoformat()
        status, _ = self._put(f"/loans/{loan['id']}", {"due_date": due})
        self.assertEqual(status, 409)

    def test_delete_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        _, loan: dict[str, Any] = self._post(
            "/loans", {"book_id": book["id"], "member_id": member["id"]}
        )
        status, _ = self._delete(f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, _ = self._get(f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self._delete("/loans/9999")
        self.assertEqual(status, 404)

    def test_delete_book_and_member_with_open_loan(self) -> None:
        book: dict[str, Any] = self._create_book()
        member: dict[str, Any] = self._create_member()
        self._post("/loans", {"book_id": book["id"], "member_id": member["id"]})
        status, _ = self._delete(f"/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self._delete(f"/members/{member['id']}")
        self.assertEqual(status, 409)

    def test_method_not_allowed(self) -> None:
        status, _ = self._request("DELETE", "/books")
        self.assertEqual(status, 405)
        status, _ = self._request("POST", "/books/1", body={})
        self.assertEqual(status, 405)
        status, _ = self._request("GET", "/loans/1/return")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main(verbosity=2)
