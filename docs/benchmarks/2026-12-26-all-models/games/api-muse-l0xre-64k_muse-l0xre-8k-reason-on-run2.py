from __future__ import annotations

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
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAX_OPEN_LOANS: int = 3
LOAN_PERIOD_DAYS: int = 14


def init_db(db_path: str) -> None:
    conn: sqlite3.Connection = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT NOT NULL UNIQUE,
                publication_year INTEGER,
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
                borrow_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                return_date TEXT,
                status TEXT NOT NULL DEFAULT 'open'
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _row_to_book(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "publication_year": row["publication_year"],
        "copies": row["copies"],
    }


def _row_to_member(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
    }


def _row_to_loan(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrow_date": row["borrow_date"],
        "due_date": row["due_date"],
        "return_date": row["return_date"],
        "status": row["status"],
    }


def _validate_book(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if not partial:
        for field in ("title", "author", "isbn"):
            if field not in data:
                return {}, f"Missing required field: {field}"
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return {}, "title must be a non-empty string"
        if len(data["title"].strip()) > 200:
            return {}, "title is too long"
        clean["title"] = data["title"].strip()
    if "author" in data:
        if not isinstance(data["author"], str) or not data["author"].strip():
            return {}, "author must be a non-empty string"
        if len(data["author"].strip()) > 100:
            return {}, "author is too long"
        clean["author"] = data["author"].strip()
    if "isbn" in data:
        if not isinstance(data["isbn"], str) or not data["isbn"].strip():
            return {}, "isbn must be a non-empty string"
        if len(data["isbn"].strip()) > 20:
            return {}, "isbn is too long"
        clean["isbn"] = data["isbn"].strip()
    if "publication_year" in data:
        if isinstance(data["publication_year"], bool) or not isinstance(data["publication_year"], int):
            return {}, "publication_year must be an integer"
        if data["publication_year"] < 1000 or data["publication_year"] > 2100:
            return {}, "publication_year must be between 1000 and 2100"
        clean["publication_year"] = data["publication_year"]
    if "copies" in data:
        if isinstance(data["copies"], bool) or not isinstance(data["copies"], int):
            return {}, "copies must be an integer"
        if data["copies"] < 0 or data["copies"] > 10000:
            return {}, "copies must be between 0 and 10000"
        clean["copies"] = data["copies"]
    if partial and not clean:
        return {}, "No valid fields to update"
    return clean, None


def _validate_member(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if not partial:
        for field in ("name", "email"):
            if field not in data:
                return {}, f"Missing required field: {field}"
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return {}, "name must be a non-empty string"
        if len(data["name"].strip()) > 100:
            return {}, "name is too long"
        clean["name"] = data["name"].strip()
    if "email" in data:
        if not isinstance(data["email"], str) or not data["email"].strip():
            return {}, "email must be a non-empty string"
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", data["email"].strip()):
            return {}, "email is invalid"
        clean["email"] = data["email"].strip()
    if "phone" in data:
        if data["phone"] is not None and (not isinstance(data["phone"], str) or len(data["phone"]) > 20):
            return {}, "phone must be a string of at most 20 characters"
        clean["phone"] = data["phone"]
    if partial and not clean:
        return {}, "No valid fields to update"
    return clean, None


def _validate_loan_update(data: dict[str, Any], partial: bool = False) -> tuple[dict[str, Any], str | None]:
    clean: dict[str, Any] = {}
    if "book_id" in data:
        if isinstance(data["book_id"], bool) or not isinstance(data["book_id"], int) or data["book_id"] <= 0:
            return {}, "book_id must be a positive integer"
        clean["book_id"] = data["book_id"]
    if "member_id" in data:
        if isinstance(data["member_id"], bool) or not isinstance(data["member_id"], int) or data["member_id"] <= 0:
            return {}, "member_id must be a positive integer"
        clean["member_id"] = data["member_id"]
    if "due_date" in data:
        if not isinstance(data["due_date"], str):
            return {}, "due_date must be a string"
        try:
            date.fromisoformat(data["due_date"])
        except ValueError:
            return {}, "due_date must be a valid ISO date"
        clean["due_date"] = data["due_date"]
    if "return_date" in data:
        if data["return_date"] is not None:
            if not isinstance(data["return_date"], str):
                return {}, "return_date must be a string or null"
            try:
                date.fromisoformat(data["return_date"])
            except ValueError:
                return {}, "return_date must be a valid ISO date"
        clean["return_date"] = data["return_date"]
    if "status" in data:
        if data["status"] not in ("open", "returned"):
            return {}, "status must be 'open' or 'returned'"
        clean["status"] = data["status"]
    if partial and not clean:
        return {}, "No valid fields to update"
    if not partial and not clean:
        return {}, "No valid fields to update"
    return clean, None


def _parse_pagination(query: dict[str, list[str]]) -> tuple[int, int]:
    page_raw: str = query.get("page", ["1"])[0]
    limit_raw: str = query.get("limit", query.get("per_page", ["20"]))[0]
    try:
        page: int = int(page_raw)
        limit: int = int(limit_raw)
    except (ValueError, TypeError):
        raise ValueError("page and limit must be integers")
    if page < 1:
        raise ValueError("page must be >= 1")
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")
    return page, limit


class LibraryHandler(BaseHTTPRequestHandler):
    db_path: str = "library.db"

    def log_message(self, format: str, *args: object) -> None:
        return None

    def _send_json(self, status: int, payload: dict[str, Any] | list[Any] | None) -> None:
        if payload is None:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b"")
            return
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _connect(self) -> sqlite3.Connection:
        conn: sqlite3.Connection = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
        try:
            length: int = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "Invalid Content-Length"
        if length <= 0:
            return {}, None
        raw: bytes = self.rfile.read(length)
        if not raw.strip():
            return {}, None
        try:
            parsed: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(parsed, dict):
            return None, "JSON body must be an object"
        return parsed, None

    # GET
    def do_GET(self) -> None:
        parsed_url: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed_url.path.rstrip("/") if len(parsed_url.path) > 1 else parsed_url.path
        query: dict[str, list[str]] = urllib.parse.parse_qs(parsed_url.query)
        try:
            if path == "/api/books":
                self._list_books(query)
            elif path == "/api/members":
                self._list_members(query)
            elif path == "/api/loans":
                self._list_loans(query)
            elif (m := re.match(r"^/api/books/(\d+)$", path)):
                self._get_book(int(m.group(1)))
            elif (m := re.match(r"^/api/members/(\d+)$", path)):
                self._get_member(int(m.group(1)))
            elif (m := re.match(r"^/api/loans/(\d+)$", path)):
                self._get_loan(int(m.group(1)))
            elif re.match(r"^/api/(books|members|loans)/.+", path):
                self._error(404, "Resource not found")
            else:
                self._error(404, "Route not found")
        except Exception:
            self._error(500, "Internal server error")

    # POST
    def do_POST(self) -> None:
        parsed_url: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed_url.path.rstrip("/") if len(parsed_url.path) > 1 else parsed_url.path
        try:
            if path == "/api/books":
                self._create_book()
            elif path == "/api/members":
                self._create_member()
            elif path == "/api/loans":
                self._create_loan()
            elif (m := re.match(r"^/api/loans/(\d+)/return$", path)):
                self._return_loan(int(m.group(1)))
            elif re.match(r"^/api/(books|members|loans)/\d+$", path):
                self._error(405, "Method not allowed")
            elif re.match(r"^/api/(books|members|loans)/.+", path):
                self._error(404, "Resource not found")
            else:
                self._error(404, "Route not found")
        except Exception:
            self._error(500, "Internal server error")

    # PUT
    def do_PUT(self) -> None:
        parsed_url: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed_url.path.rstrip("/") if len(parsed_url.path) > 1 else parsed_url.path
        try:
            if (m := re.match(r"^/api/books/(\d+)$", path)):
                self._update_book(int(m.group(1)), partial=False)
            elif (m := re.match(r"^/api/members/(\d+)$", path)):
                self._update_member(int(m.group(1)), partial=False)
            elif (m := re.match(r"^/api/loans/(\d+)$", path)):
                self._update_loan(int(m.group(1)), partial=False)
            elif path in ("/api/books", "/api/members", "/api/loans"):
                self._error(405, "Method not allowed")
            elif re.match(r"^/api/(books|members|loans)/.+", path):
                self._error(404, "Resource not found")
            else:
                self._error(404, "Route not found")
        except Exception:
            self._error(500, "Internal server error")

    # PATCH
    def do_PATCH(self) -> None:
        parsed_url: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed_url.path.rstrip("/") if len(parsed_url.path) > 1 else parsed_url.path
        try:
            if (m := re.match(r"^/api/books/(\d+)$", path)):
                self._update_book(int(m.group(1)), partial=True)
            elif (m := re.match(r"^/api/members/(\d+)$", path)):
                self._update_member(int(m.group(1)), partial=True)
            elif (m := re.match(r"^/api/loans/(\d+)$", path)):
                self._update_loan(int(m.group(1)), partial=True)
            elif path in ("/api/books", "/api/members", "/api/loans"):
                self._error(405, "Method not allowed")
            elif re.match(r"^/api/(books|members|loans)/.+", path):
                self._error(404, "Resource not found")
            else:
                self._error(404, "Route not found")
        except Exception:
            self._error(500, "Internal server error")

    # DELETE
    def do_DELETE(self) -> None:
        parsed_url: urllib.parse.ParseResult = urllib.parse.urlparse(self.path)
        path: str = parsed_url.path.rstrip("/") if len(parsed_url.path) > 1 else parsed_url.path
        try:
            if (m := re.match(r"^/api/books/(\d+)$", path)):
                self._delete_book(int(m.group(1)))
            elif (m := re.match(r"^/api/members/(\d+)$", path)):
                self._delete_member(int(m.group(1)))
            elif (m := re.match(r"^/api/loans/(\d+)$", path)):
                self._delete_loan(int(m.group(1)))
            elif path in ("/api/books", "/api/members", "/api/loans"):
                self._error(405, "Method not allowed")
            elif re.match(r"^/api/(books|members|loans)/.+", path):
                self._error(404, "Resource not found")
            else:
                self._error(404, "Route not found")
        except Exception:
            self._error(500, "Internal server error")

    def _list_books(self, query: dict[str, list[str]]) -> None:
        try:
            page, limit = _parse_pagination(query)
        except ValueError as exc:
            self._error(400, str(exc))
            return
        conditions: list[str] = []
        params: list[Any] = []
        if "title" in query:
            conditions.append("title LIKE ?")
            params.append(f"%{query['title'][0]}%")
        if "author" in query:
            conditions.append("author LIKE ?")
            params.append(f"%{query['author'][0]}%")
        if "search" in query:
            conditions.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{query['search'][0]}%", f"%{query['search'][0]}%"])
        elif "q" in query:
            conditions.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{query['q'][0]}%", f"%{query['q'][0]}%"])
        where_clause: str = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        conn: sqlite3.Connection = self._connect()
        try:
            total: int = conn.execute(f"SELECT COUNT(*) FROM books {where_clause}", params).fetchone()[0]
            offset: int = (page - 1) * limit
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT * FROM books {where_clause} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            data: list[dict[str, Any]] = [_row_to_book(r) for r in rows]
            self._send_json(200, {
                "data": data,
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit if limit else 0,
            })
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _list_members(self, query: dict[str, list[str]]) -> None:
        try:
            page, limit = _parse_pagination(query)
        except ValueError as exc:
            self._error(400, str(exc))
            return
        conn: sqlite3.Connection = self._connect()
        try:
            total: int = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            offset: int = (page - 1) * limit
            rows: list[sqlite3.Row] = conn.execute(
                "SELECT * FROM members ORDER BY id ASC LIMIT ? OFFSET ?", [limit, offset]
            ).fetchall()
            data: list[dict[str, Any]] = [_row_to_member(r) for r in rows]
            self._send_json(200, {
                "data": data,
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit if limit else 0,
            })
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _list_loans(self, query: dict[str, list[str]]) -> None:
        try:
            page, limit = _parse_pagination(query)
        except ValueError as exc:
            self._error(400, str(exc))
            return
        conditions: list[str] = []
        params: list[Any] = []
        if "member_id" in query:
            try:
                member_id: int = int(query["member_id"][0])
            except ValueError:
                self._error(400, "member_id must be an integer")
                return
            if member_id <= 0:
                self._error(400, "member_id must be positive")
                return
            conditions.append("member_id = ?")
            params.append(member_id)
        if "book_id" in query:
            try:
                book_id: int = int(query["book_id"][0])
            except ValueError:
                self._error(400, "book_id must be an integer")
                return
            if book_id <= 0:
                self._error(400, "book_id must be positive")
                return
            conditions.append("book_id = ?")
            params.append(book_id)
        if "status" in query:
            if query["status"][0] not in ("open", "returned"):
                self._error(400, "status must be 'open' or 'returned'")
                return
            conditions.append("status = ?")
            params.append(query["status"][0])
        where_clause: str = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        conn: sqlite3.Connection = self._connect()
        try:
            total: int = conn.execute(f"SELECT COUNT(*) FROM loans {where_clause}", params).fetchone()[0]
            offset: int = (page - 1) * limit
            rows: list[sqlite3.Row] = conn.execute(
                f"SELECT * FROM loans {where_clause} ORDER BY id ASC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            data: list[dict[str, Any]] = [_row_to_loan(r) for r in rows]
            self._send_json(200, {
                "data": data,
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit if limit else 0,
            })
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _get_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
            else:
                self._send_json(200, _row_to_book(row))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _get_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._error(404, "Member not found")
            else:
                self._send_json(200, _row_to_member(row))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _get_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
            else:
                self._send_json(200, _row_to_loan(row))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _create_book(self) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        clean, err = _validate_book(body, partial=False)
        if err is not None:
            self._error(400, err)
            return
        conn: sqlite3.Connection = self._connect()
        try:
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, publication_year, copies) VALUES (?, ?, ?, ?, ?)",
                (clean["title"], clean["author"], clean["isbn"], clean.get("publication_year"), clean.get("copies", 1)),
            )
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
            self._send_json(201, _row_to_book(row))
        except sqlite3.IntegrityError:
            self._error(409, "ISBN already exists")
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _create_member(self) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        clean, err = _validate_member(body, partial=False)
        if err is not None:
            self._error(400, err)
            return
        conn: sqlite3.Connection = self._connect()
        try:
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                (clean["name"], clean["email"], clean.get("phone")),
            )
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM members WHERE id = ?", (cursor.lastrowid,)).fetchone()
            self._send_json(201, _row_to_member(row))
        except sqlite3.IntegrityError:
            self._error(409, "Email already exists")
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _create_loan(self) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        if "book_id" not in body or "member_id" not in body:
            self._error(400, "book_id and member_id are required")
            return
        if isinstance(body["book_id"], bool) or not isinstance(body["book_id"], int) or body["book_id"] <= 0:
            self._error(400, "book_id must be a positive integer")
            return
        if isinstance(body["member_id"], bool) or not isinstance(body["member_id"], int) or body["member_id"] <= 0:
            self._error(400, "member_id must be a positive integer")
            return
        book_id: int = body["book_id"]
        member_id: int = body["member_id"]
        conn: sqlite3.Connection = self._connect()
        try:
            book_row: sqlite3.Row | None = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book_row is None:
                self._error(404, "Book not found")
                return
            member_row: sqlite3.Row | None = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if member_row is None:
                self._error(404, "Member not found")
                return
            open_member: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            ).fetchone()[0]
            if open_member >= MAX_OPEN_LOANS:
                self._error(409, "Member has reached limit of 3 open loans")
                return
            open_book: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            ).fetchone()[0]
            if open_book >= book_row["copies"]:
                self._error(409, "Book is not available")
                return
            today: date = date.today()
            borrow_date: str = today.isoformat()
            due_date: str = (today + timedelta(days=LOAN_PERIOD_DAYS)).isoformat()
            cursor: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrow_date, due_date, return_date, status) VALUES (?, ?, ?, ?, NULL, 'open')",
                (book_id, member_id, borrow_date, due_date),
            )
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id = ?", (cursor.lastrowid,)).fetchone()
            self._send_json(201, _row_to_loan(row))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _update_book(self, book_id: int, partial: bool) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        clean, err = _validate_book(body, partial=partial)
        if err is not None:
            self._error(400, err)
            return
        conn: sqlite3.Connection = self._connect()
        try:
            if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                self._error(404, "Book not found")
                return
            if "isbn" in clean and conn.execute(
                "SELECT id FROM books WHERE isbn = ? AND id != ?", (clean["isbn"], book_id)
            ).fetchone() is not None:
                self._error(409, "ISBN already exists")
                return
            set_clause: str = ", ".join(f"{k} = ?" for k in clean.keys())
            conn.execute(f"UPDATE books SET {set_clause} WHERE id = ?", list(clean.values()) + [book_id])
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            self._send_json(200, _row_to_book(row))
        except sqlite3.IntegrityError:
            self._error(409, "ISBN already exists")
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _update_member(self, member_id: int, partial: bool) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        clean, err = _validate_member(body, partial=partial)
        if err is not None:
            self._error(400, err)
            return
        conn: sqlite3.Connection = self._connect()
        try:
            if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                self._error(404, "Member not found")
                return
            if "email" in clean and conn.execute(
                "SELECT id FROM members WHERE email = ? AND id != ?", (clean["email"], member_id)
            ).fetchone() is not None:
                self._error(409, "Email already exists")
                return
            set_clause: str = ", ".join(f"{k} = ?" for k in clean.keys())
            conn.execute(f"UPDATE members SET {set_clause} WHERE id = ?", list(clean.values()) + [member_id])
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            self._send_json(200, _row_to_member(row))
        except sqlite3.IntegrityError:
            self._error(409, "Email already exists")
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _update_loan(self, loan_id: int, partial: bool) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        clean, err = _validate_loan_update(body, partial=partial)
        if err is not None:
            self._error(400, err)
            return
        conn: sqlite3.Connection = self._connect()
        try:
            if conn.execute("SELECT id FROM loans WHERE id = ?", (loan_id,)).fetchone() is None:
                self._error(404, "Loan not found")
                return
            if "book_id" in clean and conn.execute("SELECT id FROM books WHERE id = ?", (clean["book_id"],)).fetchone() is None:
                self._error(404, "Book not found")
                return
            if "member_id" in clean and conn.execute("SELECT id FROM members WHERE id = ?", (clean["member_id"],)).fetchone() is None:
                self._error(404, "Member not found")
                return
            set_clause: str = ", ".join(f"{k} = ?" for k in clean.keys())
            conn.execute(f"UPDATE loans SET {set_clause} WHERE id = ?", list(clean.values()) + [loan_id])
            conn.commit()
            row: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self._send_json(200, _row_to_loan(row))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _delete_book(self, book_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            if conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone() is None:
                self._error(404, "Book not found")
                return
            if conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (book_id,)
            ).fetchone()[0] > 0:
                self._error(409, "Book has open loans")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
            self._send_json(200, {"message": "Book deleted", "id": book_id})
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _delete_member(self, member_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            if conn.execute("SELECT id FROM members WHERE id = ?", (member_id,)).fetchone() is None:
                self._error(404, "Member not found")
                return
            if conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (member_id,)
            ).fetchone()[0] > 0:
                self._error(409, "Member has open loans")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            conn.commit()
            self._send_json(200, {"message": "Member deleted", "id": member_id})
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _delete_loan(self, loan_id: int) -> None:
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return
            if row["status"] == "open":
                self._error(409, "Open loan cannot be deleted")
                return
            conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
            conn.commit()
            self._send_json(200, {"message": "Loan deleted", "id": loan_id})
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()

    def _return_loan(self, loan_id: int) -> None:
        body, err = self._read_json_body()
        if err is not None or body is None:
            self._error(400, err or "Invalid JSON")
            return
        conn: sqlite3.Connection = self._connect()
        try:
            row: sqlite3.Row | None = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return
            if row["status"] != "open":
                self._error(409, "Loan already returned")
                return
            if body and "return_date" in body and body["return_date"] is not None:
                if not isinstance(body["return_date"], str):
                    self._error(400, "return_date must be a string")
                    return
                try:
                    date.fromisoformat(body["return_date"])
                except ValueError:
                    self._error(400, "return_date must be a valid ISO date")
                    return
                return_date: str = body["return_date"]
            else:
                return_date = date.today().isoformat()
            conn.execute(
                "UPDATE loans SET return_date = ?, status = 'returned' WHERE id = ?",
                (return_date, loan_id),
            )
            conn.commit()
            updated: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self._send_json(200, _row_to_loan(updated))
        except Exception:
            self._error(500, "Internal server error")
        finally:
            conn.close()


