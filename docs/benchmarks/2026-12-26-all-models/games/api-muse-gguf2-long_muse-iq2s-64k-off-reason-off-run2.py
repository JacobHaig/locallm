import json
import re
import sqlite3
import threading
import urllib.request
import urllib.error
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import unittest


DB_LOCK = threading.Lock()
DB_PATH = ":memory:"

def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    with DB_LOCK:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS books ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "title TEXT NOT NULL,"
            "author TEXT NOT NULL,"
            "isbn TEXT,"
            "published_year INTEGER,"
            "copies INTEGER NOT NULL DEFAULT 1)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS members ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "name TEXT NOT NULL,"
            "email TEXT NOT NULL UNIQUE,"
            "phone TEXT)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS loans ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "book_id INTEGER NOT NULL,"
            "member_id INTEGER NOT NULL,"
            "borrowed_date TEXT NOT NULL,"
            "due_date TEXT NOT NULL,"
            "returned_date TEXT,"
            "status TEXT NOT NULL DEFAULT 'open')"
        )
        conn.commit()
    return conn


DB = init_db()

def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)

def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        limit = int(query.get("limit", ["20"])[0])
    except ValueError:
        raise ValueError("page and limit must be integers")
    if page < 1 or limit < 1 or limit > 100:
        raise ValueError("page must be >= 1 and limit must be between 1 and 100")
    return page, limit

