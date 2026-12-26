import json
import re
import sqlite3
import threading
import socket
import urllib.request
import urllib.error
import unittest
import os
import tempfile
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT,
            published_year INTEGER
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL REFERENCES members(id),
            book_id INTEGER NOT NULL REFERENCES books(id),
            loan_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT
        );
    """)
    conn.commit()
    conn.close()


def db_connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def is_valid_email(value: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


def make_handler(db_path: str) -> type:
    class LibraryHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            pass

        def send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def error(self, status: int, message: str) -> None:
            self.send_json(status, {"error": message})

        def read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[int]]:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return None, 400
            if length <= 0:
                return None, 400
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                return None, 400
            if not isinstance(data, dict):
                return None, 400
            return data, None

        def parse_paging(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
            try:
                page = int(query.get("page", ["1"])[0])
                per_page = int(query.get("per_page", ["10"])[0])
            except ValueError:
                return 1, 10, "page and per_page must be integers"
            if page < 1 or per_page < 1 or per_page > 100:
                return 1, 10, "page must be >= 1 and per_page must be between 1 and 100"
            return page, per_page, None

        def paged(self, rows: List[Dict[str, Any]], page: int, per_page: int) -> Dict[str, Any]:
            total = len(rows)
            start = (page - 1) * per_page
            return {
                "items": rows[start:start + per_page],
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page if total else 0,
            }

        def validate_book(self, data: Dict[str, Any], partial: bool = False) -> Optional[str]:
            if not partial or "title" in data:
                if not isinstance(data.get("title"), str) or not data.get("title", "").strip():
                    return "title is required and must be a non-empty string"
            if not partial or "author" in data:
                if not isinstance(data.get("author"), str) or not data.get("author", "").strip():
                    return "author is required and must be a non-empty string"
            if "isbn" in data and data["isbn"] is not None and not isinstance(data["isbn"], str):
                return "isbn must be a string or null"
            if "published_year" in data and data["published_year"] is not None:
                if not isinstance(data["published_year"], int) or isinstance(data["published_year"], bool):
                    return "published_year must be an integer or null"
            return None

        def validate_member(self, data: Dict[str, Any], partial: bool = False) -> Optional[str]:
            if not partial or "name" in data:
                if not isinstance(data.get("name"), str) or not data.get("name", "").strip():
                    return "name is required and must be a non-empty string"
            if not partial or "email" in data:
                if not isinstance(data.get("email"), str) or not is_valid_email(data.get("email", "")):
                    return "email is required and must be a valid email address"
            return None

        def do_GET(self) -> None:
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            query = parse_qs(parsed.query)
            parts = [p for p in path.split("/") if p]
            try:
                if parts == ["books"]:
                    page, per_page, err = self.parse_paging(query)
                    if err:
                        self.error(400, err); return
                    q = query.get("q", [None])[0] or query.get("search", [None])[0] or ""
                    conn = db_connect(db_path)
                    if q:
                        rows = conn.execute(
                            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id",
                            (f"%{q}%", f"%{q}%"),
                        ).fetchall()
                    else:
                        rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
                    conn.close()
                    self.send_json(200, self.paged([dict(r) for r in rows], page, per_page)); return
                if len(parts) == 2 and parts[0] == "books":
                    try:
                        book_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid book id"); return
                    conn = db_connect(db_path)
                    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                    conn.close()
                    if not row:
                        self.error(404, "book not found"); return
                    self.send_json(200, dict(row)); return
                if parts == ["members"]:
                    page, per_page, err = self.parse_paging(query)
                    if err:
                        self.error(400, err); return
                    conn = db_connect(db_path)
                    rows = conn.execute("SELECT * FROM members ORDER BY id").fetchall()
                    conn.close()
                    self.send_json(200, self.paged([dict(r) for r in rows], page, per_page)); return
                if len(parts) == 2 and parts[0] == "members":
                    try:
                        member_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid member id"); return
                    conn = db_connect(db_path)
                    row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                    conn.close()
                    if not row:
                        self.error(404, "member not found"); return
                    self.send_json(200, dict(row)); return
                if parts == ["loans"]:
                    page, per_page, err = self.parse_paging(query)
                    if err:
                        self.error(400, err); return
                    conn = db_connect(db_path)
                    rows = conn.execute("SELECT * FROM loans ORDER BY id").fetchall()
                    conn.close()
                    self.send_json(200, self.paged([dict(r) for r in rows], page, per_page)); return
                if len(parts) == 2 and parts[0] == "loans":
                    try:
                        loan_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid loan id"); return
                    conn = db_connect(db_path)
                    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                    conn.close()
                    if not row:
                        self.error(404, "loan not found"); return
                    self.send_json(200, dict(row)); return
                self.error(404, "route not found")
            except Exception:
                self.error(500, "internal server error")

        def do_POST(self) -> None:
            from urllib.parse import urlparse
            path = urlparse(self.path).path.rstrip("/") or "/"
            parts = [p for p in path.split("/") if p]
            try:
                if parts == ["books"]:
                    data, err_status = self.read_json()
                    if err_status or data is None:
                        self.error(400, "invalid JSON body"); return
                    err = self.validate_book(data)
                    if err:
                        self.error(400, err); return
                    conn = db_connect(db_path)
                    cur = conn.execute(
                        "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                        (data["title"].strip(), data["author"].strip(), data.get("isbn"), data.get("published_year")),
                    )
                    conn.commit()
                    row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
                    conn.close()
                    self.send_json(201, dict(row)); return
                if parts == ["members"]:
                    data, err_status = self.read_json()
                    if err_status or data is None:
                        self.error(400, "invalid JSON body"); return
                    err = self.validate_member(data)
                    if err:
                        self.error(400, err); return
                    conn = db_connect(db_path)
                    try:
                        cur = conn.execute(
                            "INSERT INTO members (name, email) VALUES (?, ?)",
                            (data["name"].strip(), data["email"].strip()),
                        )
                        conn.commit()
                        row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
                    except sqlite3.IntegrityError:
                        conn.close()
                        self.error(409, "email already exists"); return
                    conn.close()
                    self.send_json(201, dict(row)); return
                if parts == ["loans"]:
                    data, err_status = self.read_json()
                    if err_status or data is None:
                        self.error(400, "invalid JSON body"); return
                    if not isinstance(data.get("member_id"), int) or isinstance(data.get("member_id"), bool):
                        self.error(400, "member_id must be an integer"); return
                    if not isinstance(data.get("book_id"), int) or isinstance(data.get("book_id"), bool):
                        self.error(400, "book_id must be an integer"); return
                    conn = db_connect(db_path)
                    if not conn.execute("SELECT 1 FROM members WHERE id = ?", (data["member_id"],)).fetchone():
                        conn.close(); self.error(404, "member not found"); return
                    if not conn.execute("SELECT 1 FROM books WHERE id = ?", (data["book_id"],)).fetchone():
                        conn.close(); self.error(404, "book not found"); return
                    open_count = conn.execute(
                        "SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL",
                        (data["member_id"],),
                    ).fetchone()[0]
                    if open_count >= 3:
                        conn.close(); self.error(409, "member already has 3 open loans"); return
                    if conn.execute(
                        "SELECT 1 FROM loans WHERE member_id = ? AND book_id = ? AND return_date IS NULL",
                        (data["member_id"], data["book_id"]),
                    ).fetchone():
                        conn.close(); self.error(409, "member already has this book on loan"); return
                    today = date.today()
                    cur = conn.execute(
                        "INSERT INTO loans (member_id, book_id, loan_date, due_date, return_date) VALUES (?, ?, ?, ?, NULL)",
                        (data["member_id"], data["book_id"], today.isoformat(), (today + timedelta(days=14)).isoformat()),
                    )
                    conn.commit()
                    row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
                    conn.close()
                    self.send_json(201, dict(row)); return
                if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                    try:
                        loan_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid loan id"); return
                    conn = db_connect(db_path)
                    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                    if not row:
                        conn.close(); self.error(404, "loan not found"); return
                    if row["return_date"]:
                        conn.close(); self.error(409, "loan already returned"); return
                    conn.execute("UPDATE loans SET return_date = ? WHERE id = ?", (date.today().isoformat(), loan_id))
                    conn.commit()
                    row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                    conn.close()
                    self.send_json(200, dict(row)); return
                self.error(404, "route not found")
            except Exception:
                self.error(500, "internal server error")

        def do_PUT(self) -> None:
            from urllib.parse import urlparse
            path = urlparse(self.path).path.rstrip("/") or "/"
            parts = [p for p in path.split("/") if p]
            try:
                if len(parts) == 2 and parts[0] == "books":
                    try:
                        book_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid book id"); return
                    data, err_status = self.read_json()
                    if err_status or data is None:
                        self.error(400, "invalid JSON body"); return
                    err = self.validate_book(data, partial=True)
                    if err:
                        self.error(400, err); return
                    if not data:
                        self.error(400, "no fields to update"); return
                    conn = db_connect(db_path)
                    if not conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
                        conn.close(); self.error(404, "book not found"); return
                    fields = []
                    values: List[Any] = []
                    for key in ("title", "author", "isbn", "published_year"):
                        if key in data:
                            fields.append(f"{key} = ?")
                            values.append(data[key].strip() if isinstance(data[key], str) else data[key])
                    conn.execute(f"UPDATE books SET {', '.join(fields)} WHERE id = ?", values + [book_id])
                    conn.commit()
                    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                    conn.close()
                    self.send_json(200, dict(row)); return
                if len(parts) == 2 and parts[0] == "members":
                    try:
                        member_id = int(parts[1])
                    except ValueError:
                        self.error(400, "invalid member id"); return
                    data, err_status = self.read_json()
                    if err_status or data is None:
                        self.error(400, "invalid JSON body"); return
                    err = self.validate_member(data, partial=True)
                    if err:
                        self.error(400, err); return
                    if not data:
                        self.error(400, "no fields to update"); return
                    conn = db_connect(db_path)
                    if not conn.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone():
                        conn.close(); self.error(404, "member not found"); return
                    fields = []
                    values: List[Any] = []
                    for key in ("name", "email"):
                        if key in data:
                            fields.append(f"{key} = ?")
                            values.append(data[key].strip())
                    try:
                        conn.execute(f"UPDATE members SET {', '.join(fields)} WHERE id = ?", values + [member_id])
                        conn.commit()
                    except sqlite3.IntegrityError:
                        conn.close(); self.error(409, "email already exists"); return
                    row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                    conn.close()
                    self.send_json(200, dict(row)); return
                if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
                    self.do_POST(); return
                self.error(404, "route not found")
            except Exception:
                self.error(500, "internal server error")

        def do_DELETE(self) -> None:
            from urllib.parse import urlparse
            path = urlparse(self.path).path.rstrip("/") or "/"
            parts = [p for p in path.split("/") if p]
            try:
                if len(parts) == 2 and parts[0] in ("books", "members", "loans"):
                    try:
                        item_id = int(parts[1])
                    except ValueError:
                        self.error(400, f"invalid {parts[0]} id"); return
                    conn = db_connect(db_path)
                    if not conn.execute(f"SELECT 1 FROM {parts[0]} WHERE id = ?", (item_id,)).fetchone():
                        conn.close(); self.error(404, f"{parts[0]} not found"); return
                    try:
                        conn.execute(f"DELETE FROM {parts[0]} WHERE id = ?", (item_id,))
                        conn.commit()
                    except sqlite3.IntegrityError:
                        conn.close(); self.error(409, "resource is referenced by a loan"); return
                    conn.close()
                    self.send_response(204)
                    self.end_headers(); return
                self.error(404, "route not found")
            except Exception:
                self.error(500, "internal server error")

    return LibraryHandler


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LibraryApiTest(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        fd, cls.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(cls.db_path)
        port = free_port()
        cls.server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(cls.db_path))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        os.unlink(cls.db_path)

    def request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                body = resp.read()
                return resp.status, json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, json.loads(body) if body else None

    def test_books_crud_search_paging(self) -> None:
        status, book = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "isbn": "111", "published_year": 2020})
        self.assertEqual(status, 201)
        status, book2 = self.request("POST", "/books", {"title": "Cooking Guide", "author": "Bob"})
        self.assertEqual(status, 201)
        status, got = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200); self.assertEqual(got["title"], "Python Basics")
        status, lst = self.request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200); self.assertEqual(len(lst["items"]), 1); self.assertEqual(lst["total"], 2)
        status, search = self.request("GET", "/books?q=Python")
        self.assertEqual(status, 200); self.assertEqual(search["total"], 1)
        status, search2 = self.request("GET", "/books?q=Bob")
        self.assertEqual(status, 200); self.assertEqual(search2["total"], 1)
        status, updated = self.request("PUT", f"/books/{book['id']}", {"title": "Python Advanced"})
        self.assertEqual(status, 200); self.assertEqual(updated["title"], "Python Advanced")
        status, err = self.request("POST", "/books", {"title": ""})
        self.assertEqual(status, 400); self.assertIn("error", err)
        status, err = self.request("GET", "/books/9999")
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", f"/books/{book2['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/books/{book2['id']}")
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, member = self.request("POST", "/members", {"name": "Carol", "email": "carol@example.com"})
        self.assertEqual(status, 201)
        status, dup = self.request("POST", "/members", {"name": "Other", "email": "carol@example.com"})
        self.assertEqual(status, 409)
        status, bad = self.request("POST", "/members", {"name": "Bad", "email": "not-an-email"})
        self.assertEqual(status, 400)
        status, got = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200); self.assertEqual(got["email"], "carol@example.com")
        status, lst = self.request("GET", "/members")
        self.assertEqual(status, 200); self.assertGreaterEqual(lst["total"], 1)
        status, updated = self.request("PUT", f"/members/{member['id']}", {"name": "Caroline"})
        self.assertEqual(status, 200); self.assertEqual(updated["name"], "Caroline")
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_loans_borrow_return_and_limit(self) -> None:
        _, member = self.request("POST", "/members", {"name": "Dave", "email": "dave@example.com"})
        book_ids: List[int] = []
        for i in range(4):
            _, b = self.request("POST", "/books", {"title": f"Loan Book {i}", "author": "Author"})
            book_ids.append(b["id"])
        loans: List[Dict[str, Any]] = []
        for bid in book_ids[:3]:
            status, loan = self.request("POST", "/loans", {"member_id": member["id"], "book_id": bid})
            self.assertEqual(status, 201)
            self.assertIn("due_date", loan)
            loans.append(loan)
        status, err = self.request("POST", "/loans", {"member_id": member["id"], "book_id": book_ids[3]})
        self.assertEqual(status, 409)
        status, lst = self.request("GET", "/loans")
        self.assertEqual(status, 200); self.assertGreaterEqual(lst["total"], 3)
        status, got = self.request("GET", f"/loans/{loans[0]['id']}")
        self.assertEqual(status, 200); self.assertIsNone(got["return_date"])
        status, returned = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 200); self.assertIsNotNone(returned["return_date"])
        status, again = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 409)
        status, err = self.request("POST", "/loans", {"member_id": 9999, "book_id": book_ids[0]})
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", f"/loans/{loans[1]['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/loans/{loans[1]['id']}")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
