import json
import sqlite3
import threading
import unittest
import tempfile
import os
import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import urllib.request
import urllib.error

DB_PATH = "library.db"

def init_db(path: str) -> None:
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_at TEXT NULL,
            FOREIGN KEY (member_id) REFERENCES members(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        );
    """)
    conn.commit()
    conn.close()

class LibraryHandler(BaseHTTPRequestHandler):
    db_path = DB_PATH

    def _get_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _send_json(self, status: int, data: Any) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_json(self) -> Optional[Dict[str, Any]]:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length)
        try:
            return json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/books":
                self.handle_books_list(query)
            elif path == "/members":
                self.handle_members_list(query)
            elif path == "/loans":
                self.handle_loans_list(query)
            elif path.startswith("/books/"):
                self.handle_books_get(path)
            elif path.startswith("/members/"):
                self.handle_members_get(path)
            else:
                self._send_error(404, "Not found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path == "/books":
                self.handle_books_create()
            elif path == "/members":
                self.handle_members_create()
            elif path.startswith("/members/") and path.endswith("/loans"):
                self.handle_borrow()
            elif "/loans/" in path and path.endswith("/return"):
                self.handle_return()
            else:
                self._send_error(404, "Not found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/books/"):
                self.handle_books_update(path)
            elif path.startswith("/members/"):
                self.handle_members_update(path)
            else:
                self._send_error(404, "Not found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/books/"):
                self.handle_books_delete(path)
            elif path.startswith("/members/"):
                self.handle_members_delete(path)
            else:
                self._send_error(404, "Not found")
        except Exception as e:
            self._send_error(500, str(e))

    def handle_books_list(self, query: Dict[str, List[str]]) -> None:
        search = query.get("search", [None])[0]
        try:
            page = int(query.get("page", ["1"])[0])
            per_page = int(query.get("per_page", ["20"])[0])
        except ValueError:
            self._send_error(400, "page and per_page must be integers")
            return
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20
        offset = (page - 1) * per_page
        conn = self._get_db()
        try:
            if search:
                rows = conn.execute(
                    "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? LIMIT ? OFFSET ?",
                    (f"%{search}%", f"%{search}%", per_page, offset)
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?",
                    (f"%{search}%", f"%{search}%")
                ).fetchone()[0]
            else:
                rows = conn.execute("SELECT * FROM books LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            books = [dict(row) for row in rows]
            self._send_json(200, {"books": books, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def handle_books_get(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            book_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        conn = self._get_db()
        row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_error(404, "Book not found")
        else:
            self._send_json(200, dict(row))

    def handle_books_create(self) -> None:
        data = self._read_json()
        if data is None:
            self._send_error(400, "Invalid JSON")
            return
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip() or not isinstance(author, str) or not author.strip():
            self._send_error(400, "title and author are required strings")
            return
        conn = self._get_db()
        try:
            cur = conn.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title.strip(), author.strip()))
            book_id = cur.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            self._send_json(201, dict(row))
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_books_update(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            book_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        data = self._read_json()
        if data is None:
            self._send_error(400, "Invalid JSON")
            return
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip() or not isinstance(author, str) or not author.strip():
            self._send_error(400, "title and author are required strings")
            return
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            conn.execute("UPDATE books SET title=?, author=? WHERE id=?", (title.strip(), author.strip(), book_id))
            conn.commit()
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            self._send_json(200, dict(row))
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_books_delete(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            book_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                self._send_error(404, "Book not found")
                return
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))
            conn.commit()
            self._send_json(200, {"deleted": book_id})
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_members_list(self, query: Dict[str, List[str]]) -> None:
        try:
            page = int(query.get("page", ["1"])[0])
            per_page = int(query.get("per_page", ["20"])[0])
        except ValueError:
            self._send_error(400, "page and per_page must be integers")
            return
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20
        offset = (page - 1) * per_page
        conn = self._get_db()
        try:
            rows = conn.execute("SELECT * FROM members LIMIT ? OFFSET ?", (per_page, offset)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            members = [dict(row) for row in rows]
            self._send_json(200, {"members": members, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def handle_members_get(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            member_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        conn = self._get_db()
        row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
        conn.close()
        if row is None:
            self._send_error(404, "Member not found")
        else:
            self._send_json(200, dict(row))

    def handle_members_create(self) -> None:
        data = self._read_json()
        if data is None:
            self._send_error(400, "Invalid JSON")
            return
        name = data.get("name")
        email = data.get("email")
        if not isinstance(name, str) or not name.strip() or not isinstance(email, str) or not email.strip():
            self._send_error(400, "name and email are required strings")
            return
        conn = self._get_db()
        try:
            cur = conn.execute("INSERT INTO members (name, email) VALUES (?, ?)", (name.strip(), email.strip()))
            member_id = cur.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            self._send_json(201, dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Member email already exists")
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_members_update(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            member_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        data = self._read_json()
        if data is None:
            self._send_error(400, "Invalid JSON")
            return
        name = data.get("name")
        email = data.get("email")
        if not isinstance(name, str) or not name.strip() or not isinstance(email, str) or not email.strip():
            self._send_error(400, "name and email are required strings")
            return
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            conn.execute("UPDATE members SET name=?, email=? WHERE id=?", (name.strip(), email.strip(), member_id))
            conn.commit()
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            self._send_json(200, dict(row))
        except sqlite3.IntegrityError:
            self._send_error(409, "Member email already exists")
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_members_delete(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            self._send_error(400, "Invalid path")
            return
        try:
            member_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        conn = self._get_db()
        try:
            row = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if row is None:
                self._send_error(404, "Member not found")
                return
            conn.execute("DELETE FROM members WHERE id=?", (member_id,))
            conn.commit()
            self._send_json(200, {"deleted": member_id})
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_loans_list(self, query: Dict[str, List[str]]) -> None:
        try:
            page = int(query.get("page", ["1"])[0])
            per_page = int(query.get("per_page", ["20"])[0])
        except ValueError:
            self._send_error(400, "page and per_page must be integers")
            return
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20
        offset = (page - 1) * per_page
        conn = self._get_db()
        try:
            rows = conn.execute("""
                SELECT l.id, l.member_id, l.book_id, l.borrowed_at, l.due_date, l.returned_at,
                       b.title AS book_title, b.author AS book_author,
                       m.name AS member_name, m.email AS member_email
                FROM loans l
                JOIN members m ON l.member_id = m.id
                JOIN books b ON l.book_id = b.id
                ORDER BY l.id
                LIMIT ? OFFSET ?
            """, (per_page, offset)).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
            loans = [dict(row) for row in rows]
            self._send_json(200, {"loans": loans, "page": page, "per_page": per_page, "total": total})
        finally:
            conn.close()

    def handle_borrow(self) -> None:
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "members" or parts[2] != "loans":
            self._send_error(400, "Invalid path")
            return
        try:
            member_id = int(parts[1])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        data = self._read_json()
        if data is None:
            self._send_error(400, "Invalid JSON")
            return
        book_id = data.get("book_id")
        if not isinstance(book_id, int):
            self._send_error(400, "book_id must be an integer")
            return
        conn = self._get_db()
        try:
            member = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if member is None:
                self._send_error(404, "Member not found")
                return
            book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            if book is None:
                self._send_error(404, "Book not found")
                return
            open_loans = conn.execute("""
                SELECT COUNT(*) FROM loans
                WHERE member_id=? AND returned_at IS NULL
            """, (member_id,)).fetchone()[0]
            if open_loans >= 3:
                self._send_error(400, "Member already has 3 open loans")
                return
            today = datetime.date.today().isoformat()
            due_date = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
            cur = conn.execute("""
                INSERT INTO loans (member_id, book_id, borrowed_at, due_date)
                VALUES (?, ?, ?, ?)
            """, (member_id, book_id, today, due_date))
            loan_id = cur.lastrowid
            conn.commit()
            row = conn.execute("""
                SELECT l.id, l.member_id, l.book_id, l.borrowed_at, l.due_date, l.returned_at,
                       b.title, b.author, m.name, m.email
                FROM loans l
                JOIN members m ON l.member_id = m.id
                JOIN books b ON l.book_id = b.id
                WHERE l.id=?
            """, (loan_id,)).fetchone()
            self._send_json(201, dict(row))
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

    def handle_return(self) -> None:
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")
        if len(parts) != 5 or parts[0] != "members" or parts[2] != "loans" or parts[4] != "return":
            self._send_error(400, "Invalid path")
            return
        try:
            member_id = int(parts[1])
            loan_id = int(parts[3])
        except ValueError:
            self._send_error(400, "Invalid id")
            return
        conn = self._get_db()
        try:
            loan = conn.execute("""
                SELECT l.id, l.member_id, l.book_id, l.borrowed_at, l.due_date, l.returned_at,
                       b.title, b.author, m.name, m.email
                FROM loans l
                JOIN members m ON l.member_id = m.id
                JOIN books b ON l.book_id = b.id
                WHERE l.id=?
            """, (loan_id,)).fetchone()
            if loan is None:
                self._send_error(404, "Loan not found")
                return
            row = dict(loan)
            if row['member_id'] != member_id:
                self._send_error(400, "Loan does not belong to this member")
                return
            if row['returned_at'] is not None:
                self._send_error(400, "Loan already returned")
                return
            conn.execute("UPDATE loans SET returned_at = datetime('now') WHERE id=?", (loan_id,))
            conn.commit()
            loan = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            self._send_json(200, dict(loan))
        except sqlite3.Error as e:
            self._send_error(500, str(e))
        finally:
            conn.close()

class TestLibraryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        cls.temp_db.close()
        Handler.db_path = cls.temp_db.name
        cls.server = ThreadingHTTPServer(("", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        init_db(cls.temp_db.name)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        os.unlink(cls.temp_db.name)

    def setUp(self):
        if os.path.exists(Handler.db_path):
            os.remove(Handler.db_path)
        init_db(Handler.db_path)

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        url = f"http://localhost:{self.port}{path}"
        req = urllib.request.Request(url, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
            req.data = json.dumps(data).encode("utf-8")
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_create_book(self):
        status, body = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self.assertEqual(status, 201)
        self.assertIn("id", body)
        self.assertEqual(body["title"], "The Hobbit")
        self.assertEqual(body["author"], "J.R.R. Tolkien")

    def test_create_book_missing_fields(self):
        status, body = self._request("POST", "/books", {"title": "The Hobbit"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_json(self):
        url = f"http://localhost:{self.port}/books"
        req = urllib.request.Request(url, method="POST")
        req.add_header("Content-Type", "application/json")
        req.data = b'{"title": "The Hobbit", "author":}'
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)
            body = json.loads(e.read().decode("utf-8"))
            self.assertIn("error", body)

    def test_read_book(self):
        self._request("POST", "/books", {"title": "1984", "author": "George Orwell"})
        status, body = self._request("GET", "/books/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "1984")

    def test_update_book(self):
        self._request("POST", "/books", {"title": "Original", "author": "Author"})
        status, body = self._request("PUT", "/books/1", {"title": "Updated", "author": "Author"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Updated")

    def test_delete_book(self):
        self._request("POST", "/books", {"title": "To Delete", "author": "Author"})
        status, body = self._request("DELETE", "/books/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["deleted"], 1)

    def test_list_books_with_search_and_paging(self):
        self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien"})
        self._request("POST", "/books", {"title": "1984", "author": "Orwell"})
        status, body = self._request("GET", "/books?search=Tolkien&page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 1)
        self.assertEqual(len(body["books"]), 1)
        self.assertEqual(body["books"][0]["title"], "The Hobbit")

    def test_create_member(self):
        status, body = self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        self.assertIn("id", body)
        self.assertEqual(body["name"], "Alice")

    def test_create_member_duplicate_email(self):
        self._request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        status, body = self._request("POST", "/members", {"name": "Bob2", "email": "bob@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_read_member(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("GET", "/members/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice")

    def test_update_member(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("PUT", "/members/1", {"name": "Alice Smith", "email": "alice@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice Smith")

    def test_delete_member(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("DELETE", "/members/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["deleted"], 1)

    def test_list_members(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self._request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        status, body = self._request("GET", "/members?page=1&per_page=10")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], 2)
        self.assertEqual(len(body["members"]), 2)

    def test_borrow_book(self):
        self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien"})
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("POST", "/members/1/loans", {"book_id": 1})
        self.assertEqual(status, 201)
        self.assertIn("id", body)
        self.assertEqual(body["member_id"], 1)
        self.assertEqual(body["book_id"], 1)
        self.assertIsNotNone(body["due_date"])

    def test_return_book(self):
        self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien"})
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self._request("POST", "/members/1/loans", {"book_id": 1})
        status, body = self._request("POST", "/members/1/loans/1/return")
        self.assertEqual(status, 200)
        self.assertIsNone(body["returned_at"])

    def test_borrow_limit(self):
        self._request("POST", "/books", {"title": "Book1", "author": "Author1"})
        self._request("POST", "/books", {"title": "Book2", "author": "Author2"})
        self._request("POST", "/books", {"title": "Book3", "author": "Author3"})
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        for i in range(1, 4):
            self._request("POST", f"/members/1/loans", {"book_id": i})
        status, body = self._request("POST", "/members/1/loans", {"book_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_return_already_returned(self):
        self._request("POST", "/books", {"title": "The Hobbit", "author": "Tolkien"})
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self._request("POST", "/members/1/loans", {"book_id": 1})
        self._request("POST", "/members/1/loans/1/return")
        status, body = self._request("POST", "/members/1/loans/1/return")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_borrow_nonexistent_member(self):
        self._request("POST", "/books", {"title": "Book", "author": "Author"})
        status, body = self._request("POST", "/members/999/loans", {"book_id": 1})
        self.assertEqual(status, 404)

    def test_borrow_nonexistent_book(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("POST", "/members/1/loans", {"book_id": 999})
        self.assertEqual(status, 404)

    def test_return_nonexistent_loan(self):
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        status, body = self._request("POST", "/members/1/loans/1/return")
        self.assertEqual(status, 404)

    def test_return_loan_not_member(self):
        self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self._request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self._request("POST", "/members/1/loans", {"book_id": 1})
        status, body = self._request("POST", "/members/2/loans/1/return")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

if __name__ == "__main__":
    unittest.main()
