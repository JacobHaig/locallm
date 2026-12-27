import json
import sqlite3
import threading
import unittest
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs

DB_PATH = "library.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT,
    published_year INTEGER,
    copies INTEGER NOT NULL DEFAULT 1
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
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT,
    status TEXT NOT NULL DEFAULT 'open'
);
"""

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db() -> None:
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: row[k] for k in row.keys()}

def parse_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except Exception:
        return None

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa
        pass

    def _send(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send(status, {"error": message})

    def _read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return None, "Empty body"
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode())
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def _paging(self, query: Dict[str, List[str]]) -> Tuple[int, int]:
        page = parse_int(query.get("page", ["1"])[0])
        per_page = parse_int(query.get("per_page", query.get("limit", ["10"]))[0])
        if page is None or page < 1:
            raise ValueError("Invalid page")
        if per_page is None or per_page < 1 or per_page > 100:
            raise ValueError("Invalid per_page")
        return page, per_page

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        query = parse_qs(parsed.query)
        method = self.command
        try:
            if len(parts) >= 1 and parts[0] == "books":
                self._books(parts, method, query)
            elif len(parts) >= 1 and parts[0] == "members":
                self._members(parts, method, query)
            elif len(parts) >= 1 and parts[0] == "loans":
                self._loans(parts, method, query)
            elif path == "/health" and method == "GET":
                self._send(200, {"status": "ok"})
            else:
                self._error(404, "Not found")
        except ValueError as e:
            self._error(400, str(e))
        except Exception:
            self._error(500, "Internal server error")

    # Books
    def _books(self, parts: List[str], method: str, query: Dict[str, List[str]]) -> None:
        conn = get_db()
        try:
            if len(parts) == 1:
                if method == "POST":
                    data, err = self._read_json()
                    if err or not data:
                        self._error(400, err or "Invalid body"); return
                    if not data.get("title") or not isinstance(data.get("title"), str):
                        self._error(400, "title is required"); return
                    if not data.get("author") or not isinstance(data.get("author"), str):
                        self._error(400, "author is required"); return
                    if "copies" in data and (not isinstance(data["copies"], int) or data["copies"] < 1):
                        self._error(400, "copies must be a positive integer"); return
                    if "published_year" in data and data["published_year"] is not None and (not isinstance(data["published_year"], int) or data["published_year"] < 0):
                        self._error(400, "published_year must be a non-negative integer"); return
                    cur = conn.execute(
                        "INSERT INTO books(title,author,isbn,published_year,copies) VALUES(?,?,?,?,?)",
                        (data["title"], data["author"], data.get("isbn"), data.get("published_year"), data.get("copies", 1)),
                    )
                    conn.commit()
                    row = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
                    self._send(201, row_to_dict(row)); return
                if method == "GET":
                    page, per_page = self._paging(query)
                    q = query.get("q", query.get("search", [""]))[0].strip()
                    title = query.get("title", [""])[0].strip()
                    author = query.get("author", [""])[0].strip()
                    where, params = [], []
                    if q:
                        where.append("(title LIKE ? OR author LIKE ?)")
                        params.extend([f"%{q}%", f"%{q}%"])
                    if title:
                        where.append("title LIKE ?"); params.append(f"%{title}%")
                    if author:
                        where.append("author LIKE ?"); params.append(f"%{author}%")
                    sql = "SELECT * FROM books"
                    if where:
                        sql += " WHERE " + " AND ".join(where)
                    sql += " ORDER BY id LIMIT ? OFFSET ?"
                    params.extend([per_page, (page - 1) * per_page])
                    rows = conn.execute(sql, params).fetchall()
                    count_sql = "SELECT COUNT(*) FROM books" + (" WHERE " + " AND ".join(where) if where else "")
                    total = conn.execute(count_sql, params[:-2]).fetchone()[0]
                    self._send(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total}); return
                self._error(405, "Method not allowed"); return

            book_id = parse_int(parts[1])
            if book_id is None:
                self._error(400, "Invalid id"); return
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if not row:
                self._error(404, "Book not found"); return
            if method == "GET":
                self._send(200, row_to_dict(row)); return
            if method == "PUT":
                data, err = self._read_json()
                if err or not data:
                    self._error(400, err or "Invalid body"); return
                if "title" in data and (not data["title"] or not isinstance(data["title"], str)):
                    self._error(400, "title must be a non-empty string"); return
                if "author" in data and (not data["author"] or not isinstance(data["author"], str)):
                    self._error(400, "author must be a non-empty string"); return
                if "copies" in data and (not isinstance(data["copies"], int) or data["copies"] < 1):
                    self._error(400, "copies must be a positive integer"); return
                if "published_year" in data and data["published_year"] is not None and (not isinstance(data["published_year"], int) or data["published_year"] < 0):
                    self._error(400, "published_year must be a non-negative integer"); return
                fields = {k: data[k] for k in ("title", "author", "isbn", "published_year", "copies") if k in data}
                if not fields:
                    self._error(400, "No fields to update"); return
                conn.execute(f"UPDATE books SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), book_id))
                conn.commit()
                updated = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                self._send(200, row_to_dict(updated)); return
            if method == "DELETE":
                if conn.execute("SELECT 1 FROM loans WHERE book_id=?", (book_id,)).fetchone():
                    self._error(409, "Book has loans"); return
                conn.execute("DELETE FROM books WHERE id=?", (book_id,))
                conn.commit()
                self._send(200, {"deleted": book_id}); return
            self._error(405, "Method not allowed")
        finally:
            conn.close()

    # Members
    def _members(self, parts: List[str], method: str, query: Dict[str, List[str]]) -> None:
        conn = get_db()
        try:
            if len(parts) == 1:
                if method == "POST":
                    data, err = self._read_json()
                    if err or not data:
                        self._error(400, err or "Invalid body"); return
                    if not data.get("name") or not isinstance(data.get("name"), str):
                        self._error(400, "name is required"); return
                    if not data.get("email") or not isinstance(data.get("email"), str) or "@" not in data["email"]:
                        self._error(400, "Valid email is required"); return
                    try:
                        cur = conn.execute("INSERT INTO members(name,email) VALUES(?,?)", (data["name"], data["email"]))
                        conn.commit()
                    except sqlite3.IntegrityError:
                        self._error(409, "Email already exists"); return
                    row = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
                    self._send(201, row_to_dict(row)); return
                if method == "GET":
                    page, per_page = self._paging(query)
                    q = query.get("q", query.get("search", [""]))[0].strip()
                    where = "name LIKE ? OR email LIKE ?" if q else ""
                    params = [f"%{q}%", f"%{q}%"] if q else []
                    sql = "SELECT * FROM members" + (f" WHERE {where}" if where else "") + " ORDER BY id LIMIT ? OFFSET ?"
                    params.extend([per_page, (page - 1) * per_page])
                    rows = conn.execute(sql, params).fetchall()
                    total = conn.execute("SELECT COUNT(*) FROM members" + (f" WHERE {where}" if where else ""), params[:-2]).fetchone()[0]
                    self._send(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total}); return
                self._error(405, "Method not allowed"); return
            member_id = parse_int(parts[1])
            if member_id is None:
                self._error(400, "Invalid id"); return
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if not row:
                self._error(404, "Member not found"); return
            if method == "GET":
                self._send(200, row_to_dict(row)); return
            if method == "PUT":
                data, err = self._read_json()
                if err or not data:
                    self._error(400, err or "Invalid body"); return
                if "name" in data and (not data["name"] or not isinstance(data["name"], str)):
                    self._error(400, "name must be a non-empty string"); return
                if "email" in data and (not data["email"] or "@" not in str(data["email"])):
                    self._error(400, "Valid email is required"); return
                fields = {k: data[k] for k in ("name", "email") if k in data}
                if not fields:
                    self._error(400, "No fields to update"); return
                try:
                    conn.execute(f"UPDATE members SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), member_id))
                    conn.commit()
                except sqlite3.IntegrityError:
                    self._error(409, "Email already exists"); return
                updated = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
                self._send(200, row_to_dict(updated)); return
            if method == "DELETE":
                if conn.execute("SELECT 1 FROM loans WHERE member_id=?", (member_id,)).fetchone():
                    self._error(409, "Member has loans"); return
                conn.execute("DELETE FROM members WHERE id=?", (member_id,))
                conn.commit()
                self._send(200, {"deleted": member_id}); return
            self._error(405, "Method not allowed")
        finally:
            conn.close()

    # Loans
    def _loans(self, parts: List[str], method: str, query: Dict[str, List[str]]) -> None:
        conn = get_db()
        try:
            if len(parts) == 1:
                if method == "POST":  # borrow
                    data, err = self._read_json()
                    if err or not data:
                        self._error(400, err or "Invalid body"); return
                    if not isinstance(data.get("book_id"), int) or not isinstance(data.get("member_id"), int):
                        self._error(400, "book_id and member_id are required integers"); return
                    book = conn.execute("SELECT * FROM books WHERE id=?", (data["book_id"],)).fetchone()
                    if not book:
                        self._error(404, "Book not found"); return
                    if not conn.execute("SELECT 1 FROM members WHERE id=?", (data["member_id"],)).fetchone():
                        self._error(404, "Member not found"); return
                    open_count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND status='open'", (data["member_id"],)).fetchone()[0]
                    if open_count >= 3:
                        self._error(409, "Member has reached the limit of 3 open loans"); return
                    book_open = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND status='open'", (data["book_id"],)).fetchone()[0]
                    if book_open >= book["copies"]:
                        self._error(409, "Book is not available"); return
                    now = datetime.now(timezone.utc)
                    due = now + timedelta(days=14)
                    cur = conn.execute(
                        "INSERT INTO loans(book_id,member_id,borrowed_at,due_date,status) VALUES(?,?,?,?, 'open')",
                        (data["book_id"], data["member_id"], now.isoformat(), due.isoformat()),
                    )
                    conn.commit()
                    row = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
                    self._send(201, row_to_dict(row)); return
                if method == "GET":
                    page, per_page = self._paging(query)
                    where, params = [], []
                    if query.get("book_id"):
                        bid = parse_int(query["book_id"][0])
                        if bid is None:
                            self._error(400, "Invalid book_id"); return
                        where.append("book_id=?"); params.append(bid)
                    if query.get("member_id"):
                        mid = parse_int(query["member_id"][0])
                        if mid is None:
                            self._error(400, "Invalid member_id"); return
                        where.append("member_id=?"); params.append(mid)
                    if query.get("status"):
                        where.append("status=?"); params.append(query["status"][0])
                    sql = "SELECT * FROM loans" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id LIMIT ? OFFSET ?"
                    params.extend([per_page, (page - 1) * per_page])
                    rows = conn.execute(sql, params).fetchall()
                    total = conn.execute("SELECT COUNT(*) FROM loans" + (" WHERE " + " AND ".join(where) if where else ""), params[:-2]).fetchone()[0]
                    self._send(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total}); return
                self._error(405, "Method not allowed"); return

            loan_id = parse_int(parts[1])
            if loan_id is None:
                self._error(400, "Invalid id"); return
            row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if not row:
                self._error(404, "Loan not found"); return
            if len(parts) == 3 and parts[2] == "return" and method == "POST":
                if row["status"] != "open":
                    self._error(409, "Loan already returned"); return
                now = datetime.now(timezone.utc).isoformat()
                conn.execute("UPDATE loans SET status='returned', returned_at=? WHERE id=?", (now, loan_id))
                conn.commit()
                updated = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                self._send(200, row_to_dict(updated)); return
            if len(parts) == 2 and method == "GET":
                self._send(200, row_to_dict(row)); return
            if len(parts) == 2 and method == "PUT":
                data, err = self._read_json()
                if err or not data:
                    self._error(400, err or "Invalid body"); return
                if "status" in data and data["status"] not in ("open", "returned"):
                    self._error(400, "status must be open or returned"); return
                fields = {k: data[k] for k in ("book_id", "member_id", "due_date", "status", "returned_at") if k in data}
                if not fields:
                    self._error(400, "No fields to update"); return
                conn.execute(f"UPDATE loans SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), loan_id))
                conn.commit()
                updated = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                self._send(200, row_to_dict(updated)); return
            if len(parts) == 2 and method == "DELETE":
                conn.execute("DELETE FROM loans WHERE id=?", (loan_id,))
                conn.commit()
                self._send(200, {"deleted": loan_id}); return
            self._error(405, "Method not allowed")
        finally:
            conn.close()

def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer((host, port), Handler)

def request(method: str, url: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            conn = get_db()
            conn.executescript("DROP TABLE IF EXISTS loans; DROP TABLE IF EXISTS books; DROP TABLE IF EXISTS members;")
            conn.commit(); conn.close()
        except Exception:
            pass
        cls.server = create_server()
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_books_crud_paging_search(self) -> None:
        status, book = request("POST", f"{self.base}/books", {"title": "Python Basics", "author": "Alice", "isbn": "1", "published_year": 2020, "copies": 2})
        self.assertEqual(status, 201)
        self.assertEqual(book["title"], "Python Basics")
        status, bad = request("POST", f"{self.base}/books", {"author": "NoTitle"})
        self.assertEqual(status, 400)
        self.assertIn("error", bad)
        status, got = request("GET", f"{self.base}/books/{book['id']}")
        self.assertEqual(status, 200)
        status, updated = request("PUT", f"{self.base}/books/{book['id']}", {"title": "Python Advanced"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Python Advanced")
        status, page = request("GET", f"{self.base}/books?page=1&per_page=10&q=Python")
        self.assertEqual(status, 200)
        self.assertTrue(any(b["id"] == book["id"] for b in page["items"]))
        status, page2 = request("GET", f"{self.base}/books?author=Alice&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(page2["items"]), 1)
        status, missing = request("GET", f"{self.base}/books/999999")
        self.assertEqual(status, 404)
        status, deleted = request("DELETE", f"{self.base}/books/{book['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"{self.base}/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, member = request("POST", f"{self.base}/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        status, dup = request("POST", f"{self.base}/members", {"name": "Bob2", "email": "bob@example.com"})
        self.assertEqual(status, 409)
        status, bad = request("POST", f"{self.base}/members", {"name": "X", "email": "not-email"})
        self.assertEqual(status, 400)
        status, got = request("GET", f"{self.base}/members/{member['id']}")
        self.assertEqual(status, 200)
        status, updated = request("PUT", f"{self.base}/members/{member['id']}", {"name": "Robert"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Robert")
        status, listing = request("GET", f"{self.base}/members?page=1&per_page=10&q=Robert")
        self.assertEqual(status, 200)
        self.assertTrue(any(m["id"] == member["id"] for m in listing["items"]))
        status, deleted = request("DELETE", f"{self.base}/members/{member['id']}")
        self.assertEqual(status, 200)

    def test_loans_borrow_return_limit(self) -> None:
        _, member = request("POST", f"{self.base}/members", {"name": "Carol", "email": "carol@example.com"})
        books = []
        for i in range(4):
            _, b = request("POST", f"{self.base}/books", {"title": f"Book {i}", "author": "Author", "copies": 1})
            books.append(b)
        loans = []
        for b in books[:3]:
            status, loan = request("POST", f"{self.base}/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            self.assertEqual(loan["status"], "open")
            self.assertIn("due_date", loan)
            loans.append(loan)
        status, fourth = request("POST", f"{self.base}/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, bad = request("POST", f"{self.base}/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, listing = request("GET", f"{self.base}/loans?member_id={member['id']}&page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(listing["total"], 3)
        status, got = request("GET", f"{self.base}/loans/{loans[0]['id']}")
        self.assertEqual(status, 200)
        status, returned = request("POST", f"{self.base}/loans/{loans[0]['id']}/return", {})
        self.assertEqual(status, 200)
        self.assertEqual(returned["status"], "returned")
        self.assertIn("returned_at", returned)
        status, again = request("POST", f"{self.base}/loans/{loans[0]['id']}/return", {})
        self.assertEqual(status, 409)
        status, updated = request("PUT", f"{self.base}/loans/{loans[1]['id']}", {"status": "returned"})
        self.assertEqual(status, 200)
        status, deleted = request("DELETE", f"{self.base}/loans/{loans[2]['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"{self.base}/loans/999999")
        self.assertEqual(status, 404)

if __name__ == "__main__":
    unittest.main()