def create_server(host: str = "127.0.0.1", port: int = 0, db_path: str = "library.db") -> ThreadingHTTPServer:
    init_db(db_path)

    class BoundHandler(LibraryHandler):
        pass

    BoundHandler.db_path = db_path
    server: ThreadingHTTPServer = ThreadingHTTPServer((host, port), BoundHandler)
    server.daemon_threads = True
    return server


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "library.db") -> None:
    server: ThreadingHTTPServer = create_server(host, port, db_path)
    print(f"Server running on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


class LibraryAPITest(unittest.TestCase):
    def setUp(self) -> None:
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.server: ThreadingHTTPServer = create_server("127.0.0.1", 0, self.db_path)
        self.port: int = self.server.server_address[1]
        self.thread: threading.Thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url: str = f"http://127.0.0.1:{self.port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def _request(self, method: str, path: str, body: Any = None) -> tuple[int, Any]:
        url: str = f"{self.base_url}{path}"
        data: bytes | None = None
        headers: dict[str, str] = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req: urllib.request.Request = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                raw: bytes = resp.read()
                return resp.status, json.loads(raw.decode("utf-8")) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed: Any = json.loads(raw.decode("utf-8")) if raw else None
            except Exception:
                parsed = None
            return exc.code, parsed

    def _request_raw(self, method: str, path: str, raw: bytes) -> tuple[int, Any]:
        url: str = f"{self.base_url}{path}"
        req: urllib.request.Request = urllib.request.Request(
            url, data=raw, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw_resp: bytes = exc.read()
            try:
                parsed: Any = json.loads(raw_resp.decode("utf-8")) if raw_resp else None
            except Exception:
                parsed = None
            return exc.code, parsed

    def _create_book(self, title: str = "Python Basics", author: str = "Alice", isbn: str = "978-1-000-00001-1", **kwargs: Any) -> dict[str, Any]:
        body: dict[str, Any] = {
            "title": title,
            "author": author,
            "isbn": isbn,
            "publication_year": 2020,
            "copies": 2,
        }
        body.update(kwargs)
        status, data = self._request("POST", "/api/books", body)
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return data  # type: ignore[return-value]

    def _create_member(self, name: str = "Alice", email: str = "alice@example.com", **kwargs: Any) -> dict[str, Any]:
        body: dict[str, Any] = {"name": name, "email": email, "phone": "1234567890"}
        body.update(kwargs)
        status, data = self._request("POST", "/api/members", body)
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return data  # type: ignore[return-value]

    def _borrow(self, book_id: int, member_id: int) -> dict[str, Any]:
        status, data = self._request("POST", "/api/loans", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        self.assertIsInstance(data, dict)
        return data  # type: ignore[return-value]

    def test_create_book(self) -> None:
        book: dict[str, Any] = self._create_book()
        self.assertEqual(book["title"], "Python Basics")
        self.assertEqual(book["author"], "Alice")
        self.assertEqual(book["isbn"], "978-1-000-00001-1")
        self.assertEqual(book["publication_year"], 2020)
        self.assertEqual(book["copies"], 2)
        self.assertIn("id", book)

    def test_create_book_validation_and_duplicate(self) -> None:
        status, data = self._request("POST", "/api/books", {"author": "Alice", "isbn": "978-2"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, data = self._request("POST", "/api/books", {"title": "", "author": "Alice", "isbn": "978-2"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/api/books", {"title": "T", "author": "A", "isbn": "978-2", "publication_year": "2020"})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/api/books", {"title": "T", "author": "A", "isbn": "978-2", "publication_year": 999})
        self.assertEqual(status, 400)
        status, data = self._request("POST", "/api/books", {"title": "T", "author": "A", "isbn": "978-2", "copies": -1})
        self.assertEqual(status, 400)
        self._create_book(isbn="978-9-000-00001-1")
        status, data = self._request("POST", "/api/books", {"title": "Other", "author": "Bob", "isbn": "978-9-000-00001-1"})
        self.assertEqual(status, 409)

    def test_get_book_and_not_found(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, data = self._request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Python Basics")
        status, _ = self._request("GET", "/api/books/9999")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/api/books/abc")
        self.assertEqual(status, 404)

    def test_update_book_put_and_patch(self) -> None:
        book: dict[str, Any] = self._create_book()
        status, data = self._request("PUT", f"/api/books/{book['id']}", {
            "title": "New Title", "author": "New Author", "isbn": "978-3-000-00001-1", "publication_year": 2021, "copies": 3,
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "New Title")
        self.assertEqual(data["copies"], 3)
        status, data = self._request("PATCH", f"/api/books/{book['id']}", {"title": "Patched"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Patched")
        self.assertEqual(data["author"], "New Author")
        status, _ = self._request("PUT", f"/api/books/{book['id']}", {"title": "Only"})
        self.assertEqual(status, 400)
        status, _ = self._request("PATCH", f"/api/books/{book['id']}", {"publication_year": "bad"})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", "/api/books/9999", {"title": "X", "author": "Y", "isbn": "978-4"})
        self.assertEqual(status, 404)
        other: dict[str, Any] = self._create_book(title="Other", isbn="978-5-000-00001-1")
        status, _ = self._request("PATCH", f"/api/books/{book['id']}", {"isbn": other["isbn"]})
        self.assertEqual(status, 409)

    def test_delete_book_and_delete_with_open_loan(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 409)
        status, _ = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, data = self._request("DELETE", f"/api/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], book["id"])
        status, _ = self._request("GET", f"/api/books/{book['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/api/books/9999")
        self.assertEqual(status, 404)

    def test_list_books_pagination_and_invalid_pagination(self) -> None:
        for i in range(3):
            self._create_book(title=f"Book {i}", isbn=f"978-6-000-0000{i}-1")
        status, data = self._request("GET", "/api/books?page=1&limit=2")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 2)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["limit"], 2)
        status, data = self._request("GET", "/api/books?page=2&limit=2")
        self.assertEqual(len(data["data"]), 1)
        status, _ = self._request("GET", "/api/books?page=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?limit=0")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?limit=101")
        self.assertEqual(status, 400)
        status, _ = self._request("GET", "/api/books?page=abc")
        self.assertEqual(status, 400)

    def test_list_books_search(self) -> None:
        self._create_book(title="Python Basics", author="Alice", isbn="978-7-000-00001-1")
        self._create_book(title="Java Guide", author="Bob", isbn="978-8-000-00001-1")
        status, data = self._request("GET", "/api/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["title"], "Python Basics")
        status, data = self._request("GET", "/api/books?search=alice")
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["author"], "Alice")
        status, data = self._request("GET", "/api/books?title=Java")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/books?author=Bob")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/books?search=nonexistent")
        self.assertEqual(len(data["data"]), 0)

    def test_create_member_validation_and_duplicate(self) -> None:
        member: dict[str, Any] = self._create_member()
        self.assertEqual(member["name"], "Alice")
        self.assertEqual(member["email"], "alice@example.com")
        status, data = self._request("POST", "/api/members", {"name": "Bob"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/members", {"name": "Bob", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/members", {"name": "", "email": "bob@example.com"})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)

    def test_get_update_delete_member(self) -> None:
        member: dict[str, Any] = self._create_member()
        status, data = self._request("GET", f"/api/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["email"], "alice@example.com")
        status, _ = self._request("GET", "/api/members/9999")
        self.assertEqual(status, 404)
        status, data = self._request("PUT", f"/api/members/{member['id']}", {"name": "Alice Updated", "email": "alice2@example.com", "phone": "999"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "Alice Updated")
        status, data = self._request("PATCH", f"/api/members/{member['id']}", {"phone": "111"})
        self.assertEqual(status, 200)
        self.assertEqual(data["phone"], "111")
        status, _ = self._request("PATCH", f"/api/members/{member['id']}", {"email": "bad"})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", "/api/members/9999", {"name": "X", "email": "x@example.com"})
        self.assertEqual(status, 404)
        self._create_member(name="Other", email="other@example.com")
        status, _ = self._request("PATCH", f"/api/members/{member['id']}", {"email": "other@example.com"})
        self.assertEqual(status, 409)
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 409)
        status, _ = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, data = self._request("DELETE", f"/api/members/{member['id']}")
        self.assertEqual(status, 200)
        status, _ = self._request("GET", f"/api/members/{member['id']}")
        self.assertEqual(status, 404)
        status, data = self._request("GET", "/api/members?page=1&limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)

    def test_borrow_loan_success_and_due_date(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        status, data = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(data["book_id"], book["id"])
        self.assertEqual(data["member_id"], member["id"])
        self.assertEqual(data["status"], "open")
        self.assertIsNone(data["return_date"])
        self.assertEqual(data["borrow_date"], date.today().isoformat())
        self.assertEqual(data["due_date"], (date.today() + timedelta(days=14)).isoformat())

    def test_borrow_loan_errors(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        status, _ = self._request("POST", "/api/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": 9999})
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"]})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/loans", {"book_id": "1", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, _ = self._request("POST", "/api/loans", {"book_id": 0, "member_id": member["id"]})
        self.assertEqual(status, 400)

    def test_borrow_limit(self) -> None:
        member: dict[str, Any] = self._create_member()
        books: list[dict[str, Any]] = [self._create_book(title=f"B{i}", isbn=f"978-10-000-0000{i}-1") for i in range(4)]
        for book in books[:3]:
            self._borrow(book["id"], member["id"])
        status, _ = self._request("POST", "/api/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)

    def test_borrow_unavailable_book(self) -> None:
        m1: dict[str, Any] = self._create_member(name="A", email="a@example.com")
        m2: dict[str, Any] = self._create_member(name="B", email="b@example.com")
        book: dict[str, Any] = self._create_book(copies=1)
        self._borrow(book["id"], m1["id"])
        status, _ = self._request("POST", "/api/loans", {"book_id": book["id"], "member_id": m2["id"]})
        self.assertEqual(status, 409)

    def test_return_loan_and_errors(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, data = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "returned")
        self.assertEqual(data["return_date"], date.today().isoformat())
        status, _ = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, _ = self._request("POST", "/api/loans/9999/return")
        self.assertEqual(status, 404)

    def test_get_and_list_loans(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, data = self._request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan["id"])
        status, _ = self._request("GET", "/api/loans/9999")
        self.assertEqual(status, 404)
        status, data = self._request("GET", f"/api/loans?member_id={member['id']}")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", f"/api/loans?book_id={book['id']}")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/loans?status=open")
        self.assertEqual(len(data["data"]), 1)
        status, data = self._request("GET", "/api/loans?status=returned")
        self.assertEqual(len(data["data"]), 0)
        status, _ = self._request("GET", "/api/loans?status=bad")
        self.assertEqual(status, 400)
        status, data = self._request("GET", "/api/loans?page=1&limit=1")
        self.assertEqual(data["total"], 1)

    def test_update_loan(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, data = self._request("PUT", f"/api/loans/{loan['id']}", {"due_date": "2030-01-01"})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], "2030-01-01")
        status, data = self._request("PATCH", f"/api/loans/{loan['id']}", {"due_date": "2031-02-02"})
        self.assertEqual(status, 200)
        self.assertEqual(data["due_date"], "2031-02-02")
        status, _ = self._request("PATCH", f"/api/loans/{loan['id']}", {"due_date": "not-a-date"})
        self.assertEqual(status, 400)
        status, _ = self._request("PUT", "/api/loans/9999", {"due_date": "2030-01-01"})
        self.assertEqual(status, 404)

    def test_delete_loan(self) -> None:
        member: dict[str, Any] = self._create_member()
        book: dict[str, Any] = self._create_book()
        loan: dict[str, Any] = self._borrow(book["id"], member["id"])
        status, _ = self._request("DELETE", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 409)
        status, _ = self._request("POST", f"/api/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        status, data = self._request("DELETE", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, _ = self._request("GET", f"/api/loans/{loan['id']}")
        self.assertEqual(status, 404)
        status, _ = self._request("DELETE", "/api/loans/9999")
        self.assertEqual(status, 404)

    def test_malformed_json_and_unknown_and_method_not_allowed(self) -> None:
        status, data = self._request_raw("POST", "/api/books", b"{ not json")
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        status, _ = self._request("GET", "/api/unknown")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _ = self._request("POST", "/api/books/1", {})
        self.assertEqual(status, 405)
        status, _ = self._request("DELETE", "/api/books")
        self.assertEqual(status, 405)
        status, _ = self._request("PUT", "/api/books")
        self.assertEqual(status, 405)
        status, _ = self._request("DELETE", "/api/members")
        self.assertEqual(status, 405)
        status, _ = self._request("PUT", "/api/loans")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    if any(a in ("test", "--test", "-t") for a in sys.argv[1:]):
        unittest.main(argv=[sys.argv[0]])
    else:
        run_server()
