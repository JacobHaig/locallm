import json
import re
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse


DB_PATH = "library.db"
DUE_DAYS = 14
MAX_OPEN_LOANS = 3


def init_db(path: str = DB_PATH) -> None:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            year INTEGER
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
        """
    )
    conn.commit()
    conn.close()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def is_nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def valid_email(v: Any) -> bool:
    return isinstance(v, str) and bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v))


def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["10"])[0])
    except ValueError:
        raise ValueError("page and per_page must be integers")
    if page < 1 or per_page < 1 or per_page > 100:
        raise ValueError("page must be >= 1 and per_page between 1 and 100")
    return page, per_page


def paged_response(rows: List[Dict[str, Any]], total: int, page: int, per_page: int) -> Dict[str, Any]:
    return {"data": rows, "page": page, "per_page": per_page, "total": total}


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

    def read_json(self) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return None, "Request body is required"
        try:
            data = json.loads(self.rfile.read(length).decode())
        except Exception:
            return None, "Invalid JSON"
        if not isinstance(data, dict):
            return None, "JSON body must be an object"
        return data, None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        query = parse_qs(parsed.query)
        try:
            if parts == ["books"]:
                self.list_books(query)
            elif len(parts) == 2 and parts[0] == "books":
                self.get_one("books", parts[1])
            elif parts == ["members"]:
                self.list_members(query)
            elif len(parts) == 2 and parts[0] == "members":
                self.get_one("members", parts[1])
            elif parts == ["loans"]:
                self.list_loans(query)
            elif len(parts) == 2 and parts[0] == "loans":
                self.get_one("loans", parts[1])
            else:
                self.send_error_json(404, "Not found")
        except ValueError as e:
            self.send_error_json(400, str(e))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if parts == ["books"]:
            self.create_book()
        elif parts == ["members"]:
            self.create_member()
        elif parts == ["loans"]:
            self.create_loan()
        elif len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            self.return_loan(parts[1])
        else:
            self.send_error_json(404, "Not found")

    def do_PUT(self) -> None:
        parts = [p for p in urlparse(self.path).strip("/").split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            self.update_book(parts[1])
        elif len(parts) == 2 and parts[0] == "members":
            self.update_member(parts[1])
        elif len(parts) == 2 and parts[0] == "loans":
            self.update_loan(parts[1])
        else:
            self.send_error_json(404, "Not found")

    def do_DELETE(self) -> None:
        parts = [p for p in urlparse(self.path).strip("/").split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            self.delete_row("books", parts[1])
        elif len(parts) == 2 and parts[0] == "members":
            self.delete_row("members", parts[1])
        elif len(parts) == 2 and parts[0] == "loans":
            self.delete_row("loans", parts[1])
        else:
            self.send_error_json(404, "Not found")

    # Books
    def list_books(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_paging(query)
        q = query.get("q", [""])[0].strip()
        conn = get_db()
        where, params = "", []
        if q:
            where = "WHERE title LIKE ? OR author LIKE ?"
            params = [f"%{q}%", f"%{q}%"]
        total = conn.execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?", params + [per_page, (page - 1) * per_page]
        ).fetchall()
        conn.close()
        self.send_json(200, paged_response([dict(r) for r in rows], total, page, per_page))

    def create_book(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        if not is_nonempty_str(data.get("title")) or not is_nonempty_str(data.get("author")) or not is_nonempty_str(data.get("isbn")):
            self.send_error_json(400, "title, author and isbn are required non-empty strings"); return
        year = data.get("year")
        if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0):
            self.send_error_json(400, "year must be a non-negative integer"); return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO books(title, author, isbn, year) VALUES(?,?,?,?)",
                               (data["title"].strip(), data["author"].strip(), data["isbn"].strip(), year))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            conn.close(); self.send_error_json(409, "isbn already exists"); return
        conn.close()
        self.send_json(201, dict(row))

    def update_book(self, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        if not is_nonempty_str(data.get("title")) or not is_nonempty_str(data.get("author")) or not is_nonempty_str(data.get("isbn")):
            self.send_error_json(400, "title, author and isbn are required non-empty strings"); return
        year = data.get("year")
        if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0):
            self.send_error_json(400, "year must be a non-negative integer"); return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM books WHERE id=?", (int(id_str),)).fetchone():
            conn.close(); self.send_error_json(404, "Book not found"); return
        try:
            conn.execute("UPDATE books SET title=?, author=?, isbn=?, year=? WHERE id=?",
                         (data["title"].strip(), data["author"].strip(), data["isbn"].strip(), year, int(id_str)))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id=?", (int(id_str),)).fetchone()
        except sqlite3.IntegrityError:
            conn.close(); self.send_error_json(409, "isbn already exists"); return
        conn.close()
        self.send_json(200, dict(row))

    # Members
    def list_members(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_paging(query)
        conn = get_db()
        total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        rows = conn.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, (page - 1) * per_page)).fetchall()
        conn.close()
        self.send_json(200, paged_response([dict(r) for r in rows], total, page, per_page))

    def create_member(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        if not is_nonempty_str(data.get("name")) or not valid_email(data.get("email")):
            self.send_error_json(400, "name is required and email must be valid"); return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO members(name, email) VALUES(?,?)", (data["name"].strip(), data["email"].strip()))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            conn.close(); self.send_error_json(409, "email already exists"); return
        conn.close()
        self.send_json(201, dict(row))

    def update_member(self, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        if not is_nonempty_str(data.get("name")) or not valid_email(data.get("email")):
            self.send_error_json(400, "name is required and email must be valid"); return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM members WHERE id=?", (int(id_str),)).fetchone():
            conn.close(); self.send_error_json(404, "Member not found"); return
        try:
            conn.execute("UPDATE members SET name=?, email=? WHERE id=?", (data["name"].strip(), data["email"].strip(), int(id_str)))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id=?", (int(id_str),)).fetchone()
        except sqlite3.IntegrityError:
            conn.close(); self.send_error_json(409, "email already exists"); return
        conn.close()
        self.send_json(200, dict(row))

    # Loans
    def list_loans(self, query: Dict[str, List[str]]) -> None:
        page, per_page = parse_paging(query)
        where, params = "", []
        if "member_id" in query:
            if not query["member_id"][0].isdigit():
                raise ValueError("member_id must be an integer")
            where += " WHERE member_id=?" if not where else " AND member_id=?"
            params.append(int(query["member_id"][0]))
        if "book_id" in query:
            if not query["book_id"][0].isdigit():
                raise ValueError("book_id must be an integer")
            where += " WHERE book_id=?" if not where else " AND book_id=?"
            params.append(int(query["book_id"][0]))
        if "open" in query:
            if query["open"][0].lower() not in ("true", "false"):
                raise ValueError("open must be true or false")
            where += " WHERE returned_date IS NULL" if not where else " AND returned_date IS NULL" if query["open"][0].lower() == "true" else " AND returned_date IS NOT NULL"
        conn = get_db()
        total = conn.execute(f"SELECT COUNT(*) FROM loans {where}", params).fetchone()[0]
        rows = conn.execute(f"SELECT * FROM loans {where} ORDER BY id LIMIT ? OFFSET ?", params + [per_page, (page - 1) * per_page]).fetchall()
        conn.close()
        self.send_json(200, paged_response([dict(r) for r in rows], total, page, per_page))

    def create_loan(self) -> None:
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        book_id, member_id = data.get("book_id"), data.get("member_id")
        if not isinstance(book_id, int) or isinstance(book_id, bool) or not isinstance(member_id, int) or isinstance(member_id, bool):
            self.send_error_json(400, "book_id and member_id must be integers"); return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone():
            conn.close(); self.send_error_json(404, "Book not found"); return
        if not conn.execute("SELECT 1 FROM members WHERE id=?", (member_id,)).fetchone():
            conn.close(); self.send_error_json(404, "Member not found"); return
        if conn.execute("SELECT 1 FROM loans WHERE book_id=? AND returned_date IS NULL", (book_id,)).fetchone():
            conn.close(); self.send_error_json(409, "Book is already on loan"); return
        count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_date IS NULL", (member_id,)).fetchone()[0]
        if count >= MAX_OPEN_LOANS:
            conn.close(); self.send_error_json(403, "Member has reached the limit of 3 open loans"); return
        today = date.today()
        cur = conn.execute("INSERT INTO loans(book_id, member_id, borrowed_date, due_date) VALUES(?,?,?,?)",
                           (book_id, member_id, today.isoformat(), (today + timedelta(days=DUE_DAYS)).isoformat()))
        conn.commit()
        row = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
        conn.close()
        self.send_json(201, dict(row))

    def return_loan(self, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        conn = get_db()
        row = conn.execute("SELECT * FROM loans WHERE id=?", (int(id_str),)).fetchone()
        if not row:
            conn.close(); self.send_error_json(404, "Loan not found"); return
        if row["returned_date"]:
            conn.close(); self.send_error_json(409, "Loan already returned"); return
        conn.execute("UPDATE loans SET returned_date=? WHERE id=?", (date.today().isoformat(), int(id_str)))
        conn.commit()
        row = conn.execute("SELECT * FROM loans WHERE id=?", (int(id_str),)).fetchone()
        conn.close()
        self.send_json(200, dict(row))

    def update_loan(self, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        data, err = self.read_json()
        if err:
            self.send_error_json(400, err); return
        due = data.get("due_date")
        if not isinstance(due, str):
            self.send_error_json(400, "due_date must be an ISO date string"); return
        try:
            date.fromisoformat(due)
        except ValueError:
            self.send_error_json(400, "due_date must be an ISO date string"); return
        conn = get_db()
        if not conn.execute("SELECT 1 FROM loans WHERE id=?", (int(id_str),)).fetchone():
            conn.close(); self.send_error_json(404, "Loan not found"); return
        conn.execute("UPDATE loans SET due_date=? WHERE id=?", (due, int(id_str)))
        conn.commit()
        row = conn.execute("SELECT * FROM loans WHERE id=?", (int(id_str),)).fetchone()
        conn.close()
        self.send_json(200, dict(row))

    def get_one(self, table: str, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        conn = get_db()
        row = conn.execute(f"SELECT * FROM {table} WHERE id=?", (int(id_str),)).fetchone()
        conn.close()
        if not row:
            self.send_error_json(404, f"{table[:-1].capitalize()} not found"); return
        self.send_json(200, dict(row))

    def delete_row(self, table: str, id_str: str) -> None:
        if not id_str.isdigit():
            self.send_error_json(400, "Invalid id"); return
        conn = get_db()
        if not conn.execute(f"SELECT 1 FROM {table} WHERE id=?", (int(id_str),)).fetchone():
            conn.close(); self.send_error_json(404, "Not found"); return
        try:
            conn.execute(f"DELETE FROM {table} WHERE id=?", (int(id_str),))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close(); self.send_error_json(409, "Record is referenced by loans"); return
        conn.close()
        self.send_response(204)
        self.end_headers()


def create_server(port: int = 0) -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def request(method: str, url: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return e.code, json.loads(body) if body else None


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global DB_PATH
        DB_PATH = "test_library.db"
        import os
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
        cls.server = create_server(0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_books_crud_paging_search(self) -> None:
        status, book = request("POST", f"{self.base}/books", {"title": "Python", "author": "Alice", "isbn": "111", "year": 2020})
        self.assertEqual(status, 201)
        bid = book["id"]
        status, got = request("GET", f"{self.base}/books/{bid}")
        self.assertEqual((status, got["title"]), (200, "Python"))
        status, page = request("GET", f"{self.base}/books?page=1&per_page=1")
        self.assertEqual((status, page["total"], len(page["data"])), (200, 1, 1))
        status, found = request("GET", f"{self.base}/books?q=Alice")
        self.assertEqual(found["total"], 1)
        status, _ = request("GET", f"{self.base}/books?page=0")
        self.assertEqual(status, 400)
        status, _ = request("POST", f"{self.base}/books", {"title": "", "author": "X", "isbn": "222"})
        self.assertEqual(status, 400)
        status, updated = request("PUT", f"{self.base}/books/{bid}", {"title": "Python 2", "author": "Alice", "isbn": "111", "year": 2021})
        self.assertEqual((status, updated["title"]), (200, "Python 2"))
        status, _ = request("PUT", f"{self.base}/books/99999", {"title": "X", "author": "Y", "isbn": "999"})
        self.assertEqual(status, 404)
        status, _ = request("DELETE", f"{self.base}/books/{bid}")
        self.assertEqual(status, 204)
        status, _ = request("GET", f"{self.base}/books/{bid}")
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, member = request("POST", f"{self.base}/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        mid = member["id"]
        status, _ = request("POST", f"{self.base}/members", {"name": "Bad", "email": "bad"})
        self.assertEqual(status, 400)
        status, page = request("GET", f"{self.base}/members?page=1&per_page=10")
        self.assertEqual(status, 200)
        status, got = request("GET", f"{self.base}/members/{mid}")
        self.assertEqual((status, got["name"]), (200, "Bob"))
        status, updated = request("PUT", f"{self.base}/members/{mid}", {"name": "Bobby", "email": "bobby@example.com"})
        self.assertEqual((status, updated["name"]), (200, "Bobby"))
        status, _ = request("DELETE", f"{self.base}/members/{mid}")
        self.assertEqual(status, 204)

    def test_loans_borrow_return_limit(self) -> None:
        _, book = request("POST", f"{self.base}/books", {"title": "Loan Book", "author": "Carol", "isbn": "L1"})
        _, member = request("POST", f"{self.base}/members", {"name": "Dan", "email": "dan@example.com"})
        status, loan = request("POST", f"{self.base}/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertIn("due_date", loan)
        lid = loan["id"]
        status, _ = request("POST", f"{self.base}/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, _ = request("POST", f"{self.base}/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, page = request("GET", f"{self.base}/loans?member_id={member['id']}&open=true")
        self.assertEqual((status, page["total"]), (200, 1))
        status, got = request("GET", f"{self.base}/loans/{lid}")
        self.assertEqual(status, 200)
        status, updated = request("PUT", f"{self.base}/loans/{lid}", {"due_date": "2030-01-01"})
        self.assertEqual((status, updated["due_date"]), (200, "2030-01-01"))
        status, returned = request("POST", f"{self.base}/loans/{lid}/return")
        self.assertEqual((status, returned["returned_date"] is not None), (200, True))
        status, _ = request("POST", f"{self.base}/loans/{lid}/return")
        self.assertEqual(status, 409)
        status, _ = request("DELETE", f"{self.base}/loans/{lid}")
        self.assertEqual(status, 204)

    def test_loan_limit_three(self) -> None:
        _, member = request("POST", f"{self.base}/members", {"name": "Eve", "email": "eve@example.com"})
        ids = []
        for i in range(4):
            _, b = request("POST", f"{self.base}/books", {"title": f"B{i}", "author": "A", "isbn": f"X{i}"})
            ids.append(b["id"])
        for bid in ids[:3]:
            status, _ = request("POST", f"{self.base}/loans", {"book_id": bid, "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, _ = request("POST", f"{self.base}/loans", {"book_id": ids[3], "member_id": member["id"]})
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
