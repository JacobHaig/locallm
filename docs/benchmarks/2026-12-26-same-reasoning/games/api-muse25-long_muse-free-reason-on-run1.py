```python
import datetime
import http.client
import http.server
import json
import re
import sqlite3
import threading
import unittest
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

MAX_OPEN_LOANS: int = 3
LOAN_PERIOD_DAYS: int = 14
EMAIL_RE: re.Pattern[str] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_date(value: Any) -> datetime.date:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("date must be a string in YYYY-MM-DD format")
    try:
        return datetime.datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("date must be in YYYY-MM-DD format") from exc


def format_date(value: datetime.date) -> str:
    return value.isoformat()


def today_str() -> str:
    return datetime.date.today().isoformat()


def is_valid_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page: int = int(query.get("page", ["1"])[0])
        page_size: int = int(query.get("page_size", ["20"])[0])
    except (ValueError, IndexError, TypeError) as exc:
        raise ValueError("page and page_size must be integers") from exc
    if page < 1:
        raise ValueError("page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be between 1 and 100")
    return page, page_size


def validate_book_payload(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    cleaned: Dict[str, Any] = {}
    if not partial or "title" in data:
        title: Any = data.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required and must be a non-empty string")
        cleaned["title"] = title.strip()
    if not partial or "author" in data:
        author: Any = data.get("author")
        if not isinstance(author, str) or not author.strip():
            raise ValueError("author is required and must be a non-empty string")
        cleaned["author"] = author.strip()
    if "isbn" in data:
        isbn: Any = data["isbn"]
        if isbn is not None:
            if not isinstance(isbn, str) or not isbn.strip():
                raise ValueError("isbn must be a non-empty string")
            cleaned["isbn"] = isbn.strip()
        else:
            cleaned["isbn"] = None
    if "published_year" in data:
        year: Any = data["published_year"]
        if year is not None:
            if isinstance(year, bool) or not isinstance(year, int):
                raise ValueError("published_year must be an integer")
            current_year: int = datetime.date.today().year
            if year < 0 or year > current_year + 1:
                raise ValueError("published_year is out of range")
            cleaned["published_year"] = year
        else:
            cleaned["published_year"] = None
    if "genre" in data:
        genre: Any = data["genre"]
        if genre is not None:
            if not isinstance(genre, str) or not genre.strip():
                raise ValueError("genre must be a non-empty string")
            cleaned["genre"] = genre.strip()
        else:
            cleaned["genre"] = None
    if partial and not cleaned:
        raise ValueError("No valid fields to update")
    return cleaned


def validate_member_payload(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    cleaned: Dict[str, Any] = {}
    if not partial or "name" in data:
        name: Any = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name is required and must be a non-empty string")
        cleaned["name"] = name.strip()
    if not partial or "email" in data:
        email: Any = data.get("email")
        if not isinstance(email, str) or not email.strip():
            raise ValueError("email is required and must be a non-empty string")
        if not EMAIL_RE.match(email.strip()):
            raise ValueError("email must be a valid email address")
        cleaned["email"] = email.strip()
    if "phone" in data:
        phone: Any = data["phone"]
        if phone is not None:
            if not isinstance(phone, str) or not phone.strip():
                raise ValueError("phone must be a non-empty string")
            cleaned["phone"] = phone.strip()
        else:
            cleaned["phone"] = None
    if partial and not cleaned:
        raise ValueError("No valid fields to update")
    return cleaned


def validate_loan_update_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    cleaned: Dict[str, Any] = {}
    if "loan_date" in data:
        cleaned["loan_date"] = format_date(parse_date(data["loan_date"]))
    if "due_date" in data:
        cleaned["due_date"] = format_date(parse_date(data["due_date"]))
    if not cleaned:
        raise ValueError("No valid fields to update; only loan_date and due_date can be updated")
    return cleaned


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON")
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
            loan_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_date TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            FOREIGN KEY (book_id) REFERENCES books(id),
            FOREIGN KEY (member_id) REFERENCES members(id)
        )
        """
    )
    conn.commit()


class LibraryRequestHandler(http.server.BaseHTTPRequestHandler):
    server_version: str = "LibraryAPI/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        return None

    def _db_conn(self) -> sqlite3.Connection:
        conn: sqlite3.Connection = getattr(self.server, "db_conn")
        return conn

    def _db_lock(self) -> threading.Lock:
        lock: threading.Lock = getattr(self.server, "db_lock")
        return lock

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
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        try:
            length: int = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return {}, None
        raw: bytes = self.rfile.read(length)
        try:
            text: str = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None, "Invalid JSON encoding"
        if not text.strip():
            return {}, None
        try:
            parsed: Any = json.loads(text)
        except json.JSONDecodeError:
            return None, "Invalid JSON"
        if not isinstance(parsed, dict):
            return None, "JSON body must be an object"
        return parsed, None

    def _parse_id(self, segment: str) -> Optional[int]:
        try:
            value: int = int(segment)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    def _get_segments(self) -> Tuple[List[str], Dict[str, List[str]]]:
        parsed: Any = urlparse(self.path)
        path: str = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        segments: List[str] = [seg for seg in path.split("/") if seg]
        query: Dict[str, List[str]] = parse_qs(parsed.query)
        return segments, query

    def do_GET(self) -> None:
        try:
            self._handle_get()
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def do_POST(self) -> None:
        try:
            self._handle_post()
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def do_PUT(self) -> None:
        try:
            self._handle_update()
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def do_PATCH(self) -> None:
        try:
            self._handle_update()
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def do_DELETE(self) -> None:
        try:
            self._handle_delete()
        except Exception:
            try:
                self._send_error(500, "Internal server error")
            except Exception:
                pass

    def _handle_get(self) -> None:
        segments, query = self._get_segments()
        if segments == ["books"]:
            self._list_books(query)
        elif len(segments) == 2 and segments[0] == "books":
            self._get_book(segments[1])
        elif segments == ["members"]:
            self._list_members(query)
        elif len(segments) == 2 and segments[0] == "members":
            self._get_member(segments[1])
        elif segments == ["loans"]:
            self._list_loans(query)
        elif len(segments) == 2 and segments[0] == "loans":
            self._get_loan(segments[1])
        else:
            self._send_error(404, "Not found")

    def _handle_post(self) -> None:
        segments, _query = self._get_segments()
        if segments == ["books"]:
            self._create_book()
        elif segments == ["members"]:
            self._create_member()
        elif segments == ["loans"] or segments == ["loans", "borrow"]:
            self._borrow_loan()
        elif len(segments) == 3 and segments[0] == "loans" and segments[2] == "return":
            self._return_loan(segments[1])
        else:
            self._send_error(404, "Not found")

    def _handle_update(self) -> None:
        segments, _query = self._get_segments()
        if len(segments) == 2 and segments[0] == "books":
            self._update_book(segments[1])
        elif len(segments) == 2 and segments[0] == "members":
            self._update_member(segments[1])
        elif len(segments) == 2 and segments[0] == "loans":
            self._update_loan(segments[1])
        else:
            self._send_error(404, "Not found")

    def _handle_delete(self) -> None:
        segments, _query = self._get_segments()
        if len(segments) == 2 and segments[0] == "books":
            self._delete_book(segments[1])
        elif len(segments) == 2 and segments[0] == "members":
            self._delete_member(segments[1])
        elif len(segments) == 2 and segments[0] == "loans":
            self._delete_loan(segments[1])
        else:
            self._send_error(404, "Not found")

    def _list_books(self, query: Dict[str, List[str]]) -> None:
        try:
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        q_value: Optional[str] = None
        if "q" in query:
            q_value = query["q"][0]
        elif "search" in query:
            q_value = query["search"][0]
        title_filter: Optional[str] = query["title"][0] if "title" in query else None
        author_filter: Optional[str] = query["author"][0] if "author" in query else None
        clauses: List[str] = []
        params: List[Any] = []
        if q_value:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q_value}%", f"%{q_value}%"])
        if title_filter:
            clauses.append("title LIKE ?")
            params.append(f"%{title_filter}%")
        if author_filter:
            clauses.append("author LIKE ?")
            params.append(f"%{author_filter}%")
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db_lock():
            count_row: Any = self._db_conn().execute(f"SELECT COUNT(*) FROM books{where_sql}", tuple(params)).fetchone()
            total: int = int(count_row[0])
            offset: int = (page - 1) * page_size
            rows: List[Any] = self._db_conn().execute(
                f"SELECT * FROM books{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
            data: List[Dict[str, Any]] = [dict(row) for row in rows]
        total_pages: int = (total + page_size - 1) // page_size if total else 0
        self._send_json(200, {"data": data, "page": page, "page_size": page_size, "total": total, "total_pages": total_pages})

    def _get_book(self, segment: str) -> None:
        book_id: Optional[int] = self._parse_id(segment)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            payload: Dict[str, Any] = dict(row)
        self._send_json(200, payload)

    def _create_book(self) -> None:
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        try:
            cleaned: Dict[str, Any] = validate_book_payload(data, partial=False)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        with self._db_lock():
            cursor: Any = self._db_conn().execute(
                "INSERT INTO books (title, author, isbn, published_year, genre) VALUES (?, ?, ?, ?, ?)",
                (cleaned.get("title"), cleaned.get("author"), cleaned.get("isbn"), cleaned.get("published_year"), cleaned.get("genre")),
            )
            self._db_conn().commit()
            row: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
            payload: Dict[str, Any] = dict(row) if row is not None else {}
        self._send_json(201, payload)

    def _update_book(self, segment: str) -> None:
        book_id: Optional[int] = self._parse_id(segment)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        try:
            cleaned: Dict[str, Any] = validate_book_payload(data, partial=True)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        with self._db_lock():
            existing: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Book not found")
                return
            set_clause: str = ", ".join(f"{key} = ?" for key in cleaned.keys())
            params: List[Any] = list(cleaned.values()) + [book_id]
            self._db_conn().execute(f"UPDATE books SET {set_clause} WHERE id = ?", tuple(params))
            self._db_conn().commit()
            row: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            payload: Dict[str, Any] = dict(row) if row is not None else {}
        self._send_json(200, payload)

    def _delete_book(self, segment: str) -> None:
        book_id: Optional[int] = self._parse_id(segment)
        if book_id is None:
            self._send_error(400, "Invalid book id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            count_row: Any = self._db_conn().execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)).fetchone()
            if int(count_row[0]) > 0:
                self._send_error(409, "Book has open loans and cannot be deleted")
                return
            self._db_conn().execute("DELETE FROM books WHERE id = ?", (book_id,))
            self._db_conn().commit()
        self._send_no_content()

    def _list_members(self, query: Dict[str, List[str]]) -> None:
        try:
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        q_value: Optional[str] = None
        if "q" in query:
            q_value = query["q"][0]
        elif "search" in query:
            q_value = query["search"][0]
        name_filter: Optional[str] = query["name"][0] if "name" in query else None
        email_filter: Optional[str] = query["email"][0] if "email" in query else None
        clauses: List[str] = []
        params: List[Any] = []
        if q_value:
            clauses.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q_value}%", f"%{q_value}%"])
        if name_filter:
            clauses.append("name LIKE ?")
            params.append(f"%{name_filter}%")
        if email_filter:
            clauses.append("email LIKE ?")
            params.append(f"%{email_filter}%")
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db_lock():
            count_row: Any = self._db_conn().execute(f"SELECT COUNT(*) FROM members{where_sql}", tuple(params)).fetchone()
            total: int = int(count_row[0])
            offset: int = (page - 1) * page_size
            rows: List[Any] = self._db_conn().execute(
                f"SELECT * FROM members{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
            data: List[Dict[str, Any]] = [dict(row) for row in rows]
        total_pages: int = (total + page_size - 1) // page_size if total else 0
        self._send_json(200, {"data": data, "page": page, "page_size": page_size, "total": total, "total_pages": total_pages})

    def _get_member(self, segment: str) -> None:
        member_id: Optional[int] = self._parse_id(segment)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            payload: Dict[str, Any] = dict(row)
        self._send_json(200, payload)

    def _create_member(self) -> None:
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        try:
            cleaned: Dict[str, Any] = validate_member_payload(data, partial=False)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        with self._db_lock():
            existing: Any = self._db_conn().execute("SELECT id FROM members WHERE email = ?", (cleaned.get("email"),)).fetchone()
            if existing is not None:
                self._send_error(409, "Email already exists")
                return
            cursor: Any = self._db_conn().execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (cleaned.get("name"), cleaned.get("email"), cleaned.get("phone")),
            )
            self._db_conn().commit()
            row: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
            payload: Dict[str, Any] = dict(row) if row is not None else {}
        self._send_json(201, payload)

    def _update_member(self, segment: str) -> None:
        member_id: Optional[int] = self._parse_id(segment)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        try:
            cleaned: Dict[str, Any] = validate_member_payload(data, partial=True)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        with self._db_lock():
            existing: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if existing is None:
                self._send_error(404, "Member not found")
                return
            if "email" in cleaned:
                duplicate: Any = self._db_conn().execute("SELECT id FROM members WHERE email = ? AND id != ?", (cleaned["email"], member_id)).fetchone()
                if duplicate is not None:
                    self._send_error(409, "Email already exists")
                    return
            set_clause: str = ", ".join(f"{key} = ?" for key in cleaned.keys())
            params: List[Any] = list(cleaned.values()) + [member_id]
            self._db_conn().execute(f"UPDATE members SET {set_clause} WHERE id = ?", tuple(params))
            self._db_conn().commit()
            row: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            payload: Dict[str, Any] = dict(row) if row is not None else {}
        self._send_json(200, payload)

    def _delete_member(self, segment: str) -> None:
        member_id: Optional[int] = self._parse_id(segment)
        if member_id is None:
            self._send_error(400, "Invalid member id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            count_row: Any = self._db_conn().execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)).fetchone()
            if int(count_row[0]) > 0:
                self._send_error(409, "Member has open loans and cannot be deleted")
                return
            self._db_conn().execute("DELETE FROM members WHERE id = ?", (member_id,))
            self._db_conn().commit()
        self._send_no_content()

    def _list_loans(self, query: Dict[str, List[str]]) -> None:
        try:
            page, page_size = parse_pagination(query)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        clauses: List[str] = []
        params: List[Any] = []
        if "member_id" in query:
            try:
                member_filter: int = int(query["member_id"][0])
            except ValueError:
                self._send_error(400, "member_id must be an integer")
                return
            if member_filter <= 0:
                self._send_error(400, "member_id must be positive")
                return
            clauses.append("member_id = ?")
            params.append(member_filter)
        if "book_id" in query:
            try:
                book_filter: int = int(query["book_id"][0])
            except ValueError:
                self._send_error(400, "book_id must be an integer")
                return
            if book_filter <= 0:
                self._send_error(400, "book_id must be positive")
                return
            clauses.append("book_id = ?")
            params.append(book_filter)
        if "status" in query:
            status_filter: str = query["status"][0]
            if status_filter not in ("open", "returned"):
                self._send_error(400, "status must be 'open' or 'returned'")
                return
            clauses.append("status = ?")
            params.append(status_filter)
        where_sql: str = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db_lock():
            count_row: Any = self._db_conn().execute(f"SELECT COUNT(*) FROM loans{where_sql}", tuple(params)).fetchone()
            total: int = int(count_row[0])
            offset: int = (page - 1) * page_size
            rows: List[Any] = self._db_conn().execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id ASC LIMIT ? OFFSET ?",
                tuple(params + [page_size, offset]),
            ).fetchall()
            data: List[Dict[str, Any]] = [dict(row) for row in rows]
        total_pages: int = (total + page_size - 1) // page_size if total else 0
        self._send_json(200, {"data": data, "page": page, "page_size": page_size, "total": total, "total_pages": total_pages})

    def _get_loan(self, segment: str) -> None:
        loan_id: Optional[int] = self._parse_id(segment)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            payload: Dict[str, Any] = dict(row)
        self._send_json(200, payload)

    def _borrow_loan(self) -> None:
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        book_id: Any = data.get("book_id")
        member_id: Any = data.get("member_id")
        if not is_valid_positive_int(book_id) or not is_valid_positive_int(member_id):
            self._send_error(400, "book_id and member_id are required and must be positive integers")
            return
        try:
            loan_date_obj: datetime.date = parse_date(data["loan_date"]) if "loan_date" in data else datetime.date.today()
            if "due_date" in data:
                due_date_obj: datetime.date = parse_date(data["due_date"])
            else:
                due_date_obj = loan_date_obj + datetime.timedelta(days=LOAN_PERIOD_DAYS)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        if due_date_obj < loan_date_obj:
            self._send_error(400, "due_date must not be before loan_date")
            return
        loan_date_str: str = format_date(loan_date_obj)
        due_date_str: str = format_date(due_date_obj)
        with self._db_lock():
            book_row: Any = self._db_conn().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book_row is None:
                self._send_error(404, "Book not found")
                return
            member_row: Any = self._db_conn().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member_row is None:
                self._send_error(404, "Member not found")
                return
            count_row: Any = self._db_conn().execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)).fetchone()
            if int(count_row[0]) >= MAX_OPEN_LOANS:
                self._send_error(409, "Member has reached the limit of 3 open loans")
                return
            existing_loan: Any = self._db_conn().execute("SELECT id FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)).fetchone()
            if existing_loan is not None:
                self._send_error(409, "Book is already borrowed")
                return
            cursor: Any = self._db_conn().execute(
                "INSERT INTO loans (book_id, member_id, loan_date, due_date, returned_date, status) VALUES (?, ?, ?, ?, NULL, 'open')",
                (book_id, member_id, loan_date_str, due_date_str),
            )
            self._db_conn().commit()
            row: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)).fetchone()
            payload: Dict[str, Any] = dict(row) if row is not None else {}
        self._send_json(201, payload)

    def _update_loan(self, segment: str) -> None:
        loan_id: Optional[int] = self._parse_id(segment)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        data, error = self._read_json()
        if error is not None or data is None:
            self._send_error(400, error or "Invalid JSON body")
            return
        try:
            cleaned: Dict[str, Any] = validate_loan_update_payload(data)
        except ValueError as exc:
            self._send_error(400, str(exc))
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["status"] == "returned":
                self._send_error(409, "Cannot update a returned loan")
                return
            effective_loan: str = cleaned.get("loan_date", row["loan_date"])
            effective_due: str = cleaned.get("due_date", row["due_date"])
            try:
                if parse_date(effective_due) < parse_date(effective_loan):
                    self._send_error(400, "due_date must not be before loan_date")
                    return
            except ValueError:
                self._send_error(400, "Invalid date")
                return
            set_clause: str = ", ".join(f"{key} = ?" for key in cleaned.keys())
            params: List[Any] = list(cleaned.values()) + [loan_id]
            self._db_conn().execute(f"UPDATE loans SET {set_clause} WHERE id = ?", tuple(params))
            self._db_conn().commit()
            updated: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            payload: Dict[str, Any] = dict(updated) if updated is not None else {}
        self._send_json(200, payload)

    def _delete_loan(self, segment: str) -> None:
        loan_id: Optional[int] = self._parse_id(segment)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            self._db_conn().execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self._db_conn().commit()
        self._send_no_content()

    def _return_loan(self, segment: str) -> None:
        loan_id: Optional[int] = self._parse_id(segment)
        if loan_id is None:
            self._send_error(400, "Invalid loan id")
            return
        data, error = self._read_json()
        if error is not None:
            self._send_error(400, error)
            return
        returned_date_str: str = today_str()
        if data and "returned_date" in data:
            try:
                returned_date_str = format_date(parse_date(data["returned_date"]))
            except ValueError as exc:
                self._send_error(400, str(exc))
                return
        with self._db_lock():
            row: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["status"] == "returned":
                self._send_error(409, "Loan already returned")
                return
            try:
                if parse_date(returned_date_str) < parse_date(row["loan_date"]):
                    self._send_error(400, "returned_date must not be before loan_date")
                    return
            except ValueError:
                self._send_error(400, "Invalid date")
                return
            self._db_conn().execute("UPDATE loans SET status = 'returned', returned_date = ? WHERE id = ?", (returned_date_str, loan_id))
            self._db_conn().commit()
            updated: Any = self._db_conn().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            payload: Dict[str, Any] = dict(updated) if updated is not None else {}
        self._send_json(200, payload)


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = ":memory:") -> http.server.ThreadingHTTPServer:
    conn: sqlite3.Connection = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    server: http.server.ThreadingHTTPServer = http.server.ThreadingHTTPServer((host, port), LibraryRequestHandler)
    setattr(server, "db_conn", conn)
    setattr(server, "db_lock", threading.Lock())
    server.daemon_threads = True
    return server


class LibraryAPITestCase(unittest.TestCase):
    server: http.server.ThreadingHTTPServer
    host: str
    port: int
    thread: threading.Thread

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server("127.0.0.1", 0)
        cls.host = str(cls.server.server_address[0])
        cls.port = int(cls.server.server_address[1])
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self) -> None:
        conn: sqlite3.Connection = getattr(self.server, "db_conn")
        lock: threading.Lock = getattr(self.server, "db_lock")
        with lock:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM members")
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('books', 'members', 'loans')")
            conn.commit()

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None, raw: Optional[str] = None) -> Tuple[int, Any]:
        conn: http.client.HTTPConnection = http.client.HTTPConnection(self.host, self.port, timeout=5)
        headers: Dict[str, str] = {}
        body: Optional[str] = None
        if raw is not None:
            body = raw
            headers["Content-Type"] = "application/json"
        elif data is not None:
            body = json.dumps(data)
            headers["Content-Type"] = "application/json"
        try:
            conn.request(method, path, body=body, headers=headers)
            response: http.client.HTTPResponse = conn.getresponse()
            raw_body: bytes = response.read()
            status: int = response.status
        finally:
            conn.close()
        if not raw_body:
            return status, None
        try:
            return status, json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            return status, raw_body.decode("utf-8", errors="replace")

    def create_book(self, title: str = "The Hobbit", author: str = "J. R. R. Tolkien", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"title": title, "author": author}
        payload.update(kwargs)
        status, body = self._request("POST", "/books", data=payload)
        self.assertEqual(status, 201, msg=f"create_book failed: {body}")
        assert isinstance(body, dict)
        return body

    def create_member(self, name: str = "Alice Smith", email: str = "alice@example.com", **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"name": name, "email": email}
        payload.update(kwargs)
        status, body = self._request("POST", "/members", data=payload)
        self.assertEqual(status, 201, msg=f"create_member failed: {body}")
        assert isinstance(body, dict)
        return body

    def create_loan(self, book_id: int, member_id: int, **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"book_id": book_id, "member_id": member_id}
        payload.update(kwargs)
        status, body = self._request("POST", "/loans", data=payload)
        self.assertEqual(status, 201, msg=f"create_loan failed: {body}")
        assert isinstance(body, dict)
        return body

    def test_create_book(self) -> None:
        status, body = self._request("POST", "/books", data={"title": "Dune", "author": "Frank Herbert", "isbn": "9780441172725", "published_year": 1965, "genre": "Science Fiction"})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertEqual(body["isbn"], "9780441172725")
        self.assertEqual(body["published_year"], 1965)
        self.assertIn("id", body)

    def test_create_book_validation(self) -> None:
        status, body = self._request("POST", "/books", data={"author": "Someone"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, body = self._request("POST", "/books", data={"title": "", "author": "Someone"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", data={"title": "T", "author": "A", "published_year": "1965"})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", data={"title": "T", "author": "A", "published_year": 3000})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", data={})
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books")
        self.assertEqual(status, 400)
        status, body = self._request("POST", "/books", raw="{invalid json")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_get_book(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status, body = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], book["id"])
        self.assertEqual(body["title"], "The Hobbit")

    def test_get_book_not_found(self) -> None:
        status, body = self._request("GET", "/books/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, body = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)

    def test_list_books_pagination(self) -> None:
        self.create_book(title="Book 1", author="Author 1")
        self.create_book(title="Book 2", author="Author 2")
        self.create_book(title="Book 3", author="Author 3")
        status, body = self._request("GET", "/books?page=1&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["data"]), 2)
        self.assertEqual(body["total"], 3)
        self.assertEqual(body["total_pages"], 2)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["page_size"], 2)
        status, body = self._request("GET", "/books?page=2&page_size=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["data"]), 1)
        status, body = self._request("GET", "/books")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["data"]), 3)

    def test_list_books_invalid_pagination(self) -> None:
        status, _body = self._request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, _body = self._request("GET", "/books?page_size=0")
        self.assertEqual(status, 400)
        status, _body = self._request("GET", "/books?page_size=abc")
        self.assertEqual(status, 400)
        status, _body = self._request("GET", "/books?page_size=101")
        self.assertEqual(status, 400)

    def test_search_books(self) -> None:
        self.create_book(title="Python in Practice", author="Alice")
        self.create_book(title="Cooking Basics", author="Bob")
        self.create_book(title="Advanced Python", author="Carol")
        status, body = self._request("GET", "/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)
        status, body = self._request("GET", "/books?q=Alice")
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["data"][0]["author"], "Alice")
        status, body = self._request("GET", "/books?author=Bob")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/books?title=Cooking")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/books?search=Carol")
        self.assertEqual(body["total"], 1)
        status, body = self._request("GET", "/books?q=NoSuchTitle")
        self.assertEqual(body["total"], 0)

    def test_update_book_put(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status, body = self._request("PUT", f"/books/{book['id']}", data={"title": "The Hobbit, Updated", "author": "J. R. R. Tolkien"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Hobbit, Updated")
        status, body = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(body["title"], "The Hobbit, Updated")

    def test_update_book_not_found_and_validation(self) -> None:
        status, _body = self._request("PUT", "/books/999", data={"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        book: Dict[str, Any] = self.create_book()
        status, _body = self._request("PUT", f"/books/{book['id']}", data={"title": ""})
        self.assertEqual(status, 400)
        status, _body = self._request("PUT", f"/books/{book['id']}", data={"published_year": "bad"})
        self.assertEqual(status, 400)

    def test_patch_book(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status, body = self._request("PATCH", f"/books/{book['id']}", data={"genre": "Fantasy"})
        self.assertEqual(status, 200)
        self.assertEqual(body["genre"], "Fantasy")

    def test_delete_book(self) -> None:
        book: Dict[str, Any] = self.create_book()
        status, _body = self._request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _body = self._request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status, _body = self._request("DELETE", "/books/999")
        self.assertEqual(status, 404)

    def test_create_member(self) -> None:
        status, body = self._request("POST", "/members", data={"name": "Bob", "email": "bob@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Bob")
        self.assertEqual(body["email"], "bob@example.com")

    def test_create_member_validation_and_duplicate(self) -> None:
        status, _body = self._request("POST", "/members", data={"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, _body = self._request("POST", "/members", data={"name": "X", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _body = self._request("POST", "/members", data={"name": "", "email": "x@example.com"})
        self.assertEqual(status, 400)
        self.create_member()
        status, body = self._request("POST", "/members", data={"name": "Other", "email": "alice@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", body)
        status, _body = self._request("POST", "/members", raw="not json")
        self.assertEqual(status, 400)

    def test_get_member(self) -> None:
        member: Dict[str, Any] = self.create_member()
        status, body = self._request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "alice@example.com")
        status, _body = self._request("GET", "/members/999")
        self.assertEqual(status, 404)
        status, _body = self._request("GET", "/members/xyz")
        self.assertEqual(status, 400)

    def test_list_members_pagination_and_search(self) -> None:
        self.create_member(name="Alice", email="alice@example.com")
        self.create_member(name="Bob", email="bob@example.com")
        self.create_member(name="Carol", email="