def validate_book(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    title = data.get("title")
    author = data.get("author")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title is required and must be a non-empty string")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("author is required and must be a non-empty string")
    isbn = data.get("isbn")
    if isbn is not None and (not isinstance(isbn, str) or not isbn.strip()):
        raise ValueError("isbn must be a non-empty string")
    published_year = data.get("published_year")
    if published_year is not None and (not isinstance(published_year, int) or isinstance(published_year, bool) or published_year < 0 or published_year > 9999):
        raise ValueError("published_year must be an integer between 0 and 9999")
    copies = data.get("copies", 1)
    if not isinstance(copies, int) or isinstance(copies, bool) or copies < 0:
        raise ValueError("copies must be an integer >= 0")
    return {"title": title.strip(), "author": author.strip(), "isbn": isbn, "published_year": published_year, "copies": copies}

def validate_member(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    name = data.get("name")
    email = data.get("email")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name is required and must be a non-empty string")
    if not isinstance(email, str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
        raise ValueError("email is required and must be a valid email address")
    phone = data.get("phone")
    if phone is not None and (not isinstance(phone, str) or not phone.strip()):
        raise ValueError("phone must be a non-empty string")
    return {"name": name.strip(), "email": email.strip(), "phone": phone}

def validate_loan(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    book_id = data.get("book_id")
    member_id = data.get("member_id")
    if not isinstance(book_id, int) or isinstance(book_id, bool):
        raise ValueError("book_id is required and must be an integer")
    if not isinstance(member_id, int) or isinstance(member_id, bool):
        raise ValueError("member_id is required and must be an integer")
    return {"book_id": book_id, "member_id": member_id}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def read_json(self) -> Dict[str, Any]:
        content_type = self.headers.get("Content-Type", "")
        if "application/json" not in content_type:
            raise ValueError("Content-Type must be application/json")
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            raise ValueError("Empty request body")
        try:
            data = json.loads(raw.decode())
        except Exception:
            raise ValueError("Invalid JSON")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        try:
            self.handle_get()
        except ValueError as e:
            self.send_error_json(400, str(e))
        except Exception as e:
            self.send_error_json(500, str(e))

    def do_POST(self) -> None:
        try:
            self.handle_post()
        except ValueError as e:
            self.send_error_json(400, str(e))
        except Exception as e:
            self.send_error_json(500, str(e))

    def do_PUT(self) -> None:
        try:
            self.handle_put()
        except ValueError as e:
            self.send_error_json(400, str(e))
        except Exception as e:
            self.send_error_json(500, str(e))

    def do_DELETE(self) -> None:
        try:
            self.handle_delete()
        except ValueError as e:
            self.send_error_json(400, str(e))
        except Exception as e:
            self.send_error_json(500, str(e))

    def handle_get(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/books":
            page, limit = parse_paging(query)
            q = query.get("q", [None])[0]
            with DB_LOCK:
                if q:
                    total = DB.execute("SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?", (f"%{q}%", f"%{q}%")).fetchone()[0]
                    rows = DB.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?", (f"%{q}%", f"%{q}%", limit, (page - 1) * limit)).fetchall()
                else:
                    total = DB.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                    rows = DB.execute("SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        m = re.match(r"^/books/(\d+)$", path)
        if m:
            with DB_LOCK:
                row = DB.execute("SELECT * FROM books WHERE id = ?", (int(m.group(1)),)).fetchone()
            if not row:
                self.send_error_json(404, "Book not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        if path == "/members":
            page, limit = parse_paging(query)
            q = query.get("q", [None])[0]
            with DB_LOCK:
                if q:
                    total = DB.execute("SELECT COUNT(*) FROM members WHERE name LIKE ? OR email LIKE ?", (f"%{q}%", f"%{q}%")).fetchone()[0]
                    rows = DB.execute("SELECT * FROM members WHERE name LIKE ? OR email LIKE ? ORDER BY id LIMIT ? OFFSET ?", (f"%{q}%", f"%{q}%", limit, (page - 1) * limit)).fetchall()
                else:
                    total = DB.execute("SELECT COUNT(*) FROM members").fetchone()[0]
                    rows = DB.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        m = re.match(r"^/members/(\d+)$", path)
        if m:
            with DB_LOCK:
                row = DB.execute("SELECT * FROM members WHERE id = ?", (int(m.group(1)),)).fetchone()
            if not row:
                self.send_error_json(404, "Member not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        if path == "/loans":
            page, limit = parse_paging(query)
            with DB_LOCK:
                total = DB.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
                rows = DB.execute("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        m = re.match(r"^/loans/(\d+)$", path)
        if m:
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (int(m.group(1)),)).fetchone()
            if not row:
                self.send_error_json(404, "Loan not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        self.send_error_json(404, "Not found")

    def handle_post(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/books":
            data = validate_book(self.read_json())
            with DB_LOCK:
                cur = DB.execute("INSERT INTO books (title, author, isbn, published_year, copies) VALUES (?, ?, ?, ?, ?)", (data["title"], data["author"], data["isbn"], data["published_year"], data["copies"]))
                DB.commit()
                row = DB.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row))
            return
        if path == "/members":
            data = validate_member(self.read_json())
            with DB_LOCK:
                try:
                    cur = DB.execute("INSERT INTO members (name, email, phone) VALUES (?, ?, ?)", (data["name"], data["email"], data["phone"]))
                    DB.commit()
                except sqlite3.IntegrityError:
                    self.send_error_json(409, "Email already exists")
                    return
                row = DB.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row))
            return
        if path == "/loans":
            data = validate_loan(self.read_json())
            with DB_LOCK:
                book = DB.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
                if not book:
                    self.send_error_json(404, "Book not found")
                    return
                member = DB.execute("SELECT * FROM members WHERE id = ?", (data["member_id"],)).fetchone()
                if not member:
                    self.send_error_json(404, "Member not found")
                    return
                open_count = DB.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (data["member_id"],)).fetchone()[0]
                if open_count >= 3:
                    self.send_error_json(409, "Member already has 3 open loans")
                    return
                borrowed = DB.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (data["book_id"],)).fetchone()[0]
                if borrowed >= book["copies"]:
                    self.send_error_json(409, "No copies available")
                    return
                today = date.today()
                cur = DB.execute("INSERT INTO loans (book_id, member_id, borrowed_date, due_date, status) VALUES (?, ?, ?, ?, 'open')", (data["book_id"], data["member_id"], today.isoformat(), (today + timedelta(days=14)).isoformat()))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row))
            return
        m = re.match(r"^/loans/(\d+)/return$", path)
        if m:
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (int(m.group(1)),)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found")
                    return
                if row["status"] != "open":
                    self.send_error_json(409, "Loan already returned")
                    return
                DB.execute("UPDATE loans SET status = 'returned', returned_date = ? WHERE id = ?", (date.today().isoformat(), int(m.group(1))))
                DB.commit()
                updated = DB.execute("SELECT * FROM loans WHERE id = ?", (int(m.group(1)),)).fetchone()
            self.send_json(200, row_to_dict(updated))
            return
        self.send_error_json(404, "Not found")

    def handle_put(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        m = re.match(r"^/books/(\d+)$", path)
        if m:
            data = validate_book(self.read_json())
            with DB_LOCK:
                if not DB.execute("SELECT * FROM books WHERE id = ?", (int(m.group(1)),)).fetchone():
                    self.send_error_json(404, "Book not found")
                    return
                DB.execute("UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ?, copies = ? WHERE id = ?", (data["title"], data["author"], data["isbn"], data["published_year"], data["copies"], int(m.group(1))))
                DB.commit()
                row = DB.execute("SELECT * FROM books WHERE id = ?", (int(m.group(1)),)).fetchone()
            self.send_json(200, row_to_dict(row))
            return
        m = re.match(r"^/members/(\d+)$", path)
        if m:
            data = validate_member(self.read_json())
            with DB_LOCK:
                if not DB.execute("SELECT * FROM members WHERE id = ?", (int(m.group(1)),)).fetchone():
                    self.send_error_json(404, "Member not found")
                    return
                try:
                    DB.execute("UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?", (data["name"], data["email"], data["phone"], int(m.group(1))))
                    DB.commit()
                except sqlite3.IntegrityError:
                    self.send_error_json(409, "Email already exists")
                    return
                row = DB.execute("SELECT * FROM members WHERE id = ?", (int(m.group(1)),)).fetchone()
            self.send_json(200, row_to_dict(row))
            return
        self.send_error_json(404, "Not found")

    def handle_delete(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        m = re.match(r"^/books/(\d+)$", path)
        if m:
            with DB_LOCK:
                if not DB.execute("SELECT * FROM books WHERE id = ?", (int(m.group(1)),)).fetchone():
                    self.send_error_json(404, "Book not found")
                    return
                if DB.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'open'", (int(m.group(1)),)).fetchone()[0] > 0:
                    self.send_error_json(409, "Book has open loans")
                    return
                DB.execute("DELETE FROM books WHERE id = ?", (int(m.group(1)),))
                DB.commit()
            self.send_no_content()
            return
        m = re.match(r"^/members/(\d+)$", path)
        if m:
            with DB_LOCK:
                if not DB.execute("SELECT * FROM members WHERE id = ?", (int(m.group(1)),)).fetchone():
                    self.send_error_json(404, "Member not found")
                    return
                if DB.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND status = 'open'", (int(m.group(1)),)).fetchone()[0] > 0:
                    self.send_error_json(409, "Member has open loans")
                    return
                DB.execute("DELETE FROM members WHERE id = ?", (int(m.group(1)),))
                DB.commit()
            self.send_no_content()
            return
        m = re.match(r"^/loans/(\d+)$", path)
        if m:
            with DB_LOCK:
                if not DB.execute("SELECT * FROM loans WHERE id = ?", (int(m.group(1)),)).fetchone():
                    self.send_error_json(404, "Loan not found")
                    return
                DB.execute("DELETE FROM loans WHERE id = ?", (int(m.group(1)),))
                DB.commit()
            self.send_no_content()
            return
        self.send_error_json(404, "Not found")

class LibraryTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        cls.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                return resp.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, json.loads(raw) if raw else None

    def test_books_crud_search_paging(self) -> None:
        status, book = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "copies": 5})
        self.assertEqual(status, 201)
        bid = book["id"]
        status, got = self.request("GET", f"/books/{bid}")
        self.assertEqual(status, 200)
        self.assertEqual(got["title"], "Python Basics")
        status, lst = self.request("GET", "/books?page=1&limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(lst["page"], 1)
        status, found = self.request("GET", "/books?q=Alice")
        self.assertEqual(status, 200)
        self.assertTrue(any(b["id"] == bid for b in found["items"]))
        status, found2 = self.request("GET", "/books?q=Python")
        self.assertTrue(any(b["id"] == bid for b in found2["items"]))
        status, updated = self.request("PUT", f"/books/{bid}", {"title": "Python Advanced", "author": "Alice", "copies": 5})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Python Advanced")
        status, err = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", err)
        status, err = self.request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", f"/books/{bid}")
        self.assertEqual(status, 204)

    def test_members_crud(self) -> None:
        status, member = self.request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        mid = member["id"]
        status, got = self.request("GET", f"/members/{mid}")
        self.assertEqual(status, 200)
        status, lst = self.request("GET", "/members?page=1&limit=10")
        self.assertEqual(status, 200)
        status, updated = self.request("PUT", f"/members/{mid}", {"name": "Bob Updated", "email": "bob@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Bob Updated")
        status, err = self.request("POST", "/members", {"name": "Bad", "email": "invalid"})
        self.assertEqual(status, 400)
        status, err = self.request("POST", "/members", {"name": "Dup", "email": "bob@example.com"})
        self.assertEqual(status, 409)
        status, _ = self.request("DELETE", f"/members/{mid}")
        self.assertEqual(status, 204)

    def test_loans_borrow_return_limit(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Loan Book", "author": "Carol", "copies": 10})
        _, member = self.request("POST", "/members", {"name": "Dave", "email": "dave@example.com"})
        bid, mid = book["id"], member["id"]
        loan_ids: List[int] = []
        for _ in range(3):
            status, loan = self.request("POST", "/loans", {"book_id": bid, "member_id": mid})
            self.assertEqual(status, 201)
            self.assertEqual(loan["status"], "open")
            self.assertIn("due_date", loan)
            loan_ids.append(loan["id"])
        status, err = self.request("POST", "/loans", {"book_id": bid, "member_id": mid})
        self.assertEqual(status, 409)
        status, lst = self.request("GET", "/loans?page=1&limit=10")
        self.assertEqual(status, 200)
        status, got = self.request("GET", f"/loans/{loan_ids[0]}")
        self.assertEqual(status, 200)
        status, returned = self.request("POST", f"/loans/{loan_ids[0]}/return")
        self.assertEqual(status, 200)
        self.assertEqual(returned["status"], "returned")
        self.assertIn("returned_date", returned)
        status, err = self.request("POST", f"/loans/{loan_ids[0]}/return")
        self.assertEqual(status, 409)
        status, err = self.request("POST", "/loans", {"book_id": 999999, "member_id": mid})
        self.assertEqual(status, 404)
        status, _ = self.request("DELETE", f"/loans/{loan_ids[0]}")
        self.assertEqual(status, 204)
        status, err = self.request("GET", "/loans/999999")
        self.assertEqual(status, 404)

if __name__ == "__main__":
    unittest.main()
