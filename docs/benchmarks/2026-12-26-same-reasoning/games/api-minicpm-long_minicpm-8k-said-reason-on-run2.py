import http.server
import sqlite3
import json
import urllib.request
import urllib.parse
import tempfile
import os
import threading
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from unittest import TestCase, main

DB_PATH = 'library.db'

def init_db_connection(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT,
        published_year INTEGER
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        due_date TEXT NOT NULL,
        returned_at TEXT,
        FOREIGN KEY(member_id) REFERENCES members(id),
        FOREIGN KEY(book_id) REFERENCES books(id)
    )''')
    conn.commit()

def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    init_db_connection(conn)
    conn.close()

class LibraryHandler(http.server.BaseHTTPRequestHandler):
    DB_PATH = DB_PATH

    def _send_json(self, status: int, data: Any) -> None:
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def _send_error(self, status: int, message: str) -> None:
        self._send_json(status, {'error': message})

    def _get_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def get_query_param(self, key: str, default: Optional[str] = None) -> Optional[str]:
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        if key in params:
            return params[key][0]
        return default

    def _parse_page_limit(self) -> Tuple[Optional[int], Optional[int]]:
        try:
            page = int(self.get_query_param('page', '1'))
            limit = int(self.get_query_param('limit', '10'))
        except ValueError:
            self._send_error(400, 'page and limit must be integers')
            return None, None
        if page < 1:
            self._send_error(400, 'page must be >= 1')
            return None, None
        if limit < 1 or limit > 100:
            self._send_error(400, 'limit must be between 1 and 100')
            return None, None
        return page, limit

    def _get_int_id(self) -> Optional[int]:
        try:
            return int(self.path.split('/')[-1])
        except ValueError:
            return None

    def _get_json_body(self) -> Optional[Dict[str, Any]]:
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            self._send_error(400, 'Request body is empty')
            return None
        try:
            body = self.rfile.read(content_length)
            return json.loads(body.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_error(400, 'Invalid JSON')
            return None

    def do_GET(self) -> None:
        if self.path.startswith('/books'):
            self.handle_get_books()
        elif self.path.startswith('/members'):
            self.handle_get_members()
        elif self.path.startswith('/loans'):
            self.handle_get_loans()
        elif self.path.startswith('/books/') and self.path.count('/') == 2:
            self.handle_get_book()
        elif self.path.startswith('/members/') and self.path.count('/') == 2:
            self.handle_get_member()
        elif self.path.startswith('/loans/') and self.path.count('/') == 2:
            self.handle_get_loan()
        else:
            self._send_error(404, 'Not found')

    def do_POST(self) -> None:
        if self.path.startswith('/books'):
            self.handle_post_book()
        elif self.path.startswith('/members'):
            self.handle_post_member()
        elif self.path.startswith('/loans'):
            self.handle_post_loan()
        elif self.path.startswith('/loans/return/'):
            self.handle_post_return_loan()
        else:
            self._send_error(404, 'Not found')

    def do_PUT(self) -> None:
        if self.path.startswith('/books/') and self.path.count('/') == 3:
            self.handle_put_book()
        elif self.path.startswith('/members/') and self.path.count('/') == 3:
            self.handle_put_member()
        elif self.path.startswith('/loans/') and self.path.count('/') == 3:
            self.handle_put_loan()
        else:
            self._send_error(404, 'Not found')

    def do_DELETE(self) -> None:
        if self.path.startswith('/books/') and self.path.count('/') == 3:
            self.handle_delete_book()
        elif self.path.startswith('/members/') and self.path.count('/') == 3:
            self.handle_delete_member()
        elif self.path.startswith('/loans/') and self.path.count('/') == 3:
            self.handle_delete_loan()
        else:
            self._send_error(404, 'Not found')

    # ---------------------- Books ----------------------
    def handle_get_books(self) -> None:
        page, limit = self._parse_page_limit()
        if page is None:
            return
        search = self.get_query_param('search')
        conn = self._get_db()
        cur = conn.cursor()
        if search:
            query = 'SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?'
            cur.execute(query, (f'%{search}%', f'%{search}%', limit, (page - 1) * limit))
        else:
            query = 'SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?'
            cur.execute(query, (limit, (page - 1) * limit))
        rows = cur.fetchall()
        total = cur.execute('SELECT COUNT(*) FROM books').fetchone()[0]
        conn.close()
        books = [dict(row) for row in rows]
        self._send_json(200, {'page': page, 'limit': limit, 'total': total, 'items': books})

    def handle_post_book(self) -> None:
        data = self._get_json_body()
        if data is None:
            return
        title = data.get('title')
        author = data.get('author')
        isbn = data.get('isbn')
        published_year = data.get('published_year')
        if not isinstance(title, str) or not title.strip():
            self._send_error(400, 'title is required and must be a non-empty string')
            return
        if not isinstance(author, str) or not author.strip():
            self._send_error(400, 'author is required and must be a non-empty string')
            return
        if isbn is not None and not isinstance(isbn, str):
            self._send_error(400, 'isbn must be a string')
            return
        if published_year is not None and not isinstance(published_year, int):
            self._send_error(400, 'published_year must be an integer')
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('INSERT INTO books (title, author, isbn, published_year) VALUES (?, ?, ?, ?)',
                    (title.strip(), author.strip(), isbn, published_year))
        conn.commit()
        book_id = cur.lastrowid
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        row = cur.fetchone()
        conn.close()
        self._send_json(201, dict(row))

    def handle_put_book(self) -> None:
        book_id = self._get_int_id()
        if book_id is None:
            return
        data = self._get_json_body()
        if data is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Book not found')
            return
        fields = []
        params = []
        if 'title' in data:
            if not isinstance(data['title'], str) or not data['title'].strip():
                conn.close()
                self._send_error(400, 'title must be a non-empty string')
                return
            fields.append('title = ?')
            params.append(data['title'].strip())
        if 'author' in data:
            if not isinstance(data['author'], str) or not data['author'].strip():
                conn.close()
                self._send_error(400, 'author must be a non-empty string')
                return
            fields.append('author = ?')
            params.append(data['author'].strip())
        if 'isbn' in data:
            if data['isbn'] is not None and not isinstance(data['isbn'], str):
                conn.close()
                self._send_error(400, 'isbn must be a string')
                return
            fields.append('isbn = ?')
            params.append(data['isbn'])
        if 'published_year' in data:
            if data['published_year'] is not None and not isinstance(data['published_year'], int):
                conn.close()
                self._send_error(400, 'published_year must be an integer')
                return
            fields.append('published_year = ?')
            params.append(data['published_year'])
        if not fields:
            conn.close()
            self._send_error(400, 'No valid fields to update')
            return
        params.append(book_id)
        query = f'UPDATE books SET {", ".join(fields)} WHERE id = ?'
        cur.execute(query, params)
        conn.commit()
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        row = cur.fetchone()
        conn.close()
        self._send_json(200, dict(row))

    def handle_delete_book(self) -> None:
        book_id = self._get_int_id()
        if book_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Book not found')
            return
        cur.execute('DELETE FROM books WHERE id = ?', (book_id,))
        conn.commit()
        conn.close()
        self._send_json(200, {'message': 'Book deleted'})

    # ---------------------- Members ----------------------
    def handle_get_members(self) -> None:
        page, limit = self._parse_page_limit()
        if page is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        query = 'SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?'
        cur.execute(query, (limit, (page - 1) * limit))
        rows = cur.fetchall()
        total = cur.execute('SELECT COUNT(*) FROM members').fetchone()[0]
        conn.close()
        members = [dict(row) for row in rows]
        self._send_json(200, {'page': page, 'limit': limit, 'total': total, 'items': members})

    def handle_post_member(self) -> None:
        data = self._get_json_body()
        if data is None:
            return
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        if not isinstance(name, str) or not name.strip():
            self._send_error(400, 'name is required and must be a non-empty string')
            return
        if not isinstance(email, str) or not email.strip():
            self._send_error(400, 'email is required and must be a non-empty string')
            return
        if phone is not None and not isinstance(phone, str):
            self._send_error(400, 'phone must be a string')
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('INSERT INTO members (name, email, phone) VALUES (?, ?, ?)',
                    (name.strip(), email.strip(), phone))
        conn.commit()
        member_id = cur.lastrowid
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        row = cur.fetchone()
        conn.close()
        self._send_json(201, dict(row))

    def handle_put_member(self) -> None:
        member_id = self._get_int_id()
        if member_id is None:
            return
        data = self._get_json_body()
        if data is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Member not found')
            return
        fields = []
        params = []
        if 'name' in data:
            if not isinstance(data['name'], str) or not data['name'].strip():
                conn.close()
                self._send_error(400, 'name must be a non-empty string')
                return
            fields.append('name = ?')
            params.append(data['name'].strip())
        if 'email' in data:
            if not isinstance(data['email'], str) or not data['email'].strip():
                conn.close()
                self._send_error(400, 'email must be a non-empty string')
                return
            fields.append('email = ?')
            params.append(data['email'].strip())
        if 'phone' in data:
            if data['phone'] is not None and not isinstance(data['phone'], str):
                conn.close()
                self._send_error(400, 'phone must be a string')
                return
            fields.append('phone = ?')
            params.append(data['phone'])
        if not fields:
            conn.close()
            self._send_error(400, 'No valid fields to update')
            return
        params.append(member_id)
        query = f'UPDATE members SET {", ".join(fields)} WHERE id = ?'
        cur.execute(query, params)
        conn.commit()
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        row = cur.fetchone()
        conn.close()
        self._send_json(200, dict(row))

    def handle_delete_member(self) -> None:
        member_id = self._get_int_id()
        if member_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Member not found')
            return
        cur.execute('DELETE FROM members WHERE id = ?', (member_id,))
        conn.commit()
        conn.close()
        self._send_json(200, {'message': 'Member deleted'})

    # ---------------------- Loans ----------------------
    def handle_get_loans(self) -> None:
        page, limit = self._parse_page_limit()
        if page is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        query = 'SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?'
        cur.execute(query, (limit, (page - 1) * limit))
        rows = cur.fetchall()
        total = cur.execute('SELECT COUNT(*) FROM loans').fetchone()[0]
        conn.close()
        loans = [dict(row) for row in rows]
        self._send_json(200, {'page': page, 'limit': limit, 'total': total, 'items': loans})

    def handle_post_loan(self) -> None:
        data = self._get_json_body()
        if data is None:
            return
        member_id = data.get('member_id')
        book_id = data.get('book_id')
        if not isinstance(member_id, int) or member_id <= 0:
            self._send_error(400, 'member_id must be a positive integer')
            return
        if not isinstance(book_id, int) or book_id <= 0:
            self._send_error(400, 'book_id must be a positive integer')
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Member not found')
            return
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Book not found')
            return
        cur.execute('SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_at IS NULL', (member_id,))
        open_loans = cur.fetchone()[0]
        if open_loans >= 3:
            conn.close()
            self._send_error(409, 'Member has more than 3 open loans')
            return
        due_date = (datetime.now() + timedelta(days=14)).date().isoformat()
        cur.execute('INSERT INTO loans (member_id, book_id, due_date, returned_at) VALUES (?, ?, ?, NULL)',
                    (member_id, book_id, due_date))
        conn.commit()
        loan_id = cur.lastrowid
        cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
        row = cur.fetchone()
        conn.close()
        self._send_json(201, dict(row))

    def handle_post_return_loan(self) -> None:
        parts = self.path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'loans' or parts[1] != 'return':
            self._send_error(404, 'Not found')
            return
        try:
            loan_id = int(parts[2])
        except ValueError:
            self._send_error(400, 'loan_id must be an integer')
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            self._send_error(404, 'Loan not found')
            return
        if row['returned_at'] is not None:
            conn.close()
            self._send_error(409, 'Loan already returned')
            return
        returned_at = datetime.now().isoformat()
        cur.execute('UPDATE loans SET returned_at = ? WHERE id = ?', (returned_at, loan_id))
        conn.commit()
        conn.close()
        self._send_json(200, dict(row))

    def handle_put_loan(self) -> None:
        loan_id = self._get_int_id()
        if loan_id is None:
            return
        data = self._get_json_body()
        if data is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
        if not cur.fetchone():
            conn.close()
            self._send_error(404, 'Loan not found')
            return
        if 'due_date' in data:
            due_date = data['due_date']
            if not isinstance(due_date, str):
                conn.close()
                self._send_error(400, 'due_date must be a string in ISO format')
                return
            cur.execute('UPDATE loans SET due_date = ? WHERE id = ?', (due_date, loan_id))
            conn.commit()
            cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
            row = cur.fetchone()
            conn.close()
            self._send_json(200, dict(row))
        else:
            conn.close()
            self._send_error(400, 'due_date is required for update')

    def handle_delete_loan(self) -> None:
        loan_id = self._get_int_id()
        if loan_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            self._send_error(404, 'Loan not found')
            return
        if row['returned_at'] is not None:
            conn.close()
            self._send_error(409, 'Cannot delete returned loan')
            return
        cur.execute('DELETE FROM loans WHERE id = ?', (loan_id,))
        conn.commit()
        conn.close()
        self._send_json(200, {'message': 'Loan deleted'})

    def handle_get_book(self) -> None:
        book_id = self._get_int_id()
        if book_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM books WHERE id = ?', (book_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self._send_json(200, dict(row))
        else:
            self._send_error(404, 'Book not found')

    def handle_get_member(self) -> None:
        member_id = self._get_int_id()
        if member_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self._send_json(200, dict(row))
        else:
            self._send_error(404, 'Member not found')

    def handle_get_loan(self) -> None:
        loan_id = self._get_int_id()
        if loan_id is None:
            return
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM loans WHERE id = ?', (loan_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self._send_json(200, dict(row))
        else:
            self._send_error(404, 'Loan not found')


class TestLibraryAPI(TestCase):
    def setUp(self) -> None:
        self.db_fd, self.db_path = tempfile.mkstemp()
        os.close(self.db_fd)
        LibraryHandler.DB_PATH = self.db_path
        init_db()
        self.server = http.server.HTTPServer(('localhost', 0), LibraryHandler)
        self.port = self.server.server_address[1]
        self.base_url = f'http://localhost:{self.port}'

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)

    def _request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> http.server.BaseHTTPRequestHandler:
        url = self.base_url + path
        req = urllib.request.Request(url, method=method)
        if data is not None:
            req.add_header('Content-Type', 'application/json')
            req.data = json.dumps(data).encode('utf-8')
        try:
            with urllib.request.urlopen(req) as resp:
                body = resp.read().decode('utf-8')
                return resp.status, json.loads(body)
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8')
            return e.code, json.loads(body)

    def test_books_crud(self) -> None:
        status, book = self._request('POST', '/books', {'title': '1984', 'author': 'Orwell', 'isbn': '9781234567890', 'published_year': 1949})
        self.assertEqual(status, 201)
        self.assertEqual(book['title'], '1984')
        book_id = book['id']

        status, book = self._request('GET', f'/books/{book_id}')
        self.assertEqual(status, 200)
        self.assertEqual(book['id'], book_id)

        status, updated = self._request('PUT', f'/books/{book_id}', {'title': '1984 Updated'})
        self.assertEqual(status, 200)
        self.assertEqual(updated['title'], '1984 Updated')

        status, _ = self._request('DELETE', f'/books/{book_id}')
        self.assertEqual(status, 200)

        status, _ = self._request('GET', f'/books/{book_id}')
        self.assertEqual(status, 404)

    def test_books_list_paging_search(self) -> None:
        self._request('POST', '/books', {'title': 'Book A', 'author': 'Author A'})
        self._request('POST', '/books', {'title': 'Book B', 'author': 'Author B'})
        status, data = self._request('GET', '/books?page=1&limit=1')
        self.assertEqual(status, 200)
        self.assertEqual(data['limit'], 1)
        self.assertEqual(len(data['items']), 1)
        self.assertEqual(data['total'], 2)

        status, data = self._request('GET', '/books?search=Book')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['items']), 2)

    def test_members_crud(self) -> None:
        status, member = self._request('POST', '/members', {'name': 'John Doe', 'email': 'john@example.com', 'phone': '123'})
        self.assertEqual(status, 201)
        member_id = member['id']

        status, member = self._request('GET', f'/members/{member_id}')
        self.assertEqual(status, 200)
        self.assertEqual(member['name'], 'John Doe')

        status, updated = self._request('PUT', f'/members/{member_id}', {'email': 'john.doe@example.com'})
        self.assertEqual(status, 200)
        self.assertEqual(updated['email'], 'john.doe@example.com')

        status, _ = self._request('DELETE', f'/members/{member_id}')
        self.assertEqual(status, 200)

    def test_loans_borrow_return(self) -> None:
        book = self._request('POST', '/books', {'title': 'Loan Book', 'author': 'Author'})[1]
        member = self._request('POST', '/members', {'name': 'Borrower', 'email': 'borrower@example.com'})[1]
        member_id = member['id']
        book_id = book['id']

        status, loan = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        self.assertEqual(status, 201)
        self.assertEqual(loan['member_id'], member_id)
        self.assertEqual(loan['book_id'], book_id)
        loan_id = loan['id']

        status, returned = self._request('POST', f'/loans/return/{loan_id}')
        self.assertEqual(status, 200)
        self.assertIsNotNone(returned['returned_at'])

        status, _ = self._request('POST', f'/loans/return/{loan_id}')
        self.assertEqual(status, 409)

    def test_loans_limit_open_loans(self) -> None:
        book = self._request('POST', '/books', {'title': 'Book', 'author': 'Author'})[1]
        member = self._request('POST', '/members', {'name': 'Member', 'email': 'member@example.com'})[1]
        member_id = member['id']
        book_id = book['id']

        for i in range(3):
            status, _ = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
            self.assertEqual(status, 201)

        status, _ = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        self.assertEqual(status, 409)

    def test_input_validation(self) -> None:
        status, _ = self._request('POST', '/books', {'title': '', 'author': 'Author'})
        self.assertEqual(status, 400)

        status, _ = self._request('POST', '/books', {'title': 'Title', 'author': 123})
        self.assertEqual(status, 400)

        status, _ = self._request('POST', '/members', {'name': 'Name'})
        self.assertEqual(status, 400)

        status, _ = self._request('GET', '/nonexistent/123')
        self.assertEqual(status, 404)

        status, _ = self._request('POST', '/loans', {'member_id': 999, 'book_id': 999})
        self.assertEqual(status, 404)

    def test_method_not_allowed(self) -> None:
        status, _ = self._request('PATCH', '/books/1')
        self.assertEqual(status, 404)


if __name__ == '__main__':
    main()
