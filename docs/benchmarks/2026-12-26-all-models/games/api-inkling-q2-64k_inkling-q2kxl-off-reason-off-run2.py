```python
from __future__ import annotations

import json
import math
import os
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import urlparse, parse_qs


SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT,
    status TEXT NOT NULL DEFAULT 'open'
);
"""


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        self.message = message


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class LibraryServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], db_path: str) -> None:
        super().__init__(address, LibraryHandler)
        self.db_path = db_path
        conn = sqlite3.connect(self.db_path)
        conn.executescript(SCHEMA)
        conn.close()


class LibraryHandler(BaseHTTPRequestHandler):
    server: LibraryServer

    def log_message(self, *args: Any) -> None:
        pass

    def do_GET(self) -> None:
        self._handle('GET')

    def do_POST(self) -> None:
        self._handle('POST')

    def do_PUT(self) -> None:
        self._handle('PUT')

    def do_DELETE(self) -> None:
        self._handle('DELETE')

    def _handle(self, method: str) -> None:
        try:
            parts = [p for p in urlparse(self.path).path.split('/') if p]
            if not parts:
                raise ApiError(404, 'Not found')
            resource = parts[0]
            if resource == 'books':
                self._books(method, parts[1:])
            elif resource == 'members':
                self._members(method, parts[1:])
            elif resource == 'loans':
                self._loans(method, parts[1:])
            else:
                raise ApiError(404, 'Not found')
        except ApiError as e:
            self._json(e.status, {'error': e.message})
        except Exception:
            self._json(500, {'error': 'Internal error'})

    def _json(self, status: int, obj: dict) -> None:
        if status == 204:
            self.send_response(204)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        payload = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _body(self) -> dict:
        length = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(length) if length else b''
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ApiError(400, 'Invalid JSON body')
        if not isinstance(data, dict):
            raise ApiError(400, 'JSON body must be an object')
        return data

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.server.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _parse_id(self, s: str) -> int:
        try:
            v = int(s)
        except ValueError:
            raise ApiError(400, 'Invalid id')
        if v < 1:
            raise ApiError(400, 'Invalid id')
        return v

    def _req_str(self, data: dict, key: str) -> str:
        v = data.get(key)
        if not isinstance(v, str) or not v.strip():
            raise ApiError(400, f'{key} is required and must be a non-empty string')
        return v.strip()

    def _req_int(self, data: dict, key: str) -> int:
        v = data.get(key)
        if isinstance(v, bool) or not isinstance(v, int):
            raise ApiError(400, f'{key} is required and must be an integer')
        return v

    def _opt_int(self, data: dict, key: str) -> Optional[int]:
        if key not in data:
            return None
        v = data[key]
        if v is None:
            return None
        if isinstance(v, bool) or not isinstance(v, int):
            raise ApiError(400, f'{key} must be an integer')
        return v

    def _int_param(self, qs: dict, name: str, default: int, minimum: int, maximum: Optional[int] = None) -> int:
        raw = qs.get(name, [None])[0]
        if raw is None:
            return default
        try:
            v = int(raw)
        except ValueError:
            raise ApiError(400, f'{name} must be an integer')
        if v < minimum:
            raise ApiError(400, f'{name} must be >= {minimum}')
        if maximum is not None and v > maximum:
            raise ApiError(400, f'{name} must be <= {maximum}')
        return v

    def _books(self, method: str, parts: list[str]) -> None:
        if not parts:
            if method == 'GET':
                return self._list_books()
            if method == 'POST':
                return self._create_book()
            raise ApiError(405, 'Method not allowed')
        if len(parts) == 1:
            book_id = self._parse_id(parts[0])
            if method == 'GET':
                return self._get_book(book_id)
            if method == 'PUT':
                return self._update_book(book_id)
            if method == 'DELETE':
                return self._delete_book(book_id)
            raise ApiError(405, 'Method not allowed')
        raise ApiError(404, 'Not found')

    def _list_books(self) -> None:
        qs = parse_qs(urlparse(self.path).query)
        page = self._int_param(qs, 'page', 1, 1)
        per_page = self._int_param(qs, 'per_page', 10, 1, 100)
        q = (qs.get('q', [''])[0] or '').strip()
        conn = self._conn()
        where = ''
        params: list[Any] = []
        if q:
            where = "WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\'"
            like = '%' + q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            params = [like, like]
        total = conn.execute(f'SELECT COUNT(*) c FROM books {where}', params).fetchone()['c']
        rows = conn.execute(
            f'SELECT * FROM books {where} ORDER BY id LIMIT ? OFFSET ?',
            params + [per_page, (page - 1) * per_page]
        ).fetchall()
        conn.close()
        self._json(200, {
            'items': [dict(r) for r in rows],
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': math.ceil(total / per_page) if total else 0
        })

    def _create_book(self) -> None:
        data = self._body()
        title = self._req_str(data, 'title')
        author = self._req_str(data, 'author')
        year = self._opt_int(data, 'year')
        conn = self._conn()
        cur = conn.execute(
            'INSERT INTO books(title, author, year, created_at) VALUES (?,?,?,?)',
            (title, author, year, now_iso())
        )
        conn.commit()
        row = conn.execute('SELECT * FROM books WHERE id=?', (cur.lastrowid,)).fetchone()
        conn.close()
        self._json(201, dict(row))

    def _get_book(self, book_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
        conn.close()
        if not row:
            raise ApiError(404, 'Book not found')
        self._json(200, dict(row))

    def _update_book(self, book_id: int) -> None:
        data = self._body()
        if 'title' not in data and 'author' not in data and 'year' not in data:
            raise ApiError(400, 'Provide at least one field to update')
        conn = self._conn()
        row = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
        if not row:
            conn.close()
            raise ApiError(404, 'Book not found')
        title = self._req_str(data, 'title') if 'title' in data else row['title']
        author = self._req_str(data, 'author') if 'author' in data else row['author']
        year = self._opt_int(data, 'year') if 'year' in data else row['year']
        conn.execute('UPDATE books SET title=?, author=?, year=? WHERE id=?', (title, author, year, book_id))
        conn.commit()
        row = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
        conn.close()
        self._json(200, dict(row))

    def _delete_book(self, book_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
        if not row:
            conn.close()
            raise ApiError(404, 'Book not found')
        open_loans = conn.execute(
            "SELECT COUNT(*) c FROM loans WHERE book_id=? AND status='open'", (book_id,)
        ).fetchone()['c']
        if open_loans:
            conn.close()
            raise ApiError(409, 'Book has open loans')
        conn.execute('DELETE FROM books WHERE id=?', (book_id,))
        conn.commit()
        conn.close()
        self._json(204, {})

    def _members(self, method: str, parts: list[str]) -> None:
        if not parts:
            if method == 'GET':
                return self._list_members()
            if method == 'POST':
                return self._create_member()
            raise ApiError(405, 'Method not allowed')
        if len(parts) == 1:
            member_id = self._parse_id(parts[0])
            if method == 'GET':
                return self._get_member(member_id)
            if method == 'PUT':
                return self._update_member(member_id)
            if method == 'DELETE':
                return self._delete_member(member_id)
            raise ApiError(405, 'Method not allowed')
        raise ApiError(404, 'Not found')

    def _list_members(self) -> None:
        qs = parse_qs(urlparse(self.path).query)
        page = self._int_param(qs, 'page', 1, 1)
        per_page = self._int_param(qs, 'per_page', 10, 1, 100)
        conn = self._conn()
        total = conn.execute('SELECT COUNT(*) c FROM members').fetchone()['c']
        rows = conn.execute(
            'SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?',
            (per_page, (page - 1) * per_page)
        ).fetchall()
        conn.close()
        self._json(200, {
            'items': [dict(r) for r in rows],
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': math.ceil(total / per_page) if total else 0
        })

    def _create_member(self) -> None:
        data = self._body()
        name = self._req_str(data, 'name')
        email = data.get('email')
        if email is not None and (not isinstance(email, str) or not email.strip()):
            raise ApiError(400, 'email must be a non-empty string')
        email = email.strip() if isinstance(email, str) else None
        conn = self._conn()
        cur = conn.execute(
            'INSERT INTO members(name, email, created_at) VALUES (?,?,?)',
            (name, email, now_iso())
        )
        conn.commit()
        row = conn.execute('SELECT * FROM members WHERE id=?', (cur.lastrowid,)).fetchone()
        conn.close()
        self._json(201, dict(row))

    def _get_member(self, member_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM members WHERE id=?', (member_id,)).fetchone()
        conn.close()
        if not row:
            raise ApiError(404, 'Member not found')
        self._json(200, dict(row))

    def _update_member(self, member_id: int) -> None:
        data = self._body()
        if 'name' not in data and 'email' not in data:
            raise ApiError(400, 'Provide at least one field to update')
        conn = self._conn()
        row = conn.execute('SELECT * FROM members WHERE id=?', (member_id,)).fetchone()
        if not row:
            conn.close()
            raise ApiError(404, 'Member not found')
        name = self._req_str(data, 'name') if 'name' in data else row['name']
        email = row['email']
        if 'email' in data:
            v = data['email']
            if v is None:
                email = None
            elif not isinstance(v, str) or not v.strip():
                conn.close()
                raise ApiError(400, 'email must be a non-empty string')
            else:
                email = v.strip()
        conn.execute('UPDATE members SET name=?, email=? WHERE id=?', (name, email, member_id))
        conn.commit()
        row = conn.execute('SELECT * FROM members WHERE id=?', (member_id,)).fetchone()
        conn.close()
        self._json(200, dict(row))

    def _delete_member(self, member_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM members WHERE id=?', (member_id,)).fetchone()
        if not row:
            conn.close()
            raise ApiError(404, 'Member not found')
        open_loans = conn.execute(
            "SELECT COUNT(*) c FROM loans WHERE member_id=? AND status='open'", (member_id,)
        ).fetchone()['c']
        if open_loans:
            conn.close()
            raise ApiError(409, 'Member has open loans')
        conn.execute('DELETE FROM members WHERE id=?', (member_id,))
        conn.commit()
        conn.close()
        self._json(204, {})

    def _loans(self, method: str, parts: list[str]) -> None:
        if not parts:
            if method == 'GET':
                return self._list_loans()
            if method == 'POST':
                return self._borrow()
            raise ApiError(405, 'Method not allowed')
        if len(parts) == 1:
            loan_id = self._parse_id(parts[0])
            if method == 'GET':
                return self._get_loan(loan_id)
            raise ApiError(405, 'Method not allowed')
        if len(parts) == 2 and parts[1] == 'return':
            loan_id = self._parse_id(parts[0])
            if method == 'POST':
                return self._return_loan(loan_id)
            raise ApiError(405, 'Method not allowed')
        raise ApiError(404, 'Not found')

    def _list_loans(self) -> None:
        qs = parse_qs(urlparse(self.path).query)
        page = self._int_param(qs, 'page', 1, 1)
        per_page = self._int_param(qs, 'per_page', 10, 1, 100)
        conn = self._conn()
        total = conn.execute('SELECT COUNT(*) c FROM loans').fetchone()['c']
        rows = conn.execute(
            'SELECT loans.*, books.title AS book_title, members.name AS member_name '
            'FROM loans JOIN books ON books.id=loans.book_id JOIN members ON members.id=loans.member_id '
            'ORDER BY loans.id LIMIT ? OFFSET ?',
            (per_page, (page - 1) * per_page)
        ).fetchall()
        conn.close()
        self._json(200, {
            'items': [dict(r) for r in rows],
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': math.ceil(total / per_page) if total else 0
        })

    def _borrow(self) -> None:
        data = self._body()
        member_id = self._req_int(data, 'member_id')
        book_id = self._req_int(data, 'book_id')
        due_date = data.get('due_date')
        if due_date is None:
            due_date = (datetime.now(timezone.utc) + timedelta(days=14)).date().isoformat()
        elif not isinstance(due_date, str):
            raise ApiError(400, 'due_date must be a string (YYYY-MM-DD)')
        else:
            try:
                datetime.strptime(due_date, '%Y-%m-%d')
            except ValueError:
                raise ApiError(400, 'due_date must be YYYY-MM-DD')
        conn = self._conn()
        member = conn.execute('SELECT * FROM members WHERE id=?', (member_id,)).fetchone()
        if not member:
            conn.close()
            raise ApiError(404, 'Member not found')
        book = conn.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone()
        if not book:
            conn.close()
            raise ApiError(404, 'Book not found')
        open_count = conn.execute(
            "SELECT COUNT(*) c FROM loans WHERE member_id=? AND status='open'", (member_id,)
        ).fetchone()['c']
        if open_count >= 3:
            conn.close()
            raise ApiError(409, 'Member has reached the limit of 3 open loans')
        book_open = conn.execute(
            "SELECT COUNT(*) c FROM loans WHERE book_id=? AND status='open'", (book_id,)
        ).fetchone()['c']
        if book_open:
            conn.close()
            raise ApiError(409, 'Book is already on loan')
        cur = conn.execute(
            'INSERT INTO loans(book_id, member_id, borrowed_at, due_date, status) VALUES (?,?,?,?,?)',
            (book_id, member_id, now_iso(), due_date, 'open')
        )
        conn.commit()
        row = conn.execute('SELECT * FROM loans WHERE id=?', (cur.lastrowid,)).fetchone()
        conn.close()
        self._json(201, dict(row))

    def _get_loan(self, loan_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM loans WHERE id=?', (loan_id,)).fetchone()
        conn.close()
        if not row:
            raise ApiError(404, 'Loan not found')
        self._json(200, dict(row))

    def _return_loan(self, loan_id: int) -> None:
        conn = self._conn()
        row = conn.execute('SELECT * FROM loans WHERE id=?', (loan_id,)).fetchone()
        if not row:
            conn.close()
            raise ApiError(404, 'Loan not found')
        if row['status'] == 'returned':
            conn.close()
            raise ApiError(409, 'Loan already returned')
        returned_at = now_iso()
        conn.execute("UPDATE loans SET status='returned', returned_at=? WHERE id=?", (returned_at, loan_id))
        conn.commit()
        row = conn.execute('SELECT * FROM loans WHERE id=?', (loan_id,)).fetchone()
        conn.close()
        self._json(200, dict(row))


class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, 'library.db')
        self.server = LibraryServer(('127.0.0.1', 0), self.db_path)
        self.port = self.server.server_address[1]
        self.base = f'http://127.0.0.1:{self.port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def req(self, method: str, path: str, body: Optional[dict] = None) -> tuple[int, dict]:
        url = self.base + path
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(r) as resp:
                if resp.status == 204:
                    return 204, {}
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            return e.code, json.loads(raw) if raw else {}

    def test_books_crud_search_paging(self) -> None:
        status, book = self.req('POST', '/books', {'title': 'Dune', 'author': 'Frank Herbert', 'year': 1965})
        self.assertEqual(status, 201)
        self.assertEqual(book['title'], 'Dune')
        book_id = book['id']

        status, _ = self.req('POST', '/books', {'author': 'No Title'})
        self.assertEqual(status, 400)

        status, _ = self.req('POST', '/books', {'title': 'Bad Year', 'author': 'X', 'year': 'old'})
        self.assertEqual(status, 400)

        status, listing = self.req('GET', '/books')
        self.assertEqual(status, 200)
        self.assertEqual(listing['total'], 1)

        status, found = self.req('GET', '/books?q=dune')
        self.assertEqual(status, 200)
        self.assertEqual(len(found['items']), 1)

        status, found = self.req('GET', '/books?q=herbert')
        self.assertEqual(status, 200)
        self.assertEqual(len(found['items']), 1)

        status, found = self.req('GET', '/books?q=zzz')
        self.assertEqual(status, 200)
        self.assertEqual(len(found['items']), 0)

        status, one = self.req('GET', f'/books/{book_id}')
        self.assertEqual(status, 200)
        self.assertEqual(one['id'], book_id)

        status, _ = self.req('GET', '/books/9999')
        self.assertEqual(status, 404)

        status, updated = self.req('PUT', f'/books/{book_id}', {'author': 'F. Herbert'})
        self.assertEqual(status, 200)
        self.assertEqual(updated['author'], 'F. Herbert')

        status, _ = self.req('PUT', f'/books/{book_id}', {})
        self.assertEqual(status, 400)

        status, _ = self.req('PUT', '/books/9999', {'title': 'X'})
        self.assertEqual(status, 404)

        status, _ = self.req('GET', '/books?page=1&per_page=1')
        self.assertEqual(status, 200)

        status, _ = self.req('GET', '/books?page=0')
        self.assertEqual(status, 400)

        status, _ = self.req('DELETE', f'/books/{book_id}')
        self.assertEqual(status, 204)

        status, _ = self.req('GET', f'/books/{book_id}')
        self.assertEqual(status, 404)

    def test_members_crud(self) -> None:
        status, member = self.req('POST', '/members', {'name': 'Alice', 'email': 'alice@example.com'})
        self.assertEqual(status, 201)
        member_id = member['id']

        status, _ = self.req('POST', '/members', {'email': 'x@example.com'})
        self.assertEqual(status, 400)

        status, listing = self.req('GET', '/members')
        self.assertEqual(status, 200)
        self.assertEqual(listing['total'], 1)

        status, one = self.req('GET', f'/members/{member_id}')
        self.assertEqual(status, 200)
        self.assertEqual(one['name'], 'Alice')

        status, updated = self.req('PUT', f'/members/{member_id}', {'email': 'new@example.com'})
        self.assertEqual(status, 200)
        self.assertEqual(updated['email'], 'new@example.com')

        status, _ = self.req('PUT', f'/members/{member_id}', {})
        self.assertEqual(status, 400)

        status, _ = self.req('GET', '/members/9999')
        self.assertEqual(status, 404)

        status, _ = self.req('DELETE', f'/members/{member_id}')
        self.assertEqual(status, 204)

        status, _ = self.req('GET', f'/members/{member_id}')
        self.assertEqual(status, 404)

    def test_loans_borrow_return_limit(self) -> None:
        status, member = self.req('POST', '/members', {'name': 'Bob'})
        self.assertEqual(status, 201)
        member_id = member['id']

        book_ids = []
        for i in range(4):
            status, book = self.req('POST', '/books', {'title': f'Book {i}', 'author': 'Author'})
            self.assertEqual(status, 201)
            book_ids.append(book['id'])

        status, loan = self.req('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[0]})
        self.assertEqual(status, 201)
        self.assertEqual(loan['status'], 'open')
        self.assertTrue(loan['due_date'])

        status, _ = self.req('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[0]})
        self.assertEqual(status, 409)

        status, _ = self.req('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[1]})
        self.assertEqual(status, 201)
        status, _ = self.req('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[2]})
        self.assertEqual(status, 201)
        status, _ = self.req('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[3]})
        self.assertEqual(status, 409)

        status, listing = self.req('GET',