import json
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DB_LOCK = threading.Lock()
DB_PATH = ":memory:"

def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    with DB_LOCK:
        conn.execute("CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT, year INTEGER, copies INTEGER NOT NULL DEFAULT 1)")
        conn.execute("CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE)")
        conn.execute("CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, member_id INTEGER NOT NULL, borrowed_at TEXT NOT NULL, due_date TEXT NOT NULL, returned_at TEXT)")
        conn.commit()
    return conn

DB = init_db()

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)

def validate_book(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    if not isinstance(data.get("title"), str) or not data["title"].strip():
        return None, "title is required and must be a non-empty string"
    if not isinstance(data.get("author"), str) or not data["author"].strip():
        return None, "author is required and must be a non-empty string"
    if "isbn" in data and data["isbn"] is not None and not isinstance(data["isbn"], str):
        return None, "isbn must be a string"
    if "year" in data and data["year"] is not None and not is_int(data["year"]):
        return None, "year must be an integer"
    if "copies" in data and not is_int(data["copies"]) or ("copies" in data and data["copies"] < 0):
        return None, "copies must be a non-negative integer"
    return {"title": data["title"].strip(), "author": data["author"].strip(), "isbn": data.get("isbn"), "year": data.get("year"), "copies": data.get("copies", 1)}, None

def validate_member(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        return None, "name is required and must be a non-empty string"
    if not isinstance(data.get("email"), str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", data["email"]):
        return None, "email is required and must be a valid email"
    return {"name": data["name"].strip(), "email": data["email"].strip()}, None

def validate_loan(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    if not is_int(data.get("book_id")):
        return None, "book_id is required and must be an integer"
    if not is_int(data.get("member_id")):
        return None, "member_id is required and must be an integer"
    due = data.get("due_date")
    if due is not None:
        if not isinstance(due, str):
            return None, "due_date must be an ISO date string"
        try:
            parse_iso(due)
        except ValueError:
            return None, "due_date must be a valid ISO date"
    return {"book_id": data["book_id"], "member_id": data["member_id"], "due_date": due}, None

def book_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "title": row["title"], "author": row["author"], "isbn": row["isbn"], "year": row["year"], "copies": row["copies"]}

def member_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}

def loan_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {"id": row["id"], "book_id": row["book_id"], "member_id": row["member_id"], "borrowed_at": row["borrowed_at"], "due_date": row["due_date"], "returned_at": row["returned_at"]}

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

    def error(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None, "Invalid Content-Length"
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return None, "Empty body"
        try:
            data = json.loads(raw.decode())
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def paging(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
        try:
            page = int(query.get("page", ["1"])[0])
            per_page = int(query.get("per_page", ["20"])[0])
        except ValueError:
            return 1, 20, "page and per_page must be integers"
        if page < 1 or per_page < 1 or per_page > 100:
            return 1, 20, "page must be >= 1 and per_page must be between 1 and 100"
        return page, per_page, None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        query = parse_qs(parsed.query)
        if parts == ["books"]:
            page, per_page, err = self.paging(query)
            if err:
                return self.error(400, err)
            q = query.get("q", [""])[0].strip()
            with DB_LOCK:
                if q:
                    rows = DB.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?", (f"%{q}%", f"%{q}%", per_page, (page - 1) * per_page)).fetchall()
                    total = DB.execute("SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?", (f"%{q}%", f"%{q}%")).fetchone()[0]
                else:
                    rows = DB.execute("SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                    total = DB.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            return self.send_json(200, {"items": [book_row(r) for r in rows], "page": page, "per_page": per_page, "total": total})
        if len(parts) == 2 and parts[0] == "books":
            try:
                bid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid book id")
            with DB_LOCK:
                row = DB.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
            if not row:
                return self.error(404, "Book not found")
            return self.send_json(200, book_row(row))
        if parts == ["members"]:
            page, per_page, err = self.paging(query)
            if err:
                return self.error(400, err)
            with DB_LOCK:
                rows = DB.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                total = DB.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            return self.send_json(200, {"items": [member_row(r) for r in rows], "page": page, "per_page": per_page, "total": total})
        if len(parts) == 2 and parts[0] == "members":
            try:
                mid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid member id")
            with DB_LOCK:
                row = DB.execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
            if not row:
                return self.error(404, "Member not found")
            return self.send_json(200, member_row(row))
        if parts == ["loans"]:
            page, per_page, err = self.paging(query)
            if err:
                return self.error(400, err)
            with DB_LOCK:
                rows = DB.execute("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                total = DB.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
            return self.send_json(200, {"items": [loan_row(r) for r in rows], "page": page, "per_page": per_page, "total": total})
        if len(parts) == 2 and parts[0] == "loans":
            try:
                lid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid loan id")
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
            if not row:
                return self.error(404, "Loan not found")
            return self.send_json(200, loan_row(row))
        return self.error(404, "Not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        if parts == ["books"]:
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            clean, err = validate_book(data)  # type: ignore
            if err:
                return self.error(400, err)
            with DB_LOCK:
                cur = DB.execute("INSERT INTO books (title, author, isbn, year, copies) VALUES (?, ?, ?, ?, ?)", (clean["title"], clean["author"], clean["isbn"], clean["year"], clean["copies"]))
                DB.commit()
                row = DB.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
            return self.send_json(201, book_row(row))
        if parts == ["members"]:
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            clean, err = validate_member(data)  # type: ignore
            if err:
                return self.error(400, err)
            try:
                with DB_LOCK:
                    cur = DB.execute("INSERT INTO members (name, email) VALUES (?, ?)", (clean["name"], clean["email"]))
                    DB.commit()
                    row = DB.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
            except sqlite3.IntegrityError:
                return self.error(409, "Email already exists")
            return self.send_json(201, member_row(row))
        if parts == ["loans"]:
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            clean, err = validate_loan(data)  # type: ignore
            if err:
                return self.error(400, err)
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id=?", (clean["book_id"],)).fetchone():
                    return self.error(404, "Book not found")
                if not DB.execute("SELECT 1 FROM members WHERE id=?", (clean["member_id"],)).fetchone():
                    return self.error(404, "Member not found")
                open_count = DB.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_at IS NULL", (clean["member_id"],)).fetchone()[0]
                if open_count >= 3:
                    return self.error(409, "Member already has 3 open loans")
                borrowed = datetime.now(timezone.utc)
                due = clean["due_date"] or (borrowed + timedelta(days=14)).isoformat()
                cur = DB.execute("INSERT INTO loans (book_id, member_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)", (clean["book_id"], clean["member_id"], borrowed.isoformat(), due))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
            return self.send_json(201, loan_row(row))
        if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            try:
                lid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid loan id")
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
                if not row:
                    return self.error(404, "Loan not found")
                if row["returned_at"]:
                    return self.error(400, "Loan already returned")
                DB.execute("UPDATE loans SET returned_at=? WHERE id=?", (now_iso(), lid))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
            return self.send_json(200, loan_row(row))
        return self.error(404, "Not found")

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            try:
                bid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid book id")
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            clean, err = validate_book(data)  # type: ignore
            if err:
                return self.error(400, err)
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id=?", (bid,)).fetchone():
                    return self.error(404, "Book not found")
                DB.execute("UPDATE books SET title=?, author=?, isbn=?, year=?, copies=? WHERE id=?", (clean["title"], clean["author"], clean["isbn"], clean["year"], clean["copies"], bid))
                DB.commit()
                row = DB.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
            return self.send_json(200, book_row(row))
        if len(parts) == 2 and parts[0] == "members":
            try:
                mid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid member id")
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            clean, err = validate_member(data)  # type: ignore
            if err:
                return self.error(400, err)
            try:
                with DB_LOCK:
                    if not DB.execute("SELECT 1 FROM members WHERE id=?", (mid,)).fetchone():
                        return self.error(404, "Member not found")
                    DB.execute("UPDATE members SET name=?, email=? WHERE id=?", (clean["name"], clean["email"], mid))
                    DB.commit()
                    row = DB.execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
            except sqlite3.IntegrityError:
                return self.error(409, "Email already exists")
            return self.send_json(200, member_row(row))
        if len(parts) == 2 and parts[0] == "loans":
            try:
                lid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid loan id")
            data, err = self.read_json()
            if err:
                return self.error(400, err)
            if not isinstance(data.get("due_date"), str):
                return self.error(400, "due_date is required and must be a string")
            try:
                parse_iso(data["due_date"])
            except ValueError:
                return self.error(400, "due_date must be a valid ISO date")
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM loans WHERE id=?", (lid,)).fetchone():
                    return self.error(404, "Loan not found")
                DB.execute("UPDATE loans SET due_date=? WHERE id=?", (data["due_date"], lid))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
            return self.send_json(200, loan_row(row))
        return self.error(404, "Not found")

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] in ("books", "members", "loans"):
            try:
                rid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid id")
            table = parts[0]
            with DB_LOCK:
                if not DB.execute(f"SELECT 1 FROM {table} WHERE id=?", (rid,)).fetchone():
                    return self.error(404, f"{table[:-1].capitalize()} not found")
                DB.execute(f"DELETE FROM {table} WHERE id=?", (rid,))
                DB.commit()
            return self.send_json(200, {"deleted": True, "id": rid})
        return self.error(404, "Not found")

def free_port() -> int:
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port

class ApiTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", free_port()), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_books_crud_search_paging(self) -> None:
        s, b1 = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "year": 2020})
        self.assertEqual(s, 201)
        s, b2 = self.request("POST", "/books", {"title": "Python Advanced", "author": "Bob", "year": 2021})
        self.assertEqual(s, 201)
        s, got = self.request("GET", f"/books/{b1['id']}")
        self.assertEqual((s, got["title"]), (200, "Python Basics"))
        s, lst = self.request("GET", "/books?page=1&per_page=1")
        self.assertEqual((s, lst["total"], len(lst["items"])), (200, 2, 1))
        s, found = self.request("GET", "/books?q=Alice")
        self.assertEqual((s, len(found["items"])), (200, 1))
        s, upd = self.request("PUT", f"/books/{b1['id']}", {"title": "Python Basics 2", "author": "Alice", "year": 2022})
        self.assertEqual((s, upd["title"]), (200, "Python Basics 2"))
        s, bad = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(s, 400)
        s, del = self.request("DELETE", f"/books/{b2['id']}")
        self.assertEqual(s, 200)
        s, _ = self.request("GET", f"/books/{b2['id']}")
        self.assertEqual(s, 404)

    def test_members_crud(self) -> None:
        s, m = self.request("POST", "/members", {"name": "Carol", "email": "carol@example.com"})
        self.assertEqual(s, 201)
        s, got = self.request("GET", f"/members/{m['id']}")
        self.assertEqual((s, got["email"]), (200, "carol@example.com"))
        s, lst = self.request("GET", "/members")
        self.assertEqual(s, 200)
        s, upd = self.request("PUT", f"/members/{m['id']}", {"name": "Carol Smith", "email": "carol@example.com"})
        self.assertEqual((s, upd["name"]), (200, "Carol Smith"))
        s, bad = self.request("POST", "/members", {"name": "Bad", "email": "invalid"})
        self.assertEqual(s, 400)
        s, dup = self.request("POST", "/members", {"name": "Dup", "email": "carol@example.com"})
        self.assertEqual(s, 409)
        s, _ = self.request("DELETE", f"/members/{m['id']}")
        self.assertEqual(s, 200)
        s, _ = self.request("GET", f"/members/{m['id']}")
        self.assertEqual(s, 404)

    def test_loans_borrow_return_limit(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Loan Book", "author": "Loan Author"})
        _, member = self.request("POST", "/members", {"name": "Dave", "email": "dave@example.com"})
        loans: List[Dict[str, Any]] = []
        for _ in range(3):
            s, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(s, 201)
            self.assertIsNotNone(loan["due_date"])
            loans.append(loan)
        s, _ = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(s, 409)
        s, got = self.request("GET", f"/loans/{loans[0]['id']}")
        self.assertEqual(s, 200)
        s, lst = self.request("GET", "/loans")
        self.assertEqual(s, 200)
        s, upd = self.request("PUT", f"/loans/{loans[0]['id']}", {"due_date": "2030-01-01T00:00:00+00:00"})
        self.assertEqual((s, upd["due_date"]), (200, "2030-01-01T00:00:00+00:00"))
        s, ret = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual((s, ret["returned_at"] is not None), (200, True))
        s, _ = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(s, 400)
        s, _ = self.request("DELETE", f"/loans/{loans[1]['id']}")
        self.assertEqual(s, 200)
        s, _ = self.request("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(s, 404)

if __name__ == "__main__":
    unittest.main()
