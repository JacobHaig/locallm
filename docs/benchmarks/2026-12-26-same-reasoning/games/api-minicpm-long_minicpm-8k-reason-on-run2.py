import json
import sqlite3
import threading
import time
import tempfile
import os
import socket
import unittest
import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs

# ---------- Database ----------

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    isbn TEXT UNIQUE,
    published_year INTEGER
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL,
    borrow_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    FOREIGN KEY(book_id) REFERENCES books(id),
    FOREIGN KEY(member_id) REFERENCES members(id)
);
"""

class LibraryServer(ThreadingHTTPServer):
    def __init__(self, db_path: str = ':memory:', *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_db()

    def init_db(self) -> None:
        with self.conn:
            self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()


# ---------- Handler ----------

class LibraryHandler(BaseHTTPRequestHandler):
    server: LibraryServer

    def _send_json(self, status: int, data: Any) -> None:
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {'error': message})

    def _read_json(self) -> Dict[str, Any]:
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            raise ValueError("Empty request body")
        body = self.rfile.read(content_length).decode('utf-8')
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            raise ValueError("Invalid JSON")

    def _get_query_params(self) -> Dict[str, str]:
        return parse_qs(urlparse(self.path).query)

    def do_GET(self) -> None:
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == '/api/books':
                self.list_books(parsed)
            elif path.startswith('/api/books/'):
                self.get_book(path)
            elif path == '/api/members':
                self.list_members(parsed)
            elif path.startswith('/api/members/'):
                self.get_member(path)
            elif path == '/api/loans':
                self.list_loans(parsed)
            elif path.startswith('/api/loans/'):
                if self.path.endswith('/return'):
                    self.return_loan(path)
                else:
                    self.get_loan(path)
            else:
                self._send_error(404, "Not Found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_POST(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path == '/api/books':
                self.create_book()
            elif parsed.path == '/api/members':
                self.create_member()
            elif parsed.path == '/api/loans':
                self.create_loan()
            else:
                self._send_error(404, "Not Found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_PUT(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path.startswith('/api/books/'):
                self.update_book(parsed.path)
            elif parsed.path.startswith('/api/members/'):
                self.update_member(parsed.path)
            else:
                self._send_error(404, "Not Found")
        except Exception as e:
            self._send_error(500, str(e))

    def do_DELETE(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path.startswith('/api/books/'):
                self.delete_book(parsed.path)
            elif parsed.path.startswith('/api/members/'):
                self.delete_member(parsed.path)
            elif parsed.path.startswith('/api/loans/'):
                self.delete_loan(parsed.path)
            else:
                self._send_error(404, "Not Found")
        except Exception as e:
            self._send_error(500, str(e))

    # ---------- Books ----------

    def list_books(self, parsed) -> None:
        params = self._get_query_params()
        try:
            page = int(params.get('page', ['1'])[0])
            per_page = int(params.get('per_page', ['10'])[0])
        except ValueError:
            self._send_error(400, "Invalid pagination parameters")
            return
        if page < 1 or per_page < 1 or per_page > 100:
            self._send_error(400, "Invalid pagination parameters")
            return

        title = params.get('title', [None])[0]
        author = params.get('author', [None])[0]
        query = "SELECT * FROM books"
        count_query = "SELECT COUNT(*) FROM books"
        count_params: List[Any] = []
        if title or author:
            query += " WHERE 1=1"
            count_query += " WHERE 1=1"
        if title:
            query += " AND title LIKE ?"
            count_query += " AND title LIKE ?"
            count_params.append(f"%{title}%")
        if author:
            query += " AND author LIKE ?"
            count_query += " AND author LIKE ?"
            count_params.append(f"%{author}%")
        query += " ORDER BY id"
        count_query += " ORDER BY id"

        total = self.server.conn.execute(count_query, count_params).fetchone()[0]
        offset = (page - 1) * per_page
        query += " LIMIT ? OFFSET ?"
        rows = self.server.conn.execute(query, count_params + [per_page, offset]).fetchall()
        self._send_json(200, {
            'items': [dict(row) for row in rows],
            'page': page,
            'per_page': per_page,
            'total': total
        })

    def get_book(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'books':
            self._send_error(404, "Not Found")
            return
        try:
            book_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        row = self.server.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self._send_error(404, "Book not found")
            return
        self._send_json(200, dict(row))

    def create_book(self) -> None:
        try:
            data = self._read_json()
        except ValueError as e:
            self._send_error(400, str(e))
            return
        title = data.get('title')
        author = data.get('author')
        if not title or not author:
            self._send_error(400, "title and author are required")
            return
        isbn = data.get('isbn')
        published_year = data.get('published_year')
        if isbn is not None and not isinstance(isbn, str):
            self._send_error(400, "isbn must be a string")
            return
        if published_year is not None and not isinstance(published_year, int):
            self._send_error(400, "published_year must be an integer")
            return
        if published_year is not None and published_year < 0:
            self._send_error(400, "published_year must be >= 0")
            return
        cur = self.server.conn.execute(
            "INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)",
            (title, author, isbn, published_year)
        )
        self.server.conn.commit()
        book_id = cur.lastrowid
        row = self.server.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(201, dict(row))

    def update_book(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'books':
            self._send_error(404, "Not Found")
            return
        try:
            book_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        row = self.server.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self._send_error(404, "Book not found")
            return
        try:
            data = self._read_json()
        except ValueError as e:
            self._send_error(400, str(e))
            return
        title = data.get('title', row['title'])
        author = data.get('author', row['author'])
        if not title or not author:
            self._send_error(400, "title and author are required")
            return
        isbn = data.get('isbn', row['isbn'])
        published_year = data.get('published_year', row['published_year'])
        if isbn is not None and not isinstance(isbn, str):
            self._send_error(400, "isbn must be a string")
            return
        if published_year is not None and not isinstance(published_year, int):
            self._send_error(400, "published_year must be an integer")
            return
        if published_year is not None and published_year < 0:
            self._send_error(400, "published_year must be >= 0")
            return
        self.server.conn.execute(
            "UPDATE books SET title = ?, author = ?, isbn = ?, published_year = ? WHERE id = ?",
            (title, author, isbn, published_year, book_id)
        )
        self.server.conn.commit()
        row = self.server.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        self._send_json(200, dict(row))

    def delete_book(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'books':
            self._send_error(404, "Not Found")
            return
        try:
            book_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid book id")
            return
        loan_count = self.server.conn.execute(
            "SELECT COUNT(*) FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)
        ).fetchone()[0]
        if loan_count > 0:
            self._send_error(409, "Cannot delete book with open loans")
            return
        self.server.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self.server.conn.commit()
        self._send_json(200, {'message': 'Book deleted'})

    # ---------- Members ----------

    def list_members(self, parsed) -> None:
        params = self._get_query_params()
        try:
            page = int(params.get('page', ['1'])[0])
            per_page = int(params.get('per_page', ['10'])[0])
        except ValueError:
            self._send_error(400, "Invalid pagination parameters")
            return
        if page < 1 or per_page < 1 or per_page > 100:
            self._send_error(400, "Invalid pagination parameters")
            return
        query = "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?"
        rows = self.server.conn.execute(query, (per_page, (page - 1) * per_page)).fetchall()
        total = self.server.conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        self._send_json(200, {
            'items': [dict(row) for row in rows],
            'page': page,
            'per_page': per_page,
            'total': total
        })

    def get_member(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'members':
            self._send_error(404, "Not Found")
            return
        try:
            member_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        row = self.server.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self._send_error(404, "Member not found")
            return
        self._send_json(200, dict(row))

    def create_member(self) -> None:
        try:
            data = self._read_json()
        except ValueError as e:
            self._send_error(400, str(e))
            return
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        if not name:
            self._send_error(400, "name is required")
            return
        if email is not None:
            if not isinstance(email, str) or '@' not in email:
                self._send_error(400, "email must be a valid email address")
                return
        if phone is not None and not isinstance(phone, str):
            self._send_error(400, "phone must be a string")
            return
        self.server.conn.execute(
            "INSERT INTO members (name, email, phone) VALUES (?, ?, ?)",
            (name, email, phone)
        )
        self.server.conn.commit()
        member_id = self.server.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        row = self.server.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(201, dict(row))

    def update_member(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'members':
            self._send_error(404, "Not Found")
            return
        try:
            member_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        row = self.server.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self._send_error(404, "Member not found")
            return
        try:
            data = self._read_json()
        except ValueError as e:
            self._send_error(400, str(e))
            return
        name = data.get('name', row['name'])
        email = data.get('email', row['email'])
        phone = data.get('phone', row['phone'])
        if not name:
            self._send_error(400, "name is required")
            return
        if email is not None:
            if not isinstance(email, str) or '@' not in email:
                self._send_error(400, "email must be a valid email address")
                return
        if phone is not None and not isinstance(phone, str):
            self._send_error(400, "phone must be a string")
            return
        self.server.conn.execute(
            "UPDATE members SET name = ?, email = ?, phone = ? WHERE id = ?",
            (name, email, phone, member_id)
        )
        self.server.conn.commit()
        row = self.server.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        self._send_json(200, dict(row))

    def delete_member(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'members':
            self._send_error(404, "Not Found")
            return
        try:
            member_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid member id")
            return
        loan_count = self.server.conn.execute(
            "SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL", (member_id,)
        ).fetchone()[0]
        if loan_count > 0:
            self._send_error(409, "Cannot delete member with open loans")
            return
        self.server.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self.server.conn.commit()
        self._send_json(200, {'message': 'Member deleted'})

    # ---------- Loans ----------

    def list_loans(self, parsed) -> None:
        params = self._get_query_params()
        try:
            page = int(params.get('page', ['1'])[0])
            per_page = int(params.get('per_page', ['10'])[0])
        except ValueError:
            self._send_error(400, "Invalid pagination parameters")
            return
        if page < 1 or per_page < 1 or per_page > 100:
            self._send_error(400, "Invalid pagination parameters")
            return
        query = "SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?"
        rows = self.server.conn.execute(query, (per_page, (page - 1) * per_page)).fetchall()
        total = self.server.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        self._send_json(200, {
            'items': [dict(row) for row in rows],
            'page': page,
            'per_page': per_page,
            'total': total
        })

    def get_loan(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'loans':
            self._send_error(404, "Not Found")
            return
        try:
            loan_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid loan id")
            return
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, dict(row))

    def create_loan(self) -> None:
        try:
            data = self._read_json()
        except ValueError as e:
            self._send_error(400, str(e))
            return
        book_id = data.get('book_id')
        member_id = data.get('member_id')
        if not isinstance(book_id, int) or book_id < 1:
            self._send_error(400, "book_id must be a positive integer")
            return
        if not isinstance(member_id, int) or member_id < 1:
            self._send_error(400, "member_id must be a positive integer")
            return
        book = self.server.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if book is None:
            self._send_error(404, "Book not found")
            return
        member = self.server.conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if member is None:
            self._send_error(404, "Member not found")
            return
        existing = self.server.conn.execute(
            "SELECT 1 FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)
        ).fetchone()
        if existing:
            self._send_error(409, "Book is already borrowed")
            return
        open_count = self.server.conn.execute(
            "SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL", (member_id,)
        ).fetchone()[0]
        if open_count >= 3:
            self._send_error(409, "Member has reached maximum open loans (3)")
            return
        borrow_date = datetime.date.today().isoformat()
        due_date = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
        cur = self.server.conn.execute(
            "INSERT INTO loans (book_id, member_id, borrow_date, due_date) VALUES (?, ?, ?, ?)",
            (book_id, member_id, borrow_date, due_date)
        )
        self.server.conn.commit()
        loan_id = cur.lastrowid
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(201, dict(row))

    def return_loan(self, path: str) -> None:
        if not path.endswith('/return'):
            self._send_error(404, "Not Found")
            return
        prefix = path.rstrip('/return').rstrip('/')
        parts = prefix.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'loans':
            self._send_error(404, "Not Found")
            return
        try:
            loan_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid loan id")
            return
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        if row['return_date'] is not None:
            self._send_error(400, "Loan already returned")
            return
        return_date = datetime.date.today().isoformat()
        self.server.conn.execute("UPDATE loans SET return_date = ? WHERE id = ?", (return_date, loan_id))
        self.server.conn.commit()
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        self._send_json(200, dict(row))

    def update_loan(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'loans':
            self._send_error(404, "Not Found")
            return
        try:
            loan_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid loan id")
            return
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        self._send_json(200, dict(row))

    def delete_loan(self, path: str) -> None:
        parts = path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'api' or parts[1] != 'loans':
            self._send_error(404, "Not Found")
            return
        try:
            loan_id = int(parts[2])
        except ValueError:
            self._send_error(400, "Invalid loan id")
            return
        row = self.server.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self._send_error(404, "Loan not found")
            return
        if row['return_date'] is None:
            self._send_error(409, "Cannot delete an open loan. Return it first.")
            return
        self.server.conn.execute("DELETE FROM loans WHERE id = ?", (loan_id,))
        self.server.conn.commit()
        self._send_json(200, {'message': 'Loan deleted'})


# ---------- Tests ----------

class LibraryAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        cls.db_path = cls.temp_db.name
        cls.server = LibraryServer(cls.db_path)
        cls.port = 0
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://localhost:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        os.unlink(cls.db_path)

    def setUp(self):
        # Reset database for each test
        self.server.conn.close()
        self.server.init_db()

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        import urllib.request
        import urllib.error
        url = self.base_url + path
        headers = {'Content-Type': 'application/json'}
        body = json.dumps(data).encode('utf-8') if data is not None else None
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode('utf-8'))

    def test_create_book(self):
        status, data = self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien', 'isbn': '123', 'published_year': 1937})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertEqual(data['title'], 'The Hobbit')
        self.assertEqual(data['author'], 'Tolkien')

    def test_create_book_missing_fields(self):
        status, data = self._request('POST', '/api/books', {'title': 'The Hobbit'})
        self.assertEqual(status, 400)
        self.assertIn('error', data)

    def test_create_book_invalid_json(self):
        import urllib.request
        import urllib.error
        url = self.base_url + '/api/books'
        req = urllib.request.Request(url, data=b'not json', headers={'Content-Type': 'application/json'}, method='POST')
        try:
            urllib.request.urlopen(req)
            self.fail("Expected HTTPError")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

    def test_get_book(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        status, data = self._request('GET', '/api/books/1')
        self.assertEqual(status, 200)
        self.assertEqual(data['title'], 'The Hobbit')

    def test_get_book_not_found(self):
        status, data = self._request('GET', '/api/books/999')
        self.assertEqual(status, 404)
        self.assertIn('error', data)

    def test_update_book(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        status, data = self._request('PUT', '/api/books/1', {'title': 'The Hobbit Updated'})
        self.assertEqual(status, 200)
        self.assertEqual(data['title'], 'The Hobbit Updated')

    def test_delete_book(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        status, data = self._request('DELETE', '/api/books/1')
        self.assertEqual(status, 200)
        self.assertIn('message', data)

    def test_list_books_paging(self):
        for i in range(15):
            self._request('POST', '/api/books', {'title': f'Book {i}', 'author': 'Author'})
        status, data = self._request('GET', '/api/books?page=1&per_page=10')
        self.assertEqual(status, 200)
        self.assertEqual(data['total'], 15)
        self.assertEqual(len(data['items']), 10)
        status, data = self._request('GET', '/api/books?page=2&per_page=10')
        self.assertEqual(len(data['items']), 5)

    def test_list_books_search(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/books', {'title': 'The Lord of the Rings', 'author': 'Tolkien'})
        status, data = self._request('GET', '/api/books?title=The')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['items']), 2)
        status, data = self._request('GET', '/api/books?author=Tolkien')
        self.assertEqual(len(data['items']), 2)

    def test_create_member(self):
        status, data = self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com', 'phone': '123'})
        self.assertEqual(status, 201)
        self.assertIn('id', data)

    def test_create_member_invalid_email(self):
        status, data = self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'invalid'})
        self.assertEqual(status, 400)

    def test_get_member(self):
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('GET', '/api/members/1')
        self.assertEqual(status, 200)
        self.assertEqual(data['name'], 'John Doe')

    def test_update_member(self):
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('PUT', '/api/members/1', {'name': 'Jane Doe'})
        self.assertEqual(status, 200)
        self.assertEqual(data['name'], 'Jane Doe')

    def test_delete_member(self):
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('DELETE', '/api/members/1')
        self.assertEqual(status, 200)

    def test_list_members_paging(self):
        for i in range(5):
            self._request('POST', '/api/members', {'name': f'Member {i}'})
        status, data = self._request('GET', '/api/members?page=1&per_page=2')
        self.assertEqual(status, 200)
        self.assertEqual(data['total'], 5)
        self.assertEqual(len(data['items']), 2)

    def test_create_loan(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertIsNotNone(data['borrow_date'])
        self.assertIsNotNone(data['due_date'])

    def test_create_loan_book_not_found(self):
        status, data = self._request('POST', '/api/loans', {'book_id': 999, 'member_id': 1})
        self.assertEqual(status, 404)

    def test_create_loan_member_not_found(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 999})
        self.assertEqual(status, 404)

    def test_create_loan_book_already_borrowed(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        self.assertEqual(status, 409)

    def test_create_loan_member_limit_exceeded(self):
        self._request('POST', '/api/books', {'title': 'Book1', 'author': 'Author'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        for i in range(3):
            self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        self.assertEqual(status, 409)

    def test_return_loan(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        loan_id = data['id']
        status, data = self._request('POST', f'/api/loans/{loan_id}/return')
        self.assertEqual(status, 200)
        self.assertIsNotNone(data['return_date'])

    def test_return_loan_already_returned(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        loan_id = data['id']
        self._request('POST', f'/api/loans/{loan_id}/return')
        status, data = self._request('POST', f'/api/loans/{loan_id}/return')
        self.assertEqual(status, 400)

    def test_delete_loan_open_not_allowed(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        loan_id = data['id']
        status, data = self._request('DELETE', f'/api/loans/{loan_id}')
        self.assertEqual(status, 409)

    def test_delete_loan_returned_allowed(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        loan_id = data['id']
        self._request('POST', f'/api/loans/{loan_id}/return')
        status, data = self._request('DELETE', f'/api/loans/{loan_id}')
        self.assertEqual(status, 200)

    def test_loan_update_returns_current(self):
        self._request('POST', '/api/books', {'title': 'The Hobbit', 'author': 'Tolkien'})
        self._request('POST', '/api/members', {'name': 'John Doe', 'email': 'john@example.com'})
        status, data = self._request('POST', '/api/loans', {'book_id': 1, 'member_id': 1})
        loan_id = data['id']
        status, data = self._request('PUT', f'/api/loans/{loan_id}', {})
        self.assertEqual(status, 200)
        self.assertEqual(data['id'], loan_id)


if __name__ == '__main__':
    unittest.main()
