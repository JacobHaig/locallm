import json
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DB_PATH = "library.db"

def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT UNIQUE NOT NULL, published_year INTEGER, copies INTEGER NOT NULL DEFAULT 1)")
    conn.execute("CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL REFERENCES books(id), member_id INTEGER NOT NULL REFERENCES members(id), borrowed_date TEXT NOT NULL, due_date TEXT NOT NULL, returned_date TEXT)")
    conn.commit()
    conn.close()

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def parse_body(handler: BaseHTTPRequestHandler) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[int, Dict[str, Any]]]]:
    length = int(handler.headers.get("Content-Length", 0) or 0)
    if length == 0:
        return None, (400, {"error": "Empty body"})
    try:
        data = json.loads(handler.rfile.read(length).decode("utf-8"))
    except Exception:
        return None, (400, {"error": "Invalid JSON"})
    if not isinstance(data, dict):
        return None, (400, {"error": "JSON body must be an object"})
    return data, None

def is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)

def validate_book(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    if not partial or "title" in data:
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            return "title must be a non-empty string"
    if not partial or "author" in data:
        if not isinstance(data.get("author"), str) or not data["author"].strip():
            return "author must be a non-empty string"
    if not partial or "isbn" in data:
        if not isinstance(data.get("isbn"), str) or not data["isbn"].strip():
            return "isbn must be a non-empty string"
    if "published_year" in data and data["published_year"] is not None and not is_int(data["published_year"]):
        return "published_year must be an integer"
    if "copies" in data and (not is_int(data["copies"]) or data["copies"] < 0):
        return "copies must be a non-negative integer"
    return None

def validate_member(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    if not partial or "name" in data:
        if not isinstance(data.get("name"), str) or not data["name"].strip():
            return "name must be a non-empty string"
    if not partial or "email" in data:
        if not isinstance(data.get("email"), str) or "@" not in data["email"]:
            return "email must be a valid email string"
    return None

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status: int, obj: Any) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self.handle()

    def do_POST(self) -> None:
        self.handle()

    def do_PUT(self) -> None:
        self.handle()

    def do_DELETE(self) -> None:
        self.handle()

    def handle(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        query = parse_qs(parsed.query)
        method = self.command

        # Books
        if parts and parts[0] == "books":
            if len(parts) == 1:
                if method == "GET":
                    self.list_books(query)
                elif method == "POST":
                    self.create_book()
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            if len(parts) == 2:
                try:
                    bid = int(parts[1])
                except ValueError:
                    self.send_json(400, {"error": "Invalid book id"})
                    return
                if method == "GET":
                    self.get_book(bid)
                elif method == "PUT":
                    self.update_book(bid)
                elif method == "DELETE":
                    self.delete_book(bid)
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            self.send_json(404, {"error": "Not found"})
            return

        # Members
        if parts and parts[0] == "members":
            if len(parts) == 1:
                if method == "GET":
                    self.list_members(query)
                elif method == "POST":
                    self.create_member()
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            if len(parts) == 2:
                try:
                    mid = int(parts[1])
                except ValueError:
                    self.send_json(400, {"error": "Invalid member id"})
                    return
                if method == "GET":
                    self.get_member(mid)
                elif method == "PUT":
                    self.update_member(mid)
                elif method == "DELETE":
                    self.delete_member(mid)
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            self.send_json(404, {"error": "Not found"})
            return

        # Loans
        if parts and parts[0] == "loans":
            if len(parts) == 1:
                if method == "GET":
                    self.list_loans(query)
                elif method == "POST":
                    self.borrow()
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            if len(parts) == 2:
                try:
                    lid = int(parts[1])
                except ValueError:
                    self.send_json(400, {"error": "Invalid loan id"})
                    return
                if method == "GET":
                    self.get_loan(lid)
                elif method == "DELETE":
                    self.delete_loan(lid)
                else:
                    self.send_json(405, {"error": "Method not allowed"})
                return
            if len(parts) == 3 and parts[2] == "return" and method == "POST":
                try:
                    lid = int(parts[1])
                except ValueError:
                    self.send_json(400, {"error": "Invalid loan id"})
                    return
                self.return_book(lid)
                return
            self.send_json(404, {"error": "Not found"})
            return

        self.send_json(404, {"error": "Not found"})

    def paging(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[Tuple[int, Dict[str, Any]]]]:
        try:
            page = int(query.get("page", ["1"])[0])
            limit = int(query.get("limit", ["20"])[0])
        except ValueError:
            return 1, 20, (400, {"error": "page and limit must be integers"})
        if page < 1 or limit < 1 or limit > 100:
            return 1, 20, (400, {"error": "page must be >=1 and limit between 1 and 100"})
        return page, limit, None

    def list_books(self, query: Dict[str, List[str]]) -> None:
        page, limit, err = self.paging(query)
        if err:
            self.send_json(*err)
            return
        q = query.get("q", [None])[0]
        conn = get_db()
        if q:
            rows = conn.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?", (f"%{q}%", f"%{q}%", limit, (page - 1) * limit)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?", (f"%{q}%", f"%{q}%")).fetchone()[0]
        else:
            rows = conn.execute("SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        conn.close()
        self.send_json(200, {"items": [dict(r) for r in rows], "page": page, "limit": limit, "total": total})

    def create_book(self) -> None:
        data, err = parse_body(self)
        if err:
            self.send_json(*err)
            return
        assert data is not None
        msg = validate_book(data)
        if msg:
            self.send_json(400, {"error": msg})
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO books (title, author, isbn, published_year, copies) VALUES (?, ?, ?, ?, ?)", (data["title"], data["author"], data["isbn"], data.get("published_year"), data.get("copies", 1)))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            conn.close()
            self.send_json(409, {"error": "isbn already exists"})
            return
        conn.close()
        self.send_json(201, dict(row))

    def get_book(self, bid: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM books WHERE id = ?", (bid,)).fetchone()
        conn.close()
        if not row:
            self.send_json(404, {"error": "Book not found"})
        else:
            self.send_json(200, dict(row))

    def update_book(self, bid: int) -> None:
        data, err = parse_body(self)
        if err:
            self.send_json(*err)
            return
        assert data is not None
        msg = validate_book(data, partial=True)
        if msg:
            self.send_json(400, {"error": msg})
            return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM books WHERE id = ?", (bid,)).fetchone():
            conn.close()
            self.send_json(404, {"error": "Book not found"})
            return
        fields = ["title", "author", "isbn", "published_year", "copies"]
        updates = {k: data[k] for k in fields if k in data}
        if not updates:
            conn.close()
            self.send_json(400, {"error": "No fields to update"})
            return
        try:
            conn.execute(f"UPDATE books SET {', '.join(k + ' = ?' for k in updates)} WHERE id = ?", (*updates.values(), bid))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            self.send_json(409, {"error": "isbn already exists"})
            return
        row = conn.execute("SELECT * FROM books WHERE id = ?", (bid,)).fetchone()
        conn.close()
        self.send_json(200, dict(row))

    def delete_book(self, bid: int) -> None:
        conn = get_db()
        cur = conn.execute("DELETE FROM books WHERE id = ?", (bid,))
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            self.send_json(404, {"error": "Book not found"})
        else:
            self.send_json(204, None) if False else self.send_response(204)

    def list_members(self, query: Dict[str, List[str]]) -> None:
        page, limit, err = self.paging(query)
        if err:
            self.send_json(*err)
            return
        conn = get_db()
        rows = conn.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        conn.close()
        self.send_json(200, {"items": [dict(r) for r in rows], "page": page, "limit": limit, "total": total})

    def create_member(self) -> None:
        data, err = parse_body(self)
        if err:
            self.send_json(*err)
            return
        assert data is not None
        msg = validate_member(data)
        if msg:
            self.send_json(400, {"error": msg})
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO members (name, email) VALUES (?, ?)", (data["name"], data["email"]))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            conn.close()
            self.send_json(409, {"error": "email already exists"})
            return
        conn.close()
        self.send_json(201, dict(row))

    def get_member(self, mid: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM members WHERE id = ?", (mid,)).fetchone()
        conn.close()
        if not row:
            self.send_json(404, {"error": "Member not found"})
        else:
            self.send_json(200, dict(row))

    def update_member(self, mid: int) -> None:
        data, err = parse_body(self)
        if err:
            self.send_json(*err)
            return
        assert data is not None
        msg = validate_member(data, partial=True)
        if msg:
            self.send_json(400, {"error": msg})
            return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM members WHERE id = ?", (mid,)).fetchone():
            conn.close()
            self.send_json(404, {"error": "Member not found"})
            return
        updates = {k: data[k] for k in ["name", "email"] if k in data}
        if not updates:
            conn.close()
            self.send_json(400, {"error": "No fields to update"})
            return
        try:
            conn.execute(f"UPDATE members SET {', '.join(k + ' = ?' for k in updates)} WHERE id = ?", (*updates.values(), mid))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            self.send_json(409, {"error": "email already exists"})
            return
        row = conn.execute("SELECT * FROM members WHERE id = ?", (mid,)).fetchone()
        conn.close()
        self.send_json(200, dict(row))

    def delete_member(self, mid: int) -> None:
        conn = get_db()
        cur = conn.execute("DELETE FROM members WHERE id = ?", (mid,))
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            self.send_json(404, {"error": "Member not found"})
        else:
            self.send_response(204)
            self.end_headers()

    def list_loans(self, query: Dict[str, List[str]]) -> None:
        page, limit, err = self.paging(query)
        if err:
            self.send_json(*err)
            return
        conn = get_db()
        rows = conn.execute("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (limit, (page - 1) * limit)).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        conn.close()
        self.send_json(200, {"items": [dict(r) for r in rows], "page": page, "limit": limit, "total": total})

    def get_loan(self, lid: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        conn.close()
        if not row:
            self.send_json(404, {"error": "Loan not found"})
        else:
            self.send_json(200, dict(row))

    def delete_loan(self, lid: int) -> None:
        conn = get_db()
        cur = conn.execute("DELETE FROM loans WHERE id = ?", (lid,))
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            self.send_json(404, {"error": "Loan not found"})
        else:
            self.send_response(204)
            self.end_headers()

    def borrow(self) -> None:
        data, err = parse_body(self)
        if err:
            self.send_json(*err)
            return
        assert data is not None
        if not is_int(data.get("book_id")) or not is_int(data.get("member_id")):
            self.send_json(400, {"error": "book_id and member_id must be integers"})
            return
        conn = get_db()
        book = conn.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
        member = conn.execute("SELECT * FROM members WHERE id = ?", (data["member_id"],)).fetchone()
        if not book:
            conn.close()
            self.send_json(404, {"error": "Book not found"})
            return
        if not member:
            conn.close()
            self.send_json(404, {"error": "Member not found"})
            return
        open_count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_date IS NULL", (data["member_id"],)).fetchone()[0]
        if open_count >= 3:
            conn.close()
            self.send_json(403, {"error": "Member already has 3 open loans"})
            return
        borrowed = date.today().isoformat()
        due = (date.today() + timedelta(days=14)).isoformat()
        cur = conn.execute("INSERT INTO loans (book_id, member_id, borrowed_date, due_date) VALUES (?, ?, ?, ?)", (data["book_id"], data["member_id"], borrowed, due))
        conn.commit()
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.close()
        self.send_json(201, dict(row))

    def return_book(self, lid: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        if not row:
            conn.close()
            self.send_json(404, {"error": "Loan not found"})
            return
        if row["returned_date"] is not None:
            conn.close()
            self.send_json(409, {"error": "Loan already returned"})
            return
        conn.execute("UPDATE loans SET returned_date = ? WHERE id = ?", (date.today().isoformat(), lid))
        conn.commit()
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (lid,)).fetchone()
        conn.close()
        self.send_json(200, dict(row))

    def log_message(self, format: str, *args: Any) -> None:
        pass

def run_server(port: int = 0) -> Tuple[ThreadingHTTPServer, threading.Thread]:
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread

class TestLibrary(unittest.TestCase):
    server: ThreadingHTTPServer
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server, _ = run_server(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def req(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        import urllib.request, urllib.error
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request) as resp:
                return resp.status, json.loads(resp.read().decode()) if resp.status != 204 else None
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            return e.code, json.loads(raw) if raw else None

    def test_books(self) -> None:
        s, b = self.req("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "978-1", "published_year": 1965, "copies": 2})
        self.assertEqual(s, 201)
        bid = b["id"]
        s, b = self.req("GET", f"/books/{bid}")
        self.assertEqual(s, 200)
        self.assertEqual(b["title"], "Dune")
        s, b = self.req("GET", "/books?q=Dune")
        self.assertEqual(b["total"], 1)
        s, b = self.req("GET", "/books?q=Herbert")
        self.assertEqual(b["total"], 1)
        s, b = self.req("GET", "/books?page=1&limit=1")
        self.assertEqual(s, 200)
        s, b = self.req("PUT", f"/books/{bid}", {"title": "Dune Messiah"})
        self.assertEqual(s, 200)
        self.assertEqual(b["title"], "Dune Messiah")
        s, b = self.req("POST", "/books", {"title": "", "author": "X", "isbn": "978-2"})
        self.assertEqual(s, 400)
        s, b = self.req("GET", "/books/99999")
        self.assertEqual(s, 404)
        s, _ = self.req("DELETE", f"/books/{bid}")
        self.assertEqual(s, 204)

    def test_members(self) -> None:
        s, m = self.req("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(s, 201)
        mid = m["id"]
        s, m = self.req("GET", f"/members/{mid}")
        self.assertEqual(s, 200)
        s, m = self.req("GET", "/members?page=1&limit=10")
        self.assertEqual(s, 200)
        s, m = self.req("PUT", f"/members/{mid}", {"name": "Alice Smith"})
        self.assertEqual(s, 200)
        s, m = self.req("POST", "/members", {"name": "Bad", "email": "no-at"})
        self.assertEqual(s, 400)
        s, _ = self.req("DELETE", f"/members/{mid}")
        self.assertEqual(s, 204)

    def test_loans(self) -> None:
        _, book = self.req("POST", "/books", {"title": "Test", "author": "Author", "isbn": "978-loan"})
        _, member = self.req("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        s, loan = self.req("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(s, 201)
        self.assertIn("due_date", loan)
        lid = loan["id"]
        s, loan = self.req("GET", f"/loans/{lid}")
        self.assertEqual(s, 200)
        s, loans = self.req("GET", "/loans?page=1&limit=10")
        self.assertEqual(s, 200)
        s, loan = self.req("POST", f"/loans/{lid}/return")
        self.assertEqual(s, 200)
        self.assertIsNotNone(loan["returned_date"])
        s, _ = self.req("DELETE", f"/loans/{lid}")
        self.assertEqual(s, 204)

    def test_loan_limit(self) -> None:
        _, member = self.req("POST", "/members", {"name": "Carol", "email": "carol@example.com"})
        ids = []
        for i in range(3):
            _, book = self.req("POST", "/books", {"title": f"B{i}", "author": "A", "isbn": f"978-limit-{i}"})
            ids.append(book["id"])
            s, _ = self.req("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(s, 201)
        _, book = self.req("POST", "/books", {"title": "Extra", "author": "A", "isbn": "978-limit-extra"})
        s, _ = self.req("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(s, 403)

if __name__ == "__main__":
    unittest.main()
