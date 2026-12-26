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


DB_PATH: str = ":memory:"
DB_LOCK: threading.Lock = threading.Lock()
DB: Optional[sqlite3.Connection] = None


def init_db() -> None:
    global DB
    DB = sqlite3.connect(DB_PATH, check_same_thread=False)
    DB.row_factory = sqlite3.Row
    with DB_LOCK:
        DB.execute(
            "CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT, year INTEGER, genre TEXT)"
        )
        DB.execute(
            "CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, phone TEXT)"
        )
        DB.execute(
            "CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, member_id INTEGER NOT NULL, borrowed_date TEXT NOT NULL, due_date TEXT NOT NULL, returned_date TEXT)"
        )
        DB.commit()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def is_valid_email(value: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page: int = int(query.get("page", ["1"])[0])
        limit: int = int(query.get("limit", ["20"])[0])
    except ValueError:
        raise ValueError("page and limit must be integers")
    if page < 1 or limit < 1 or limit > 100:
        raise ValueError("page must be >= 1 and limit must be between 1 and 100")
    return page, limit


def validate_book(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    title: Any = data.get("title")
    author: Any = data.get("author")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title is required and must be a non-empty string")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("author is required and must be a non-empty string")
    isbn: Any = data.get("isbn")
    if isbn is not None and not isinstance(isbn, str):
        raise ValueError("isbn must be a string")
    year: Any = data.get("year")
    if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0 or year > 9999):
        raise ValueError("year must be an integer between 0 and 9999")
    genre: Any = data.get("genre")
    if genre is not None and not isinstance(genre, str):
        raise ValueError("genre must be a string")
    return {"title": title.strip(), "author": author.strip(), "isbn": isbn, "year": year, "genre": genre}


def validate_member(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    name: Any = data.get("name")
    email: Any = data.get("email")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name is required and must be a non-empty string")
    if not isinstance(email, str) or not is_valid_email(email):
        raise ValueError("email is required and must be a valid email address")
    phone: Any = data.get("phone")
    if phone is not None and not isinstance(phone, str):
        raise ValueError("phone must be a string")
    return {"name": name.strip(), "email": email.strip(), "phone": phone}


def validate_loan(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    book_id: Any = data.get("book_id")
    member_id: Any = data.get("member_id")
    if not isinstance(book_id, int) or isinstance(book_id, bool) or book_id < 1:
        raise ValueError("book_id is required and must be a positive integer")
    if not isinstance(member_id, int) or isinstance(member_id, bool) or member_id < 1:
        raise ValueError("member_id is required and must be a positive integer")
    loan_days: Any = data.get("loan_days", 14)
    if not isinstance(loan_days, int) or isinstance(loan_days, bool) or loan_days < 1 or loan_days > 365:
        raise ValueError("loan_days must be an integer between 1 and 365")
    return {"book_id": book_id, "member_id": member_id, "loan_days": loan_days}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def send_json(self, status: int, payload: Any) -> None:
        body: bytes = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status: int, message: str) -> None:
        self.send_json(status, {"error": message})

    def read_json(self) -> Dict[str, Any]:
        length: int = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            raise ValueError("Request body is required")
        raw: bytes = self.rfile.read(length)
        try:
            data: Any = json.loads(raw.decode())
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
        parsed: urlparse = urlparse(self.path)
        parts: List[str] = [p for p in parsed.path.split("/") if p]
        query: Dict[str, List[str]] = parse_qs(parsed.query)
        if parts == ["books"]:
            page, limit = parse_pagination(query)
            q: str = query.get("q", [""])[0].strip()
            title_q: str = query.get("title", [""])[0].strip()
            author_q: str = query.get("author", [""])[0].strip()
            conditions: List[str] = []
            params: List[Any] = []
            if q:
                conditions.append("(title LIKE ? OR author LIKE ?)")
                params.extend([f"%{q}%", f"%{q}%"])
            if title_q:
                conditions.append("title LIKE ?")
                params.append(f"%{title_q}%")
            if author_q:
                conditions.append("author LIKE ?")
                params.append(f"%{author_q}%")
            where: str = (" WHERE " + " AND ".join(conditions)) if conditions else ""
            with DB_LOCK:
                total: int = DB.execute(f"SELECT COUNT(*) FROM books{where}", params).fetchone()[0]
                rows: List[sqlite3.Row] = DB.execute(
                    f"SELECT * FROM books{where} ORDER BY id LIMIT ? OFFSET ?", params + [limit, (page - 1) * limit]
                ).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        if len(parts) == 2 and parts[0] == "books":
            try:
                book_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid book id"); return
            with DB_LOCK:
                row: Optional[sqlite3.Row] = DB.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not row:
                self.send_error_json(404, "Book not found"); return
            self.send_json(200, row_to_dict(row)); return
        if parts == ["members"]:
            page, limit = parse_pagination(query)
            q: str = query.get("q", [""])[0].strip()
            where: str = " WHERE (name LIKE ? OR email LIKE ?)" if q else ""
            params: List[Any] = [f"%{q}%", f"%{q}%"] if q else []
            with DB_LOCK:
                total: int = DB.execute(f"SELECT COUNT(*) FROM members{where}", params).fetchone()[0]
                rows: List[sqlite3.Row] = DB.execute(
                    f"SELECT * FROM members{where} ORDER BY id LIMIT ? OFFSET ?", params + [limit, (page - 1) * limit]
                ).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        if len(parts) == 2 and parts[0] == "members":
            try:
                member_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid member id"); return
            with DB_LOCK:
                row: Optional[sqlite3.Row] = DB.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if not row:
                self.send_error_json(404, "Member not found"); return
            self.send_json(200, row_to_dict(row)); return
        if parts == ["loans"]:
            page, limit = parse_pagination(query)
            status: str = query.get("status", [""])[0].strip()
            where: str = ""
            params: List[Any] = []
            if status == "open":
                where = " WHERE returned_date IS NULL"
            elif status == "returned":
                where = " WHERE returned_date IS NOT NULL"
            elif status:
                self.send_error_json(400, "status must be 'open' or 'returned'"); return
            with DB_LOCK:
                total: int = DB.execute(f"SELECT COUNT(*) FROM loans{where}").fetchone()[0]
                rows: List[sqlite3.Row] = DB.execute(
                    f"SELECT * FROM loans{where} ORDER BY id LIMIT ? OFFSET ?", [limit, (page - 1) * limit]
                ).fetchall()
            self.send_json(200, {"items": [row_to_dict(r) for r in rows], "page": page, "limit": limit, "total": total})
            return
        if len(parts) == 2 and parts[0] == "loans":
            try:
                loan_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id"); return
            with DB_LOCK:
                row: Optional[sqlite3.Row] = DB.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not row:
                self.send_error_json(404, "Loan not found"); return
            self.send_json(200, row_to_dict(row)); return
        self.send_error_json(404, "Not found")

    def handle_post(self) -> None:
        parsed: urlparse = urlparse(self.path)
        parts: List[str] = [p for p in parsed.path.split("/") if p]
        if parts == ["books"]:
            data: Dict[str, Any] = validate_book(self.read_json())
            with DB_LOCK:
                cur: sqlite3.Cursor = DB.execute(
                    "INSERT INTO books (title, author, isbn, year, genre) VALUES (?, ?, ?, ?, ?)",
                    (data["title"], data["author"], data["isbn"], data["year"], data["genre"]),
                )
                DB.commit()
                row: sqlite3.Row = DB.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row)); return
        if parts == ["members"]:
            data: Dict[str, Any] = validate_member(self.read_json())
            try:
                with DB_LOCK:
                    cur: sqlite3.Cursor = DB.execute(
                        "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
                        (data["name"], data["email"], data["phone"]),
                    )
                    DB.commit()
                    row: sqlite3.Row = DB.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Email already exists"); return
            self.send_json(201, row_to_dict(row)); return
        if parts == ["loans"]:
            data: Dict[str, Any] = validate_loan(self.read_json())
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (data["book_id"],)).fetchone():
                    self.send_error_json(404, "Book not found"); return
                if not DB.execute("SELECT 1 FROM members WHERE id = ?", (data["member_id"],)).fetchone():
                    self.send_error_json(404, "Member not found"); return
                if DB.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_date IS NULL", (data["member_id"],)).fetchone()[0] >= 3:
                    self.send_error_json(409, "Member already has 3 open loans"); return
                if DB.execute("SELECT 1 FROM loans WHERE book_id = ? AND returned_date IS NULL", (data["book_id"],)).fetchone():
                    self.send_error_json(409, "Book is already borrowed"); return
                borrowed: str = date.today().isoformat()
                due: str = (date.today() + timedelta(days=data["loan_days"])).isoformat()
                cur: sqlite3.Cursor = DB.execute(
                    "INSERT INTO loans (book_id, member_id, borrowed_date, due_date, returned_date) VALUES (?, ?, ?, ?, NULL)",
                    (data["book_id"], data["member_id"], borrowed, due),
                )
                DB.commit()
                row: sqlite3.Row = DB.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row)); return
        if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            try:
                loan_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id"); return
            with DB_LOCK:
                row: Optional[sqlite3.Row] = DB.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if not row:
                    self.send_error_json(404, "Loan not found"); return
                if row["returned_date"] is not None:
                    self.send_error_json(409, "Loan already returned"); return
                DB.execute("UPDATE loans SET returned_date = ? WHERE id = ?", (date.today().isoformat(), loan_id))
                DB.commit()
                updated: sqlite3.Row = DB.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self.send_json(200, row_to_dict(updated)); return
        self.send_error_json(404, "Not found")

    def handle_put(self) -> None:
        parsed: urlparse = urlparse(self.path)
        parts: List[str] = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            try:
                book_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid book id"); return
            data: Dict[str, Any] = validate_book(self.read_json())
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
                    self.send_error_json(404, "Book not found"); return
                DB.execute(
                    "UPDATE books SET title = ?, author = ?, isbn = ?, year = ?, genre = ? WHERE id = ?",
                    (data["title"], data["author"], data["isbn"], data["year"], data["genre"], book_id),
                )
                DB.commit()
                row: sqlite3.Row = DB.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        if len(parts) == 2 and parts[0] == "members":
            try:
                member_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid member id"); return
            data: Dict[str, Any] = validate_member(self.read_json())
            try:
                with DB_LOCK:
                    if not DB.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone():
                        self.send_error_json(404, "Member not found"); return
                    DB.execute(
                        "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
                        (data["name"], data["email"], data["phone"], member_id),
                    )
                    DB.commit()
                    row: sqlite3.Row = DB.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            except sqlite3.IntegrityError:
                self.send_error_json(409, "Email already exists"); return
            self.send_json(200, row_to_dict(row)); return
        if len(parts) == 2 and parts[0] == "loans":
            try:
                loan_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id"); return
            data: Dict[str, Any] = self.read_json()
            if "returned_date" not in data:
                self.send_error_json(400, "returned_date is required"); return
            returned: Any = data["returned_date"]
            if returned is not None and not isinstance(returned, str):
                self.send_error_json(400, "returned_date must be a string or null"); return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM loans WHERE id = ?", (loan_id,)).fetchone():
                    self.send_error_json(404, "Loan not found"); return
                DB.execute("UPDATE loans SET returned_date = ? WHERE id = ?", (returned, loan_id))
                DB.commit()
                row: sqlite3.Row = DB.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        self.send_error_json(404, "Not found")

    def handle_delete(self) -> None:
        parsed: urlparse = urlparse(self.path)
        parts: List[str] = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[0] == "books":
            try:
                book_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid book id"); return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
                    self.send_error_json(404, "Book not found"); return
                DB.execute("DELETE FROM books WHERE id = ?", (book_id,))
                DB.commit()
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if len(parts) == 2 and parts[0] == "members":
            try:
                member_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid member id"); return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone():
                    self.send_error_json(404, "Member not found"); return
                DB.execute("DELETE FROM members WHERE id = ?", (member_id,))
                DB.commit()
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if len(parts) == 2 and parts[0] == "loans":
            try:
                loan_id: int = int(parts[1])
            except ValueError:
                self.send_error_json(400, "Invalid loan id"); return
            with DB_LOCK:
                if not DB.execute("SELECT 1 FROM loans WHERE id = ?", (loan_id,)).fetchone():
                    self.send_error_json(404, "Loan not found"); return
                DB.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
                DB.commit()
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_error_json(404, "Not found")


