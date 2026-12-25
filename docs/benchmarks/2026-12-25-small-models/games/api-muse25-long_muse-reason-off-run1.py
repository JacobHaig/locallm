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


DB_LOCK = threading.Lock()
DB_PATH = ":memory:"
_conn: Optional[sqlite3.Connection] = None


def get_db() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        with DB_LOCK:
            _conn.executescript("""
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
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    loan_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    returned_date TEXT,
                    status TEXT NOT NULL
                );
            """)
            _conn.commit()
    return _conn


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def is_nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validate_book(data: Dict[str, Any]) -> Optional[str]:
    if not isinstance(data, dict):
        return "JSON object required"
    if not is_nonempty_str(data.get("title")):
        return "title is required and must be a non-empty string"
    if not is_nonempty_str(data.get("author")):
        return "author is required and must be a non-empty string"
    if "isbn" in data and data["isbn"] is not None and not isinstance(data["isbn"], str):
        return "isbn must be a string"
    if "published_year" in data and data["published_year"] is not None:
        if not isinstance(data["published_year"], int) or isinstance(data["published_year"], bool):
            return "published_year must be an integer"
        if data["published_year"] < 0 or data["published_year"] > 9999:
            return "published_year out of range"
    return None


def validate_member(data: Dict[str, Any]) -> Optional[str]:
    if not isinstance(data, dict):
        return "JSON object required"
    if not is_nonempty_str(data.get("name")):
        return "name is required and must be a non-empty string"
    if not is_nonempty_str(data.get("email")):
        return "email is required and must be a non-empty string"
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", data["email"]):
        return "email is invalid"
    return None


