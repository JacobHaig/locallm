import json
import re
import sqlite3
import threading
import socket
import time
import unittest
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from typing import Any, Dict, List, Optional, Tuple


DB_LOCK = threading.Lock()

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT UNIQUE,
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
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                status TEXT NOT NULL DEFAULT 'borrowed'
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class LibraryHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    # ---------- helpers ----------
    def get_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.server.db_path)  # type: ignore[attr-defined]
        conn.row_factory = sqlite3.Row
        return conn

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str, detail: Optional[str] = None) -> None:
        payload: Dict[str, Any] = {"error": message}
        if detail is not None:
            payload["detail"] = detail
        self.send_json(status, payload)

    def read_json_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[int, str]]]:
        length = self.headers.get("Content-Length")
        if length is None:
            return None, (400, "Missing Content-Length header")
        try:
            size = int(length)
        except ValueError:
            return None, (400, "Invalid Content-Length header")
        raw = self.rfile.read(size) if size > 0 else b""
        if not raw:
            return None, (400, "Empty request body")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None, (400, "Invalid JSON")
        if not isinstance(data, dict):
            return None, (400, "JSON body must be an object")
        return data, None

    def parse_paging(self, query: Dict[str, List[str]]) -> Tuple[Optional[Tuple[int, int]], Optional[Tuple[int, str]]]:
        page_str = query.get("page", ["1"])[0]
        limit_str = query.get("limit", ["10"])[0]
        try:
            page = int(page_str)
            limit = int(limit_str)
        except ValueError:
            return None, (400, "page and limit must be integers")
        if page < 1:
            return None, (400, "page must be >= 1")
        if limit < 1 or limit > 100:
            return None, (400, "limit must be between 1 and 100")
        return (page, limit), None

    def book_from_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "isbn": row["isbn"],
            "published_year": row["published_year"],
            "genre": row["genre"],
        }

    def member_from_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
        }

    def loan_from_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "member_id": row["member_id"],
            "borrowed_at": row["borrowed_at"],
            "due_date": row["due_date"],
            "returned_at": row["returned_at"],
            "status": row["status"],
        }

    def validate_book_payload(self, data: Dict[str, Any], partial: bool = False) -> Optional[str]:
        if not partial or "title" in data:
            title = data.get("title")
            if not isinstance(title, str) or not title.strip():
                return "title must be a non-empty string"
        if not partial or "author" in data:
            author = data.get("author")
            if not isinstance(author, str) or not author.strip():
                return "author must be a non-empty string"
        if "isbn" in data and data["isbn"] is not None:
            if not isinstance(data["isbn"], str) or not data["isbn"].strip():
                return "isbn must be a non-empty string"
        if "published_year" in data and data["published_year"] is not None:
            if not is_int(data["published_year"]):
                return "published_year must be an integer"
            if data["published_year"] < 0 or data["published_year"] > 9999:
                return "published_year must be between 0 and 9999"
        if "genre" in data and data["genre"] is not None:
            if not isinstance(data["genre"], str):
                return "genre must be a string"
        return None

    def validate_member_payload(self, data: Dict[str, Any], partial: bool = False) -> Optional[str]:
        if not partial or "name" in data:
            name = data.get("name")
            if not isinstance(name, str) or not name.strip():
                return "name must be a non-empty string"
        if not partial or "email" in data:
            email = data.get("email")
            if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
                return "email must be a valid email address"
        if "phone" in data and data["phone"] is not None:
            if not isinstance(data["phone"], str):
                return "phone must be a string"
        return None

    # ---------- routing ----------
    def route(self) -> Tuple[str, Optional[int], Optional[str]]:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        query = parse_qs(parsed.query)
        if parts == ["books"]:
            return ("books", None, None)
        if len(parts) == 2 and parts[0] == "books":
            try:
                return ("book", int(parts[1]), None)
            except ValueError:
                return ("unknown", None, None)
        if parts == ["members"]:
            return ("members", None, None)
        if len(parts) == 2 and parts[0] == "members":
            try:
                return ("member", int(parts[1]), None)
            except ValueError:
                return ("unknown", None, None)
        if parts == ["loans"]:
            return ("loans", None, None)
        if len(parts) == 2 and parts[0] == "loans":
            try:
                return ("loan", int(parts[1]), None)
            except ValueError:
                return ("unknown", None, None)
        if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            try:
                return ("loan_return", int(parts[1]), None)
            except ValueError:
                return ("unknown", None, None)
        return ("unknown", None, None)

    # ---------- GET ----------
    def do_GET(self) -> None:
        kind, ident, _ = self.route()
        query = parse_qs(urlparse(self.path).query)
        if kind == "books":
            self.list_books(query)
        elif kind == "book":
            self.get_book(ident)
        elif kind == "members":
            self.list_members(query)
        elif kind == "member":
            self.get_member(ident)
        elif kind == "loans":
            self.list_loans(query)
        elif kind == "loan":
            self.get_loan(ident)
        else:
            self.send_error_json(404, "Not found")

    def list_books(self, query: Dict[str, List[str]]) -> None:
        paging = self.parse_paging(query)
        if paging[1] is not None:
            self.send_error_json(paging[1][0], paging[1][1])
            return
        page, limit = paging[0]  # type: ignore[operator]
        q_term = query.get("q", [None])[0] or query.get("search", [None])[0]
        title_term = query.get("title", [None])[0]
        author_term = query.get("author", [None])[0]
        conditions: List[str] = []
        params: List[Any] = []
        if q_term:
            conditions.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{q_term}%", f"%{q_term}%"])
        if title_term:
            conditions.append("title LIKE ?")
            params.append(f"%{title_term}%")
        if author_term:
            conditions.append("author LIKE ?")
            params.append(f"%{author_term}%")
        where = ""
        if conditions:
            where = "WHERE " + " AND ".join(conditions)
        conn = self.get_db()
        try:
            total = conn.execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
        finally:
            conn.close()
        items = [self.book_from_row(r) for r in rows]
        self.send_json(200, {
            "items": items,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit if limit else 0,
        })

    def get_book(self, book_id: Optional[int]) -> None:
        conn = self.get_db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            self.send_error_json(404, "Book not found")
        else:
            self.send_json(200, self.book_from_row(row))

    def list_members(self, query: Dict[str, List[str]]) -> None:
        paging = self.parse_paging(query)
        if paging[1] is not None:
            self.send_error_json(paging[1][0], paging[1][1])
            return
        page, limit = paging[0]  # type: ignore[operator]
        q_term = query.get("q", [None])[0] or query.get("search", [None])[0]
        conditions: List[str] = []
        params: List[Any] = []
        if q_term:
            conditions.append("(name LIKE ? OR email LIKE ?)")
            params.extend([f"%{q_term}%", f"%{q_term}%"])
        where = ""
        if conditions:
            where = "WHERE " + " AND ".join(conditions)
        conn = self.get_db()
        try:
            total = conn.execute(f"SELECT COUNT(*) FROM members {where}", params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM members {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
        finally:
            conn.close()
        items = [self.member_from_row(r) for r in rows]
        self.send_json(200, {
            "items": items,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit if limit else 0,
        })

    def get_member(self, member_id: Optional[int]) -> None:
        conn = self.get_db()
        try:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            self.send_error_json(404, "Member not found")
        else:
            self.send_json(200, self.member_from_row(row))

    def list_loans(self, query: Dict[str, List[str]]) -> None:
        paging = self.parse_paging(query)
        if paging[1] is not None:
            self.send_error_json(paging[1][0], paging[1][1])
            return
        page, limit = paging[0]  # type: ignore[operator]
        conditions: List[str] = []
        params: List[Any] = []
        if query.get("member_id"):
            try:
                mid = int(query["member_id"][0])
            except ValueError:
                self.send_error_json(400, "member_id must be an integer")
                return
            conditions.append("member_id = ?")
            params.append(mid)
        if query.get("book_id"):
            try:
                bid = int(query["book_id"][0])
            except ValueError:
                self.send_error_json(400, "book_id must be an integer")
                return
            conditions.append("book_id = ?")
            params.append(bid)
        if query.get("status"):
            st = query["status"][0]
            if st not in ("borrowed", "returned"):
                self.send_error_json(400, "status must be 'borrowed' or 'returned'")
                return
            conditions.append("status = ?")
            params.append(st)
        where = ""
        if conditions:
            where = "WHERE " + " AND ".join(conditions)
        conn = self.get_db()
        try:
            total = conn.execute(f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
                params + [limit, (page - 1) * limit],
            ).fetchall()
        finally:
            conn.close()
        items = [self.loan_from_row(r) for r in rows]
        self.send_json(200, {
            "items": items,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit if limit else 0,
        })

    def get_loan(self, loan_id: Optional[int]) -> None:
        conn = self.get_db()
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            self.send_error_json(404, "Loan not found")
        else:
            self.send_json(200, self.loan_from_row(row))

    # ---------- POST ----------
    def do_POST(self) -> None:
        kind, ident, _ = self.route()
        if kind == "books":
            self.create_book()
        elif kind == "members":
            self.create_member()
        elif kind == "loans":
            self.create_loan()
        elif kind == "loan_return":
            self.return_loan(ident)
        else:
            self.send_error_json(404, "Not found")

    def create_book(self) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        validation = self.validate_book_payload(data)
        if validation:
            self.send_error_json(400, validation)
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                if data.get("isbn") is not None:
                    exists = conn.execute("SELECT 1 FROM books WHERE isbn = ?", (data["isbn"],)).fetchone()
                    if exists:
                        self.send_error_json(409, "ISBN already exists")
                        conn.close()
                        return
                cur = conn.execute(
                    "INSERT INTO books (title, author, isbn, published_year, genre) VALUES (?, ?, ?, ?, ?)",
                    (data["title"].strip(), data["author"].strip(),
                     data.get("isbn"), data.get("published_year"), data.get("genre")),
                )
                conn.commit()
                new_id = cur.lastrowid
                row = conn.execute("SELECT * FROM books WHERE id = ?", (new_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(201, self.book_from_row(row))

    def create_member(self) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        validation = self.validate_member_payload(data)
        if validation:
            self.send_error_json(400, validation)
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                exists = conn.execute("SELECT 1 FROM members WHERE email = ?", (data["email"].strip(),)).fetchone()
                if exists:
                    self.send_error_json(409, "Email already exists")
                    conn.close()
                    return
                cur = conn.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (data["name"].strip(), data["email"].strip(), data.get("phone")),
                )
                conn.commit()
                new_id = cur.lastrowid
                row = conn.execute("SELECT * FROM members WHERE id = ?", (new_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(201, self.member_from_row(row))

    def create_loan(self) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        if not is_int(data.get("book_id")):
            self.send_error_json(400, "book_id must be an integer")
            return
        if not is_int(data.get("member_id")):
            self.send_error_json(400, "member_id must be an integer")
            return
        borrowed: date = date.today()
        if "borrowed_at" in data:
            parsed = parse_date(data["borrowed_at"])
            if parsed is None:
                self.send_error_json(400, "borrowed_at must be a valid date (YYYY-MM-DD)")
                return
            borrowed = parsed
        due: date = borrowed + timedelta(days=14)
        if "due_date" in data:
            parsed = parse_date(data["due_date"])
            if parsed is None:
                self.send_error_json(400, "due_date must be a valid date (YYYY-MM-DD)")
                return
            due = parsed
        if due <= borrowed:
            self.send_error_json(400, "due_date must be after borrowed_at")
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                book = conn.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
                if book is None:
                    self.send_error_json(404, "Book not found")
                    conn.close()
                    return
                member = conn.execute("SELECT * FROM members WHERE id = ?", (data["member_id"],)).fetchone()
                if member is None:
                    self.send_error_json(404, "Member not found")
                    conn.close()
                    return
                active_book = conn.execute(
                    "SELECT 1 FROM loans WHERE book_id = ? AND status = 'borrowed'", (data["book_id"],)
                ).fetchone()
                if active_book:
                    self.send_error_json(409, "Book already borrowed")
                    conn.close()
                    return
                count = conn.execute(
                    "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'borrowed'",
                    (data["member_id"],),
                ).fetchone()[0]
                if count >= 3:
                    self.send_error_json(409, "Member already has 3 open loans")
                    conn.close()
                    return
                cur = conn.execute(
                    "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at, status) VALUES (?, ?, ?, ?, NULL, 'borrowed')",
                    (data["book_id"], data["member_id"], borrowed.isoformat(), due.isoformat()),
                )
                conn.commit()
                new_id = cur.lastrowid
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (new_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(201, self.loan_from_row(row))

    def return_loan(self, loan_id: Optional[int]) -> None:
        # Body is optional; ignore it if present.
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Loan not found")
                    conn.close()
                    return
                if row["status"] == "returned":
                    self.send_error_json(409, "Loan already returned")
                    conn.close()
                    return
                conn.execute(
                    "UPDATE loans SET status = 'returned', returned_at = ? WHERE id = ?",
                    (date.today().isoformat(), loan_id),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(200, self.loan_from_row(updated))

    # ---------- PUT / PATCH ----------
    def do_PUT(self) -> None:
        self.update_handler(full=True)

    def do_PATCH(self) -> None:
        self.update_handler(full=False)

    def update_handler(self, full: bool) -> None:
        kind, ident, _ = self.route()
        if kind == "book":
            self.update_book(ident, full)
        elif kind == "member":
            self.update_member(ident, full)
        elif kind == "loan":
            self.update_loan(ident)
        else:
            self.send_error_json(404, "Not found")

    def update_book(self, book_id: Optional[int], full: bool) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        if not full and not data:
            self.send_error_json(400, "At least one field must be provided")
            return
        validation = self.validate_book_payload(data, partial=not full)
        if validation:
            self.send_error_json(400, validation)
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Book not found")
                    conn.close()
                    return
                if "isbn" in data and data["isbn"] is not None:
                    dup = conn.execute(
                        "SELECT 1 FROM books WHERE isbn = ? AND id != ?", (data["isbn"], book_id)
                    ).fetchone()
                    if dup:
                        self.send_error_json(409, "ISBN already exists")
                        conn.close()
                        return
                title = data.get("title", row["title"])
                author = data.get("author", row["author"])
                isbn = data.get("isbn", row["isbn"]) if "isbn" in data else row["isbn"]
                year = data.get("published_year", row["published_year"]) if "published_year" in data else row["published_year"]
                genre = data.get("genre", row["genre"]) if "genre" in data else row["genre"]
                conn.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ?, genre = ? WHERE id = ?",
                    (str(title).strip(), str(author).strip(), isbn, year, genre, book_id),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(200, self.book_from_row(updated))

    def update_member(self, member_id: Optional[int], full: bool) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        if not full and not data:
            self.send_error_json(400, "At least one field must be provided")
            return
        validation = self.validate_member_payload(data, partial=not full)
        if validation:
            self.send_error_json(400, validation)
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Member not found")
                    conn.close()
                    return
                if "email" in data:
                    dup = conn.execute(
                        "SELECT 1 FROM members WHERE email = ? AND id != ?",
                        (data["email"].strip(), member_id),
                    ).fetchone()
                    if dup:
                        self.send_error_json(409, "Email already exists")
                        conn.close()
                        return
                name = data.get("name", row["name"])
                email = data.get("email", row["email"])
                phone = data.get("phone", row["phone"]) if "phone" in data else row["phone"]
                conn.execute(
                    "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                    (str(name).strip(), str(email).strip(), phone, member_id),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(200, self.member_from_row(updated))

    def update_loan(self, loan_id: Optional[int]) -> None:
        data, err = self.read_json_body()
        if err:
            self.send_error_json(err[0], err[1])
            return
        assert data is not None
        if not data:
            self.send_error_json(400, "At least one field must be provided")
            return
        if "book_id" in data and not is_int(data["book_id"]):
            self.send_error_json(400, "book_id must be an integer")
            return
        if "member_id" in data and not is_int(data["member_id"]):
            self.send_error_json(400, "member_id must be an integer")
            return
        if "borrowed_at" in data and parse_date(data["borrowed_at"]) is None:
            self.send_error_json(400, "borrowed_at must be a valid date (YYYY-MM-DD)")
            return
        if "due_date" in data and parse_date(data["due_date"]) is None:
            self.send_error_json(400, "due_date must be a valid date (YYYY-MM-DD)")
            return
        if "status" in data and data["status"] not in ("borrowed", "returned"):
            self.send_error_json(400, "status must be 'borrowed' or 'returned'")
            return
        if "returned_at" in data and data["returned_at"] is not None and parse_date(data["returned_at"]) is None:
            self.send_error_json(400, "returned_at must be a valid date (YYYY-MM-DD)")
            return
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Loan not found")
                    conn.close()
                    return
                if "book_id" in data:
                    if conn.execute("SELECT 1 FROM books WHERE id = ?", (data["book_id"],)).fetchone() is None:
                        self.send_error_json(404, "Book not found")
                        conn.close()
                        return
                if "member_id" in data:
                    if conn.execute("SELECT 1 FROM members WHERE id = ?", (data["member_id"],)).fetchone() is None:
                        self.send_error_json(404, "Member not found")
                        conn.close()
                        return
                borrowed = data.get("borrowed_at", row["borrowed_at"])
                due = data.get("due_date", row["due_date"])
                if parse_date(borrowed) is None or parse_date(due) is None or parse_date(due) <= parse_date(borrowed):
                    self.send_error_json(400, "due_date must be after borrowed_at")
                    conn.close()
                    return
                conn.execute(
                    "UPDATE loans SET book_id = ?, member_id = ?, borrowed_at = ?, due_date = ?, returned_at = ?, status = ? WHERE id = ?",
                    (
                        data.get("book_id", row["book_id"]),
                        data.get("member_id", row["member_id"]),
                        borrowed,
                        due,
                        data.get("returned_at", row["returned_at"]),
                        data.get("status", row["status"]),
                        loan_id,
                    ),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            finally:
                conn.close()
        self.send_json(200, self.loan_from_row(updated))

    # ---------- DELETE ----------
    def do_DELETE(self) -> None:
        kind, ident, _ = self.route()
        if kind == "book":
            self.delete_book(ident)
        elif kind == "member":
            self.delete_member(ident)
        elif kind == "loan":
            self.delete_loan(ident)
        else:
            self.send_error_json(404, "Not found")

    def delete_book(self, book_id: Optional[int]) -> None:
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Book not found")
                    conn.close()
                    return
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
            finally:
                conn.close()
        self.send_response(204)
        self.end_headers()

    def delete_member(self, member_id: Optional[int]) -> None:
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Member not found")
                    conn.close()
                    return
                conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
                conn.commit()
            finally:
                conn.close()
        self.send_response(204)
        self.end_headers()

    def delete_loan(self, loan_id: Optional[int]) -> None:
        with DB_LOCK:
            conn = self.get_db()
            try:
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if row is None:
                    self.send_error_json(404, "Loan not found")
                    conn.close()
                    return
                conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
                conn.commit()
            finally:
                conn.close()
        self.send_response(204)
        self.end_headers()


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db(db_path)
    server = ThreadingHTTPServer((host, port), LibraryHandler)  # type: ignore[arg-type]
    server.db_path = db_path  # type: ignore[attr-defined]
    return server


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class ApiTestCase(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    port: int

    @classmethod
    def setUpClass(cls) -> None:
        import os, tempfile
        cls.db_path = os.path.join(tempfile.mkdtemp(), "test.db")
        cls.port = free_port()
        cls.server = create_server(cls.db_path, "127.0.0.1", cls.port)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        for _ in range(50):
            try:
                import http.client
                conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=2)
                conn.request("GET", "/books")
                conn.getresponse().read()
                conn.close()
                break
            except Exception:
                time.sleep(0.05)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, raw: Optional[str] = None) -> Tuple[int, Any]:
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers: Dict[str, str] = {}
        payload: Optional[str] = None
        if raw is not None:
            payload = raw
            headers["Content-Type"] = "application/json"
        elif body is not None:
            payload = json.dumps(body)
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        raw_body = resp.read().decode("utf-8")
        conn.close()
        if not raw_body:
            return resp.status, None
        try:
            return resp.status, json.loads(raw_body)
        except json.JSONDecodeError:
            return resp.status, raw_body

    # Books
    def test_books_create_and_get(self) -> None:
        status, data = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "isbn": "111", "published_year": 2020, "genre": "Tech"})
        self.assertEqual(status, 201)
        self.assertEqual(data["title"], "Python Basics")
        book_id = data["id"]
        status, data = self.request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["author"], "Alice")

    def test_books_validation_and_duplicate(self) -> None:
        status, data = self.request("POST", "/books", {"author": "Bob"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, data = self.request("POST", "/books", {"title": "", "author": "Bob"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", raw="{invalid")
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", {"title": "Dup", "author": "X", "isbn": "111"})
        self.assertEqual(status, 409)

    def test_books_list_paging_and_search(self) -> None:
        for i in range(3):
            self.request("POST", "/books", {"title": f"SearchBook {i}", "author": "SearchAuthor", "isbn": f"search-{i}"})
        status, data = self.request("GET", "/books?page=1&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["limit"], 2)
        status, data = self.request("GET", "/books?q=SearchBook")
        self.assertEqual(status, 200)
        self.assertTrue(all("SearchBook" in item["title"] for item in data["items"]))
        status, data = self.request("GET", "/books?author=SearchAuthor")
        self.assertEqual(status, 200)
        self.assertTrue(all(item["author"] == "SearchAuthor" for item in data["items"]))
        status, data = self.request("GET", "/books?title=SearchBook%201")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        status, data = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, data = self.request("GET", "/books?limit=101")
        self.assertEqual(status, 400)

    def test_books_update_delete_404(self) -> None:
        _, created = self.request("POST", "/books", {"title": "To Update", "author": "U", "isbn": "upd-1"})
        bid = created["id"]
        status, data = self.request("PUT", f"/books/{bid}", {"title": "Updated", "author": "U2"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated")
        status, data = self.request("PATCH", f"/books/{bid}", {"genre": "Fiction"})
        self.assertEqual(status, 200)
        self.assertEqual(data["genre"], "Fiction")
        status, _ = self.request("DELETE", f"/books/{bid}")
        self.assertEqual(status, 204)
        status, data = self.request("GET", f"/books/{bid}")
        self.assertEqual(status, 404)
        status, data = self.request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, data = self.request("PUT", "/books/999999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)

    # Members
    def test_members_create_get_list(self) -> None:
        status, data = self.request("POST", "/members", {"name": "Member One", "email": "one@example.com", "phone": "123"})
        self.assertEqual(status, 201)
        mid = data["id"]
        status, data = self.request("GET", f"/members/{mid}")
        self.assertEqual(status, 200)
        self.assertEqual(data["email"], "one@example.com")
        status, data = self.request("GET", "/members?page=1&limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 1)
        status, data = self.request("GET", "/members?q=Member%20One")
        self.assertTrue(all("Member One" in item["name"] for item in data["items"]))

    def test_members_validation_duplicate(self) -> None:
        status, data = self.request("POST", "/members", {"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/members", {"email": "x@example.com"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/members", {"name": "Dup", "email": "one@example.com"})
        self.assertEqual(status, 409)

    def test_members_update_delete(self) -> None:
        _, created = self.request("POST", "/members", {"name": "To Update M", "email": "update@example.com"})
        mid = created["id"]
        status, data = self.request("PUT", f"/members/{mid}", {"name": "Updated M", "email": "updated@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Updated M")
        status, data = self.request("PATCH", f"/members/{mid}", {"phone": "999"})
        self.assertEqual(status, 200)
        self.assertEqual(data["phone"], "999")
        status, _ = self.request("DELETE", f"/members/{mid}")
        self.assertEqual(status, 204)
        status, data = self.request("GET", f"/members/{mid}")
        self.assertEqual(status, 404)
        status, data = self.request("GET", "/members/999999")
        self.assertEqual(status, 404)

    # Loans
    def test_loans_borrow_and_return(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Loan Book", "author": "L", "isbn": "loan-1"})
        _, member = self.request("POST", "/members", {"name": "Loan Member", "email": "loan@example.com"})
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "2099-12-31"})
        self.assertEqual(status, 201)
        self.assertEqual(loan["status"], "borrowed")
        self.assertEqual(loan["due_date"], "2099-12-31")
        lid = loan["id"]
        status, data = self.request("GET", f"/loans/{lid}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", f"/loans?member_id={member['id']}&page=1&limit=10")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["total"], 1)
        status, data = self.request("POST", f"/loans/{lid}/return")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "returned")
        self.assertIsNotNone(data["returned_at"])
        status, data = self.request("POST", f"/loans/{lid}/return")
        self.assertEqual(status, 409)

    def test_loans_default_due_date(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Due Book", "author": "D", "isbn": "due-1"})
        _, member = self.request("POST", "/members", {"name": "Due Member", "email": "due@example.com"})
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(loan["due_date"], (date.fromisoformat(loan["borrowed_at"]) + timedelta(days=14)).isoformat())

    def test_loans_validation_and_not_found(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Valid Loan", "author": "V", "isbn": "valid-1"})
        _, member = self.request("POST", "/members", {"name": "Valid Member", "email": "valid@example.com"})
        status, data = self.request("POST", "/loans", {"book_id": "bad", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, data = self.request("POST", "/loans", {"book_id": book["id"], "member_id": 999999})
        self.assertEqual(status, 404)
        status, data = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"], "due_date": "2020-01-01", "borrowed_at": "2020-01-02"})
        self.assertEqual(status, 400)
        status, data = self.request("GET", "/loans/999999")
        self.assertEqual(status, 404)
        status, data = self.request("POST", "/loans/999999/return")
        self.assertEqual(status, 404)

    def test_loans_limit_three(self) -> None:
        _, member = self.request("POST", "/members", {"name": "Limit Member", "email": "limit@example.com"})
        books: List[int] = []
        for i in range(4):
            _, b = self.request("POST", "/books", {"title": f"Limit Book {i}", "author": "Lim", "isbn": f"limit-{i}"})
            books.append(b["id"])
        for bid in books[:3]:
            status, _ = self.request("POST", "/loans", {"book_id": bid, "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, data = self.request("POST", "/loans", {"book_id": books[3], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_loans_book_already_borrowed(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Already Book", "author": "A", "isbn": "already-1"})
        _, m1 = self.request("POST", "/members", {"name": "M1", "email": "m1@example.com"})
        _, m2 = self.request("POST", "/members", {"name": "M2", "email": "m2@example.com"})
        status, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": m1["id"]})
        self.assertEqual(status, 201)
        status, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_loans_update_delete(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Update Loan", "author": "U", "isbn": "ul-1"})
        _, member = self.request("POST", "/members", {"name": "Update Loan Member", "email": "ul@example.com"})
        _, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        lid = loan["id"]
        status, data = self.request("PUT", f"/loans/{lid}", {"due_date": "2099-01-01"})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], "2099-01-01")
        status, data = self.request("PUT", f"/loans/{lid}", {"status": "bad"})
        self.assertEqual(status, 400)
        status, _ = self.request("DELETE", f"/loans/{lid}")
        self.assertEqual(status, 204)
        status, data = self.request("GET", f"/loans/{lid}")
        self.assertEqual(status, 404)

    def test_unknown_route_and_method(self) -> None:
        status, data = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
