import json
import re
import sqlite3
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from typing import Any, Dict, List, Optional, Tuple

DB_PATH: str = ":memory:"
DB_LOCK: threading.Lock = threading.Lock()
DB: Optional[sqlite3.Connection] = None


def init_db() -> None:
    global DB
    with DB_LOCK:
        if DB is not None:
            return
        DB = sqlite3.connect(DB_PATH, check_same_thread=False)
        DB.row_factory = sqlite3.Row
        DB.execute("CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT, year INTEGER)")
        DB.execute("CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE)")
        DB.execute("CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, member_id INTEGER NOT NULL, borrowed_at TEXT NOT NULL, due_date TEXT NOT NULL, returned_at TEXT)")
        DB.commit()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and re.fullmatch(r"-?\d+", value.strip()):
        return int(value.strip())
    return None


def is_valid_email(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value))


def validate_book(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    title = data.get("title")
    author = data.get("author")
    if not isinstance(title, str) or not title.strip():
        return None, "title is required and must be a non-empty string"
    if not isinstance(author, str) or not author.strip():
        return None, "author is required and must be a non-empty string"
    isbn = data.get("isbn")
    if isbn is not None and not isinstance(isbn, str):
        return None, "isbn must be a string"
    year = data.get("year")
    if year is not None:
        year = parse_int(year)
        if year is None or not (0 <= year <= 2100):
            return None, "year must be an integer between 0 and 2100"
    return {"title": title.strip(), "author": author.strip(), "isbn": isbn, "year": year}, None


def validate_member(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    name = data.get("name")
    email = data.get("email")
    if not isinstance(name, str) or not name.strip():
        return None, "name is required and must be a non-empty string"
    if not is_valid_email(email):
        return None, "email is required and must be a valid email address"
    return {"name": name.strip(), "email": email.strip()}, None


def validate_loan(data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "JSON body must be an object"
    book_id = parse_int(data.get("book_id"))
    member_id = parse_int(data.get("member_id"))
    if book_id is None or book_id <= 0:
        return None, "book_id is required and must be a positive integer"
    if member_id is None or member_id <= 0:
        return None, "member_id is required and must be a positive integer"
    return {"book_id": book_id, "member_id": member_id}, None


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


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
        if length <= 0:
            return None, "JSON body is required"
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode())
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def parse_paging(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
        try:
            page = int(query.get("page", ["1"])[0])
            per_page = int(query.get("per_page", ["20"])[0])
        except ValueError:
            return 1, 20, "page and per_page must be integers"
        if page < 1 or per_page < 1 or per_page > 100:
            return 1, 20, "page must be >= 1 and per_page must be between 1 and 100"
        return page, per_page, None

    def do_GET(self) -> None:
        self.handle()

    def do_POST(self) -> None:
        self.handle()

    def do_PUT(self) -> None:
        self.handle()

    def do_DELETE(self) -> None:
        self.handle()

    def do_PATCH(self) -> None:
        self.handle()

    def handle(self) -> None:
        init_db()
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        query = parse_qs(parsed.query)
        method = self.command

        if not parts or parts[0] not in ("books", "members", "loans"):
            self.error(404, "Not found")
            return

        resource = parts[0]
        resource_id: Optional[int] = None
        action: Optional[str] = None
        if len(parts) == 2:
            resource_id = parse_int(parts[1])
            if resource_id is None or resource_id <= 0:
                self.error(400, "Invalid id")
                return
        elif len(parts) == 3 and resource == "loans" and parts[2] == "return":
            resource_id = parse_int(parts[1])
            if resource_id is None or resource_id <= 0:
                self.error(400, "Invalid id")
                return
            action = "return"
        elif len(parts) != 1:
            self.error(404, "Not found")
            return

        if resource == "books":
            self.handle_books(method, resource_id, query)
        elif resource == "members":
            self.handle_members(method, resource_id, query)
        else:
            self.handle_loans(method, resource_id, action, query)

    def handle_books(self, method: str, resource_id: Optional[int], query: Dict[str, List[str]]) -> None:
        if resource_id is None:
            if method == "GET":
                page, per_page, err = self.parse_paging(query)
                if err:
                    self.error(400, err)
                    return
                search = query.get("q", [None])[0] or query.get("search", [None])[0] or query.get("title", [None])[0]
                with DB_LOCK:
                    if search:
                        rows = DB.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?", (f"%{search}%", f"%{search}%", per_page, (page - 1) * per_page)).fetchall()
                        total = DB.execute("SELECT COUNT(*) AS c FROM books WHERE title LIKE ? OR author LIKE ?", (f"%{search}%", f"%{search}%")).fetchone()["c"]
                    else:
                        rows = DB.execute("SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                        total = DB.execute("SELECT COUNT(*) AS c FROM books").fetchone()["c"]
                self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total})
                return
            if method == "POST":
                data, err = self.read_json()
                if err:
                    self.error(400, err)
                    return
                validated, err = validate_book(data)
                if err:
                    self.error(400, err)
                    return
                with DB_LOCK:
                    cur = DB.execute("INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)", (validated["title"], validated["author"], validated["isbn"], validated["year"]))
                    DB.commit()
                    row = DB.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_dict(row))
                return
            self.error(405, "Method not allowed")
            return

        if method == "GET":
            with DB_LOCK:
                row = DB.execute("SELECT * FROM books WHERE id = ?", (resource_id,)).fetchone()
            if not row:
                self.error(404, "Book not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        if method == "PUT":
            data, err = self.read_json()
            if err:
                self.error(400, err)
                return
            validated, err = validate_book(data)
            if err:
                self.error(400, err)
                return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Book not found")
                    return
                DB.execute("UPDATE books SET title=?, author=?, isbn=?, year=? WHERE id=?", (validated["title"], validated["author"], validated["isbn"], validated["year"], resource_id))
                DB.commit()
                row = DB.execute("SELECT * FROM books WHERE id = ?", (resource_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
            return
        if method == "DELETE":
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Book not found")
                    return
                DB.execute("DELETE FROM books WHERE id = ?", (resource_id,))
                DB.commit()
            self.send_json(200, {"deleted": True, "id": resource_id})
            return
        self.error(405, "Method not allowed")

    def handle_members(self, method: str, resource_id: Optional[int], query: Dict[str, List[str]]) -> None:
        if resource_id is None:
            if method == "GET":
                page, per_page, err = self.parse_paging(query)
                if err:
                    self.error(400, err)
                    return
                with DB_LOCK:
                    rows = DB.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                    total = DB.execute("SELECT COUNT(*) AS c FROM members").fetchone()["c"]
                self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total})
                return
            if method == "POST":
                data, err = self.read_json()
                if err:
                    self.error(400, err)
                    return
                validated, err = validate_member(data)
                if err:
                    self.error(400, err)
                    return
                with DB_LOCK:
                    try:
                        cur = DB.execute("INSERT INTO members (name, email) VALUES (?, ?)", (validated["name"], validated["email"]))
                        DB.commit()
                    except sqlite3.IntegrityError:
                        self.error(409, "Email already exists")
                        return
                    row = DB.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_dict(row))
                return
            self.error(405, "Method not allowed")
            return

        if method == "GET":
            with DB_LOCK:
                row = DB.execute("SELECT * FROM members WHERE id = ?", (resource_id,)).fetchone()
            if not row:
                self.error(404, "Member not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        if method == "PUT":
            data, err = self.read_json()
            if err:
                self.error(400, err)
                return
            validated, err = validate_member(data)
            if err:
                self.error(400, err)
                return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM members WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Member not found")
                    return
                try:
                    DB.execute("UPDATE members SET name=?, email=? WHERE id=?", (validated["name"], validated["email"], resource_id))
                    DB.commit()
                except sqlite3.IntegrityError:
                    self.error(409, "Email already exists")
                    return
                row = DB.execute("SELECT * FROM members WHERE id = ?", (resource_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
            return
        if method == "DELETE":
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM members WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Member not found")
                    return
                DB.execute("DELETE FROM members WHERE id = ?", (resource_id,))
                DB.commit()
            self.send_json(200, {"deleted": True, "id": resource_id})
            return
        self.error(405, "Method not allowed")

    def handle_loans(self, method: str, resource_id: Optional[int], action: Optional[str], query: Dict[str, List[str]]) -> None:
        if action == "return":
            if method != "POST":
                self.error(405, "Method not allowed")
                return
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (resource_id,)).fetchone()
                if not row:
                    self.error(404, "Loan not found")
                    return
                if row["returned_at"]:
                    self.error(409, "Loan already returned")
                    return
                DB.execute("UPDATE loans SET returned_at=? WHERE id=?", (now_iso(), resource_id))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (resource_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
            return

        if resource_id is None:
            if method == "GET":
                page, per_page, err = self.parse_paging(query)
                if err:
                    self.error(400, err)
                    return
                member_id = parse_int(query.get("member_id", [None])[0]) if "member_id" in query else None
                book_id = parse_int(query.get("book_id", [None])[0]) if "book_id" in query else None
                with DB_LOCK:
                    if member_id is not None:
                        rows = DB.execute("SELECT * FROM loans WHERE member_id=? ORDER BY id LIMIT ? OFFSET ?", (member_id, per_page, (page - 1) * per_page)).fetchall()
                        total = DB.execute("SELECT COUNT(*) AS c FROM loans WHERE member_id=?", (member_id,)).fetchone()["c"]
                    elif book_id is not None:
                        rows = DB.execute("SELECT * FROM loans WHERE book_id=? ORDER BY id LIMIT ? OFFSET ?", (book_id, per_page, (page - 1) * per_page)).fetchall()
                        total = DB.execute("SELECT COUNT(*) AS c FROM loans WHERE book_id=?", (book_id,)).fetchone()["c"]
                    else:
                        rows = DB.execute("SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
                        total = DB.execute("SELECT COUNT(*) AS c FROM loans").fetchone()["c"]
                self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total})
                return
            if method == "POST":
                data, err = self.read_json()
                if err:
                    self.error(400, err)
                    return
                validated, err = validate_loan(data)
                if err:
                    self.error(400, err)
                    return
                with DB_LOCK:
                    if not DB.execute("SELECT 1 FROM books WHERE id = ?", (validated["book_id"],)).fetchone():
                        self.error(404, "Book not found")
                        return
                    if not DB.execute("SELECT 1 FROM members WHERE id = ?", (validated["member_id"],)).fetchone():
                        self.error(404, "Member not found")
                        return
                    open_count = DB.execute("SELECT COUNT(*) AS c FROM loans WHERE member_id=? AND returned_at IS NULL", (validated["member_id"],)).fetchone()["c"]
                    if open_count >= 3:
                        self.error(409, "Member already has 3 open loans")
                        return
                    borrowed = datetime.now(timezone.utc)
                    due = borrowed + timedelta(days=14)
                    cur = DB.execute("INSERT INTO loans (book_id, member_id, borrowed_at, due_date, returned_at) VALUES (?, ?, ?, ?, NULL)", (validated["book_id"], validated["member_id"], borrowed.isoformat(), due.isoformat()))
                    DB.commit()
                    row = DB.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_dict(row))
                return
            self.error(405, "Method not allowed")
            return

        if method == "GET":
            with DB_LOCK:
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (resource_id,)).fetchone()
            if not row:
                self.error(404, "Loan not found")
                return
            self.send_json(200, row_to_dict(row))
            return
        if method == "PUT":
            data, err = self.read_json()
            if err:
                self.error(400, err)
                return
            validated, err = validate_loan(data)
            if err:
                self.error(400, err)
                return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM loans WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Loan not found")
                    return
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (validated["book_id"],)).fetchone():
                    self.error(404, "Book not found")
                    return
                if not DB.execute("SELECT 1 FROM members WHERE id = ?", (validated["member_id"],)).fetchone():
                    self.error(404, "Member not found")
                    return
                DB.execute("UPDATE loans SET book_id=?, member_id=? WHERE id=?", (validated["book_id"], validated["member_id"], resource_id))
                DB.commit()
                row = DB.execute("SELECT * FROM loans WHERE id = ?", (resource_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
            return
        if method == "DELETE":
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM loans WHERE id = ?", (resource_id,)).fetchone():
                    self.error(404, "Loan not found")
                    return
                DB.execute("DELETE FROM loans WHERE id = ?", (resource_id,))
                DB.commit()
            self.send_json(200, {"deleted": True, "id": resource_id})
            return
        self.error(405, "Method not allowed")


def create_server() -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


class ApiTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server()
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method: str, path: str, payload: Any = None) -> Tuple[int, Any]:
        data = json.dumps(payload).encode() if payload is not None else None
        req = Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode())
        except HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_books_crud_search_paging(self) -> None:
        status, b1 = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "isbn": "111", "year": 2020})
        self.assertEqual(status, 201)
        status, b2 = self.request("POST", "/books", {"title": "Python Advanced", "author": "Bob", "year": 2021})
        self.assertEqual(status, 201)
        status, bad = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", bad)
        status, got = self.request("GET", f"/books/{b1['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["title"], "Python Basics")
        status, missing = self.request("GET", "/books/999999")
        self.assertEqual(status, 404)
        status, updated = self.request("PUT", f"/books/{b1['id']}", {"title": "Python Basics Updated", "author": "Alice", "year": 2022})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Python Basics Updated")
        status, page = self.request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(page["total"], 2)
        status, search = self.request("GET", "/books?q=Python")
        self.assertEqual(status, 200)
        self.assertEqual(search["total"], 2)
        status, search2 = self.request("GET", "/books?q=Alice")
        self.assertEqual(status, 200)
        self.assertEqual(search2["total"], 1)
        status, deleted = self.request("DELETE", f"/books/{b2['id']}")
        self.assertEqual(status, 200)
        status, gone = self.request("GET", f"/books/{b2['id']}")
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, m = self.request("POST", "/members", {"name": "Carol", "email": "carol@example.com"})
        self.assertEqual(status, 201)
        status, bad = self.request("POST", "/members", {"name": "Bad", "email": "invalid"})
        self.assertEqual(status, 400)
        status, dup = self.request("POST", "/members", {"name": "Other", "email": "carol@example.com"})
        self.assertEqual(status, 409)
        status, got = self.request("GET", f"/members/{m['id']}")
        self.assertEqual(status, 200)
        status, updated = self.request("PUT", f"/members/{m['id']}", {"name": "Carol Updated", "email": "carol2@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Carol Updated")
        status, page = self.request("GET", "/members?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(page["total"], 1)
        status, deleted = self.request("DELETE", f"/members/{m['id']}")
        self.assertEqual(status, 200)
        status, gone = self.request("GET", f"/members/{m['id']}")
        self.assertEqual(status, 404)

    def test_loans_borrow_return_limit(self) -> None:
        _, book = self.request("POST", "/books", {"title": "Loan Book", "author": "Loan Author"})
        _, member = self.request("POST", "/members", {"name": "Dave", "email": "dave@example.com"})
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertIn("due_date", loan)
        self.assertIsNone(loan["returned_at"])
        status, bad = self.request("POST", "/loans", {"book_id": 999999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, got = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, updated = self.request("PUT", f"/loans/{loan['id']}", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 200)
        status, page = self.request("GET", f"/loans?member_id={member['id']}&page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(page["total"], 1)
        status, returned = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned["returned_at"])
        status, again = self.request("POST", f"/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, deleted = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, gone = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_loan_limit_three(self) -> None:
        _, member = self.request("POST", "/members", {"name": "Eve", "email": "eve@example.com"})
        ids: List[int] = []
        for i in range(3):
            _, book = self.request("POST", "/books", {"title": f"Limit {i}", "author": "Author"})
            status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            ids.append(loan["id"])
        _, book = self.request("POST", "/books", {"title": "Extra", "author": "Author"})
        status, denied = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        self.assertIn("error", denied)
        for loan_id in ids:
            self.request("DELETE", f"/loans/{loan_id}")


if __name__ == "__main__":
    unittest.main()