def create_server() -> ThreadingHTTPServer:
    import socket
    sock: socket.socket = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port: int = sock.getsockname()[1]
    sock.close()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


class ApiTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str

    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.server = create_server()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        data: Optional[bytes] = json.dumps(payload).encode() if payload is not None else None
        req: urllib.request.Request = urllib.request.Request(
            self.base + path, data=data, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req) as resp:
                body: bytes = resp.read()
                return resp.status, json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            body: bytes = e.read()
            return e.code, json.loads(body) if body else None

    def test_books_crud_search_paging(self) -> None:
        status, book = self.request("POST", "/books", {"title": "Python Basics", "author": "Alice", "year": 2020})
        self.assertEqual(status, 201)
        self.assertEqual(book["title"], "Python Basics")
        status, data = self.request("GET", "/books?q=Python")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["total"], 1)
        status, data = self.request("GET", "/books?author=Alice&limit=1&page=1")
        self.assertEqual(status, 200)
        self.assertEqual(data["limit"], 1)
        status, got = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["id"], book["id"])
        status, updated = self.request("PUT", f"/books/{book['id']}", {"title": "Python Advanced", "author": "Alice", "year": 2021})
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Python Advanced")
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/books/{book['id']}")
        self.assertEqual(status, 404)

    def test_book_validation(self) -> None:
        status, err = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", err)
        status, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)

    def test_members_crud(self) -> None:
        status, member = self.request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        self.assertEqual(status, 201)
        status, _ = self.request("POST", "/members", {"name": "Bob2", "email": "bob@example.com"})
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/members", {"name": "Bad", "email": "invalid"})
        self.assertEqual(status, 400)
        status, got = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", "/members?q=Bob")
        self.assertEqual(status, 200)
        status, updated = self.request("PUT", f"/members/{member['id']}", {"name": "Bob Updated", "email": "bob@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(updated["name"], "Bob Updated")
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_loans_borrow_return_limit(self) -> None:
        _, member = self.request("POST", "/members", {"name": "Carol", "email": "carol@example.com"})
        books: List[Dict[str, Any]] = []
        for i in range(4):
            _, b = self.request("POST", "/books", {"title": f"Loan Book {i}", "author": "Author"})
            books.append(b)
        loans: List[Dict[str, Any]] = []
        for b in books[:3]:
            status, loan = self.request("POST", "/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
            self.assertIn("due_date", loan)
            loans.append(loan)
        status, _ = self.request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/loans", {"book_id": 99999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self.request("POST", "/loans", {"book_id": "bad", "member_id": member["id"]})
        self.assertEqual(status, 400)
        status, got = self.request("GET", f"/loans/{loans[0]['id']}")
        self.assertEqual(status, 200)
        status, data = self.request("GET", "/loans?status=open")
        self.assertEqual(status, 200)
        status, returned = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned["returned_date"])
        status, _ = self.request("POST", f"/loans/{loans[0]['id']}/return")
        self.assertEqual(status, 409)
        status, updated = self.request("PUT", f"/loans/{loans[1]['id']}", {"returned_date": None})
        self.assertEqual(status, 200)
        status, _ = self.request("DELETE", f"/loans/{loans[2]['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/loans/{loans[2]['id']}")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
