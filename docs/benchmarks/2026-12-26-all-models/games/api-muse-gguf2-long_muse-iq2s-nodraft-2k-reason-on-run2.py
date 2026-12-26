from __future__ import annotations

import json
import re
import socket
import sqlite3
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value.strip())
    except Exception:
        return None


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT,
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
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            FOREIGN KEY (book_id) REFERENCES books (id),
            FOREIGN KEY (member_id) REFERENCES members (id)
        )
        """
    )
    conn.commit()
    return conn


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def validate_pagination(query: dict[str, list[str]]) -> tuple[int, int] | tuple[None, str]:
    try:
        if "limit" in query and "offset" in query:
            limit = int(query["limit"][0])
            offset = int(query["offset"][0])
            if limit < 1 or limit > 100 or offset < 0:
                return None, "limit must be 1-100 and offset >= 0"
            page = offset // limit + 1
            per_page = limit
            return page, per_page
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["10"])[0])
        if page < 1 or per_page < 1 or per_page > 100:
            return None, "page must be >= 1 and per_page must be 1-100"
        return page, per_page
    except ValueError:
        return None, "page and per_page must be integers"


def paginate(items: list[dict[str, Any]], page: int, per_page: int) -> dict[str, Any]:
    total = len(items)
    start = (page - 1) * per_page
    end = start + per_page
    total_pages = (total + per_page - 1) // per_page if total else 0
    return {
        "items": items[start:end],
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
    }


def validate_book(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    if not partial:
        if "title" not in data or "author" not in data:
            return None, "title and author are required"
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return None, "title must be a non-empty string"
    if "author" in data:
        if not isinstance(data["author"], str) or not data["author"].strip():
            return None, "author must be a non-empty string"
    if "isbn" in data and data["isbn"] is not None:
        if not isinstance(data["isbn"], str) or not data["isbn"].strip():
            return None, "isbn must be a non-empty string"
    if "published_year" in data and data["published_year"] is not None:
        if not isinstance(data["published_year"], int) or isinstance(data["published_year"], bool):
            return None, "published_year must be an integer"
        if data["published_year"] < 0 or data["published_year"] > 9999:
            return None, "published_year must be between 0 and 9999"
    return data, None


def validate_member(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    if not partial:
        if "name" not in data or "email" not in data:
            return None, "name and email are required"
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return None, "name must be a non-empty string"
    if "email" in data:
        if not isinstance(data["email"], str) or not EMAIL_RE.match(data["email"].strip()):
            return None, "email must be a valid email address"
    if "phone" in data and data["phone"] is not None:
        if not isinstance(data["phone"], str) or not data["phone"].strip():
            return None, "phone must be a non-empty string"
    return data, None


class LibraryHandler(BaseHTTPRequestHandler):
    db: sqlite3.Connection
    lock: threading.Lock

    def log_message(self, format: str, *args: Any) -> None:  # type: ignore[override]
        pass

    def send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_json(self) -> tuple[dict[str, Any] | None, str | None]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return None, "Request body is required"
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "Request body must be a JSON object"
        return data, None

    def book_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        result = row_to_dict(row)
        with self.lock:
            open_count = self.db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (result["id"],),
            ).fetchone()["c"]
        result["available"] = open_count == 0
        return result

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        query = urllib.parse.parse_qs(parsed.query)

        if parts == []:
            self.send_json(200, {"status": "ok"})
            return

        if parts[0] == "books":
            if len(parts) == 1:
                self.list_books(query)
            elif len(parts) == 2 and parts[1].isdigit():
                self.get_book(int(parts[1]))
            else:
                self.send_error_json(404, "Not found")
            return

        if parts[0] == "members":
            if len(parts) == 1:
                self.list_members(query)
            elif len(parts) == 2 and parts[1].isdigit():
                self.get_member(int(parts[1]))
            elif len(parts) == 3 and parts[1].isdigit() and parts[2] == "loans":
                self.list_member_loans(int(parts[1]), query)
            else:
                self.send_error_json(404, "Not found")
            return

        if parts[0] == "loans":
            if len(parts) == 1:
                self.list_loans(query)
            elif len(parts) == 2 and parts[1].isdigit():
                self.get_loan(int(parts[1]))
            else:
                self.send_error_json(404, "Not found")
            return

        self.send_error_json(404, "Not found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]

        if parts == ["books"]:
            self.create_book()
            return
        if parts == ["members"]:
            self.create_member()
            return
        if parts == ["loans"] or parts == ["borrow"]:
            self.borrow()
            return
        if len(parts) == 3 and parts[0] == "loans" and parts[1].isdigit() and parts[2] == "return":
            self.return_loan(int(parts[1]))
            return
        self.send_error_json(404, "Not found")

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self.update_book(int(parts[1]), partial=False)
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self.update_member(int(parts[1]), partial=False)
        elif len(parts) == 2 and parts[0] == "loans" and parts[1].isdigit():
            self.update_loan(int(parts[1]))
        else:
            self.send_error_json(404, "Not found")

    def do_PATCH(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self.update_book(int(parts[1]), partial=True)
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self.update_member(int(parts[1]), partial=True)
        else:
            self.send_error_json(404, "Not found")

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            self.delete_book(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "members" and parts[1].isdigit():
            self.delete_member(int(parts[1]))
        elif len(parts) == 2 and parts[0] == "loans" and parts[1].isdigit():
            self.delete_loan(int(parts[1]))
        else:
            self.send_error_json(404, "Not found")

    # Books
    def list_books(self, query: dict[str, list[str]]) -> None:
        pagination = validate_pagination(query)
        if pagination[0] is None:
            self.send_error_json(400, pagination[1])  # type: ignore
            return
        page, per_page = pagination  # type: ignore
        conditions: list[str] = []
        params: list[Any] = []
        if "q" in query:
            conditions.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{query['q'][0]}%", f"%{query['q'][0]}%"])
        if "title" in query:
            conditions.append("title LIKE ?")
            params.append(f"%{query['title'][0]}%")
        if "author" in query:
            conditions.append("author LIKE ?")
            params.append(f"%{query['author'][0]}%")
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        with self.lock:
            rows = self.db.execute(f"SELECT * FROM books{where} ORDER BY id", params).fetchall()
        items = [self.book_dict(r) for r in rows]
        self.send_json(200, paginate(items, page, per_page))

    def create_book(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        valid, verr = validate_book(data, partial=False)
        if verr:
            self.send_error_json(400, verr)
            return
        try:
            with self.lock:
                cur = self.db.execute(
                    "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                    (valid["title"].strip(), valid["author"].strip(), valid.get("isbn"), valid.get("published_year")),
                )
                self.db.commit()
                row = self.db.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            self.send_error_json(409, "Book already exists")
            return
        self.send_json(201, self.book_dict(row))

    def get_book(self, book_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Book not found")
            return
        self.send_json(200, self.book_dict(row))

    def update_book(self, book_id: int, partial: bool) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        valid, verr = validate_book(data, partial=partial)
        if verr:
            self.send_error_json(400, verr)
            return
        if partial and not data:
            self.send_error_json(400, "No fields to update")
            return
        with self.lock:
            row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Book not found")
            return
        merged = dict(row)
        for key in ("title", "author", "isbn", "published_year"):
            if key in data:
                merged[key] = data[key].strip() if isinstance(data[key], str) else data[key]
        with self.lock:
            self.db.execute(
                "UPDATE books SET title=?, author=?, isbn=?, published_year=? WHERE id=?",
                (merged["title"], merged["author"], merged.get("isbn"), merged.get("published_year"), book_id),
            )
            self.db.commit()
            updated = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self.send_json(200, self.book_dict(updated))

    def delete_book(self, book_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self.send_error_json(404, "Book not found")
                return
            open_count = self.db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (book_id,),
            ).fetchone()["c"]
            if open_count > 0:
                self.send_error_json(409, "Book has an open loan")
                return
            self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self.db.commit()
        self.send_json(200, {"message": "Book deleted", "id": book_id})

    # Members
    def list_members(self, query: dict[str, list[str]]) -> None:
        pagination = validate_pagination(query)
        if pagination[0] is None:
            self.send_error_json(400, pagination[1])  # type: ignore
            return
        page, per_page = pagination  # type: ignore
        with self.lock:
            rows = self.db.execute("SELECT * FROM members ORDER BY id").fetchall()
        self.send_json(200, paginate([row_to_dict(r) for r in rows], page, per_page))

    def create_member(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        valid, verr = validate_member(data, partial=False)
        if verr:
            self.send_error_json(400, verr)
            return
        try:
            with self.lock:
                cur = self.db.execute(
                    "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                    (valid["name"].strip(), valid["email"].strip(), valid.get("phone")),
                )
                self.db.commit()
                row = self.db.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            self.send_error_json(409, "Member with this email already exists")
            return
        self.send_json(201, row_to_dict(row))

    def get_member(self, member_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Member not found")
            return
        self.send_json(200, row_to_dict(row))

    def update_member(self, member_id: int, partial: bool) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        valid, verr = validate_member(data, partial=partial)
        if verr:
            self.send_error_json(400, verr)
            return
        if partial and not data:
            self.send_error_json(400, "No fields to update")
            return
        with self.lock:
            row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Member not found")
            return
        merged = dict(row)
        for key in ("name", "email", "phone"):
            if key in data:
                merged[key] = data[key].strip() if isinstance(data[key], str) else data[key]
        try:
            with self.lock:
                self.db.execute(
                    "UPDATE members SET name=?, email=?, phone=? WHERE id=?",
                    (merged["name"], merged["email"], merged.get("phone"), member_id),
                )
                self.db.commit()
                updated = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        except sqlite3.IntegrityError:
            self.send_error_json(409, "Member with this email already exists")
            return
        self.send_json(200, row_to_dict(updated))

    def delete_member(self, member_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self.send_error_json(404, "Member not found")
                return
            open_count = self.db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (member_id,),
            ).fetchone()["c"]
            if open_count > 0:
                self.send_error_json(409, "Member has open loans")
                return
            self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
            self.db.commit()
        self.send_json(200, {"message": "Member deleted", "id": member_id})

    def list_member_loans(self, member_id: int, query: dict[str, list[str]]) -> None:
        pagination = validate_pagination(query)
        if pagination[0] is None:
            self.send_error_json(400, pagination[1])  # type: ignore
            return
        page, per_page = pagination  # type: ignore
        with self.lock:
            member = self.db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member is None:
                self.send_error_json(404, "Member not found")
                return
            rows = self.db.execute(
                "SELECT * FROM loans WHERE member_id = ? ORDER BY id",
                (member_id,),
            ).fetchall()
        self.send_json(200, paginate([row_to_dict(r) for r in rows], page, per_page))

    # Loans
    def list_loans(self, query: dict[str, list[str]]) -> None:
        pagination = validate_pagination(query)
        if pagination[0] is None:
            self.send_error_json(400, pagination[1])  # type: ignore
            return
        page, per_page = pagination  # type: ignore
        conditions: list[str] = []
        params: list[Any] = []
        if "member_id" in query:
            try:
                params.append(int(query["member_id"][0]))
                conditions.append("member_id = ?")
            except ValueError:
                self.send_error_json(400, "member_id must be an integer")
                return
        if "book_id" in query:
            try:
                params.append(int(query["book_id"][0]))
                conditions.append("book_id = ?")
            except ValueError:
                self.send_error_json(400, "book_id must be an integer")
                return
        if "status" in query:
            if query["status"][0] == "open":
                conditions.append("returned_at IS NULL")
            elif query["status"][0] == "returned":
                conditions.append("returned_at IS NOT NULL")
            else:
                self.send_error_json(400, "status must be 'open' or 'returned'")
                return
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        with self.lock:
            rows = self.db.execute(f"SELECT * FROM loans{where} ORDER BY id", params).fetchall()
        self.send_json(200, paginate([row_to_dict(r) for r in rows], page, per_page))

    def get_loan(self, loan_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self.send_error_json(404, "Loan not found")
            return
        self.send_json(200, row_to_dict(row))

    def borrow(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        if "book_id" not in data or "member_id" not in data:
            self.send_error_json(400, "book_id and member_id are required")
            return
        if not isinstance(data["book_id"], int) or isinstance(data["book_id"], bool) or data["book_id"] < 1:
            self.send_error_json(400, "book_id must be a positive integer")
            return
        if not isinstance(data["member_id"], int) or isinstance(data["member_id"], bool) or data["member_id"] < 1:
            self.send_error_json(400, "member_id must be a positive integer")
            return
        borrowed_at = utc_now_iso()
        due_date: str
        if "due_date" in data and data["due_date"] is not None:
            if not isinstance(data["due_date"], str) or parse_iso_date(data["due_date"]) is None:
                self.send_error_json(400, "due_date must be a valid ISO date")
                return
            parsed = parse_iso_date(data["due_date"])
            if parsed is not None and parsed < date.today():
                self.send_error_json(400, "due_date must not be in the past")
                return
            due_date = data["due_date"]
        else:
            due_date = (date.today() + timedelta(days=14)).isoformat()
        with self.lock:
            book = self.db.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
            if book is None:
                self.send_error_json(404, "Book not found")
                return
            member = self.db.execute("SELECT * FROM members WHERE id = ?", (data["member_id"],)).fetchone()
            if member is None:
                self.send_error_json(404, "Member not found")
                return
            already = self.db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned_at IS NULL",
                (data["book_id"],),
            ).fetchone()["c"]
            if already > 0:
                self.send_error_json(409, "Book is already borrowed")
                return
            open_count = self.db.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned_at IS NULL",
                (data["member_id"],),
            ).fetchone()["c"]
            if open_count >= 3:
                self.send_error_json(409, "Member already has 3 open loans")
                return
            cur = self.db.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)",
                (data["book_id"], data["member_id"], borrowed_at, due_date),
            )
            self.db.commit()
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def return_loan(self, loan_id: int) -> None:
        # Body is optional; consume it if present.
        length = int(self.headers.get("Content-Length", "0") or 0)
        returned_at = utc_now_iso()
        if length > 0:
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                self.send_error_json(400, "Invalid JSON")
                return
            if not isinstance(data, dict):
                self.send_error_json(400, "Request body must be a JSON object")
                return
            if "returned_at" in data and data["returned_at"] is not None:
                if not isinstance(data["returned_at"], str) or not data["returned_at"].strip():
                    self.send_error_json(400, "returned_at must be a non-empty string")
                    return
                returned_at = data["returned_at"]
        with self.lock:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self.send_error_json(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self.send_error_json(409, "Loan already returned")
                return
            self.db.execute(
                "UPDATE loans SET returned_at = ? WHERE id = ?",
                (returned_at, loan_id),
            )
            self.db.commit()
            updated = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self.send_json(200, row_to_dict(updated))

    def update_loan(self, loan_id: int) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err)
            return
        if "due_date" not in data:
            self.send_error_json(400, "due_date is required")
            return
        if not isinstance(data["due_date"], str) or parse_iso_date(data["due_date"]) is None:
            self.send_error_json(400, "due_date must be a valid ISO date")
            return
        with self.lock:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self.send_error_json(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self.send_error_json(409, "Cannot update a returned loan")
                return
            self.db.execute("UPDATE loans SET due_date = ? WHERE id = ?", (data["due_date"], loan_id))
            self.db.commit()
            updated = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self.send_json(200, row_to_dict(updated))

    def delete_loan(self, loan_id: int) -> None:
        with self.lock:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self.send_error_json(404, "Loan not found")
                return
            self.db.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            self.db.commit()
        self.send_json(200, {"message": "Loan deleted", "id": loan_id})


def create_server(db_path: str, host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, threading.Thread]:
    conn = init_db(db_path)
    handler_cls = type("Handler", (LibraryHandler,), {})
    handler_cls.db = conn  # type: ignore[attr-defined]
    handler_cls.lock = threading.Lock()  # type: ignore[attr-defined]
    server = ThreadingHTTPServer((host, port), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class LibraryAPITest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        import tempfile, os
        cls.db_path = tempfile.mktemp(suffix=".db")  # type: ignore[attr-defined]
        cls.server, cls.thread = create_server(cls.db_path, port=free_port())
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        for _ in range(50):
            try:
                urllib.request.urlopen(cls.base + "/", timeout=1)
                break
            except Exception:
                import time
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method: str, path: str, body: Any = None, raw: bool = False) -> tuple[int, Any]:
        url = self.base + path
        data: bytes | None = None
        headers = {}
        if body is not None:
            if raw:
                data = body if isinstance(body, bytes) else body.encode()
            else:
                data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def make_book(self, title: str = "Test Book", author: str = "Test Author") -> dict[str, Any]:
        status, data = self.request("POST", "/books", {"title": title, "author": author})
        self.assertEqual(status, 201)
        return data  # type: ignore[return-value]

    def make_member(self, name: str = "Test Member", email: str | None = None) -> dict[str, Any]:
        email = email or f"member{threading.current_thread().name}_{id(self)}@example.com"
        # Ensure uniqueness via timestamp-like random suffix
        import random
        email = f"m{random.randint(1, 10**9)}@example.com"
        status, data = self.request("POST", "/members", {"name": name, "email": email})
        self.assertEqual(status, 201)
        return data  # type: ignore[return-value]

    def test_create_and_get_book(self) -> None:
        book = self.make_book("Unique Book 1", "Author One")
        status, data = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Unique Book 1")
        status, data = self.request("GET", "/books/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_list_books_paging_and_search(self) -> None:
        b1 = self.make_book("Paging Alpha", "Search Author")
        self.make_book("Paging Beta", "Other Author")
        status, data = self.request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["per_page"], 1)
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["total_pages"], data["total"] // 1 if data["total"] % 1 == 0 else data["total_pages"])
        status, data = self.request("GET", "/books?title=Paging%20Alpha")
        self.assertEqual(status, 200)
        self.assertTrue(any(x["id"] == b1["id"] for x in data["items"]))
        status, data = self.request("GET", "/books?author=Search%20Author")
        self.assertTrue(any(x["id"] == b1["id"] for x in data["items"]))
        status, data = self.request("GET", "/books?q=Beta")
        self.assertTrue(any(x["title"] == "Paging Beta" for x in data["items"]))
        status, data = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)

    def test_update_book(self) -> None:
        book = self.make_book()
        status, data = self.request("PUT", f"/books/{book['id']}", {"title": "Updated", "author": "New Author"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Updated")
        status, data = self.request("PATCH", f"/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Patched")
        status, data = self.request("PUT", "/books/999999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)

    def test_delete_book(self) -> None:
        book = self.make_book()
        status, data = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)
        status, data = self.request("DELETE", "/books/999999")
        self.assertEqual(status, 404)

    def test_create_and_get_member(self) -> None:
        member = self.make_member()
        status, data = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["email"], member["email"])
        status, data = self.request("GET", "/members/999999")
        self.assertEqual(status, 404)

    def test_list_members_paging(self) -> None:
        self.make_member("Member A")
        status, data = self.request("GET", "/members?page=1&per_page=2")
        self.assertEqual(status, 200)
        self.assertEqual(data["per_page"], 2)
        self.assertLessEqual(len(data["items"]), 2)

    def test_update_member(self) -> None:
        member = self.make_member()
        import random
        new_email = f"upd{random.randint(1, 10**9)}@example.com"
        status, data = self.request("PUT", f"/members/{member['id']}", {"name": "Updated Name", "email": new_email})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Updated Name")
        status, data = self.request("PATCH", f"/members/{member['id']}", {"name": "Patched Name"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Patched Name")

    def test_delete_member(self) -> None:
        member = self.make_member()
        status, data = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_borrow_and_return(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertIsNone(loan["returned_at"])
        status, data = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", "/loans?member_id=" + str(member["id"]))
        self.assertTrue(any(x["id"] == loan["id"] for x in data["items"]))
        status, data = self.request("GET", f"/members/{member['id']}/loans")
        self.assertTrue(any(x["id"] == loan["id"] for x in data["items"]))
        status, data = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(data["returned_at"])
        status, data = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)

    def test_borrow_limit_three(self) -> None:
        member = self.make_member()
        loans = []
        for i in range(3):
            book = self.make_book(f"Limit Book {i}")
            status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            loans.append(loan)
        extra = self.make_book("Limit Extra")
        status, data = self.request("POST", "/loans", {"book_id": extra["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, data = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 200)
        status, data = self.request("POST", "/loans", {"book_id": extra["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)

    def test_borrow_duplicate_and_invalid(self) -> None:
        book = self.make_book()
        member = self.make_member()
        other = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, data = self.request("POST", "/loans", {"book_id": book["id"], "member_id": other["id"]})
        self.assertEqual(status, 409)
        status, data = self.request("POST", "/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, data = self.request("POST", "/loans", {"book_id": book["id"], "member_id": 999999})
        self.assertEqual(status, 404)
        status, data = self.request("POST", "/loans", {"book_id": "bad", "member_id": member["id"]})
        self.assertEqual(status, 400)

    def test_update_and_delete_loan(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        status, data = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2099-01-01"})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], "2099-01-01")
        status, data = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "bad"})
        self.assertEqual(status, 400)
        status, data = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_validation_errors(self) -> None:
        status, data = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", {"title": "Only"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/members", {"name": "X", "email": "bad-email"})
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", "{invalid json", raw=True)
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/books", {"title": "T", "author": "A", "published_year": "2020"})
        self.assertEqual(status, 400)

    def test_list_loans_paging(self) -> None:
        status, data = self.request("GET", "/loans?page=1&per_page=5")
        self.assertEqual(status, 200)
        self.assertEqual(data["page"], 1)


if __name__ == "__main__":
    if len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "test":
        unittest.main()
    else:
        server, thread = create_server("library.db", port=8000)
        print(f"Library API running at http://127.0.0.1:{server.server_port}")
        thread.join()
