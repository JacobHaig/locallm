import json
import re
import sqlite3
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from typing import Any, Dict, List, Optional, Tuple


DB_PATH: str = ":memory:"
DB_LOCK: threading.Lock = threading.Lock()


def get_db() -> sqlite3.Connection:
    conn: sqlite3.Connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with DB_LOCK, get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT NOT NULL UNIQUE,
                published_year INTEGER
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
                returned_at TEXT
            );
            """
        )


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def is_valid_email(value: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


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

    def error(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_body(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length: int = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return None, "Request body is required"
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode("utf-8"))
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON object is required"
        return data, None

    def parse_pagination(self, query: Dict[str, List[str]]) -> Tuple[int, int, Optional[str]]:
        try:
            page: int = int(query.get("page", ["1"])[0])
            per_page: int = int(query.get("per_page", ["10"])[0])
        except ValueError:
            return 1, 10, "page and per_page must be integers"
        if page < 1 or per_page < 1 or per_page > 100:
            return 1, 10, "page must be >= 1 and per_page must be between 1 and 100"
        return page, per_page, None

    def do_GET(self) -> None:
        parsed: urlparse = urlparse(self.path)
        path: str = parsed.path.rstrip("/") or "/"
        query: Dict[str, List[str]] = parse_qs(parsed.query)
        m: Optional[re.Match[str]] = None

        if path == "/books":
            self.list_books(query)
            return
        if (m := re.fullmatch(r"/books/(\d+)", path)):
            self.get_one("books", int(m.group(1)))
            return
        if path == "/members":
            self.list_members(query)
            return
        if (m := re.fullmatch(r"/members/(\d+)", path)):
            self.get_one("members", int(m.group(1)))
            return
        if path == "/loans":
            self.list_loans(query)
            return
        if (m := re.fullmatch(r"/loans/(\d+)", path)):
            self.get_one("loans", int(m.group(1)))
            return
        self.error(404, "Not found")

    def do_POST(self) -> None:
        parsed: urlparse = urlparse(self.path)
        path: str = parsed.path.rstrip("/") or "/"
        if path == "/books":
            self.create_book()
            return
        if path == "/members":
            self.create_member()
            return
        if path == "/loans":
            self.borrow()
            return
        m: Optional[re.Match[str]] = re.fullmatch(r"/loans/(\d+)/return", path)
        if m:
            self.return_loan(int(m.group(1)))
            return
        self.error(404, "Not found")

    def do_PUT(self) -> None:
        parsed: urlparse = urlparse(self.path)
        path: str = parsed.path.rstrip("/") or "/"
        m: Optional[re.Match[str]] = None
        if (m := re.fullmatch(r"/books/(\d+)", path)):
            self.update_book(int(m.group(1)))
            return
        if (m := re.fullmatch(r"/members/(\d+)", path)):
            self.update_member(int(m.group(1)))
            return
        if (m := re.fullmatch(r"/loans/(\d+)", path)):
            self.update_loan(int(m.group(1)))
            return
        self.error(404, "Not found")

    def do_DELETE(self) -> None:
        parsed: urlparse = urlparse(self.path)
        path: str = parsed.path.rstrip("/") or "/"
        m: Optional[re.Match[str]] = None
        if (m := re.fullmatch(r"/books/(\d+)", path)):
            self.delete("books", int(m.group(1)))
            return
        if (m := re.fullmatch(r"/members/(\d+)", path)):
            self.delete("members", int(m.group(1)))
            return
        if (m := re.fullmatch(r"/loans/(\d+)", path)):
            self.delete("loans", int(m.group(1)))
            return
        self.error(404, "Not found")

    def get_one(self, table: str, item_id: int) -> None:
        with DB_LOCK, get_db() as conn:
            row: Optional[sqlite3.Row] = conn.execute(
                f"SELECT * FROM {table} WHERE id=?", (item_id,)
            ).fetchone()
        if row is None:
            self.error(404, f"{table[:-1]} not found")
            return
        self.send_json(200, row_to_dict(row))

    def delete(self, table: str, item_id: int) -> None:
        with DB_LOCK, get_db() as conn:
            cur: sqlite3.Cursor = conn.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
            if cur.rowcount == 0:
                self.error(404, f"{table[:-1]} not found")
                return
        self.send_json(200, {"deleted": True, "id": item_id})

    def list_books(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self.parse_pagination(query)
        if err:
            self.error(400, err)
            return
        title: Optional[str] = query.get("title", [None])[0]
        author: Optional[str] = query.get("author", [None])[0]
        search: Optional[str] = query.get("q", query.get("search", [None]))[0]
        clauses: List[str] = []
        params: List[Any] = []
        if title:
            clauses.append("title LIKE ?")
            params.append(f"%{title}%")
        if author:
            clauses.append("author LIKE ?")
            params.append(f"%{author}%")
        if search:
            clauses.append("(title LIKE ? OR author LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        where: str = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with DB_LOCK, get_db() as conn:
            total: int = conn.execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0]
            rows: List[sqlite3.Row] = conn.execute(
                f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?",
                [*params, per_page, (page - 1) * per_page],
            ).fetchall()
        self.send_json(200, {
            "data": [row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def list_members(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self.parse_pagination(query)
        if err:
            self.error(400, err)
            return
        search: Optional[str] = query.get("q", query.get("search", [None]))[0]
        where: str = "WHERE name LIKE ? OR email LIKE ?" if search else ""
        params: List[Any] = [f"%{search}%", f"%{search}%"] if search else []
        with DB_LOCK, get_db() as conn:
            total: int = conn.execute(f"SELECT COUNT(*) FROM members {where}", params).fetchone()[0]
            rows: List[sqlite3.Row] = conn.execute(
                f"SELECT * FROM members {where} ORDER BY id LIMIT ? OFFSET ?",
                [*params, per_page, (page - 1) * per_page],
            ).fetchall()
        self.send_json(200, {
            "data": [row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def list_loans(self, query: Dict[str, List[str]]) -> None:
        page, per_page, err = self.parse_pagination(query)
        if err:
            self.error(400, err)
            return
        clauses: List[str] = []
        params: List[Any] = []
        if query.get("book_id"):
            try:
                clauses.append("book_id=?")
                params.append(int(query["book_id"][0]))
            except ValueError:
                self.error(400, "book_id must be an integer")
                return
        if query.get("member_id"):
            try:
                clauses.append("member_id=?")
                params.append(int(query["member_id"][0]))
            except ValueError:
                self.error(400, "member_id must be an integer")
                return
        if query.get("status") == "open":
            clauses.append("returned_at IS NULL")
        elif query.get("status") == "returned":
            clauses.append("returned_at IS NOT NULL")
        where: str = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with DB_LOCK, get_db() as conn:
            total: int = conn.execute(f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0]
            rows: List[sqlite3.Row] = conn.execute(
                f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?",
                [*params, per_page, (page - 1) * per_page],
            ).fetchall()
        self.send_json(200, {
            "data": [row_to_dict(r) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
        })

    def create_book(self) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            self.error(400, "title is required and must be a non-empty string")
            return
        if not isinstance(data.get("author"), str) or not data["author"].strip():
            self.error(400, "author is required and must be a non-empty string")
            return
        if not isinstance(data.get("isbn"), str) or not data["isbn"].strip():
            self.error(400, "isbn is required and must be a non-empty string")
            return
        year: Any = data.get("published_year")
        if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0 or year > 2100):
            self.error(400, "published_year must be an integer between 0 and 2100")
            return
        with DB_LOCK, get_db() as conn:
            try:
                cur: sqlite3.Cursor = conn.execute(
                    "INSERT INTO books(title, author, isbn, published_year) VALUES(?,?,?,?)",
                    (data["title"].strip(), data["author"].strip(), data["isbn"].strip(), year),
                )
            except sqlite3.IntegrityError:
                self.error(409, "isbn already exists")
                return
            row: sqlite3.Row = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def update_book(self, item_id: int) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        if "title" in data and (not isinstance(data["title"], str) or not data["title"].strip()):
            self.error(400, "title must be a non-empty string")
            return
        if "author" in data and (not isinstance(data["author"], str) or not data["author"].strip()):
            self.error(400, "author must be a non-empty string")
            return
        if "isbn" in data and (not isinstance(data["isbn"], str) or not data["isbn"].strip()):
            self.error(400, "isbn must be a non-empty string")
            return
        if "published_year" in data and data["published_year"] is not None and (
            not isinstance(data["published_year"], int) or isinstance(data["published_year"], bool)
            or data["published_year"] < 0 or data["published_year"] > 2100
        ):
            self.error(400, "published_year must be an integer between 0 and 2100")
            return
        if not data:
            self.error(400, "No fields to update")
            return
        fields: List[str] = []
        values: List[Any] = []
        for key in ("title", "author", "isbn", "published_year"):
            if key in data:
                fields.append(f"{key}=?")
                values.append(data[key].strip() if isinstance(data[key], str) else data[key])
        values.append(item_id)
        with DB_LOCK, get_db() as conn:
            try:
                cur: sqlite3.Cursor = conn.execute(
                    f"UPDATE books SET {', '.join(fields)} WHERE id=?", values
                )
            except sqlite3.IntegrityError:
                self.error(409, "isbn already exists")
                return
            if cur.rowcount == 0:
                self.error(404, "book not found")
                return
            row: sqlite3.Row = conn.execute("SELECT * FROM books WHERE id=?", (item_id,)).fetchone()
        self.send_json(200, row_to_dict(row))

    def create_member(self) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        if not isinstance(data.get("name"), str) or not data["name"].strip():
            self.error(400, "name is required and must be a non-empty string")
            return
        if not isinstance(data.get("email"), str) or not is_valid_email(data["email"]):
            self.error(400, "email is required and must be a valid email")
            return
        with DB_LOCK, get_db() as conn:
            try:
                cur: sqlite3.Cursor = conn.execute(
                    "INSERT INTO members(name, email) VALUES(?,?)",
                    (data["name"].strip(), data["email"].strip()),
                )
            except sqlite3.IntegrityError:
                self.error(409, "email already exists")
                return
            row: sqlite3.Row = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def update_member(self, item_id: int) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
            self.error(400, "name must be a non-empty string")
            return
        if "email" in data and (not isinstance(data["email"], str) or not is_valid_email(data["email"])):
            self.error(400, "email must be a valid email")
            return
        if not data:
            self.error(400, "No fields to update")
            return
        fields: List[str] = []
        values: List[Any] = []
        for key in ("name", "email"):
            if key in data:
                fields.append(f"{key}=?")
                values.append(data[key].strip())
        values.append(item_id)
        with DB_LOCK, get_db() as conn:
            try:
                cur: sqlite3.Cursor = conn.execute(
                    f"UPDATE members SET {', '.join(fields)} WHERE id=?", values
                )
            except sqlite3.IntegrityError:
                self.error(409, "email already exists")
                return
            if cur.rowcount == 0:
                self.error(404, "member not found")
                return
            row: sqlite3.Row = conn.execute("SELECT * FROM members WHERE id=?", (item_id,)).fetchone()
        self.send_json(200, row_to_dict(row))

    def borrow(self) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        book_id: Any = data.get("book_id")
        member_id: Any = data.get("member_id")
        if not isinstance(book_id, int) or isinstance(book_id, bool):
            self.error(400, "book_id is required and must be an integer")
            return
        if not isinstance(member_id, int) or isinstance(member_id, bool):
            self.error(400, "member_id is required and must be an integer")
            return
        with DB_LOCK, get_db() as conn:
            if conn.execute("SELECT id FROM books WHERE id=?", (book_id,)).fetchone() is None:
                self.error(404, "book not found")
                return
            if conn.execute("SELECT id FROM members WHERE id=?", (member_id,)).fetchone() is None:
                self.error(404, "member not found")
                return
            if conn.execute(
                "SELECT id FROM loans WHERE book_id=? AND returned_at IS NULL", (book_id,)
            ).fetchone():
                self.error(409, "book is already on loan")
                return
            open_count: int = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_at IS NULL", (member_id,)
            ).fetchone()[0]
            if open_count >= 3:
                self.error(409, "member has reached the limit of three open loans")
                return
            now: datetime = datetime.now(timezone.utc)
            due: datetime = now + timedelta(days=14)
            cur: sqlite3.Cursor = conn.execute(
                "INSERT INTO loans(book_id, member_id, borrowed_at, due_date, returned_at) VALUES(?,?,?,?,NULL)",
                (book_id, member_id, now.isoformat(), due.isoformat()),
            )
            row: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def return_loan(self, loan_id: int) -> None:
        with DB_LOCK, get_db() as conn:
            row: Optional[sqlite3.Row] = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if row is None:
                self.error(404, "loan not found")
                return
            if row["returned_at"]:
                self.error(409, "loan already returned")
                return
            now: str = datetime.now(timezone.utc).isoformat()
            conn.execute("UPDATE loans SET returned_at=? WHERE id=?", (now, loan_id))
            updated: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        self.send_json(200, row_to_dict(updated))

    def update_loan(self, loan_id: int) -> None:
        data, err = self.read_body()
        if err or data is None:
            self.error(400, err or "Invalid body")
            return
        if "due_date" not in data:
            self.error(400, "due_date is required")
            return
        try:
            datetime.fromisoformat(str(data["due_date"]))
        except Exception:
            self.error(400, "due_date must be an ISO 8601 datetime")
            return
        with DB_LOCK, get_db() as conn:
            cur: sqlite3.Cursor = conn.execute(
                "UPDATE loans SET due_date=? WHERE id=?", (data["due_date"], loan_id)
            )
            if cur.rowcount == 0:
                self.error(404, "loan not found")
                return
            row: sqlite3.Row = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        self.send_json(200, row_to_dict(row))


def make_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer((host, port), Handler)


def request(method: str, url: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
    data: Optional[bytes] = json.dumps(payload).encode() if payload is not None else None
    req: Request = Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


class ApiTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = make_server("127.0.0.1", 0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_books_crud_paging_search(self) -> None:
        status, book = request("POST", f"{self.base}/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "1", "published_year": 1965})
        self.assertEqual(status, 201)
        self.assertEqual(book["title"], "Dune")
        status, _ = request("POST", f"{self.base}/books", {"title": "Dune Messiah", "author": "Frank Herbert", "isbn": "2"})
        self.assertEqual(status, 201)
        status, bad = request("POST", f"{self.base}/books", {"title": "", "author": "X", "isbn": "3"})
        self.assertEqual(status, 400)
        self.assertIn("error", bad)
        status, bad = request("POST", f"{self.base}/books", {"title": "X", "author": "Y", "isbn": "1"})
        self.assertEqual(status, 409)
        status, page = request("GET", f"{self.base}/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertEqual(len(page["data"]), 1)
        self.assertEqual(page["per_page"], 1)
        status, found = request("GET", f"{self.base}/books?author=Frank%20Herbert")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(found["total"], 2)
        status, found = request("GET", f"{self.base}/books?title=Dune&q=Herbert")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(found["total"], 1)
        status, one = request("GET", f"{self.base}/books/{book['id']}")
        self.assertEqual(status, 200)
        status, updated = request("PUT", f"{self.base}/books/{book['id']}", {"title": "Dune Updated"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Dune Updated")
        status, missing = request("GET", f"{self.base}/books/999999")
        self.assertEqual(status, 404)
        status, deleted = request("DELETE", f"{self.base}/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])

    def test_members_crud(self) -> None:
        status, member = request("POST", f"{self.base}/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        status, bad = request("POST", f"{self.base}/members", {"name": "Bob", "email": "not-email"})
        self.assertEqual(status, 400)
        status, bad = request("POST", f"{self.base}/members", {"name": "Bob", "email": "alice@example.com"})
        self.assertEqual(status, 409)
        status, one = request("GET", f"{self.base}/members/{member['id']}")
        self.assertEqual(status, 200)
        status, updated = request("PUT", f"{self.base}/members/{member['id']}", {"name": "Alice Smith"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Alice Smith")
        status, listing = request("GET", f"{self.base}/members?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertIn("data", listing)
        status, deleted = request("DELETE", f"{self.base}/members/{member['id']}")
        self.assertEqual(status, 200)
        self.assertTrue(deleted["deleted"])

    def test_loans_borrow_return_limit(self) -> None:
        _, member = request("POST", f"{self.base}/members", {"name": "Carol", "email": "carol@example.com"})
        books: List[Dict[str, Any]] = []
        for i in range(4):
            _, b = request("POST", f"{self.base}/books", {"title": f"Book {i}", "author": "Author", "isbn": f"loan-{i}"})
            books.append(b)
        loans: List[Dict[str, Any]] = []
        for b in books[:3]:
            status, loan = request("POST", f"{self.base}/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            self.assertIsNotNone(loan["due_date"])
            loans.append(loan)
        status, err = request("POST", f"{self.base}/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, err = request("POST", f"{self.base}/loans", {"book_id": books[0]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, err = request("POST", f"{self.base}/loans", {"book_id": "x", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, one = request("GET", f"{self.base}/loans/{loans[0]['id']}")
        self.assertEqual(status, 200)
        status, listing = request("GET", f"{self.base}/loans?member_id={member['id']}&status=open&page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(listing["total"], 3)
        status, updated = request("PUT", f"{self.base}/loans/{loans[0]['id']}", {"due_date": "2030-01-01T00:00:00+00:00"})
        self.assertEqual(status, 200)
        status, returned = request("POST", f"{self.base}/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned["returned_at"])
        status, err = request("POST", f"{self.base}/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 409)
        status, deleted = request("DELETE", f"{self.base}/loans/{loans[1]['id']}")
        self.assertEqual(status, 200)
        status, missing = request("GET", f"{self.base}/loans/999999")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
