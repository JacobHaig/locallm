import http.server
import sqlite3
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import unittest
import threading
import urllib.request
import urllib.error
from urllib.parse import urlparse, parse_qs


def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.execute('''
        CREATE TABLE books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE
        )
    ''')
    conn.execute('''
        CREATE TABLE members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE
        )
    ''')
    conn.execute('''
        CREATE TABLE loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            returned INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(member_id) REFERENCES members(id),
            FOREIGN KEY(book_id) REFERENCES books(id)
        )
    ''')
    conn.commit()
    return conn


def make_handler(db: sqlite3.Connection) -> type:
    class LibraryHandler(http.server.BaseHTTPRequestHandler):
        db = db

        def _send_json(self, status: int, obj: Any) -> None:
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(obj).encode('utf-8'))

        def _get_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get('Content-Length', 0))
            if length == 0:
                raise ValueError("Request body is empty")
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode('utf-8'))
            except json.JSONDecodeError:
                raise ValueError("Invalid JSON")
            if not isinstance(data, dict):
                raise ValueError("JSON body must be an object")
            return data

        def _paging_params(self, query: Dict[str, str]) -> Tuple[int, int]:
            try:
                page = int(query.get('page', ['1'])[0])
                limit = int(query.get('limit', ['20'])[0])
            except ValueError:
                raise ValueError("page and limit must be integers")
            if page < 1 or limit < 1 or limit > 100:
                raise ValueError("page >= 1 and limit between 1 and 100")
            return page, limit

        def _list_books(self, query: Dict[str, str]) -> None:
            try:
                page, limit = self._paging_params(query)
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            q = query.get('q', [''])[0].strip()
            sql = "SELECT * FROM books WHERE 1=1"
            params: List[Any] = []
            if q:
                sql += " AND (title LIKE ? OR author LIKE ?)"
                params.extend([f"%{q}%", f"%{q}%"])
            sql += " ORDER BY id ASC"
            total = self.db.execute(sql, params).fetchone()[0]
            offset = (page - 1) * limit
            rows = self.db.execute(sql + " LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
            data = [dict(row) for row in rows]
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total, "total_pages": total_pages})

        def _get_book(self, book_id: int, query: Dict[str, str]) -> None:
            row = self.db.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Book not found"})
                return
            self._send_json(200, dict(row))

        def _create_book(self) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            title = body.get('title')
            author = body.get('author')
            if not isinstance(title, str) or not title.strip():
                self._send_json(400, {"error": "title is required and must be a non-empty string"})
                return
            if not isinstance(author, str) or not author.strip():
                self._send_json(400, {"error": "author is required and must be a non-empty string"})
                return
            isbn = body.get('isbn')
            if isbn is not None and not isinstance(isbn, str):
                self._send_json(400, {"error": "isbn must be a string"})
                return
            try:
                if isbn is not None:
                    cur = self.db.execute("INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)", [title.strip(), author.strip(), isbn])
                else:
                    cur = self.db.execute("INSERT INTO books (title, author) VALUES (?, ?)", [title.strip(), author.strip()])
                self.db.commit()
                book_id = cur.lastrowid
                row = self.db.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
                self._send_json(201, dict(row))
            except sqlite3.IntegrityError:
                self._send_json(400, {"error": "isbn already exists"})

        def _update_book(self, book_id: int) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            if not body:
                self._send_json(400, {"error": "JSON body must contain fields to update"})
                return
            existing = self.db.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
            if existing is None:
                self._send_json(404, {"error": "Book not found"})
                return
            title = body.get('title')
            author = body.get('author')
            isbn = body.get('isbn')
            params = []
            if title is not None or author is not None or isbn is not None:
                if title is not None:
                    if not isinstance(title, str) or not title.strip():
                        self._send_json(400, {"error": "title must be a non-empty string"})
                        return
                    params.append(title.strip())
                if author is not None:
                    if not isinstance(author, str) or not author.strip():
                        self._send_json(400, {"error": "author must be a non-empty string"})
                        return
                    params.append(author.strip())
                if isbn is not None:
                    if not isinstance(isbn, str):
                        self._send_json(400, {"error": "isbn must be a string"})
                        return
                    params.append(isbn)
                sql = "UPDATE books SET "
                if title is not None: sql += "title = ?, "
                if author is not None: sql += "author = ?, "
                if isbn is not None: sql += "isbn = ?, "
                sql = sql.rstrip(", ") + " WHERE id = ?"
                params.append(book_id)
                self.db.execute(sql, params)
                self.db.commit()
                row = self.db.execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
                self._send_json(200, dict(row))
            else:
                self._send_json(400, {"error": "No valid fields provided"})

        def _delete_book(self, book_id: int) -> None:
            exists = self.db.execute("SELECT id FROM books WHERE id = ?", [book_id]).fetchone()
            if exists is None:
                self._send_json(404, {"error": "Book not found"})
                return
            self.db.execute("DELETE FROM books WHERE id = ?", [book_id])
            self.db.commit()
            self._send_json(200, {"id": book_id})

        def _list_members(self, query: Dict[str, str]) -> None:
            try:
                page, limit = self._paging_params(query)
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            sql = "SELECT * FROM members WHERE 1=1"
            params: List[Any] = []
            name = query.get('name', [''])[0].strip()
            if name:
                sql += " AND name LIKE ?"
                params.append(f"%{name}%")
            sql += " ORDER BY id ASC"
            total = self.db.execute(sql, params).fetchone()[0]
            offset = (page - 1) * limit
            rows = self.db.execute(sql + " LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
            data = [dict(row) for row in rows]
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total, "total_pages": total_pages})

        def _get_member(self, member_id: int, query: Dict[str, str]) -> None:
            row = self.db.execute("SELECT * FROM members WHERE id = ?", [member_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Member not found"})
                return
            self._send_json(200, dict(row))

        def _create_member(self) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            name = body.get('name')
            if not isinstance(name, str) or not name.strip():
                self._send_json(400, {"error": "name is required and must be a non-empty string"})
                return
            email = body.get('email')
            if email is not None and not isinstance(email, str):
                self._send_json(400, {"error": "email must be a string"})
                return
            try:
                if email is not None:
                    cur = self.db.execute("INSERT INTO members (name, email) VALUES (?, ?)", [name.strip(), email])
                else:
                    cur = self.db.execute("INSERT INTO members (name) VALUES (?)", [name.strip()])
                self.db.commit()
                member_id = cur.lastrowid
                row = self.db.execute("SELECT * FROM members WHERE id = ?", [member_id]).fetchone()
                self._send_json(201, dict(row))
            except sqlite3.IntegrityError:
                self._send_json(400, {"error": "email already exists"})

        def _update_member(self, member_id: int) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            if not body:
                self._send_json(400, {"error": "JSON body must contain fields to update"})
                return
            existing = self.db.execute("SELECT * FROM members WHERE id = ?", [member_id]).fetchone()
            if existing is None:
                self._send_json(404, {"error": "Member not found"})
                return
            name = body.get('name')
            email = body.get('email')
            params = []
            if name is not None or email is not None:
                if name is not None:
                    if not isinstance(name, str) or not name.strip():
                        self._send_json(400, {"error": "name must be a non-empty string"})
                        return
                    params.append(name.strip())
                if email is not None:
                    if not isinstance(email, str):
                        self._send_json(400, {"error": "email must be a string"})
                        return
                    params.append(email)
                sql = "UPDATE members SET "
                if name is not None: sql += "name = ?, "
                if email is not None: sql += "email = ?, "
                sql = sql.rstrip(", ") + " WHERE id = ?"
                params.append(member_id)
                self.db.execute(sql, params)
                self.db.commit()
                row = self.db.execute("SELECT * FROM members WHERE id = ?", [member_id]).fetchone()
                self._send_json(200, dict(row))
            else:
                self._send_json(400, {"error": "No valid fields provided"})

        def _delete_member(self, member_id: int) -> None:
            exists = self.db.execute("SELECT id FROM members WHERE id = ?", [member_id]).fetchone()
            if exists is None:
                self._send_json(404, {"error": "Member not found"})
                return
            self.db.execute("DELETE FROM members WHERE id = ?", [member_id])
            self.db.commit()
            self._send_json(200, {"id": member_id})

        def _list_loans(self, query: Dict[str, str]) -> None:
            try:
                page, limit = self._paging_params(query)
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            member_id_str = query.get('member_id', [''])[0]
            sql = "SELECT * FROM loans WHERE 1=1"
            params: List[Any] = []
            if member_id_str:
                try:
                    member_id = int(member_id_str)
                except ValueError:
                    self._send_json(400, {"error": "member_id must be an integer"})
                    return
                sql += " AND member_id = ?"
                params.append(member_id)
            sql += " ORDER BY id ASC"
            total = self.db.execute(sql, params).fetchone()[0]
            offset = (page - 1) * limit
            rows = self.db.execute(sql + " LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
            data = [dict(row) for row in rows]
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            self._send_json(200, {"data": data, "page": page, "limit": limit, "total": total, "total_pages": total_pages})

        def _get_loan(self, loan_id: int, query: Dict[str, str]) -> None:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Loan not found"})
                return
            self._send_json(200, dict(row))

        def _create_loan(self) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            member_id = body.get('member_id')
            book_id = body.get('book_id')
            due_date = body.get('due_date')
            if not isinstance(member_id, int) or member_id < 1:
                self._send_json(400, {"error": "member_id must be a positive integer"})
                return
            if not isinstance(book_id, int) or book_id < 1:
                self._send_json(400, {"error": "book_id must be a positive integer"})
                return
            member = self.db.execute("SELECT id FROM members WHERE id = ?", [member_id]).fetchone()
            if member is None:
                self._send_json(404, {"error": "Member not found"})
                return
            book = self.db.execute("SELECT id FROM books WHERE id = ?", [book_id]).fetchone()
            if book is None:
                self._send_json(404, {"error": "Book not found"})
                return
            open_count = self.db.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned = 0", [member_id]).fetchone()[0]
            if open_count >= 3:
                self._send_json(409, {"error": "Member has too many open loans (max 3)"})
                return
            if due_date is None:
                due_date = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d')
            else:
                if not isinstance(due_date, str):
                    self._send_json(400, {"error": "due_date must be a string in YYYY-MM-DD format"})
                    return
                try:
                    datetime.strptime(due_date, '%Y-%m-%d')
                except ValueError:
                    self._send_json(400, {"error": "due_date must be a valid YYYY-MM-DD date"})
            cur = self.db.execute("INSERT INTO loans (member_id, book_id, due_date, returned) VALUES (?, ?, ?, 0)", [member_id, book_id, due_date])
            self.db.commit()
            loan_id = cur.lastrowid
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            self._send_json(201, dict(row))

        def _borrow_book(self) -> None:
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            member_id = body.get('member_id')
            book_id = body.get('book_id')
            if not isinstance(member_id, int) or member_id < 1:
                self._send_json(400, {"error": "member_id must be a positive integer"})
                return
            if not isinstance(book_id, int) or book_id < 1:
                self._send_json(400, {"error": "book_id must be a positive integer"})
                return
            member = self.db.execute("SELECT id FROM members WHERE id = ?", [member_id]).fetchone()
            if member is None:
                self._send_json(404, {"error": "Member not found"})
                return
            book = self.db.execute("SELECT id FROM books WHERE id = ?", [book_id]).fetchone()
            if book is None:
                self._send_json(404, {"error": "Book not found"})
                return
            open_count = self.db.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned = 0", [member_id]).fetchone()[0]
            if open_count >= 3:
                self._send_json(409, {"error": "Member has too many open loans (max 3)"})
                return
            due_date = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d')
            cur = self.db.execute("INSERT INTO loans (member_id, book_id, due_date, returned) VALUES (?, ?, ?, 0)", [member_id, book_id, due_date])
            self.db.commit()
            loan_id = cur.lastrowid
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            self._send_json(201, dict(row))

        def _return_loan(self, loan_id: int) -> None:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Loan not found"})
                return
            if row['returned'] == 1:
                self._send_json(409, {"error": "Loan already returned"})
                return
            self.db.execute("UPDATE loans SET returned = 1 WHERE id = ?", [loan_id])
            self.db.commit()
            updated = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            self._send_json(200, dict(updated))

        def _update_loan(self, loan_id: int) -> None:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Loan not found"})
                return
            try:
                body = self._get_json_body()
            except ValueError as e:
                self._send_json(400, {"error": str(e)})
                return
            params = []
            sql = ""
            if 'member_id' in body:
                member_id = body['member_id']
                if not isinstance(member_id, int) or member_id < 1:
                    self._send_json(400, {"error": "member_id must be a positive integer"})
                    return
                sql += "member_id = ?, "
                params.append(member_id)
            if 'book_id' in body:
                book_id = body['book_id']
                if not isinstance(book_id, int) or book_id < 1:
                    self._send_json(400, {"error": "book_id must be a positive integer"})
                    return
                sql += "book_id = ?, "
                params.append(book_id)
            if 'due_date' in body:
                due_date = body['due_date']
                if not isinstance(due_date, str):
                    self._send_json(400, {"error": "due_date must be a string in YYYY-MM-DD format"})
                    return
                try:
                    datetime.strptime(due_date, '%Y-%m-%d')
                except ValueError:
                    self._send_json(400, {"error": "due_date must be a valid YYYY-MM-DD date"})
                sql += "due_date = ?, "
                params.append(due_date)
            if not sql:
                self._send_json(400, {"error": "No valid fields provided"})
                return
            sql = sql.rstrip(", ") + " WHERE id = ?"
            params.append(loan_id)
            self.db.execute(sql, params)
            self.db.commit()
            updated = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            self._send_json(200, dict(updated))

        def _delete_loan(self, loan_id: int) -> None:
            row = self.db.execute("SELECT * FROM loans WHERE id = ?", [loan_id]).fetchone()
            if row is None:
                self._send_json(404, {"error": "Loan not found"})
                return
            self.db.execute("DELETE FROM loans WHERE id = ?", [loan_id])
            self.db.commit()
            self._send_json(200, {"id": loan_id})

        def _handle_get(self) -> None:
            path_parts = [p for p in self.path.split('/') if p]
            query = parse_qs(urlparse(self.path).query)
            if len(path_parts) < 2 or path_parts[0] != 'api':
                self._send_json(404, {"error": "Not found"})
                return
            resource = path_parts[1]
            if resource == 'books':
                if len(path_parts) == 2:
                    self._list_books(query)
                elif len(path_parts) == 3:
                    self._get_book(int(path_parts[2]), query)
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'members':
                if len(path_parts) == 2:
                    self._list_members(query)
                elif len(path_parts) == 3:
                    self._get_member(int(path_parts[2]), query)
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'loans':
                if len(path_parts) == 2:
                    self._list_loans(query)
                elif len(path_parts) == 3:
                    self._get_loan(int(path_parts[2]), query)
                else:
                    self._send_json(404, {"error": "Not found"})
            else:
                self._send_json(404, {"error": "Not found"})

        def _handle_post(self) -> None:
            path_parts = [p for p in self.path.split('/') if p]
            if len(path_parts) < 2 or path_parts[0] != 'api':
                self._send_json(404, {"error": "Not found"})
                return
            resource = path_parts[1]
            if resource == 'books':
                self._create_book()
            elif resource == 'members':
                self._create_member()
            elif resource == 'loans':
                if len(path_parts) == 2:
                    self._create_loan()
                elif len(path_parts) == 3 and path_parts[2] == 'borrow':
                    self._borrow_book()
                else:
                    self._send_json(404, {"error": "Not found"})
            else:
                self._send_json(404, {"error": "Not found"})

        def _handle_put(self) -> None:
            path_parts = [p for p in self.path.split('/') if p]
            if len(path_parts) < 2 or path_parts[0] != 'api':
                self._send_json(404, {"error": "Not found"})
                return
            resource = path_parts[1]
            if resource == 'books':
                if len(path_parts) == 3:
                    self._update_book(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'members':
                if len(path_parts) == 3:
                    self._update_member(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'loans':
                if len(path_parts) == 3:
                    self._update_loan(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            else:
                self._send_json(404, {"error": "Not found"})

        def _handle_delete(self) -> None:
            path_parts = [p for p in self.path.split('/') if p]
            if len(path_parts) < 2 or path_parts[0] != 'api':
                self._send_json(404, {"error": "Not found"})
                return
            resource = path_parts[1]
            if resource == 'books':
                if len(path_parts) == 3:
                    self._delete_book(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'members':
                if len(path_parts) == 3:
                    self._delete_member(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            elif resource == 'loans':
                if len(path_parts) == 3:
                    self._delete_loan(int(path_parts[2]))
                else:
                    self._send_json(404, {"error": "Not found"})
            else:
                self._send_json(404, {"error": "Not found"})

        def do_GET(self) -> None:
            self._handle_get()

        def do_POST(self) -> None:
            self._handle_post()

        def do_PUT(self) -> None:
            self._handle_put()

        def do_DELETE(self) -> None:
            self._handle_delete()

        def do_OPTIONS(self) -> None:
            self._send_json(200, {"Allow": "GET, POST, PUT, DELETE, OPTIONS"})

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return LibraryHandler


class TestLibraryAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.db = init_db()
        self.handler_class = make_handler(self.db)
        self.server = http.server.HTTPServer(('127.0.0.1', 0), self.handler_class)
        self.port = self.server.server_address[1]
        self.base_url = f'http://127.0.0.1:{self.port}/api'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        import time
        time.sleep(0.1)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1)

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        url = self.base_url + path
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                status = resp.status
                content = resp.read().decode('utf-8')
                return status, json.loads(content) if content else {}
        except urllib.error.HTTPError as e:
            content = e.read().decode('utf-8')
            try:
                return e.code, json.loads(content)
            except json.JSONDecodeError:
                return e.code, {}

    def test_list_books_empty(self) -> None:
        status, data = self._request('GET', '/books')
        self.assertEqual(status, 200)
        self.assertEqual(data['data'], [])
        self.assertEqual(data['total'], 0)
        self.assertEqual(data['total_pages'], 0)

    def test_create_book(self) -> None:
        status, data = self._request('POST', '/books', {'title': 'Python', 'author': 'John'})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertEqual(data['title'], 'Python')
        self.assertEqual(data['author'], 'John')
        status, data2 = self._request('GET', f'/books/{data["id"]}')
        self.assertEqual(status, 200)
        self.assertEqual(data2['title'], 'Python')

    def test_create_book_validation(self) -> None:
        status, data = self._request('POST', '/books', {'title': ''})
        self.assertEqual(status, 400)
        self.assertIn('error', data)
        status, data = self._request('POST', '/books', {'title': 123})
        self.assertEqual(status, 400)

    def test_get_book_not_found(self) -> None:
        status, data = self._request('GET', '/books/999')
        self.assertEqual(status, 404)
        self.assertIn('error', data)

    def test_update_book(self) -> None:
        status, data = self._request('POST', '/books', {'title': 'Old', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('PUT', f'/books/{book_id}', {'title': 'New'})
        self.assertEqual(status, 200)
        self.assertEqual(data['title'], 'New')
        status, data2 = self._request('GET', f'/books/{book_id}')
        self.assertEqual(data2['title'], 'New')

    def test_delete_book(self) -> None:
        status, data = self._request('POST', '/books', {'title': 'ToDelete', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('DELETE', f'/books/{book_id}')
        self.assertEqual(status, 200)
        self.assertEqual(data['id'], book_id)
        status, data = self._request('GET', f'/books/{book_id}')
        self.assertEqual(status, 404)

    def test_list_members_empty(self) -> None:
        status, data = self._request('GET', '/members')
        self.assertEqual(status, 200)
        self.assertEqual(data['data'], [])
        self.assertEqual(data['total'], 0)

    def test_create_member(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Alice', 'email': 'alice@example.com'})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertEqual(data['name'], 'Alice')
        self.assertEqual(data['email'], 'alice@example.com')

    def test_create_member_validation(self) -> None:
        status, data = self._request('POST', '/members', {'name': ''})
        self.assertEqual(status, 400)

    def test_get_member_not_found(self) -> None:
        status, data = self._request('GET', '/members/999')
        self.assertEqual(status, 404)
        self.assertIn('error', data)

    def test_update_member(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Old'})
        member_id = data['id']
        status, data = self._request('PUT', f'/members/{member_id}', {'name': 'New'})
        self.assertEqual(status, 200)
        self.assertEqual(data['name'], 'New')
        status, data2 = self._request('GET', f'/members/{member_id}')
        self.assertEqual(data2['name'], 'New')

    def test_delete_member(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'ToDelete'})
        member_id = data['id']
        status, data = self._request('DELETE', f'/members/{member_id}')
        self.assertEqual(status, 200)
        self.assertEqual(data['id'], member_id)
        status, data = self._request('GET', f'/members/{member_id}')
        self.assertEqual(status, 404)

    def test_list_loans_empty(self) -> None:
        status, data = self._request('GET', '/loans')
        self.assertEqual(status, 200)
        self.assertEqual(data['data'], [])
        self.assertEqual(data['total'], 0)

    def test_create_loan(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Member'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'Book', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertEqual(data['member_id'], member_id)
        self.assertEqual(data['book_id'], book_id)
        self.assertEqual(data['returned'], 0)

    def test_borrow_book(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Borrower'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'BorrowBook', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans/borrow', {'member_id': member_id, 'book_id': book_id})
        self.assertEqual(status, 201)
        self.assertIn('id', data)
        self.assertEqual(data['returned'], 0)
        self.assertRegex(data['due_date'], r'^\d{4}-\d{2}-\d{2}$')

    def test_return_loan(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Returner'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'ReturnBook', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        loan_id = data['id']
        status, data = self._request('POST', f'/loans/{loan_id}/return')
        self.assertEqual(status, 200)
        self.assertEqual(data['returned'], 1)
        status, data = self._request('GET', f'/loans/{loan_id}')
        self.assertEqual(data['returned'], 1)

    def test_return_already_returned(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Returner'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'ReturnBook', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        loan_id = data['id']
        status, data = self._request('POST', f'/loans/{loan_id}/return')
        self.assertEqual(status, 200)
        status, data = self._request('POST', f'/loans/{loan_id}/return')
        self.assertEqual(status, 409)

    def test_open_loans_limit(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'LimitMember'})
        member_id = data['id']
        book_ids = []
        for i in range(3):
            status, data = self._request('POST', '/books', {'title': f'Book {i}', 'author': 'Author'})
            book_ids.append(data['id'])
        for i in range(3):
            status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[i]})
            self.assertEqual(status, 201)
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_ids[0]})
        self.assertEqual(status, 409)
        self.assertIn('error', data)

    def test_update_loan(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Loaner'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'LoanBook', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        loan_id = data['id']
        new_due_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        status, data = self._request('PUT', f'/loans/{loan_id}', {'due_date': new_due_date})
        self.assertEqual(status, 200)
        self.assertEqual(data['due_date'], new_due_date)

    def test_delete_loan(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Deleter'})
        member_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'LoanBook', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        loan_id = data['id']
        status, data = self._request('DELETE', f'/loans/{loan_id}')
        self.assertEqual(status, 200)
        self.assertEqual(data['id'], loan_id)
        status, data = self._request('GET', f'/loans/{loan_id}')
        self.assertEqual(status, 404)

    def test_paging(self) -> None:
        for i in range(5):
            self._request('POST', '/books', {'title': f'Book {i}', 'author': 'Author'})
        status, data = self._request('GET', '/books?page=1&limit=2')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 2)
        self.assertEqual(data['total'], 5)
        self.assertEqual(data['total_pages'], 3)
        status, data = self._request('GET', '/books?page=3&limit=2')
        self.assertEqual(len(data['data']), 2)
        status, data = self._request('GET', '/books?page=4&limit=2')
        self.assertEqual(len(data['data']), 1)
        status, data = self._request('GET', '/books?page=0')
        self.assertEqual(status, 400)
        status, data = self._request('GET', '/books?limit=200')
        self.assertEqual(status, 400)

    def test_search_books(self) -> None:
        self._request('POST', '/books', {'title': 'Python Basics', 'author': 'John'})
        self._request('POST', '/books', {'title': 'Advanced Python', 'author': 'Jane'})
        status, data = self._request('GET', '/books?q=Python')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 2)
        status, data = self._request('GET', '/books?q=John')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 1)
        status, data = self._request('GET', '/books?q=NonExistent')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 0)

    def test_loans_paging(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Member'})
        member_id = data['id']
        for i in range(5):
            status, data = self._request('POST', '/books', {'title': f'Book {i}', 'author': 'Author'})
            book_id = data['id']
            status, data = self._request('POST', '/loans', {'member_id': member_id, 'book_id': book_id})
        status, data = self._request('GET', f'/loans?member_id={member_id}&page=1&limit=2')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 2)
        self.assertEqual(data['total'], 5)

    def test_loans_member_id_filter(self) -> None:
        status, data = self._request('POST', '/members', {'name': 'Member1'})
        member1_id = data['id']
        status, data = self._request('POST', '/members', {'name': 'Member2'})
        member2_id = data['id']
        status, data = self._request('POST', '/books', {'title': 'Book1', 'author': 'Author'})
        book_id = data['id']
        status, data = self._request('POST', '/loans', {'member_id': member1_id, 'book_id': book_id})
        loan_id = data['id']
        status, data = self._request('GET', f'/loans?member_id={member1_id}')
        self.assertEqual(status, 200)
        self.assertEqual(len(data['data']), 1)
        self.assertEqual(data['data'][0]['id'], loan_id)


if __name__ == '__main__':
    unittest.main()
