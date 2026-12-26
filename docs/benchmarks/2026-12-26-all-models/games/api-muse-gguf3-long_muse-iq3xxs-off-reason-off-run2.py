import json
import re
import sqlite3
import threading
import unittest
import urllib.request
import urllib.error
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs, unquote

DB_PATH: str = "library.db"

def init_db(path: str = DB_PATH) -> None:
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT NOT NULL UNIQUE,
                year INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_date TEXT
            );
        """)
        conn.commit()

def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)

def validate_book(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    if not isinstance(data, dict):
        return "Request body must be a JSON object"
    if not partial:
        for f in ("title", "author", "isbn", "year"):
            if f not in data:
                return f"Missing field: {f}"
    if "title" in data and (not isinstance(data["title"], str) or not data["title"].strip()):
        return "title must be a non-empty string"
    if "author" in data and (not isinstance(data["author"], str) or not data["author"].strip()):
        return "author must be a non-empty string"
    if "isbn" in data and (not isinstance(data["isbn"], str) or not data["isbn"].strip()):
        return "isbn must be a non-empty string"
    if "year" in data and (not is_int(data["year"]) or not (1450 <= data["year"] <= date.today().year + 1)):
        return "year must be an integer between 1450 and current year + 1"
    return None

def validate_member(data: Dict[str, Any], partial: bool = False) -> Optional[str]:
    if not isinstance(data, dict):
        return "Request body must be a JSON object"
    if not partial:
        for f in ("name", "email"):
            if f not in data:
                return f"Missing field: {f}"
    if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
        return "name must be a non-empty string"
    if "email" in data and (not isinstance(data["email"], str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"])):
        return "email must be a valid email address"
    return None

def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["10"])[0])
    except ValueError:
        raise ValueError("page and per_page must be integers")
    if page < 1 or per_page < 1 or per_page > 100:
        raise ValueError("page must be >= 1 and per_page must be between 1 and 100")
    q = query.get("q", [None])[0]
    return page, per_page, q

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args: Any, **kwargs: Any) -> None:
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
        raw = self.rfile.read(length) if length > 0 else b""
        try:
            data = json.loads(raw.decode()) if raw else {}
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "Request body must be a JSON object"
        return data, None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        query = parse_qs(parsed.query)
        try:
            if parts == ["books"]:
                page, per_page, q = parse_paging(query)
                sql = "SELECT * FROM books"
                params: List[Any] = []
                if q:
                    sql += " WHERE title LIKE ? OR author LIKE ?"
                    params += [f"%{q}%", f"%{q}%"]
                total = connect().execute(sql.replace("SELECT *", "SELECT COUNT(*)"), params).fetchone()[0]
                rows = connect().execute(sql + " ORDER BY id LIMIT ? OFFSET ?", params + [per_page, (page - 1) * per_page]).fetchall()
                self.send_json(200, {"page": page, "per_page": per_page, "total": total, "items": [dict(r) for r in rows]})
            elif len(parts) == 2 and parts[0] == "books":
                try:
                    bid = int(parts[1])
                except ValueError:
                    return self.error(400, "Invalid book id")
                row = connect().execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
                if not row:
                    return self.error(404, "Book not found")
                self.send_json(200, dict(row))
            elif parts == ["members"]:
                page, per_page, _ = parse_paging(query)
                total = connect().execute("SELECT COUNT(*) FROM members").fetchone()[0]
                rows = connect().execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                self.send_json(200, {"page": page, "per_page": per_page, "total": total, "items": [dict(r) for r in rows]})
            elif len(parts) == 2 and parts[0] == "members":
                try:
                    mid = int(parts[1])
                except ValueError:
                    return self.error(400, "Invalid member id")
                row = connect().execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
                if not row:
                    return self.error(404, "Member not found")
                self.send_json(200, dict(row))
            elif parts == ["loans"]:
                page, per_page, _ = parse_paging(query)
                total = connect().execute("SELECT COUNT(*) FROM loans").fetchone()[0]
                rows = connect().execute("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                self.send_json(200, {"page": page, "per_page": per_page, "total": total, "items": [dict(r) for r in rows]})
            elif len(parts) == 2 and parts[0] == "loans":
                try:
                    lid = int(parts[1])
                except ValueError:
                    return self.error(400, "Invalid loan id")
                row = connect().execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
                if not row:
                    return self.error(404, "Loan not found")
                self.send_json(200, dict(row))
            else:
                self.error(404, "Not found")
        except ValueError as e:
            self.error(400, str(e))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        data, err = self.read_json()
        if err or data is None:
            return self.error(400, err or "Invalid JSON")
        if parts == ["books"]:
            err = validate_book(data)
            if err:
                return self.error(400, err)
            try:
                with connect() as conn:
                    cur = conn.execute("INSERT INTO books(title,author,isbn,year) VALUES(?,?,?,?)", (data["title"], data["author"], data["isbn"], data["year"]))
                    row = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, dict(row))
            except sqlite3.IntegrityError:
                self.error(409, "ISBN already exists")
        elif parts == ["members"]:
            err = validate_member(data)
            if err:
                return self.error(400, err)
            try:
                with connect() as conn:
                    cur = conn.execute("INSERT INTO members(name,email) VALUES(?,?)", (data["name"], data["email"]))
                    row = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, dict(row))
            except sqlite3.IntegrityError:
                self.error(409, "Email already exists")
        elif parts == ["loans"]:
            if not is_int(data.get("book_id")) or not is_int(data.get("member_id")):
                return self.error(400, "book_id and member_id must be integers")
            with connect() as conn:
                if not conn.execute("SELECT 1 FROM books WHERE id=?", (data["book_id"],)).fetchone():
                    return self.error(404, "Book not found")
                if not conn.execute("SELECT 1 FROM members WHERE id=?", (data["member_id"],)).fetchone():
                    return self.error(404, "Member not found")
                if conn.execute("SELECT 1 FROM loans WHERE book_id=? AND returned_date IS NULL", (data["book_id"],)).fetchone():
                    return self.error(409, "Book already on loan")
                if conn.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_date IS NULL", (data["member_id"],)).fetchone()[0] >= 3:
                    return self.error(409, "Member already has 3 open loans")
                borrowed = date.today()
                due = borrowed + timedelta(days=14)
                cur = conn.execute("INSERT INTO loans(book_id,member_id,borrowed_date,due_date) VALUES(?,?,?,?)", (data["book_id"], data["member_id"], borrowed.isoformat(), due.isoformat()))
                row = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
            self.send_json(201, dict(row))
        elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            try:
                lid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid loan id")
            with connect() as conn:
                row = conn.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
                if not row:
                    return self.error(404, "Loan not found")
                if row["returned_date"]:
                    return self.error(409, "Loan already returned")
                conn.execute("UPDATE loans SET returned_date=? WHERE id=?", (date.today().isoformat(), lid))
                row = conn.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
            self.send_json(200, dict(row))
        else:
            self.error(404, "Not found")

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        data, err = self.read_json()
        if err or data is None:
            return self.error(400, err or "Invalid JSON")
        if len(parts) == 2 and parts[0] == "books":
            try:
                bid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid book id")
            if not data:
                return self.error(400, "No fields to update")
            err = validate_book(data, partial=True)
            if err:
                return self.error(400, err)
            with connect() as conn:
                if not conn.execute("SELECT 1 FROM books WHERE id=?", (bid,)).fetchone():
                    return self.error(404, "Book not found")
                fields = [f for f in ("title", "author", "isbn", "year") if f in data]
                conn.execute(f"UPDATE books SET {','.join(f'\"{f}\"=?' for f in fields)} WHERE id=?", [data[f] for f in fields] + [bid])
                row = conn.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
            self.send_json(200, dict(row))
        elif len(parts) == 2 and parts[0] == "members":
            try:
                mid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid member id")
            if not data:
                return self.error(400, "No fields to update")
            err = validate_member(data, partial=True)
            if err:
                return self.error(400, err)
            with connect() as conn:
                if not conn.execute("SELECT 1 FROM members WHERE id=?", (mid,)).fetchone():
                    return self.error(404, "Member not found")
                fields = [f for f in ("name", "email") if f in data]
                conn.execute(f"UPDATE members SET {','.join(f'\"{f}\"=?' for f in fields)} WHERE id=?", [data[f] for f in fields] + [mid])
                row = conn.execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
            self.send_json(200, dict(row))
        elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            # Allow PUT return as alias
            self.do_POST()
        else:
            self.error(404, "Not found")

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        if len(parts) == 2 and parts[0] in ("books", "members"):
            try:
                rid = int(parts[1])
            except ValueError:
                return self.error(400, f"Invalid {parts[0]} id")
            table = parts[0]
            with connect() as conn:
                if not conn.execute(f"SELECT 1 FROM {table} WHERE id=?", (rid,)).fetchone():
                    return self.error(404, f"{table[:-1].capitalize()} not found")
                if conn.execute("SELECT 1 FROM loans WHERE " + ("book_id" if table == "books" else "member_id") + "=? AND returned_date IS NULL", (rid,)).fetchone():
                    return self.error(409, "Cannot delete with open loans")
                conn.execute(f"DELETE FROM {table} WHERE id=?", (rid,))
            self.send_json(200, {"deleted": True, "id": rid})
        elif len(parts) == 2 and parts[0] == "loans":
            try:
                lid = int(parts[1])
            except ValueError:
                return self.error(400, "Invalid loan id")
            with connect() as conn:
                if not conn.execute("SELECT 1 FROM loans WHERE id=?", (lid,)).fetchone():
                    return self.error(404, "Loan not found")
                conn.execute("DELETE FROM loans WHERE id=?", (lid,))
            self.send_json(200, {"deleted": True, "id": lid})
        else:
            self.error(404, "Not found")

    def do_PATCH(self) -> None:
        self.error(405, "Method not allowed")

class LibraryTests(unittest.TestCase):
    server: ThreadingHTTPServer
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        global DB_PATH
        DB_PATH = "test_library.db"
        init_db(DB_PATH)
        with connect() as conn:
            conn.execute("DELETE FROM loans"); conn.execute("DELETE FROM books"); conn.execute("DELETE FROM members")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown(); cls.server.server_close()

    def req(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        req = urllib.request.Request(self.base + path, method=method, data=json.dumps(data).encode() if data is not None else None, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def make_book(self, isbn: str = "111") -> Dict[str, Any]:
        s, b = self.req("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": isbn, "year": 1965})
        self.assertEqual(s, 201); return b

    def make_member(self, email: str = "a@example.com") -> Dict[str, Any]:
        s, b = self.req("POST", "/members", {"name": "Alice", "email": email})
        self.assertEqual(s, 201); return b

    def test_books_crud(self) -> None:
        book = self.make_book("111")
        s, b = self.req("GET", f"/books/{book['id']}"); self.assertEqual((s, b["title"]), (200, "Dune"))
        s, b = self.req("PUT", f"/books/{book['id']}", {"title": "Dune Messiah"}); self.assertEqual((s, b["title"]), (200, "Dune Messiah"))
        s, b = self.req("GET", "/books?page=1&per_page=10"); self.assertEqual(s, 200); self.assertIn("items", b)
        s, b = self.req("GET", "/books?q=Herbert"); self.assertEqual(s, 200); self.assertTrue(any(x["id"] == book["id"] for x in b["items"]))
        s, b = self.req("GET", "/books?q=Dune"); self.assertEqual(s, 200)
        s, b = self.req("GET", "/books/99999"); self.assertEqual(s, 404)
        s, b = self.req("POST", "/books", {"title": ""}); self.assertEqual(s, 400)
        s, b = self.req("POST", "/books", {"title": "X", "author": "Y", "isbn": "111", "year": 2000}); self.assertEqual(s, 409)
        s, b = self.req("DELETE", f"/books/{book['id']}"); self.assertEqual(s, 200)
        s, b = self.req("GET", f"/books/{book['id']}"); self.assertEqual(s, 404)

    def test_members_crud(self) -> None:
        m = self.make_member("a@example.com")
        s, b = self.req("GET", f"/members/{m['id']}"); self.assertEqual(s, 200)
        s, b = self.req("PUT", f"/members/{m['id']}", {"name": "Bob"}); self.assertEqual((s, b["name"]), (200, "Bob"))
        s, b = self.req("GET", "/members?page=1&per_page=1"); self.assertEqual(s, 200)
        s, b = self.req("POST", "/members", {"name": "X", "email": "bad"}); self.assertEqual(s, 400)
        s, b = self.req("POST", "/members", {"name": "X", "email": "a@example.com"}); self.assertEqual(s, 409)
        s, b = self.req("GET", "/members/99999"); self.assertEqual(s, 404)
        s, b = self.req("DELETE", f"/members/{m['id']}"); self.assertEqual(s, 200)

    def test_loans(self) -> None:
        books = [self.make_book(str(200 + i)) for i in range(4)]
        member = self.make_member("loan@example.com")
        s, loan = self.req("POST", "/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(s, 201); self.assertIsNotNone(loan["due_date"])
        s, b = self.req("GET", f"/loans/{loan['id']}"); self.assertEqual(s, 200)
        s, b = self.req("GET", "/loans?page=1&per_page=10"); self.assertEqual(s, 200)
        s, b = self.req("POST", "/loans", {"book_id": books[0]["id"], "member_id": member["id"]}); self.assertEqual(s, 409)
        for book in books[1:3]:
            s, _ = self.req("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]}); self.assertEqual(s, 201)
        s, b = self.req("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]}); self.assertEqual(s, 409)
        s, b = self.req("POST", "/loans", {"book_id": 99999, "member_id": member["id"]}); self.assertEqual(s, 404)
        s, b = self.req("POST", f"/loans/{loan['id']}/return"); self.assertEqual(s, 200); self.assertIsNotNone(b["returned_date"])
        s, b = self.req("POST", f"/loans/{loan['id']}/return"); self.assertEqual(s, 409)
        s, b = self.req("DELETE", f"/loans/{loan['id']}"); self.assertEqual(s, 200)
        s, b = self.req("GET", "/unknown"); self.assertEqual(s, 404)

if __name__ == "__main__":
    unittest.main()
