import datetime
import json
import re
import sqlite3
import sys
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple


class ApiError(Exception):
    """Exception carrying an HTTP status code and a JSON-safe message."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status: int = status
        self.message: str = message


_EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(value: Any, field: str) -> datetime.date:
    if not isinstance(value, str):
        raise ApiError(400, f"{field} must be a YYYY-MM-DD date string")
    try:
        return datetime.datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(400, f"{field} must be a valid YYYY-MM-DD date") from None


def _query_value(query: Dict[str, List[str]], key: str) -> Optional[str]:
    values: List[str] = query.get(key, [])
    if not values:
        return None
    return values[0]


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page: int = int(query.get("page", ["1"])[0])
    except (ValueError, IndexError):
        raise ApiError(400, "page must be an integer") from None
    try:
        per_page: int = int(query.get("per_page", ["20"])[0])
    except (ValueError, IndexError):
        raise ApiError(400, "per_page must be an integer") from None
    if page < 1:
        raise ApiError(400, "page must be >= 1")
    if per_page < 1:
        raise ApiError(400, "per_page must be >= 1")
    if per_page > 100:
        per_page = 100
    return page, per_page


def validate_book_payload(data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
    cleaned: Dict[str, Any] = {}
    if not partial or "title" in data:
        if "title" not in data:
            raise ApiError(400, "title is required")
        title: Any = data["title"]
        if not isinstance(title, str) or not title.strip():
            raise ApiError(400, "title must be a non-empty string")
        cleaned["title"] = title.strip()
    if not partial or "author" in data:
        if "author" not in data:
            raise ApiError(400, "author is required")
        author: Any = data["author"]
        if not isinstance(author, str) or not author.strip():
            raise ApiError(400, "author must be a non-empty string")
        cleaned["author"] = author.strip()
    if "isbn" in data:
        if data["isbn"] is None:
            cleaned["isbn"] = None
        elif not isinstance(data["isbn"], str) or not data["isbn"].strip():
            raise ApiError(400, "isbn must be a non-empty string")
        else:
            cleaned["isbn"] = data["isbn"].strip()
    if "published_year" in data:
        if data["published_year"] is None:
            cleaned["published_year"] = None
        elif not _is_int(data["published_year"]):
            raise ApiError(400, "published_year must be an integer")
        elif not (1 <= data["published_year"] <= 2100):
            raise ApiError(400, "published_year must be between 1 and 2100")
        else:
            cleaned["published_year"] = data["published_year"]
    if partial and not cleaned:
        raise ApiError(400, "At least one field must be provided")
    return cleaned


def validate_member_payload(data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
    cleaned: Dict[str, Any] = {}
    if not partial or "name" in data:
        if "name" not in data:
            raise ApiError(400, "name is required")
        name: Any = data["name"]
        if not isinstance(name, str) or not name.strip():
            raise ApiError(400, "name must be a non-empty string")
        cleaned["name"] = name.strip()
    if not partial or "email" in data:
        if "email" not in data:
            raise ApiError(400, "email is required")
        email: Any = data["email"]
        if not isinstance(email, str) or not email.strip():
            raise ApiError(400, "email must be a non-empty string")
        if not _EMAIL_RE.match(email.strip()):
            raise ApiError(400, "email must be a valid email address")
        cleaned["email"] = email.strip()
    if "phone" in data:
        if data["phone"] is None:
            cleaned["phone"] = None
        elif not isinstance(data["phone"], str) or not data["phone"].strip():
            raise ApiError(400, "phone must be a non-empty string")
        else:
            cleaned["phone"] = data["phone"].strip()
    if partial and not cleaned:
        raise ApiError(400, "At least one field must be provided")
    return cleaned


def validate_loan_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if "book_id" not in data:
        raise ApiError(400, "book_id is required")
    if not _is_int(data["book_id"]) or data["book_id"] <= 0:
        raise ApiError(400, "book_id must be a positive integer")
    if "member_id" not in data:
        raise ApiError(400, "member_id is required")
    if not _is_int(data["member_id"]) or data["member_id"] <= 0:
        raise ApiError(400, "member_id must be a positive integer")
    loan_date: datetime.date = (
        _parse_date(data["loan_date"], "loan_date")
        if "loan_date" in data
        else datetime.date.today()
    )
    due_date: datetime.date = (
        _parse_date(data["due_date"], "due_date")
        if "due_date" in data
        else loan_date + datetime.timedelta(days=14)
    )
    if due_date <= loan_date:
        raise ApiError(400, "due_date must be after loan_date")
    return {
        "book_id": data["book_id"],
        "member_id": data["member_id"],
        "loan_date": loan_date.isoformat(),
        "due_date": due_date.isoformat(),
    }


def book_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "published_year": row["published_year"],
    }


def member_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
    }


def loan_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "loan_date": row["loan_date"],
        "due_date": row["due_date"],
        "return_date": row["return_date"],
        "status": row["status"],
    }


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE,
            published_year INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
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
            loan_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            status TEXT NOT NULL DEFAULT 'borrowed'
        )
        """
    )
    conn.commit()