def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["20"])[0])
    except (ValueError, TypeError):
        return 1, 20, "page and per_page must be integers"
    if page < 1:
        return 1, 20, "page must be >= 1"
    if per_page < 1 or per_page > 100:
        return 1, 20, "per_page must be between 1 and 100"
    return page, per_page, None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return None, "Request body is required"
        try:
            raw = self.rfile.read(length).decode("utf-8")
            data = json.loads(raw)
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON object required"
        return data, None

    def do_GET(self) -> None:
        self.handle_request("GET")

    def do_POST(self) -> None:
        self.handle_request("POST")

    def do_PUT(self) -> None:
        self.handle_request("PUT")

    def do_DELETE(self) -> None:
        self.handle_request("DELETE")

    def do_PATCH(self) -> None:
        self.handle_request("PATCH")

    def handle_request(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        parts = [unquote(p) for p in path.split("/") if p]
        try:
            if not parts:
                self.send_error_json(404, "Not found")
                return
            resource = parts[0]
            if resource == "books":
                self.handle_books(method, parts, query)
            elif resource == "members":
                self.handle_members(method, parts, query)
            elif resource == "loans":
                self.handle_loans(method, parts, query)
            else:
                self.send_error_json(404, "Not found")
        except Exception as exc:  # pragma: no cover
            self.send_error_json(500, str(exc))

    # ---------- Books ----------
    def handle_books(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        db = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page, err = parse_paging(query)
                if err:
                    self.send_error_json(400, err); return
                q = query.get("q", [None])[0]
                title_q = query.get("title", [None])[0]
                author_q = query.get("author", [None])[0]
                where: List[str] = []
                params: List[Any] = []
                if q:
                    where.append("(title LIKE ? OR author LIKE ?)")
                    params.extend([f"%{q}%", f"%{q}%"])
                if title_q:
                    where.append("title LIKE ?"); params.append(f"%{title_q}%")
                if author_q:
                    where.append("author LIKE ?"); params.append(f"%{author_q}%")
                where_sql = f" WHERE {' AND '.join(where)}" if where else ""
                with DB_LOCK:
                    total = db.execute(f"SELECT COUNT(*) FROM books{where_sql}", params).fetchone()[0]
                    rows = db.execute(
                        f"SELECT * FROM books{where_sql} ORDER BY id LIMIT ? OFFSET ?",
                        params + [per_page, (page - 1) * per_page],
                    ).fetchall()
                self.send_json(200, {"data": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total})
                return
            if method == "POST":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                err = validate_book(data)
                if err:
                    self.send_error_json(400, err); return
                with DB_LOCK:
                    cur = db.execute(
                        "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
                        (data["title"].strip(), data["author"].strip(), data.get("isbn"), data.get("published_year")),
                    )
                    db.commit()
                    row = db.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_dict(row)); return
            self.send_error_json(405, "Method not allowed"); return

        if len(parts) == 2 and parts[1].isdigit():
            book_id = int(parts[1])
            if method == "GET":
                with DB_LOCK:
                    row = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Book not found"); return
                self.send_json(200, row_to_dict(row)); return
            if method == "PUT":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                err = validate_book(data)
                if err:
                    self.send_error_json(400, err); return
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
                        self.send_error_json(404, "Book not found"); return
                    db.execute(
                        "UPDATE books SET title=?, author=?, isbn=?, published_year=? WHERE id=?",
                        (data["title"].strip(), data["author"].strip(), data.get("isbn"), data.get("published_year"), book_id),
                    )
                    db.commit()
                    row = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
                self.send_json(200, row_to_dict(row)); return
            if method == "DELETE":
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
                        self.send_error_json(404, "Book not found"); return
                    db.execute("DELETE FROM books WHERE id=?", (book_id,)); db.commit()
                self.send_json(200, {"message": "Book deleted"}); return
            self.send_error_json(405, "Method not allowed"); return
        self.send_error_json(404, "Not found")

    # ---------- Members ----------
    def handle_members(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        db = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page, err = parse_paging(query)
                if err:
                    self.send_error_json(400, err); return
                q = query.get("q", [None])[0]
                where = " WHERE name LIKE ?" if q else ""
                params: List[Any] = [f"%{q}%"] if q else []
                with DB_LOCK:
                    total = db.execute(f"SELECT COUNT(*) FROM members{where}", params).fetchone()[0]
                    rows = db.execute(f"SELECT * FROM members{where} ORDER BY id LIMIT ? OFFSET ?", params + [per_page, (page - 1) * per_page]).fetchall()
                self.send_json(200, {"data": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total}); return
            if method == "POST":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                err = validate_member(data)
                if err:
                    self.send_error_json(400, err); return
                try:
                    with DB_LOCK:
                        cur = db.execute("INSERT INTO members (name, email) VALUES (?, ?)", (data["name"].strip(), data["email"].strip()))
                        db.commit()
                        row = db.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
                except sqlite3.IntegrityError:
                    self.send_error_json(409, "Email already exists"); return
                self.send_json(201, row_to_dict(row)); return
            self.send_error_json(405, "Method not allowed"); return

        if len(parts) == 2 and parts[1].isdigit():
            member_id = int(parts[1])
            if method == "GET":
                with DB_LOCK:
                    row = db.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Member not found"); return
                self.send_json(200, row_to_dict(row)); return
            if method == "PUT":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                err = validate_member(data)
                if err:
                    self.send_error_json(400, err); return
                try:
                    with DB_LOCK:
                        if not db.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
                            self.send_error_json(404, "Member not found"); return
                        db.execute("UPDATE members SET name=?, email=? WHERE id=?", (data["name"].strip(), data["email"].strip(), member_id))
                        db.commit()
                        row = db.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
                except sqlite3.IntegrityError:
                    self.send_error_json(409, "Email already exists"); return
                self.send_json(200, row_to_dict(row)); return
            if method == "DELETE":
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
                        self.send_error_json(404, "Member not found"); return
                    db.execute("DELETE FROM members WHERE id=?", (member_id,)); db.commit()
                self.send_json(200, {"message": "Member deleted"}); return
            self.send_error_json(405, "Method not allowed"); return
        self.send_error_json(404, "Not found")

    # ---------- Loans ----------
    def handle_loans(self, method: str, parts: List[str], query: Dict[str, List[str]]) -> None:
        db = get_db()
        if len(parts) == 1:
            if method == "GET":
                page, per_page, err = parse_paging(query)
                if err:
                    self.send_error_json(400, err); return
                where: List[str] = []; params: List[Any] = []
                if query.get("book_id"):
                    where.append("book_id=?"); params.append(query["book_id"][0])
                if query.get("member_id"):
                    where.append("member_id=?"); params.append(query["member_id"][0])
                if query.get("status"):
                    where.append("status=?"); params.append(query["status"][0])
                where_sql = f" WHERE {' AND '.join(where)}" if where else ""
                with DB_LOCK:
                    total = db.execute(f"SELECT COUNT(*) FROM loans{where_sql}", params).fetchone()[0]
                    rows = db.execute(f"SELECT * FROM loans{where_sql} ORDER BY id LIMIT ? OFFSET ?", params + [per_page, (page - 1) * per_page]).fetchall()
                self.send_json(200, {"data": [row_to_dict(r) for r in rows], "page": page, "per_page": per_page, "total": total}); return
            if method == "POST":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                if not isinstance(data.get("book_id"), int) or isinstance(data.get("book_id"), bool):
                    self.send_error_json(400, "book_id is required and must be an integer"); return
                if not isinstance(data.get("member_id"), int) or isinstance(data.get("member_id"), bool):
                    self.send_error_json(400, "member_id is required and must be an integer"); return
                if "due_date" in data and data["due_date"] is not None:
                    try:
                        date.fromisoformat(str(data["due_date"]))
                    except ValueError:
                        self.send_error_json(400, "due_date must be ISO date YYYY-MM-DD"); return
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM books WHERE id=?", (data["book_id"],)).fetchone():
                        self.send_error_json(404, "Book not found"); return
                    if not db.execute("SELECT 1 FROM members WHERE id=?", (data["member_id"],)).fetchone():
                        self.send_error_json(404, "Member not found"); return
                    if db.execute("SELECT 1 FROM loans WHERE book_id=? AND status='borrowed'", (data["book_id"],)).fetchone():
                        self.send_error_json(409, "Book is already borrowed"); return
                    open_count = db.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND status='borrowed'", (data["member_id"],)).fetchone()[0]
                    if open_count >= 3:
                        self.send_error_json(409, "Member has reached the limit of 3 open loans"); return
                    today = date.today()
                    due = data.get("due_date") or (today + timedelta(days=14)).isoformat()
                    cur = db.execute(
                        "INSERT INTO loans (book_id, member_id, loan_date, due_date, returned_date, status) VALUES (?, ?, ?, ?, NULL, 'borrowed')",
                        (data["book_id"], data["member_id"], today.isoformat(), due),
                    )
                    db.commit()
                    row = db.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, row_to_dict(row)); return
            self.send_error_json(405, "Method not allowed"); return

        if len(parts) == 2 and parts[1].isdigit():
            loan_id = int(parts[1])
            if method == "GET":
                with DB_LOCK:
                    row = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found"); return
                self.send_json(200, row_to_dict(row)); return
            if method == "PUT":
                data, err = self.read_json()
                if err or data is None:
                    self.send_error_json(400, err or "Invalid body"); return
                if not isinstance(data.get("book_id"), int) or not isinstance(data.get("member_id"), int):
                    self.send_error_json(400, "book_id and member_id must be integers"); return
                if not is_nonempty_str(data.get("due_date")):
                    self.send_error_json(400, "due_date is required"); return
                try:
                    date.fromisoformat(data["due_date"])
                except ValueError:
                    self.send_error_json(400, "due_date must be ISO date"); return
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM loans WHERE id=?", (loan_id,)).fetchone():
                        self.send_error_json(404, "Loan not found"); return
                    db.execute("UPDATE loans SET book_id=?, member_id=?, due_date=? WHERE id=?", (data["book_id"], data["member_id"], data["due_date"], loan_id))
                    db.commit()
                    row = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                self.send_json(200, row_to_dict(row)); return
            if method == "DELETE":
                with DB_LOCK:
                    if not db.execute("SELECT 1 FROM loans WHERE id=?", (loan_id,)).fetchone():
                        self.send_error_json(404, "Loan not found"); return
                    db.execute("DELETE FROM loans WHERE id=?", (loan_id,)); db.commit()
                self.send_json(200, {"message": "Loan deleted"}); return
            self.send_error_json(405, "Method not allowed"); return

        if len(parts) == 3 and parts[1].isdigit() and parts[2] == "return" and method == "POST":
            loan_id = int(parts[1])
            with DB_LOCK:
                row = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found"); return
                if row["status"] == "returned":
                    self.send_error_json(409, "Loan already returned"); return
                db.execute("UPDATE loans SET status='returned', returned_date=? WHERE id=?", (date.today().isoformat(), loan_id))
                db.commit()
                row = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            self.send_json(200, row_to_dict(row)); return

        self.send_error_json(404, "Not found")


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    get_db()
    return ThreadingHTTPServer((host, port), Handler)


def request(method: str, url: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw) if raw else None
        except json.JSONDecodeError:
            return e.code, {"error": raw}


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server()
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        with DB_LOCK:
            db = get_db()
            db.executescript("DELETE FROM loans; DELETE FROM books; DELETE FROM members;")
            db.commit()

    def test_books_crud_search_paging(self) -> None:
        status, b1 = request("POST", f"{self.base}/books", {"title": "Python Basics", "author": "Alice", "isbn": "111", "published_year": 2020})
        self.assertEqual(status, 201); self.assertEqual(b1["title"], "Python Basics")
        status, b2 = request("POST", f"{self.base}/books", {"title": "Advanced Python", "author": "Bob"})
        self.assertEqual(status, 201)
        status, bad = request("POST", f"{self.base}/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400); self.assertIn("error", bad)
        status, got = request("GET", f"{self.base}/books/{b1['id']}")
        self.assertEqual(status, 200); self.assertEqual(got["id"], b1["id"])
        status, _ = request("GET", f"{self.base}/books/9999")
        self.assertEqual(status, 404)
        status, lst = request("GET", f"{self.base}/books?page=1&per_page=1")
        self.assertEqual(status, 200); self.assertEqual(lst["total"], 2); self.assertEqual(len(lst["data"]), 1)
        status, lst = request("GET", f"{self.base}/books?q=Python")
        self.assertEqual(len(lst["data"]), 2)
        status, lst = request("GET", f"{self.base}/books?author=Alice")
        self.assertEqual(len(lst["data"]), 1)
        status, lst = request("GET", f"{self.base}/books?title=Advanced")
        self.assertEqual(len(lst["data"]), 1)
        status, upd = request("PUT", f"{self.base}/books/{b1['id']}", {"title": "Python Updated", "author": "Alice"})
        self.assertEqual(status, 200); self.assertEqual(upd["title"], "Python Updated")
        status, _ = request("PUT", f"{self.base}/books/9999", {"title": "X", "author": "Y"})
        self.assertEqual(status, 404)
        status, _ = request("DELETE", f"{self.base}/books/{b2['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"{self.base}/books/{b2['id']}")
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, m = request("POST", f"{self.base}/members", {"name": "John", "email": "john@example.com"})
        self.assertEqual(status, 201)
        status, _ = request("POST", f"{self.base}/members", {"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, _ = request("POST", f"{self.base}/members", {"name": "Dup", "email": "john@example.com"})
        self.assertEqual(status, 409)
        status, got = request("GET", f"{self.base}/members/{m['id']}")
        self.assertEqual(status, 200)
        status, lst = request("GET", f"{self.base}/members?page=1&per_page=10")
        self.assertEqual(lst["total"], 1)
        status, upd = request("PUT", f"{self.base}/members/{m['id']}", {"name": "Johnny", "email": "johnny@example.com"})
        self.assertEqual(status, 200); self.assertEqual(upd["name"], "Johnny")
        status, _ = request("DELETE", f"{self.base}/members/{m['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"{self.base}/members/{m['id']}")
        self.assertEqual(status, 404)

    def test_loans_borrow_return_limit(self) -> None:
        _, member = request("POST", f"{self.base}/members", {"name": "Jane", "email": "jane@example.com"})
        books = []
        for i in range(4):
            _, b = request("POST", f"{self.base}/books", {"title": f"Book {i}", "author": "Auth"})
            books.append(b)
        status, loan = request("POST", f"{self.base}/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(status, 201); self.assertEqual(loan["status"], "borrowed"); self.assertIn("due_date", loan)
        status, _ = request("POST", f"{self.base}/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)  # already borrowed
        status, _ = request("POST", f"{self.base}/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = request("POST", f"{self.base}/loans", {"book_id": books[1]["id"]})
        self.assertEqual(status, 400)
        for b in books[1:3]:
            status, _ = request("POST", f"{self.base}/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, _ = request("POST", f"{self.base}/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)  # limit 3
        status, lst = request("GET", f"{self.base}/loans?member_id={member['id']}&page=1&per_page=10")
        self.assertEqual(lst["total"], 3)
        status, got = request("GET", f"{self.base}/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, upd = request("PUT", f"{self.base}/loans/{loan['id']}", {"book_id": books[0]["id"], "member_id": member["id"], "due_date": "2030-01-01"})
        self.assertEqual(status, 200); self.assertEqual(upd["due_date"], "2030-01-01")
        status, ret = request("POST", f"{self.base}/loans/{loan['id']}/return")
        self.assertEqual(status, 200); self.assertEqual(ret["status"], "returned")
        status, _ = request("POST", f"{self.base}/loans/{loan['id']}/return")
        self.assertEqual(status, 409)
        status, _ = request("DELETE", f"{self.base}/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, _ = request("GET", f"{self.base}/loans/{loan['id']}")
        self.assertEqual(status, 404)

    def test_invalid_paging_and_unknown(self) -> None:
        status, _ = request("GET", f"{self.base}/books?page=0")
        self.assertEqual(status, 400)
        status, _ = request("GET", f"{self.base}/unknown")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
