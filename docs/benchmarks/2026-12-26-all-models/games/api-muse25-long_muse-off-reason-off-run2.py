import json
import re
import sqlite3
import threading
import unittest
import urllib.request
import urllib.error
from datetime import datetime, date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs, unquote


DB_PATH: str = ":memory:"
DB_LOCK: threading.Lock = threading.Lock()
DB_CONN: Optional[sqlite3.Connection] = None


def get_db() -> sqlite3.Connection:
    global DB_CONN
    if DB_CONN is None:
        DB_CONN = sqlite3.connect(DB_PATH, check_same_thread=False)
        DB_CONN.row_factory = sqlite3.Row
        with DB_LOCK:
            DB_CONN.executescript("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT,
                    year INTEGER,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    borrowed_at TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_at TEXT,
                    status TEXT NOT NULL DEFAULT 'open'
                );
            """)
            DB_CONN.commit()
    return DB_CONN


def reset_db() -> None:
    conn: sqlite3.Connection = get_db()
    with DB_LOCK:
        conn.executescript("DELETE FROM loans; DELETE FROM books; DELETE FROM members; DELETE FROM sqlite_sequence WHERE name IN ('books','members','loans');")
        conn.commit()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page: int = int(query.get("page", ["1"])[0])
        per_page: int = int(query.get("per_page", ["20"])[0])
    except (ValueError, TypeError):
        raise ValueError("page and per_page must be integers")
    if page < 1:
        raise ValueError("page must be >= 1")
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100")
    return page, per_page


def paginate(rows: List[Dict[str, Any]], page: int, per_page: int) -> Dict[str, Any]:
    total: int = len(rows)
    total_pages: int = (total + per_page - 1) // per_page if total else 0
    start: int = (page - 1) * per_page
    return {"data": rows[start:start + per_page], "page": page, "per_page": per_page, "total": total, "total_pages": total_pages}


def validate_book(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    out: Dict[str, Any] = {}
    if not partial or "title" in data:
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            raise ValueError("title is required and must be a non-empty string")
        out["title"] = data["title"].strip()
    if not partial or "author" in data:
        if not isinstance(data.get("author"), str) or not data["author"].strip():
            raise ValueError("author is required and must be a non-empty string")
        out["author"] = data["author"].strip()
    if "isbn" in data:
        if data["isbn"] is not None and not isinstance(data["isbn"], str):
            raise ValueError("isbn must be a string or null")
        out["isbn"] = data["isbn"]
    if "year" in data:
        if data["year"] is not None and (not isinstance(data["year"], int) or isinstance(data["year"], bool)):
            raise ValueError("year must be an integer or null")
        out["year"] = data["year"]
    return out


def validate_member(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    out: Dict[str, Any] = {}
    if not partial or "name" in data:
        if not isinstance(data.get("name"), str) or not data["name"].strip():
            raise ValueError("name is required and must be a non-empty string")
        out["name"] = data["name"].strip()
    if not partial or "email" in data:
        email: Any = data.get("email")
        if not isinstance(email, str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValueError("email is required and must be a valid email address")
        out["email"] = email.strip()
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    def send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_json(self) -> Dict[str, Any]:
        length: int = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            raise ValueError("Request body is required")
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            raise ValueError("Invalid JSON")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        self.handle_request("GET")

    def do_POST(self) -> None:
        self.handle_request("POST")

    def do_PUT(self) -> None:
        self.handle_request("PUT")

    def do_DELETE(self) -> None:
        self.handle_request("DELETE")

    def handle_request(self, method: str) -> None:
        try:
            parsed: Any = urlparse(self.path)
            path: str = parsed.path.rstrip("/") or "/"
            query: Dict[str, List[str]] = parse_qs(parsed.query)
            parts: List[str] = [unquote(p) for p in path.split("/") if p]
            if not parts:
                self.send_error_json(404, "Not found")
                return
            resource: str = parts[0]
            if resource == "books":
                self.handle_books(method, parts, query)
            elif resource == "members":
                self.handle_members(method, parts, query)
            elif resource == "loans":
                self.handle_loans(method, parts, query)
            else:
                self.send_error_json(404, "Not found")
        except ValueError as exc:
            self.send_error_json(400, str(exc))
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, f"Internal server error: {exc}")

    # ---------- Books ----------
    def handle_books(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        conn: sqlite3.Connection = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page = parse_paging(query)
                where: List[str] = []
                params: List[Any] = []
                search: Optional[str] = query.get("search", [None])[0]
                title: Optional[str] = query.get("title", [None])[0]
                author: Optional[str] = query.get("author", [None])[0]
                if search:
                    where.append("(title LIKE ? OR author LIKE ?)")
                    params.extend([f"%{search}%", f"%{search}%"])
                if title:
                    where.append("title LIKE ?")
                    params.append(f"%{title}%")
                if author:
                    where.append("author LIKE ?")
                    params.append(f"%{author}%")
                sql: str = "SELECT * FROM books" + (f" WHERE {' AND '.join(where)}" if where else "") + " ORDER BY id"
                with DB_LOCK:
                    rows: List[Dict[str, Any]] = [dict(r) for r in conn.execute(sql, params).fetchall()]
                self.send_json(200, paginate(rows, page, per_page))
                return
            if method == "POST":
                data: Dict[str, Any] = self.read_json()
                vals: Dict[str, Any] = validate_book(data)
                with DB_LOCK:
                    cur: sqlite3.Cursor = conn.execute(
                        "INSERT INTO books (title, author, isbn, year, created_at) VALUES (?, ?, ?, ?, ?)",
                        (vals["title"], vals["author"], vals.get("isbn"), vals.get("year"), now_iso()))
                    conn.commit()
                    row: Any = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, dict(row))
                return
            self.send_error_json(405, "Method not allowed")
            return
        if len(parts) == 2:
            try:
                book_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid book id")
                return
            if method == "GET":
                with DB_LOCK:
                    row: Any = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Book not found")
                    return
                self.send_json(200, dict(row))
                return
            if method == "PUT":
                data = self.read_json()
                vals = validate_book(data, partial=True)
                if not vals:
                    self.send_error_json(400, "No valid fields to update")
                    return
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
                        self.send_error_json(404, "Book not found")
                        return
                    sets: str = ", ".join(f"{k}=?" for k in vals)
                    conn.execute(f"UPDATE books SET {sets} WHERE id=?", (*vals.values(), book_id))
                    conn.commit()
                    row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                self.send_json(200, dict(row))
                return
            if method == "DELETE":
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
                        self.send_error_json(404, "Book not found")
                        return
                    if conn.execute("SELECT 1 FROM loans WHERE book_id=? AND status='open'", (book_id,)).fetchone():
                        self.send_error_json(409, "Book has open loans")
                        return
                    conn.execute("DELETE FROM books WHERE id=?", (book_id,))
                    conn.commit()
                self.send_json(200, {"message": "Book deleted"})
                return
            self.send_error_json(405, "Method not allowed")
            return
        self.send_error_json(404, "Not found")

    # ---------- Members ----------
    def handle_members(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        conn: sqlite3.Connection = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page = parse_paging(query)
                where: List[str] = []
                params: List[Any] = []
                search: Optional[str] = query.get("search", [None])[0]
                name: Optional[str] = query.get("name", [None])[0]
                if search:
                    where.append("(name LIKE ? OR email LIKE ?)")
                    params.extend([f"%{search}%", f"%{search}%"])
                if name:
                    where.append("name LIKE ?")
                    params.append(f"%{name}%")
                sql: str = "SELECT * FROM members" + (f" WHERE {' AND '.join(where)}" if where else "") + " ORDER BY id"
                with DB_LOCK:
                    rows: List[Dict[str, Any]] = [dict(r) for r in conn.execute(sql, params).fetchall()]
                self.send_json(200, paginate(rows, page, per_page))
                return
            if method == "POST":
                data: Dict[str, Any] = self.read_json()
                vals: Dict[str, Any] = validate_member(data)
                with DB_LOCK:
                    if conn.execute("SELECT 1 FROM members WHERE email=?", (vals["email"],)).fetchone():
                        self.send_error_json(409, "Email already exists")
                        return
                    cur: sqlite3.Cursor = conn.execute(
                        "INSERT INTO members (name, email, created_at) VALUES (?, ?, ?)",
                        (vals["name"], vals["email"], now_iso()))
                    conn.commit()
                    row: Any = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, dict(row))
                return
            self.send_error_json(405, "Method not allowed")
            return
        if len(parts) == 2:
            try:
                member_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid member id")
                return
            if method == "GET":
                with DB_LOCK:
                    row: Any = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Member not found")
                    return
                self.send_json(200, dict(row))
                return
            if method == "PUT":
                data = self.read_json()
                vals = validate_member(data, partial=True)
                if not vals:
                    self.send_error_json(400, "No valid fields to update")
                    return
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
                        self.send_error_json(404, "Member not found")
                        return
                    if "email" in vals and conn.execute("SELECT 1 FROM members WHERE email=? AND id!=?", (vals["email"], member_id)).fetchone():
                        self.send_error_json(409, "Email already exists")
                        return
                    sets: str = ", ".join(f"{k}=?" for k in vals)
                    conn.execute(f"UPDATE members SET {sets} WHERE id=?", (*vals.values(), member_id))
                    conn.commit()
                    row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
                self.send_json(200, dict(row))
                return
            if method == "DELETE":
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
                        self.send_error_json(404, "Member not found")
                        return
                    if conn.execute("SELECT 1 FROM loans WHERE member_id=? AND status='open'", (member_id,)).fetchone():
                        self.send_error_json(409, "Member has open loans")
                        return
                    conn.execute("DELETE FROM members WHERE id=?", (member_id,))
                    conn.commit()
                self.send_json(200, {"message": "Member deleted"})
                return
            self.send_error_json(405, "Method not allowed")
            return
        self.send_error_json(404, "Not found")

    # ---------- Loans ----------
    def handle_loans(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        conn: sqlite3.Connection = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page = parse_paging(query)
                where: List[str] = []
                params: List[Any] = []
                if query.get("book_id"):
                    where.append("book_id=?")
                    params.append(int(query["book_id"][0]))
                if query.get("member_id"):
                    where.append("member_id=?")
                    params.append(int(query["member_id"][0]))
                if query.get("status"):
                    where.append("status=?")
                    params.append(query["status"][0])
                sql: str = "SELECT * FROM loans" + (f" WHERE {' AND '.join(where)}" if where else "") + " ORDER BY id"
                with DB_LOCK:
                    rows: List[Dict[str, Any]] = [dict(r) for r in conn.execute(sql, params).fetchall()]
                self.send_json(200, paginate(rows, page, per_page))
                return
            if method == "POST":  # borrow
                data: Dict[str, Any] = self.read_json()
                book_id: Any = data.get("book_id")
                member_id: Any = data.get("member_id")
                if not isinstance(book_id, int) or isinstance(book_id, bool):
                    self.send_error_json(400, "book_id is required and must be an integer")
                    return
                if not isinstance(member_id, int) or isinstance(member_id, bool):
                    self.send_error_json(400, "member_id is required and must be an integer")
                    return
                due_date: str = (date.today() + timedelta(days=14)).isoformat()
                if "due_date" in data and data["due_date"] is not None:
                    try:
                        parsed_due: date = date.fromisoformat(str(data["due_date"]))
                    except ValueError:
                        self.send_error_json(400, "due_date must be YYYY-MM-DD")
                        return
                    if parsed_due < date.today():
                        self.send_error_json(400, "due_date must not be in the past")
                        return
                    due_date = parsed_due.isoformat()
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
                        self.send_error_json(404, "Book not found")
                        return
                    if not conn.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
                        self.send_error_json(404, "Member not found")
                        return
                    if conn.execute("SELECT 1 FROM loans WHERE book_id=? AND status='open'", (book_id,)).fetchone():
                        self.send_error_json(409, "Book is already borrowed")
                        return
                    count: int = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND status='open'", (member_id,)).fetchone()[0]
                    if count >= 3:
                        self.send_error_json(409, "Member has reached the limit of 3 open loans")
                        return
                    cur: sqlite3.Cursor = conn.execute(
                        "INSERT INTO loans (book_id, member_id, borrowed_at, due_date, status) VALUES (?, ?, ?, ?, 'open')",
                        (book_id, member_id, now_iso(), due_date))
                    conn.commit()
                    row: Any = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, dict(row))
                return
            self.send_error_json(405, "Method not allowed")
            return
        if len(parts) == 2:
            try:
                loan_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id")
                return
            if method == "GET":
                with DB_LOCK:
                    row: Any = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found")
                    return
                self.send_json(200, dict(row))
                return
            if method == "DELETE":
                with DB_LOCK:
                    if not conn.execute("SELECT 1 FROM loans WHERE id=?", (loan_id,)).fetchone():
                        self.send_error_json(404, "Loan not found")
                        return
                    conn.execute("DELETE FROM loans WHERE id=?", (loan_id,))
                    conn.commit()
                self.send_json(200, {"message": "Loan deleted"})
                return
            self.send_error_json(405, "Method not allowed")
            return
        if len(parts) == 3 and parts[2] == "return" and method == "POST":
            try:
                loan_id = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id")
                return
            with DB_LOCK:
                row: Any = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found")
                    return
                if row["status"] == "returned":
                    self.send_error_json(409, "Loan already returned")
                    return
                conn.execute("UPDATE loans SET status='returned', returned_at=? WHERE id=?", (now_iso(), loan_id))
                conn.commit()
                row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            self.send_json(200, dict(row))
            return
        self.send_error_json(404, "Not found")


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    get_db()
    return ThreadingHTTPServer((host, port), Handler)


def request(method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    url: str = f"http://127.0.0.1:{PORT}{path}"
    body: Optional[bytes] = json.dumps(data).encode() if data is not None else None
    req: urllib.request.Request = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        raw: bytes = exc.read()
        try:
            return exc.code, json.loads(raw.decode())
        except Exception:
            return exc.code, {"error": raw.decode()}


PORT: int = 0


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global PORT
        cls.server: ThreadingHTTPServer = create_server()
        PORT = cls.server.server_address[1]
        cls.thread: threading.Thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        reset_db()

    def make_book(self, title: str = "Dune", author: str = "Frank Herbert") -> Dict[str, Any]:
        status, body = request("POST", "/books", {"title": title, "author": author, "year": 1965})
        self.assertEqual(status, 201)
        return body

    def make_member(self, email: str = "a@example.com") -> Dict[str, Any]:
        status, body = request("POST", "/members", {"name": "Alice", "email": email})
        self.assertEqual(status, 201)
        return body

    def test_books_crud_search_paging(self) -> None:
        b1 = self.make_book("Dune", "Frank Herbert")
        b2 = self.make_book("Dune Messiah", "Frank Herbert")
        self.make_book("Foundation", "Isaac Asimov")
        status, body = request("GET", f"/books/{b1['id']}")
        self.assertEqual((status, body["title"]), (200, "Dune"))
        status, body = request("GET", "/books?search=dune")
        self.assertEqual((status, len(body["data"])), (200, 2))
        status, body = request("GET", "/books?author=Asimov")
        self.assertEqual(len(body["data"]), 1)
        status, body = request("GET", "/books?page=1&per_page=2")
        self.assertEqual((body["total"], len(body["data"]), body["total_pages"]), (3, 2, 2))
        status, body = request("PUT", f"/books/{b1['id']}", {"title": "Dune Updated"})
        self.assertEqual((status, body["title"]), (200, "Dune Updated"))
        status, body = request("DELETE", f"/books/{b2['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"/books/{b2['id']}")
        self.assertEqual(status, 404)
        status, _ = request("POST", "/books", {"title": ""})
        self.assertEqual(status, 400)
        status, _ = request("GET", "/books?page=0")
        self.assertEqual(status, 400)

    def test_members_crud(self) -> None:
        m = self.make_member()
        status, body = request("GET", f"/members/{m['id']}")
        self.assertEqual((status, body["email"]), (200, "a@example.com"))
        status, body = request("GET", "/members?search=Alice")
        self.assertEqual(len(body["data"]), 1)
        status, body = request("PUT", f"/members/{m['id']}", {"name": "Alice Smith"})
        self.assertEqual((status, body["name"]), (200, "Alice Smith"))
        status, _ = request("POST", "/members", {"name": "Bob", "email": "bad"})
        self.assertEqual(status, 400)
        status, _ = request("POST", "/members", {"name": "Dup", "email": "a@example.com"})
        self.assertEqual(status, 409)
        status, _ = request("DELETE", f"/members/{m['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", "/members/9999")
        self.assertEqual(status, 404)

    def test_loans_borrow_return_limit(self) -> None:
        member = self.make_member()
        books = [self.make_book(f"Book {i}", "Author") for i in range(4)]
        loan_ids: List[int] = []
        for b in books[:3]:
            status, loan = request("POST", "/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            self.assertIn("due_date", loan)
            loan_ids.append(loan["id"])
        status, _ = request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)  # limit 3
        status, _ = request("POST", "/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)  # already borrowed
        status, body = request("GET", "/loans")
        self.assertEqual(len(body["data"]), 3)
        status, body = request("GET", f"/loans/{loan_ids[0]}")
        self.assertEqual(status, 200)
        status, body = request("POST", f"/loans/{loan_ids[0]}/return")
        self.assertEqual((status, body["status"]), (200, "returned"))
        status, _ = request("POST", f"/loans/{loan_ids[0]}/return")
        self.assertEqual(status, 409)
        status, _ = request("POST", "/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = request("POST", "/loans", {"book_id": books[3]["id"]})
        self.assertEqual(status, 400)
        status, _ = request("DELETE", f"/loans/{loan_ids[1]}")
        self.assertEqual(status, 200)
        status, _ = request("GET", "/unknown")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