class LibraryRequestHandler(BaseHTTPRequestHandler):
    protocol_version: str = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _db(self) -> sqlite3.Connection:
        return self.server.db_conn  # type: ignore[attr-defined]

    def _lock(self) -> threading.RLock:
        return self.server.db_lock  # type: ignore[attr-defined]

    def _send_json(self, status: int, payload: Optional[Dict[str, Any]] = None) -> None:
        if status == 204 or payload is None:
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json_body(self) -> Dict[str, Any]:
        length_header: Optional[str] = self.headers.get("Content-Length")
        try:
            length: int = int(length_header) if length_header else 0
        except ValueError:
            raise ApiError(400, "Invalid Content-Length") from None
        if length <= 0:
            return {}
        raw: bytes = self.rfile.read(length)
        if not raw:
            return {}
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "Invalid JSON") from None
        if not isinstance(parsed, dict):
            raise ApiError(400, "JSON body must be an object")
        return parsed

    def _parse_id(self, segment: str) -> int:
        try:
            value: int = int(segment)
        except ValueError:
            raise ApiError(400, "Invalid id") from None
        if value <= 0:
            raise ApiError(400, "Invalid id")
        return value

    # ---------- Books ----------
    def _list_books(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_pagination(query)
        search: Optional[str] = _query_value(query, "search") or _query_value(query, "q")
        title_filter: Optional[str] = _query_value(query, "title")
        author_filter: Optional[str] = _query_value(query, "author")
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if title_filter:
            clauses.append("title LIKE ?")
            params.append(f"%{title_filter}%")
        if author_filter:
            clauses.append("author LIKE ?")
            params.append(f"%{author_filter}%")
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock():
            total: int = self._db().execute(
                f"SELECT COUNT(*) FROM books{where}", params
            ).fetchone()[0]
            rows: List[sqlite3.Row] = self._db().execute(
                f"SELECT * FROM books{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        data: List[Dict[str, Any]] = [book_row_to_dict(r) for r in rows]
        self._send_json(
            200,
            {
                "data": data,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page if total else 0,
            },
        )

    def _create_book(self) -> None:
        cleaned: Dict[str, Any] = validate_book_payload(self._read_json_body(), partial=False)
        try:
            with self._lock():
                cursor: sqlite3.Cursor = self._db().execute(
                    "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                    (cleaned["title"], cleaned["author"], cleaned.get("isbn"), cleaned.get("published_year")),
                )
                self._db().commit()
                row: Optional[sqlite3.Row] = self._db().execute(
                    "SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError:
            raise ApiError(409, "A book with this ISBN already exists") from None
        if row is None:
            raise ApiError(500, "Failed to create book")
        self._send_json(201, book_row_to_dict(row))

    def _get_book(self, book_id: int) -> None:
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, "Book not found")
        self._send_json(200, book_row_to_dict(row))

    def _update_book(self, book_id: int, partial: bool) -> None:
        cleaned: Dict[str, Any] = validate_book_payload(self._read_json_body(), partial=partial)
        with self._lock():
            if self._db().execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                raise ApiError(404, "Book not found")
            assignments: List[str] = []
            values: List[Any] = []
            for key in ("title", "author", "isbn", "published_year"):
                if key in cleaned:
                    assignments.append(f"{key} = ?")
                    values.append(cleaned[key])
            values.append(book_id)
            try:
                self._db().execute(
                    f"UPDATE books SET {', '.join(assignments)} WHERE id = ?", values
                )
                self._db().commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A book with this ISBN already exists") from None
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM books WHERE id = ?", (book_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, "Book not found")
        self._send_json(200, book_row_to_dict(row))

    def _delete_book(self, book_id: int) -> None:
        with self._lock():
            if self._db().execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                raise ApiError(404, "Book not found")
            open_count: int = self._db().execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'borrowed'", (book_id,)
            ).fetchone()[0]
            if open_count > 0:
                raise ApiError(409, "Book cannot be deleted while it has open loans")
            self._db().execute("DELETE FROM books WHERE id = ?", (book_id,))
            self._db().commit()
        self._send_json(204)

    # ---------- Members ----------
    def _list_members(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_pagination(query)
        search: Optional[str] = _query_value(query, "search") or _query_value(query, "q")
        name_filter: Optional[str] = _query_value(query, "name")
        email_filter: Optional[str] = _query_value(query, "email")
        clauses: List[str] = []
        params: List[Any] = []
        if search:
            clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        if name_filter:
            clauses.append("name LIKE ?")
            params.append(f"%{name_filter}%")
        if email_filter:
            clauses.append("email LIKE ?")
            params.append(f"%{email_filter}%")
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock():
            total: int = self._db().execute(
                f"SELECT COUNT(*) FROM members{where}", params
            ).fetchone()[0]
            rows: List[sqlite3.Row] = self._db().execute(
                f"SELECT * FROM members{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        data: List[Dict[str, Any]] = [member_row_to_dict(r) for r in rows]
        self._send_json(
            200,
            {
                "data": data,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page if total else 0,
            },
        )

    def _create_member(self) -> None:
        cleaned: Dict[str, Any] = validate_member_payload(self._read_json_body(), partial=False)
        try:
            with self._lock():
                cursor: sqlite3.Cursor = self._db().execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (cleaned["name"], cleaned["email"], cleaned.get("phone")),
                )
                self._db().commit()
                row: Optional[sqlite3.Row] = self._db().execute(
                    "SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError:
            raise ApiError(409, "A member with this email already exists") from None
        if row is None:
            raise ApiError(500, "Failed to create member")
        self._send_json(201, member_row_to_dict(row))

    def _get_member(self, member_id: int) -> None:
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, "Member not found")
        self._send_json(200, member_row_to_dict(row))

    def _update_member(self, member_id: int, partial: bool) -> None:
        cleaned: Dict[str, Any] = validate_member_payload(self._read_json_body(), partial=partial)
        with self._lock():
            if self._db().execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                raise ApiError(404, "Member not found")
            assignments: List[str] = []
            values: List[Any] = []
            for key in ("name", "email", "phone"):
                if key in cleaned:
                    assignments.append(f"{key} = ?")
                    values.append(cleaned[key])
            values.append(member_id)
            try:
                self._db().execute(
                    f"UPDATE members SET {', '.join(assignments)} WHERE id = ?", values
                )
                self._db().commit()
            except sqlite3.IntegrityError:
                raise ApiError(409, "A member with this email already exists") from None
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, "Member not found")
        self._send_json(200, member_row_to_dict(row))

    def _delete_member(self, member_id: int) -> None:
        with self._lock():
            if self._db().execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                raise ApiError(404, "Member not found")
            open_count: int = self._db().execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'borrowed'", (member_id,)
            ).fetchone()[0]
            if open_count > 0:
                raise ApiError(409, "Member cannot be deleted while they have open loans")
            self._db().execute("DELETE FROM members WHERE id = ?", (member_id,))
            self._db().commit()
        self._send_json(204)

    # ---------- Loans ----------
    def _create_loan(self) -> None:
        cleaned: Dict[str, Any] = validate_loan_payload(self._read_json_body())
        with self._lock():
            if self._db().execute("SELECT 1 FROM books WHERE id = ?", (cleaned["book_id"],)).fetchone() is None:
                raise ApiError(404, "Book not found")
            if self._db().execute("SELECT 1 FROM members WHERE id = ?", (cleaned["member_id"],)).fetchone() is None:
                raise ApiError(404, "Member not found")
            if self._db().execute(
                "SELECT 1 FROM loans WHERE book_id = ? AND status = 'borrowed'", (cleaned["book_id"],)
            ).fetchone() is not None:
                raise ApiError(409, "Book is already borrowed")
            open_count: int = self._db().execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'borrowed'",
                (cleaned["member_id"],),
            ).fetchone()[0]
            if open_count >= 3:
                raise ApiError(409, "Member has reached the limit of 3 open loans")
            cursor: sqlite3.Cursor = self._db().execute(
                "INSERT INTO loans (book_id, member_id, loan_date, due_date, status) VALUES (?, ?, ?, ?, 'borrowed')",
                (cleaned["book_id"], cleaned["member_id"], cleaned["loan_date"], cleaned["due_date"]),
            )
            self._db().commit()
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        if row is None:
            raise ApiError(500, "Failed to create loan")
        self._send_json(201, loan_row_to_dict(row))

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_pagination(query)
        clauses: List[str] = []
        params: List[Any] = []
        member_id_raw: Optional[str] = _query_value(query, "member_id")
        if member_id_raw is not None:
            try:
                member_id: int = int(member_id_raw)
            except ValueError:
                raise ApiError(400, "member_id must be an integer") from None
            if member_id <= 0:
                raise ApiError(400, "member_id must be a positive integer")
            clauses.append("member_id = ?")
            params.append(member_id)
        book_id_raw: Optional[str] = _query_value(query, "book_id")
        if book_id_raw is not None:
            try:
                book_id: int = int(book_id_raw)
            except ValueError:
                raise ApiError(400, "book_id must be an integer") from None
            if book_id <= 0:
                raise ApiError(400, "book_id must be a positive integer")
            clauses.append("book_id = ?")
            params.append(book_id)
        status_filter: Optional[str] = _query_value(query, "status")
        if status_filter is not None:
            if status_filter not in ("borrowed", "returned"):
                raise ApiError(400, "status must be 'borrowed' or 'returned'")
            clauses.append("status = ?")
            params.append(status_filter)
        where: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock():
            total: int = self._db().execute(
                f"SELECT COUNT(*) FROM loans{where}", params
            ).fetchone()[0]
            rows: List[sqlite3.Row] = self._db().execute(
                f"SELECT * FROM loans{where} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [per_page, (page - 1) * per_page],
            ).fetchall()
        data: List[Dict[str, Any]] = [loan_row_to_dict(r) for r in rows]
        self._send_json(
            200,
            {
                "data": data,
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page if total else 0,
            },
        )

    def _get_loan(self, loan_id: int) -> None:
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if row is None:
            raise ApiError(404, "Loan not found")
        self._send_json(200, loan_row_to_dict(row))

    def _update_loan(self, loan_id: int, partial: bool) -> None:
        data: Dict[str, Any] = self._read_json_body()
        if partial and not data:
            raise ApiError(400, "At least one field must be provided")
        if not partial and "due_date" not in data:
            raise ApiError(400, "due_date is required")
        if "due_date" not in data:
            raise ApiError(400, "At least one field must be provided")
        due_date: datetime.date = _parse_date(data["due_date"], "due_date")
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if row is None:
                raise ApiError(404, "Loan not found")
            if row["status"] == "returned":
                raise ApiError(409, "Returned loan cannot be updated")
            if due_date <= _parse_date(row["loan_date"], "loan_date"):
                raise ApiError(400, "due_date must be after loan_date")
            self._db().execute(
                "UPDATE loans SET due_date = ? WHERE id = ?", (due_date.isoformat(), loan_id)
            )
            self._db().commit()
            updated: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if updated is None:
            raise ApiError(404, "Loan not found")
        self._send_json(200, loan_row_to_dict(updated))

    def _delete_loan(self, loan_id: int) -> None:
        with self._lock():
            if self._db().execute("SELECT 1 FROM loans WHERE id = ?", (loan_id,)).fetchone() is None:
                raise ApiError(404, "Loan not found")
            self._db().execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self._db().commit()
        self._send_json(204)

    def _return_loan(self, loan_id: int) -> None:
        data: Dict[str, Any] = self._read_json_body()
        return_date: datetime.date = (
            _parse_date(data["return_date"], "return_date")
            if "return_date" in data
            else datetime.date.today()
        )
        with self._lock():
            row: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
            if row is None:
                raise ApiError(404, "Loan not found")
            if row["status"] == "returned":
                raise ApiError(409, "Loan has already been returned")
            if return_date < _parse_date(row["loan_date"], "loan_date"):
                raise ApiError(400, "return_date must not be before loan_date")
            self._db().execute(
                "UPDATE loans SET status = 'returned', return_date = ? WHERE id = ?",
                (return_date.isoformat(), loan_id),
            )
            self._db().commit()
            updated: Optional[sqlite3.Row] = self._db().execute(
                "SELECT * FROM loans WHERE id = ?", (loan_id,)
            ).fetchone()
        if updated is None:
            raise ApiError(404, "Loan not found")
        self._send_json(200, loan_row_to_dict(updated))

    # ---------- Routing ----------
    def _handle(self, method: str) -> None:
        try:
            parsed: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
            segments: List[str] = [seg for seg in parsed.path.split("/") if seg]
            query: Dict[str, List[str]] = urllib.parse.parse_qs(parsed.query)
            if not segments:
                if method == "GET":
                    self._send_json(200, {"status": "ok", "service": "library-api"})
                else:
                    self._send_error(405, "Method not allowed")
                return
            if segments[0] == "health":
                if len(segments) == 1 and method == "GET":
                    self._send_json(200, {"status": "ok", "service": "library-api"})
                elif len(segments) == 1:
                    self._send_error(405, "Method not allowed")
                else:
                    self._send_error(404, "Not found")
                return
            if segments[0] == "books":
                if len(segments) == 1:
                    if method == "GET":
                        self._list_books(query)
                    elif method == "POST":
                        self._create_book()
                    else:
                        self._send_error(405, "Method not allowed")
                elif len(segments) == 2:
                    book_id: int = self._parse_id(segments[1])
                    if method == "GET":
                        self._get_book(book_id)
                    elif method == "PUT":
                        self._update_book(book_id, partial=False)
                    elif method == "PATCH":
                        self._update_book(book_id, partial=True)
                    elif method == "DELETE":
                        self._delete_book(book_id)
                    else:
                        self._send_error(405, "Method not allowed")
                else:
                    self._send_error(404, "Not found")
                return
            if segments[0] == "members":
                if len(segments) == 1:
                    if method == "GET":
                        self._list_members(query)
                    elif method == "POST":
                        self._create_member()
                    else:
                        self._send_error(405, "Method not allowed")
                elif len(segments) == 2:
                    member_id: int = self._parse_id(segments[1])
                    if method == "GET":
                        self._get_member(member_id)
                    elif method == "PUT":
                        self._update_member(member_id, partial=False)
                    elif method == "PATCH":
                        self._update_member(member_id, partial=True)
                    elif method == "DELETE":
                        self._delete_member(member_id)
                    else:
                        self._send_error(405, "Method not allowed")
                else:
                    self._send_error(404, "Not found")
                return
            if segments[0] == "loans":
                if len(segments) == 1:
                    if method == "GET":
                        self._list_loans(query)
                    elif method == "POST":
                        self._create_loan()
                    else:
                        self._send_error(405, "Method not allowed")
                elif len(segments) == 2:
                    loan_id: int = self._parse_id(segments[1])
                    if method == "GET":
                        self._get_loan(loan_id)
                    elif method == "PUT":
                        self._update_loan(loan_id, partial=False)
                    elif method == "PATCH":
                        self._update_loan(loan_id, partial=True)
                    elif method == "DELETE":
                        self._delete_loan(loan_id)
                    else:
                        self._send_error(405, "Method not allowed")
                elif len(segments) == 3 and segments[2] == "return":
                    loan_id = self._parse_id(segments[1])
                    if method == "POST":
                        self._return_loan(loan_id)
                    else:
                        self._send_error(405, "Method not allowed")
                else:
                    self._send_error(404, "Not found")
                return
            self._send_error(404, "Not found")
        except ApiError as exc:
            self._send_error(exc.status, exc.message)
        except sqlite3.IntegrityError:
            self._send_error(409, "Conflict")
        except Exception:  # pragma: no cover
            self._send_error(500, "Internal server error")

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_DELETE(self) -> None:
        self._handle("DELETE")


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> ThreadingHTTPServer:
    conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), LibraryRequestHandler)
    server.db_conn = conn  # type: ignore[attr-defined]
    server.db_lock = threading.RLock()  # type: ignore[attr-defined]
    return server


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "library.db") -> None:
    server: ThreadingHTTPServer = create_server(host=host, port=port, db_path=db_path)
    print(f"Library API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


class LibraryApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    port: int

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(host="127.0.0.1", port=0, db_path=":memory:")
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        with self.server.db_lock:  # type: ignore[attr-defined]
            conn: sqlite3.Connection = self.server.db_conn  # type: ignore[attr-defined]
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')")
            conn.commit()

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Optional[Dict[str, Any]], bytes]:
        data: Optional[bytes] = json.dumps(body).encode("utf-8") if body is not None else None
        req: urllib.request.Request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as resp:
                raw: bytes = resp.read()
                status: int = resp.status
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            status = exc.code
        parsed: Optional[Dict[str, Any]] = json.loads(raw.decode("utf-8")) if raw else None
        return status, parsed, raw

    def request_raw(self, method: str, path: str, raw: bytes) -> Tuple[int, Optional[Dict[str, Any]], bytes]:
        req: urllib.request.Request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=raw, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as resp:
                body_bytes: bytes = resp.read()
                status = resp.status
        except urllib.error.HTTPError as exc:
            body_bytes = exc.read()
            status = exc.code
        parsed: Optional[Dict[str, Any]] = json.loads(body_bytes.decode("utf-8")) if body_bytes else None
        return status, parsed, body_bytes

    def create_book(self, title: str = "Python", author: str = "Guido", isbn: Optional[str] = "111", year: int = 2020) -> Dict[str, Any]:
        status, body, _ = self.request("POST", "/books", {"title": title, "author": author, "isbn": isbn, "published_year": year})
        self.assertEqual(status, 201, body)
        assert body is not None
        return body

    def create_member(self, name: str = "Alice", email: str = "alice@example.com") -> Dict[str, Any]:
        status, body, _ = self.request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201, body)
        assert body is not None
        return body

    def borrow(self, book_id: int, member_id: int, **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(kwargs)
        status, body, _ = self.request("POST", "/loans", payload)
        self.assertEqual(status, 201, body)
        assert body is not None
        return body

    # Health
    def test_health_root_and_health(self) -> None:
        status, body, _ = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")  # type: ignore[index]
        status, body, _ = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")  # type: ignore[index]

    # Books
    def test_create_book(self) -> None:
        status, body, _ = self.request("POST", "/books", {"title": "Clean Code", "author": "Robert C. Martin", "isbn": "978-1", "published_year": 2008})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Clean Code")  # type: ignore[index]
        self.assertEqual(body["author"], "Robert C. Martin")  # type: ignore[index]
        self.assertIn("id", body)  # type: ignore[operator]

    def test_create_book_missing_and_invalid(self) -> None:
        status, body, _ = self.request("POST", "/books", {"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)  # type: ignore[operator]
        status, _, _ = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", {"title": "T", "author": "A", "published_year": 9999})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/books", {"title": 123, "author": "A"})
        self.assertEqual(status, 400)

    def test_create_book_invalid_json_and_non_object(self) -> None:
        status, body, _ = self.request_raw("POST", "/books", b"{not-json")
        self.assertEqual(status, 400)
        self.assertIn("error", body)  # type: ignore[operator]
        status, _, _ = self.request_raw("POST", "/books", b"[1,2,3]")
        self.assertEqual(status, 400)

    def test_create_book_duplicate_isbn(self) -> None:
        self.create_book(isbn="dup-1")
        status, _, _ = self.request("POST", "/books", {"title": "Other", "author": "Other", "isbn": "dup-1"})
        self.assertEqual(status, 409)

    def test_get_book(self) -> None:
        book = self.create_book()
        status, body, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])  # type: ignore[index]
        status, _, _ = self.request("GET", "/books/99999")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_paging(self) -> None:
        for i in range(3):
            self.create_book(title=f"Book {i}", author=f"Author {i}", isbn=f"isbn-{i}")
        status, body, _ = self.request("GET", "/books?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 3)  # type: ignore[index]
        self.assertEqual(body["total_pages"], 2)  # type: ignore[index]
        self.assertEqual(len(body["data"]), 2)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/books?page=2&per_page=2")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, _, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/books?per_page=0")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/books?page=abc")
        self.assertEqual(status, 400)

    def test_list_books_search_title_and_author(self) -> None:
        self.create_book(title="Python Basics", author="Guido", isbn="p1")
        self.create_book(title="Java Deep", author="James Gosling", isbn="j1")
        status, body, _ = self.request("GET", "/books?search=Python")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        self.assertEqual(body["data"][0]["title"], "Python Basics")  # type: ignore[index]
        status, body, _ = self.request("GET", "/books?search=Gosling")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/books?title=Python")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/books?author=Guido")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/books?q=Java")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]

    def test_update_book_put_and_patch(self) -> None:
        book = self.create_book()
        status, body, _ = self.request("PUT", f"/books/{book['id']}", {"title": "New Title", "author": "New Author", "isbn": "new-1", "published_year": 2021})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "New Title")  # type: ignore[index]
        status, body, _ = self.request("PATCH", f"/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Patched")  # type: ignore[index]
        self.assertEqual(body["author"], "New Author")  # type: ignore[index]

    def test_update_book_not_found_and_invalid(self) -> None:
        status, _, _ = self.request("PUT", "/books/99999", {"title": "T", "author": "A"})
        self.assertEqual(status, 404)
        status, _, _ = self.request("PATCH", "/books/99999", {"title": "T"})
        self.assertEqual(status, 404)
        book = self.create_book()
        status, _, _ = self.request("PUT", f"/books/{book['id']}", {"title": "Only Title"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PATCH", f"/books/{book['id']}", {})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PATCH", f"/books/{book['id']}", {"published_year": "bad"})
        self.assertEqual(status, 400)

    def test_delete_book(self) -> None:
        book = self.create_book()
        status, _, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/books/99999")
        self.assertEqual(status, 404)

    def test_delete_book_with_open_loan_conflict(self) -> None:
        book = self.create_book()
        member = self.create_member()
        self.borrow(book["id"], member["id"])
        status, _, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 409)

    # Members
    def test_create_member(self) -> None:
        status, body, _ = self.request("POST", "/members", {"name": "Bob", "email": "bob@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(body["email"], "bob@example.com")  # type: ignore[index]

    def test_create_member_invalid(self) -> None:
        status, _, _ = self.request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/members", {"name": "X", "email": "not-an-email"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/members", {"name": "X", "email": 123})
        self.assertEqual(status, 400)
        status, _, _ = self.request_raw("POST", "/members", b"invalid")
        self.assertEqual(status, 400)

    def test_create_member_duplicate_email(self) -> None:
        self.create_member(email="dup@example.com")
        status, _, _ = self.request("POST", "/members", {"name": "Other", "email": "dup@example.com"})
        self.assertEqual(status, 409)

    def test_get_member(self) -> None:
        member = self.create_member()
        status, body, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], member["id"])  # type: ignore[index]
        status, _, _ = self.request("GET", "/members/99999")
        self.assertEqual(status, 404)

    def test_list_members_paging_and_search(self) -> None:
        self.create_member(name="Alice", email="alice@example.com")
        self.create_member(name="Bob", email="bob@example.com")
        status, body, _ = self.request("GET", "/members?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)  # type: ignore[index]
        status, body, _ = self.request("GET", "/members?search=Alice")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/members?search=bob@example")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/members?name=Bob")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, _, _ = self.request("GET", "/members?page=0")
        self.assertEqual(status, 400)

    def test_update_member_put_and_patch(self) -> None:
        member = self.create_member()
        status, body, _ = self.request("PUT", f"/members/{member['id']}", {"name": "Alice2", "email": "alice2@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice2")  # type: ignore[index]
        status, body, _ = self.request("PATCH", f"/members/{member['id']}", {"phone": "555"})
        self.assertEqual(status, 200)
        self.assertEqual(body["phone"], "555")  # type: ignore[index]
        self.assertEqual(body["name"], "Alice2")  # type: ignore[index]

    def test_update_member_not_found_and_invalid(self) -> None:
        status, _, _ = self.request("PUT", "/members/99999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        member = self.create_member()
        status, _, _ = self.request("PATCH", f"/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", f"/members/{member['id']}", {"name": "Only"})
        self.assertEqual(status, 400)

    def test_delete_member(self) -> None:
        member = self.create_member()
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/members/99999")
        self.assertEqual(status, 404)

    def test_delete_member_with_open_loan_conflict(self) -> None:
        book = self.create_book()
        member = self.create_member()
        self.borrow(book["id"], member["id"])
        status, _, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 409)

    # Loans
    def test_borrow_success_auto_due_date(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01")
        self.assertEqual(loan["status"], "borrowed")
        self.assertEqual(loan["due_date"], "2024-01-15")
        self.assertIsNone(loan["return_date"])

    def test_borrow_custom_due_date(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-02-01", due_date="2024-02-10")
        self.assertEqual(loan["due_date"], "2024-02-10")

    def test_borrow_invalid(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _, _ = self.request("POST", "/loans", {"member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_date": "01/01/2024"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_date": "2024-01-10", "due_date": "2024-01-10"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_date": "2024-01-10", "due_date": "2024-01-01"})
        self.assertEqual(status, 400)

    def test_borrow_nonexistent_book_or_member(self) -> None:
        book = self.create_book()
        member = self.create_member()
        status, _, _ = self.request("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": 99999})
        self.assertEqual(status, 404)

    def test_borrow_already_borrowed(self) -> None:
        book = self.create_book()
        m1 = self.create_member(name="M1", email="m1@example.com")
        m2 = self.create_member(name="M2", email="m2@example.com")
        self.borrow(book["id"], m1["id"])
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_borrow_limit_three(self) -> None:
        member = self.create_member()
        books = [self.create_book(title=f"B{i}", author="A", isbn=f"lim-{i}") for i in range(4)]
        for b in books[:3]:
            self.borrow(b["id"], member["id"])
        status, body, _ = self.request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", body)  # type: ignore[operator]

    def test_get_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"])
        status, body, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], loan["id"])  # type: ignore[index]
        status, _, _ = self.request("GET", "/loans/99999")
        self.assertEqual(status, 404)

    def test_list_loans_filters_and_paging(self) -> None:
        b1 = self.create_book(title="B1", author="A", isbn="l1")
        b2 = self.create_book(title="B2", author="A", isbn="l2")
        m1 = self.create_member(name="M1", email="m1@example.com")
        m2 = self.create_member(name="M2", email="m2@example.com")
        self.borrow(b1["id"], m1["id"])
        self.borrow(b2["id"], m2["id"])
        status, body, _ = self.request("GET", "/loans")
        self.assertEqual(body["total"], 2)  # type: ignore[index]
        status, body, _ = self.request("GET", f"/loans?member_id={m1['id']}")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", f"/loans?book_id={b2['id']}")
        self.assertEqual(len(body["data"]), 1)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/loans?status=borrowed")
        self.assertEqual(len(body["data"]), 2)  # type: ignore[arg-type]
        status, body, _ = self.request("GET", "/loans?status=returned")
        self.assertEqual(len(body["data"]), 0)  # type: ignore[arg-type]
        status, _, _ = self.request("GET", "/loans?status=unknown")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/loans?member_id=abc")
        self.assertEqual(status, 400)
        status, _, _ = self.request("GET", "/loans?page=0")
        self.assertEqual(status, 400)

    def test_update_loan_due_date(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01", due_date="2024-01-15")
        status, body, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2024-01-20"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_date"], "2024-01-20")  # type: ignore[index]
        status, body, _ = self.request("PATCH", f"/loans/{loan['id']}", {"due_date": "2024-01-25"})
        self.assertEqual(status, 200)
        self.assertEqual(body["due_date"], "2024-01-25")  # type: ignore[index]

    def test_update_loan_invalid(self) -> None:
        status, _, _ = self.request("PUT", "/loans/99999", {"due_date": "2024-01-20"})
        self.assertEqual(status, 404)
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01")
        status, _, _ = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2023-12-31"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PUT", f"/loans/{loan['id']}", {})
        self.assertEqual(status, 400)
        status, _, _ = self.request("PATCH", f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)

    def test_delete_loan(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"])
        status, _, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)
        status, _, _ = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/loans/99999")
        self.assertEqual(status, 404)

    def test_return_loan_success(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01")
        status, body, _ = self.request("POST", f"/loans/{loan['id']}/return", {"return_date": "2024-01-10"})
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "returned")  # type: ignore[index]
        self.assertEqual(body["return_date"], "2024-01-10")  # type: ignore[index]
        # Book can be borrowed again after return
        status, _, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "loan_date": "2024-01-11"})
        self.assertEqual(status, 201)

    def test_return_loan_default_date(self) -> None:
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01")
        status, body, _ = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "returned")  # type: ignore[index]

    def test_return_loan_errors(self) -> None:
        status, _, _ = self.request("POST", "/loans/99999/return", {})
        self.assertEqual(status, 404)
        book = self.create_book()
        member = self.create_member()
        loan = self.borrow(book["id"], member["id"], loan_date="2024-01-01")
        status, _, _ = self.request("POST", f"/loans/{loan['id']}/return", {"return_date": "2023-12-31"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", f"/loans/{loan['id']}/return", {"return_date": "bad"})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", f"/loans/{loan['id']}/return", {"return_date": "2024-01-05"})
        self.assertEqual(status, 200)
        status, _, _ = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 409)

    def test_method_not_allowed_and_unknown_route(self) -> None:
        book = self.create_book()
        status, _, _ = self.request("POST", f"/books/{book['id']}", {"title": "X"})
        self.assertEqual(status, 405)
        status, _, _ = self.request("DELETE", "/")
        self.assertEqual(status, 405)
        status, _, _ = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/books/1/extra")
        self.assertEqual(status, 404)
        status, _, _ = self.request("GET", "/loans/1/unknown")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--serve":
        _port: int = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
        run_server(port=_port)
    else:
        unittest.main()
