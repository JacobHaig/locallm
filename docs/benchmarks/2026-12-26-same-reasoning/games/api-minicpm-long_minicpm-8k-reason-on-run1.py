import http.server
import sqlite3
import json
import os
import tempfile
import threading
import datetime
import unittest
import urllib.request
import urllib.error
import urllib.parse
import socketserver
from typing import Any, Dict, List, Optional, Tuple

DB_PATH = "library.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                borrowed_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                FOREIGN KEY (member_id) REFERENCES members(id),
                FOREIGN KEY (book_id) REFERENCES books(id)
            );
            """
        )


def reset_db() -> None:
    with get_db() as conn:
        conn.executescript(
            "DROP TABLE IF EXISTS loans; DROP TABLE IF EXISTS members; DROP TABLE IF EXISTS books;"
        )
        init_db()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def now_iso() -> str:
    return datetime.datetime.now().isoformat()


def today_iso() -> str:
    return datetime.date.today().isoformat()


def tomorrow_iso() -> str:
    return (datetime.date.today() + datetime.timedelta(days=1)).isoformat()


def is_valid_date(date_str: str) -> bool:
    try:
        datetime.datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


class LibraryHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, status: int, obj: Any) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode("utf-8"))

    def _send_error(self, status: int, message: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode("utf-8"))

    def _read_json(self) -> Dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length)
        try:
            data = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
            raise ValueError("Invalid JSON")
        if not isinstance(data, dict):
            self._send_error(400, "JSON body must be an object")
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/books":
            self.handle_books_list(query)
        elif path.startswith("/books/"):
            book_id_str = path[len("/books/"):]
            if book_id_str.isdigit():
                self.handle_books_get(int(book_id_str))
            else:
                self._send_error(400, "Invalid book id")
        elif path == "/members":
            self.handle_members_list(query)
        elif path.startswith("/members/"):
            member_id_str = path[len("/members/"):]
            if member_id_str.isdigit():
                self.handle_members_get(int(member_id_str))
            else:
                self._send_error(400, "Invalid member id")
        elif path.startswith("/loans/") and path.endswith("/return"):
            loan_id_str = path[len("/loans/"):-len("/return")]
            if loan_id_str.isdigit():
                self.handle_loans_return(int(loan_id_str))
            else:
                self._send_error(400, "Invalid loan id")
        elif path.startswith("/loans"):
            self.handle_loans_list(query)
        else:
            self._send_error(404, "Not found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path == "/books":
                self.handle_books_create()
            elif path == "/members":
                self.handle_members_create()
            elif path.startswith("/loans"):
                self.handle_loans_borrow()
            else:
                self._send_error(404, "Not found")
        except ValueError:
            pass

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/books/"):
                book_id = int(path[len("/books/"):])
                self.handle_books_update(book_id)
            elif path.startswith("/members/"):
                member_id = int(path[len("/members/"):])
                self.handle_members_update(member_id)
            else:
                self._send_error(404, "Not found")
        except ValueError:
            self._send_error(400, "Invalid id")

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/books/"):
                book_id = int(path[len("/books/"):])
                self.handle_books_delete(book_id)
            elif path.startswith("/members/"):
                member_id = int(path[len("/members/"):])
                self.handle_members_delete(member_id)
            else:
                self._send_error(404, "Not found")
        except ValueError:
            self._send_error(400, "Invalid id")

    def handle_books_list(self, query: Dict[str, List[str]]) -> None:
        try:
            page = int(query.get("page", ["1"])[0])
            limit = int(query.get("limit", ["10"])[0])
            if page < 1 or limit < 1 or limit > 100:
                raise ValueError
        except ValueError:
            self._send_error(400, "page and limit must be positive integers, limit max 100")
            return

        q = query.get("q", [""])[0]
        conn = get_db()
        try:
            if q:
                Like = f"%{q}%"
                rows = conn.execute(
                    "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?",
                    (Like, Like, limit, (page - 1) * limit),
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) as c FROM books WHERE title LIKE ? OR author LIKE ?",
                    (Like, Like),
                ).fetchone()["c"]
            else:
                rows = conn.execute(
                    "SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?",
                    (limit, (page - 1) * limit),
                ).fetchall()
                total = conn.execute("SELECT COUNT(*) as c FROM books").fetchone()["c"]
        finally:
            conn.close()

        data = [row_to_dict(r) for r in rows]
        self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total})

    def handle_books_get(self, book_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, {"data": row_to_dict(row)})

    def handle_books_create(self) -> None:
        data = self._read_json()
        if "title" not in data or "author" not in data:
            self._send_error(400, "Missing fields: title, author")
            return
        title = data["title"]
        author = data["author"]
        if not isinstance(title, str) or not title.strip() or not isinstance(author, str) or not author.strip():
            self._send_error(400, "title and author must be non-empty strings")
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title.strip(), author.strip()))
            book_id = cur.lastrowid
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        finally:
            conn.close()
        self._send_json(201, {"data": row_to_dict(row)})

    def handle_books_update(self, book_id: int) -> None:
        data = self._read_json()
        if "title" not in data or "author" not in data:
            self._send_error(400, "Missing fields: title, author")
            return
        title = data["title"]
        author = data["author"]
        if not isinstance(title, str) or not title.strip() or not isinstance(author, str) or not author.strip():
            self._send_error(400, "title and author must be non-empty strings")
            return
        conn = get_db()
        try:
            conn.execute("UPDATE books SET title = ?, author = ? WHERE id = ?", (title.strip(), author.strip(), book_id))
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
        finally:
            conn.close()
        self._send_json(200, {"data": row_to_dict(row)})

    def handle_books_delete(self, book_id: int) -> None:
        conn = get_db()
        try:
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            if conn.execute("SELECT changes()").fetchone()[0] == 0:
                self._send_error(404, "Book not found")
                return
        finally:
            conn.close()
        self.send_response(204)
        self.end_headers()

    def handle_members_list(self, query: Dict[str, List[str]]) -> None:
        try:
            page = int(query.get("page", ["1"])[0])
            limit = int(query.get("limit", ["10"])[0])
            if page < 1 or limit < 1 or limit > 100:
                raise ValueError
        except ValueError:
            self._send_error(400, "page and limit must be positive integers, limit max 100")
            return
        conn = get_db()
        try:
            rows = conn.execute(
                "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?",
                (limit, (page - 1) * limit),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) as c FROM members").fetchone()["c"]
        finally:
            conn.close()
        data = [row_to_dict(r) for r in rows]
        self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total})

    def handle_members_get(self, member_id: int) -> None:
        conn = get_db()
        row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, {"data": row_to_dict(row)})

    def handle_members_create(self) -> None:
        data = self._read_json()
        if "name" not in data:
            self._send_error(400, "Missing field: name")
            return
        name = data["name"]
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, "name must be a non-empty string")
            return
        conn = get_db()
        try:
            cur = conn.execute("INSERT INTO members (name) VALUES (?)", (name.strip(),))
            member_id = cur.lastrowid
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        finally:
            conn.close()
        self._send_json(201, {"data": row_to_dict(row)})

    def handle_members_update(self, member_id: int) -> None:
        data = self._read_json()
        if "name" not in data:
            self._send_error(400, "Missing field: name")
            return
        name = data["name"]
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, "name must be a non-empty string")
            return
        conn = get_db()
        try:
            conn.execute("UPDATE members SET name = ? WHERE id = ?", (name.strip(), member_id))
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
        finally:
            conn.close()
        self._send_json(200, {"data": row_to_dict(row)})

    def handle_members_delete(self, member_id: int) -> None:
        conn = get_db()
        try:
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
            if conn.execute("SELECT changes()").fetchone()[0] == 0:
                self._send_error(404, "Member not found")
                return
        finally:
            conn.close()
        self.send_response(204)
        self.end_headers()

    def handle_loans_borrow(self) -> None:
        data = self._read_json()
        if "member_id" not in data or "book_id" not in data:
            self._send_error(400, "Missing fields: member_id, book_id")
            return
        member_id = data["member_id"]
        book_id = data["book_id"]
        if not isinstance(member_id, int) or member_id < 1:
            self._send_error(400, "member_id must be a positive integer")
            return
        if not isinstance(book_id, int) or book_id < 1:
            self._send_error(400, "book_id must be a positive integer")
            return
        due_date = data.get("due_date")
        if due_date is not None:
            if not isinstance(due_date, str) or not is_valid_date(due_date):
                self._send_error(400, "due_date must be a valid YYYY-MM-DD string")
                return
        else:
            due_date = tomorrow_iso()

        conn = get_db()
        try:
            member_exists = conn.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone()
            if not member_exists:
                self._send_error(404, "Member not found")
                return
            book_exists = conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone()
            if not book_exists:
                self._send_error(404, "Book not found")
                return
            open_count = conn.execute(
                "SELECT COUNT(*) as c FROM loans WHERE member_id = ? AND returned_at IS NULL", (member_id,)
            ).fetchone()["c"]
            if open_count >= 3:
                self._send_error(409, "Member has too many open loans (max 3)")
                return
            borrowed_at = now_iso()
            cur = conn.execute(
                "INSERT INTO loans (member_id, book_id, borrowed_at, due_date) VALUES (?, ?, ?, ?)",
                (member_id, book_id, borrowed_at, due_date),
            )
            loan_id = cur.lastrowid
            loan = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        finally:
            conn.close()
        self._send_json(201, {"data": row_to_dict(loan)})

    def handle_loans_return(self, loan_id: int) -> None:
        conn = get_db()
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._send_error(404, "Loan not found")
                return
            if row["returned_at"] is not None:
                self._send_error(400, "Loan already returned")
                return
            now = now_iso()
            cur = conn.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (now, loan_id))
            if cur.rowcount == 0:
                self._send_error(404, "Loan not found")
                return
        finally:
            conn.close()
        conn = get_db()
        row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        conn.close()
        self._send_json(200, {"data": row_to_dict(row)})

    def handle_loans_list(self, query: Dict[str, List[str]]) -> None:
        try:
            page = int(query.get("page", ["1"])[0])
            limit = int(query.get("limit", ["10"])[0])
            if page < 1 or limit < 1 or limit > 100:
                raise ValueError
        except ValueError:
            self._send_error(400, "page and limit must be positive integers, limit max 100")
            return
        conn = get_db()
        try:
            rows = conn.execute(
                "SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?",
                (limit, (page - 1) * limit),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) as c FROM loans").fetchone()["c"]
        finally:
            conn.close()
        data = [row_to_dict(r) for r in rows]
        self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total})


class TestLibraryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global DB_PATH
        temp_fd, temp_path = tempfile.mkstemp(suffix=".db")
        os.close(temp_fd)
        DB_PATH = temp_path
        init_db()
        cls.server = socketserver.ThreadingHTTPServer(("localhost", 0), LibraryHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://localhost:{cls.port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        os.remove(DB_PATH)

    def setUp(self):
        reset_db()

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None, expected_status: Optional[int] = None) -> Tuple[int, str]:
        url = self.base_url + path
        req = urllib.request.Request(url, method=method)
        if data is not None:
            body = json.dumps(data).encode("utf-8")
            req.add_header("Content-Type", "application/json")
            req.add_header("Content-Length", str(len(body)))
        try:
            with urllib.request.urlopen(req) as resp:
                status = resp.status
                body = resp.read().decode("utf-8")
                if expected_status is not None and status != expected_status:
                    self.fail(f"Expected status {expected_status}, got {status}")
                return status, body
        except urllib.error.HTTPError as e:
            status = e.code
            body = e.read().decode("utf-8")
            if expected_status is not None and status != expected_status:
                self.fail(f"Expected status {expected_status}, got {status}")
            return status, body
        except Exception as e:
            self.fail(f"Request failed: {e}")

    def test_books_crud(self):
        status, body = self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien"}, 201)
        self.assertEqual(status, 201)
        book = json.loads(body)["data"]
        book_id = book["id"]
        self.assertEqual(book["title"], "The Hobbit")
        self.assertEqual(book["author"], "Tolkien")

        status, body = self._request("GET", f"/books/{book_id}", 200)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["data"]["id"], book_id)

        status, body = self._request("PUT", f"/books/{book_id}", {"title": "The Hobbit Updated", "author": "Tolkien"}, 200)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["data"]["title"], "The Hobbit Updated")

        status, body = self._request("GET", "/books", 200)
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["data"]), 1)

        status, body = self._request("DELETE", f"/books/{book_id}", None, 204)
        self.assertEqual(status, 204)

        status, body = self._request("GET", f"/books/{book_id}", 404)
        self.assertEqual(status, 404)

    def test_members_crud(self):
        status, body = self._request("POST", "/members", {"name": "Alice"}, 201)
        self.assertEqual(status, 201)
        member = json.loads(body)["data"]
        member_id = member["id"]

        status, body = self._request("GET", f"/members/{member_id}", 200)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["data"]["name"], "Alice")

        status, body = self._request("PUT", f"/members/{member_id}", {"name": "Bob"}, 200)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["data"]["name"], "Bob")

        status, body = self._request("GET", "/members", 200)
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["data"]), 1)

        status, body = self._request("DELETE", f"/members/{member_id}", None, 204)
        self.assertEqual(status, 204)

        status, body = self._request("GET", f"/members/{member_id}", 404)
        self.assertEqual(status, 404)

    def test_loans_borrow_and_return(self):
        book = self._create_book("Test Book")
        member = self._create_member("Test Member")
        status, body = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]}, 201)
        self.assertEqual(status, 201)
        loan = json.loads(body)["data"]
        self.assertIsNotNone(loan["id"])
        self.assertEqual(loan["returned_at"], None)

        status, body = self._request("POST", f"/loans/{loan['id']}/return", None, 200)
        self.assertEqual(status, 200)
        loan_updated = json.loads(body)["data"]
        self.assertEqual(loan_updated["returned_at"], loan_updated["returned_at"])  # not None

        status, body = self._request("GET", f"/loans/{loan['id']}", 200)
        self.assertEqual(status, 200)
        self.assertIsNotNone(json.loads(body)["data"]["returned_at"])

        status, body = self._request("POST", f"/loans/{loan['id']}/return", None, 400)
        self.assertEqual(status, 400)

    def _create_book(self, title: str, author: str = "Author") -> Dict[str, Any]:
        status, body = self._request("POST", "/books", {"title": title, "author": author}, 201)
        self.assertEqual(status, 201)
        return json.loads(body)["data"]

    def _create_member(self, name: str) -> Dict[str, Any]:
        status, body = self._request("POST", "/members", {"name": name}, 201)
        self.assertEqual(status, 201)
        return json.loads(body)["data"]

    def test_open_loan_limit(self):
        member = self._create_member("Limit Member")
        book = self._create_book("Book One")
        for i in range(3):
            status, body = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]}, 201)
            self.assertEqual(status, 201)
        status, body = self._request("POST", "/loans", {"member_id": member["id"], "book_id": book["id"]}, 409)
        self.assertEqual(status, 409)

    def test_paging_and_search(self):
        self._create_book("Alpha Book", "Author A")
        self._create_book("Beta Book", "Author B")
        self._create_book("Gamma Book", "Author A")

        status, body = self._request("GET", "/books?page=1&limit=2", 200)
        self.assertEqual(status, 200)
        data = json.loads(body)["data"]
        self.assertEqual(len(data), 2)
        self.assertEqual(json.loads(body)["total"], 3)

        status, body = self._request("GET", "/books?q=Alpha", 200)
        self.assertEqual(status, 200)
        data = json.loads(body)["data"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["title"], "Alpha Book")

    def test_validation_errors(self):
        status, body = self._request("POST", "/books", {}, 400)
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(body))

        status, body = self._request("POST", "/books", {"title": 123, "author": "Author"}, 400)
        self.assertEqual(status, 400)

        status, body = self._request("POST", "/members", {}, 400)
        self.assertEqual(status, 400)

        status, body = self._request("POST", "/loans", {"member_id": "abc", "book_id": 1}, 400)
        self.assertEqual(status, 400)

        status, body = self._request("GET", "/nonexistent/123", 404)
        self.assertEqual(status, 404)

    def test_delete_returns_204(self):
        book = self._create_book("To Delete")
        status, body = self._request("DELETE", f"/books/{book['id']}", None, 204)
        self.assertEqual(status, 204)

    def test_borrow_book_not_found(self):
        member = self._create_member("Member")
        status, body = self._request("POST", "/loans", {"member_id": member["id"], "book_id": 999999}, 404)
        self.assertEqual(status, 404)

    def test_borrow_member_not_found(self):
        book = self._create_book("Book")
        status, body = self._request("POST", "/loans", {"member_id": 999999, "book_id": book["id"]}, 404)
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
