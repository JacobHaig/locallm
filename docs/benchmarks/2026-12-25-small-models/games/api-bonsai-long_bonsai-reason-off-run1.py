import json
import sqlite3
import threading
import time
import unittest
import uuid
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs


class LibraryDB:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()

    def _init_db(self) -> None:
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    isbn TEXT UNIQUE
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    member_id INTEGER NOT NULL,
                    loan_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    return_date TEXT,
                    FOREIGN KEY (book_id) REFERENCES books(id),
                    FOREIGN KEY (member_id) REFERENCES members(id)
                )
            """)
            conn.commit()
            conn.close()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_book(self, title: str, author: str, isbn: Optional[str] = None) -> Dict[str, Any]:
        with self.lock:
            conn = self._get_conn()
            try:
                if isbn:
                    cur = conn.execute("INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)", (title, author, isbn))
                else:
                    cur = conn.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))
                conn.commit()
                book_id = cur.lastrowid
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                return self._row_to_dict(row)
            except sqlite3.IntegrityError:
                return {"error": "Book with this ISBN already exists"}
            finally:
                conn.close()

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            conn = self._get_conn()
            try:
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                return self._row_to_dict(row) if row else None
            finally:
                conn.close()

    def update_book(self, book_id: int, title: Optional[str] = None, author: Optional[str] = None, isbn: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self.lock:
            conn = self._get_conn()
            try:
                if not self.get_book(book_id):
                    return None
                fields = []
                values = []
                if title is not None:
                    fields.append("title = ?")
                    values.append(title)
                if author is not None:
                    fields.append("author = ?")
                    values.append(author)
                if isbn is not None:
                    fields.append("isbn = ?")
                    values.append(isbn)
                if not fields:
                    return self.get_book(book_id)
                values.append(book_id)
                conn.execute(f"UPDATE books SET {', '.join(fields)} WHERE id = ?", values)
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def delete_book(self, book_id: int) -> bool:
        with self.lock:
            conn = self._get_conn()
            try:
                # Check if book is currently on loan
                loan_count = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)).fetchone()[0]
                if loan_count > 0:
                    return False
                cur = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def list_books(self, page: int = 1, page_size: int = 10, title: Optional[str] = None, author: Optional[str] = None) -> Tuple[List[Dict[str, Any]], int, int]:
        with self.lock:
            conn = self._get_conn()
            try:
                query = "SELECT * FROM books"
                params: List[Any] = []
                if title:
                    query += " WHERE title LIKE ?"
                    params.append(f"%{title}%")
                if author:
                    if title:
                        query += " AND author LIKE ?"
                    else:
                        query += " WHERE author LIKE ?"
                    params.append(f"%{author}%")
                total = conn.execute(query, params).fetchone()[0] if not (title or author) else conn.execute(query, params).fetchone()[0]
                # Recalculate total properly
                if title or author:
                    count_query = "SELECT COUNT(*) FROM books"
                    count_params: List[Any] = []
                    if title:
                        count_query += " WHERE title LIKE ?"
                        count_params.append(f"%{title}%")
                    if author:
                        if title:
                            count_query += " AND author LIKE ?"
                        else:
                            count_query += " WHERE author LIKE ?"
                        count_params.append(f"%{author}%")
                    total = conn.execute(count_query, count_params).fetchone()[0]
                else:
                    total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                
                offset = (page - 1) * page_size
                query += " ORDER BY id LIMIT ? OFFSET ?"
                params.extend([page_size, offset])
                rows = conn.execute(query, params).fetchall()
                books = [self._row_to_dict(row) for row in rows]
                return books, total, page_size
            finally:
                conn.close()

    def create_member(self, name: str, email: str) -> Dict[str, Any]:
        with self.lock:
            conn = self._get_conn()
            try:
                cur = conn.execute("INSERT INTO members (name, email) VALUES (?, ?)", (name, email))
                conn.commit()
                member_id = cur.lastrowid
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                return self._row_to_dict(row)
            except sqlite3.IntegrityError:
                return {"error": "Member with this email already exists"}
            finally:
                conn.close()

    def get_member(self, member_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            conn = self._get_conn()
            try:
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                return self._row_to_dict(row) if row else None
            finally:
                conn.close()

    def update_member(self, member_id: int, name: Optional[str] = None, email: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self.lock:
            conn = self._get_conn()
            try:
                if not self.get_member(member_id):
                    return None
                fields = []
                values = []
                if name is not None:
                    fields.append("name = ?")
                    values.append(name)
                if email is not None:
                    fields.append("email = ?")
                    values.append(email)
                if not fields:
                    return self.get_member(member_id)
                values.append(member_id)
                conn.execute(f"UPDATE members SET {', '.join(fields)} WHERE id = ?", values)
                conn.commit()
                row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def delete_member(self, member_id: int) -> bool:
        with self.lock:
            conn = self._get_conn()
            try:
                # Check if member has open loans
                loan_count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL", (member_id,)).fetchone()[0]
                if loan_count > 0:
                    return False
                cur = conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def list_members(self, page: int = 1, page_size: int = 10) -> Tuple[List[Dict[str, Any]], int, int]:
        with self.lock:
            conn = self._get_conn()
            try:
                total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
                offset = (page - 1) * page_size
                rows = conn.execute("SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)).fetchall()
                members = [self._row_to_dict(row) for row in rows]
                return members, total, page_size
            finally:
                conn.close()

    def borrow_book(self, book_id: int, member_id: int, due_date: Optional[str] = None) -> Dict[str, Any]:
        with self.lock:
            conn = self._get_conn()
            try:
                # Check if book exists
                book = self.get_book(book_id)
                if not book:
                    return {"error": "Book not found"}
                # Check if member exists
                member = self.get_member(member_id)
                if not member:
                    return {"error": "Member not found"}
                # Check if book is already on loan
                loan_count = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND return_date IS NULL", (book_id,)).fetchone()[0]
                if loan_count > 0:
                    return {"error": "Book is already on loan"}
                # Check member's open loans limit
                open_loans = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL", (member_id,)).fetchone()[0]
                if open_loans >= 3:
                    return {"error": "Member has reached the maximum of 3 open loans"}
                # Set due date if not provided
                if due_date is None:
                    due_date = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")
                loan_date = datetime.now().strftime("%Y-%m-%d")
                cur = conn.execute("INSERT INTO loans (book_id, member_id, loan_date, due_date) VALUES (?, ?, ?, ?)", (book_id, member_id, loan_date, due_date))
                conn.commit()
                loan_id = cur.lastrowid
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def return_book(self, loan_id: int) -> Dict[str, Any]:
        with self.lock:
            conn = self._get_conn()
            try:
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                if not row:
                    return {"error": "Loan not found"}
                if row["return_date"] is not None:
                    return {"error": "Book has already been returned"}
                return_date = datetime.now().strftime("%Y-%m-%d")
                conn.execute("UPDATE loans SET return_date = ? WHERE id = ?", (return_date, loan_id))
                conn.commit()
                row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def list_loans(self, page: int = 1, page_size: int = 10, member_id: Optional[int] = None, book_id: Optional[int] = None) -> Tuple[List[Dict[str, Any]], int, int]:
        with self.lock:
            conn = self._get_conn()
            try:
                query = "SELECT * FROM loans"
                params: List[Any] = []
                if member_id:
                    query += " WHERE member_id = ?"
                    params.append(member_id)
                if book_id:
                    if member_id:
                        query += " AND book_id = ?"
                    else:
                        query += " WHERE book_id = ?"
                    params.append(book_id)
                if member_id or book_id:
                    count_query = "SELECT COUNT(*) FROM loans"
                    count_params: List[Any] = []
                    if member_id:
                        count_query += " WHERE member_id = ?"
                        count_params.append(member_id)
                    if book_id:
                        if member_id:
                            count_query += " AND book_id = ?"
                        else:
                            count_query += " WHERE book_id = ?"
                        count_params.append(book_id)
                    total = conn.execute(count_query, count_params).fetchone()[0]
                else:
                    total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
                
                offset = (page - 1) * page_size
                query += " ORDER BY id LIMIT ? OFFSET ?"
                params.extend([page_size, offset])
                rows = conn.execute(query, params).fetchall()
                loans = [self._row_to_dict(row) for row in rows]
                return loans, total, page_size
            finally:
                conn.close()

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        return dict(row)


class LibraryHandler(BaseHTTPRequestHandler):
    db: LibraryDB = None  # Type: LibraryDB

    def _send_json(self, data: Dict[str, Any], status_code: int = 200) -> None:
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return None
            body = self.rfile.read(content_length)
            return json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def _get_query_params(self) -> Dict[str, str]:
        parsed = urlparse(self.path)
        return parse_qs(parsed.query)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        params = self._get_query_params()

        if path == "/books":
            self._handle_list_books(params)
        elif path.startswith("/books/"):
            self._handle_get_book(path)
        elif path == "/members":
            self._handle_list_members(params)
        elif path.startswith("/members/"):
            self._handle_get_member(path)
        elif path == "/loans":
            self._handle_list_loans(params)
        elif path.startswith("/loans/"):
            self._handle_get_loan(path)
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        body = self._read_json_body()

        if body is None:
            self._send_json({"error": "Invalid or missing JSON body"}, 400)
            return

        if path == "/books":
            self._handle_create_book(body)
        elif path == "/members":
            self._handle_create_member(body)
        elif path == "/loans/borrow":
            self._handle_borrow_book(body)
        elif path == "/loans/return":
            self._handle_return_book(body)
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        body = self._read_json_body()

        if body is None:
            self._send_json({"error": "Invalid or missing JSON body"}, 400)
            return

        if path.startswith("/books/"):
            self._handle_update_book(path, body)
        elif path.startswith("/members/"):
            self._handle_update_member(path, body)
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path.startswith("/books/"):
            self._handle_delete_book(path)
        elif path.startswith("/members/"):
            self._handle_delete_member(path)
        elif path.startswith("/loans/"):
            self._handle_delete_loan(path)
        else:
            self._send_json({"error": "Not found"}, 404)

    def _handle_list_books(self, params: Dict[str, str]) -> None:
        try:
            page = int(params.get("page", ["1"])[0])
            page_size = int(params.get("page_size", ["10"])[0])
            title = params.get("title", [None])[0]
            author = params.get("author", [None])[0]
            if page < 1:
                page = 1
            if page_size < 1:
                page_size = 1
            books, total, actual_page_size = self.db.list_books(page, page_size, title, author)
            self._send_json({
                "books": books,
                "total": total,
                "page": page,
                "page_size": actual_page_size,
                "total_pages": (total + actual_page_size - 1) // actual_page_size if total > 0 else 0
            })
        except (ValueError, KeyError):
            self._send_json({"error": "Invalid page or page_size parameter"}, 400)

    def _handle_get_book(self, path: str) -> None:
        try:
            book_id = int(path.split("/")[-1])
            book = self.db.get_book(book_id)
            if book:
                self._send_json(book)
            else:
                self._send_json({"error": "Book not found"}, 404)
        except ValueError:
            self._send_json({"error": "Invalid book ID"}, 400)

    def _handle_create_book(self, body: Dict[str, Any]) -> None:
        title = body.get("title")
        author = body.get("author")
        isbn = body.get("isbn")
        if not title or not author:
            self._send_json({"error": "Title and author are required"}, 400)
            return
        if not isinstance(title, str) or not isinstance(author, str):
            self._send_json({"error": "Title and author must be strings"}, 400)
            return
        if isbn is not None and not isinstance(isbn, str):
            self._send_json({"error": "ISBN must be a string"}, 400)
            return
        result = self.db.create_book(title, author, isbn)
        if "error" in result:
            self._send_json(result, 409)
        else:
            self._send_json(result, 201)

    def _handle_update_book(self, path: str, body: Dict[str, Any]) -> None:
        try:
            book_id = int(path.split("/")[-1])
        except ValueError:
            self._send_json({"error": "Invalid book ID"}, 400)
            return
        title = body.get("title")
        author = body.get("author")
        isbn = body.get("isbn")
        if title is not None and not isinstance(title, str):
            self._send_json({"error": "Title must be a string"}, 400)
            return
        if author is not None and not isinstance(author, str):
            self._send_json({"error": "Author must be a string"}, 400)
            return
        if isbn is not None and not isinstance(isbn, str):
            self._send_json({"error": "ISBN must be a string"}, 400)
            return
        result = self.db.update_book(book_id, title, author, isbn)
        if result is None:
            self._send_json({"error": "Book not found"}, 404)
        else:
            self._send_json(result)

    def _handle_delete_book(self, path: str) -> None:
        try:
            book_id = int(path.split("/")[-1])
        except ValueError:
            self._send_json({"error": "Invalid book ID"}, 400)
            return
        if self.db.delete_book(book_id):
            self._send_json({"message": "Book deleted"})
        else:
            self._send_json({"error": "Book not found or has open loans"}, 409)

    def _handle_list_members(self, params: Dict[str, str]) -> None:
        try:
            page = int(params.get("page", ["1"])[0])
            page_size = int(params.get("page_size", ["10"])[0])
            if page < 1:
                page = 1
            if page_size < 1:
                page_size = 1
            members, total, actual_page_size = self.db.list_members(page, page_size)
            self._send_json({
                "members": members,
                "total": total,
                "page": page,
                "page_size": actual_page_size,
                "total_pages": (total + actual_page_size - 1) // actual_page_size if total > 0 else 0
            })
        except (ValueError, KeyError):
            self._send_json({"error": "Invalid page or page_size parameter"}, 400)

    def _handle_get_member(self, path: str) -> None:
        try:
            member_id = int(path.split("/")[-1])
            member = self.db.get_member(member_id)
            if member:
                self._send_json(member)
            else:
                self._send_json({"error": "Member not found"}, 404)
        except ValueError:
            self._send_json({"error": "Invalid member ID"}, 400)

    def _handle_create_member(self, body: Dict[str, Any]) -> None:
        name = body.get("name")
        email = body.get("email")
        if not name or not email:
            self._send_json({"error": "Name and email are required"}, 400)
            return
        if not isinstance(name, str) or not isinstance(email, str):
            self._send_json({"error": "Name and email must be strings"}, 400)
            return
        result = self.db.create_member(name, email)
        if "error" in result:
            self._send_json(result, 409)
        else:
            self._send_json(result, 201)

    def _handle_update_member(self, path: str, body: Dict[str, Any]) -> None:
        try:
            member_id = int(path.split("/")[-1])
        except ValueError:
            self._send_json({"error": "Invalid member ID"}, 400)
            return
        name = body.get("name")
        email = body.get("email")
        if name is not None and not isinstance(name, str):
            self._send_json({"error": "Name must be a string"}, 400)
            return
        if email is not None and not isinstance(email, str):
            self._send_json({"error": "Email must be a string"}, 400)
            return
        result = self.db.update_member(member_id, name, email)
        if result is None:
            self._send_json({"error": "Member not found"}, 404)
        else:
            self._send_json(result)

    def _handle_delete_member(self, path: str) -> None:
        try:
            member_id = int(path.split("/")[-1])
        except ValueError:
            self._send_json({"error": "Invalid member ID"}, 400)
            return
        if self.db.delete_member(member_id):
            self._send_json({"message": "Member deleted"})
        else:
            self._send_json({"error": "Member not found or has open loans"}, 409)

    def _handle_list_loans(self, params: Dict[str, str]) -> None:
        try:
            page = int(params.get("page", ["1"])[0])
            page_size = int(params.get("page_size", ["10"])[0])
            member_id = params.get("member_id", [None])[0]
            book_id = params.get("book_id", [None])[0]
            if page < 1:
                page = 1
            if page_size < 1:
                page_size = 1
            member_id = int(member_id) if member_id else None
            book_id = int(book_id) if book_id else None
            loans, total, actual_page_size = self.db.list_loans(page, page_size, member_id, book_id)
            self._send_json({
                "loans": loans,
                "total": total,
                "page": page,
                "page_size": actual_page_size,
                "total_pages": (total + actual_page_size - 1) // actual_page_size if total > 0 else 0
            })
        except (ValueError, KeyError):
            self._send_json({"error": "Invalid page or page_size parameter"}, 400)

    def _handle_get_loan(self, path: str) -> None:
        try:
            loan_id = int(path.split("/")[-1])
            loans, _, _ = self.db.list_loans(1, 1000)
            loan = next((l for l in loans if l["id"] == loan_id), None)
            if loan:
                self._send_json(loan)
            else:
                self._send_json({"error": "Loan not found"}, 404)
        except ValueError:
            self._send_json({"error": "Invalid loan ID"}, 400)

    def _handle_borrow_book(self, body: Dict[str, Any]) -> None:
        book_id = body.get("book_id")
        member_id = body.get("member_id")
        due_date = body.get("due_date")
        if book_id is None or member_id is None:
            self._send_json({"error": "book_id and member_id are required"}, 400)
            return
        if not isinstance(book_id, int) or not isinstance(member_id, int):
            self._send_json({"error": "book_id and member_id must be integers"}, 400)
            return
        if due_date is not None and not isinstance(due_date, str):
            self._send_json({"error": "due_date must be a string"}, 400)
            return
        result = self.db.borrow_book(book_id, member_id, due_date)
        if "error" in result:
            self._send_json(result, 409)
        else:
            self._send_json(result, 201)

    def _handle_return_book(self, body: Dict[str, Any]) -> None:
        loan_id = body.get("loan_id")
        if loan_id is None:
            self._send_json({"error": "loan_id is required"}, 400)
            return
        if not isinstance(loan_id, int):
            self._send_json({"error": "loan_id must be an integer"}, 400)
            return
        result = self.db.return_book(loan_id)
        if "error" in result:
            self._send_json(result, 409)
        else:
            self._send_json(result)

    def _handle_delete_loan(self, path: str) -> None:
        try:
            loan_id = int(path.split("/")[-1])
            # Loans cannot be deleted, only returned
            self._send_json({"error": "Loans cannot be deleted, use return endpoint"}, 405)
        except ValueError:
            self._send_json({"error": "Invalid loan ID"}, 400)

    def log_message(self, format: str, *args: Any) -> None:
        pass  # Suppress default logging


def start_server(db: LibraryDB) -> ThreadingHTTPServer:
    handler = type("LibraryHandler", (LibraryHandler,), {"db": db})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    return server


class LibraryAPITest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = LibraryDB(":memory:")
        self.server = start_server(self.db)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
        import urllib.request
        import urllib.error
        url = self.base_url + path
        data = json.dumps(body).encode("utf-8") if body else None
        req = urllib.request.Request(url, data=data, method=method)
        if body:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_create_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien", "isbn": "978-0-547-92822-7"})
        self.assertEqual(status, 201)
        self.assertIn("id", data)
        self.assertEqual(data["title"], "The Hobbit")
        self.assertEqual(data["author"], "J.R.R. Tolkien")

    def test_create_book_missing_fields(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_book_duplicate_isbn(self) -> None:
        self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien", "isbn": "978-0-547-92822-7"})
        status, data = self._request("POST", "/books", {"title": "Another Book", "author": "Someone", "isbn": "978-0-547-92822-7"})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_get_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("GET", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "The Hobbit")

    def test_get_book_not_found(self) -> None:
        status, data = self._request("GET", "/books/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_update_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("PUT", f"/books/{book_id}", {"title": "The Hobbit (Updated)"})
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "The Hobbit (Updated)")

    def test_update_book_not_found(self) -> None:
        status, data = self._request("PUT", "/books/99999", {"title": "New Title"})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_delete_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 200)
        self.assertIn("message", data)

    def test_delete_book_with_loans(self) -> None:
        status, data = self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        status, data = self._request("DELETE", f"/books/{book_id}")
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_list_books(self) -> None:
        self._request("POST", "/books", {"title": "Book 1", "author": "Author 1"})
        self._request("POST", "/books", {"title": "Book 2", "author": "Author 2"})
        self._request("POST", "/books", {"title": "Book 3", "author": "Author 3"})
        status, data = self._request("GET", "/books?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 3)
        self.assertEqual(data["total"], 3)

    def test_list_books_paging(self) -> None:
        for i in range(15):
            self._request("POST", "/books", {"title": f"Book {i}", "author": f"Author {i}"})
        status, data = self._request("GET", "/books?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 10)
        self.assertEqual(data["total"], 15)
        self.assertEqual(data["total_pages"], 2)
        status, data = self._request("GET", "/books?page=2&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 5)

    def test_list_books_search_title(self) -> None:
        self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "The Lord of the Rings", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "1984", "author": "George Orwell"})
        status, data = self._request("GET", "/books?title=Hobbit")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 1)
        self.assertEqual(data["books"][0]["title"], "The Hobbit")

    def test_list_books_search_author(self) -> None:
        self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "The Lord of the Rings", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "1984", "author": "George Orwell"})
        status, data = self._request("GET", "/books?author=Tolkien")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 2)

    def test_list_books_search_both(self) -> None:
        self._request("POST", "/books", {"title": "The Hobbit", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "The Lord of the Rings", "author": "J.R.R. Tolkien"})
        self._request("POST", "/books", {"title": "1984", "author": "George Orwell"})
        status, data = self._request("GET", "/books?title=Hobbit&author=Tolkien")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["books"]), 1)

    def test_create_member(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        self.assertEqual(status, 201)
        self.assertIn("id", data)
        self.assertEqual(data["name"], "John Doe")
        self.assertEqual(data["email"], "john@example.com")

    def test_create_member_missing_fields(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe"})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_create_member_duplicate_email(self) -> None:
        self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        status, data = self._request("POST", "/members", {"name": "Jane Doe", "email": "john@example.com"})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_get_member(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("GET", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "John Doe")

    def test_get_member_not_found(self) -> None:
        status, data = self._request("GET", "/members/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_update_member(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("PUT", f"/members/{member_id}", {"name": "John Smith"})
        self.assertEqual(status, 200)
        self.assertEqual(data["name"], "John Smith")

    def test_update_member_not_found(self) -> None:
        status, data = self._request("PUT", "/members/99999", {"name": "New Name"})
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_delete_member(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 200)
        self.assertIn("message", data)

    def test_delete_member_with_loans(self) -> None:
        status, data = self._request("POST", "/members", {"name": "John Doe", "email": "john@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        status, data = self._request("DELETE", f"/members/{member_id}")
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_list_members(self) -> None:
        self._request("POST", "/members", {"name": "Member 1", "email": "m1@example.com"})
        self._request("POST", "/members", {"name": "Member 2", "email": "m2@example.com"})
        self._request("POST", "/members", {"name": "Member 3", "email": "m3@example.com"})
        status, data = self._request("GET", "/members?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["members"]), 3)
        self.assertEqual(data["total"], 3)

    def test_list_members_paging(self) -> None:
        for i in range(15):
            self._request("POST", "/members", {"name": f"Member {i}", "email": f"m{i}@example.com"})
        status, data = self._request("GET", "/members?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["members"]), 10)
        self.assertEqual(data["total"], 15)
        self.assertEqual(data["total_pages"], 2)
        status, data = self._request("GET", "/members?page=2&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["members"]), 5)

    def test_borrow_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        self.assertIn("id", data)
        self.assertEqual(data["book_id"], book_id)
        self.assertEqual(data["member_id"], member_id)
        self.assertIn("due_date", data)

    def test_borrow_book_missing_fields(self) -> None:
        status, data = self._request("POST", "/loans/borrow", {"book_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_borrow_book_not_found(self) -> None:
        status, data = self._request("POST", "/loans/borrow", {"book_id": 99999, "member_id": 1})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_book_already_loaned(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 1", "email": "m1@example.com"})
        self.assertEqual(status, 201)
        member_id1 = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 2", "email": "m2@example.com"})
        self.assertEqual(status, 201)
        member_id2 = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id1})
        self.assertEqual(status, 201)
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id2})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_borrow_book_max_loans(self) -> None:
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        for i in range(3):
            status, data = self._request("POST", "/books", {"title": f"Book {i}", "author": "Author"})
            self.assertEqual(status, 201)
            book_id = data["id"]
            status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
            self.assertEqual(status, 201)
        status, data = self._request("POST", "/books", {"title": "Book 3", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_return_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        loan_id = data["id"]
        status, data = self._request("POST", "/loans/return", {"loan_id": loan_id})
        self.assertEqual(status, 200)
        self.assertIsNotNone(data["return_date"])

    def test_return_book_not_found(self) -> None:
        status, data = self._request("POST", "/loans/return", {"loan_id": 99999})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_return_book_already_returned(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        loan_id = data["id"]
        self._request("POST", "/loans/return", {"loan_id": loan_id})
        status, data = self._request("POST", "/loans/return", {"loan_id": loan_id})
        self.assertEqual(status, 409)
        self.assertIn("error", data)

    def test_list_loans(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        status, data = self._request("GET", "/loans?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["loans"]), 1)
        self.assertEqual(data["total"], 1)

    def test_list_loans_by_member(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book 1", "author": "Author"})
        self.assertEqual(status, 201)
        book_id1 = data["id"]
        status, data = self._request("POST", "/books", {"title": "Book 2", "author": "Author"})
        self.assertEqual(status, 201)
        book_id2 = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 1", "email": "m1@example.com"})
        self.assertEqual(status, 201)
        member_id1 = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 2", "email": "m2@example.com"})
        self.assertEqual(status, 201)
        member_id2 = data["id"]
        self._request("POST", "/loans/borrow", {"book_id": book_id1, "member_id": member_id1})
        self._request("POST", "/loans/borrow", {"book_id": book_id2, "member_id": member_id2})
        status, data = self._request("GET", f"/loans?member_id={member_id1}")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["loans"]), 1)
        self.assertEqual(data["loans"][0]["book_id"], book_id1)

    def test_list_loans_by_book(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book 1", "author": "Author"})
        self.assertEqual(status, 201)
        book_id1 = data["id"]
        status, data = self._request("POST", "/books", {"title": "Book 2", "author": "Author"})
        self.assertEqual(status, 201)
        book_id2 = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 1", "email": "m1@example.com"})
        self.assertEqual(status, 201)
        member_id1 = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member 2", "email": "m2@example.com"})
        self.assertEqual(status, 201)
        member_id2 = data["id"]
        self._request("POST", "/loans/borrow", {"book_id": book_id1, "member_id": member_id1})
        self._request("POST", "/loans/borrow", {"book_id": book_id2, "member_id": member_id2})
        status, data = self._request("GET", f"/loans?book_id={book_id1}")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["loans"]), 1)
        self.assertEqual(data["loans"][0]["book_id"], book_id1)

    def test_list_loans_paging(self) -> None:
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        for i in range(15):
            status, data = self._request("POST", "/books", {"title": f"Book {i}", "author": "Author"})
            self.assertEqual(status, 201)
            book_id = data["id"]
            self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        status, data = self._request("GET", "/loans?page=1&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["loans"]), 10)
        self.assertEqual(data["total"], 15)
        self.assertEqual(data["total_pages"], 2)
        status, data = self._request("GET", "/loans?page=2&page_size=10")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["loans"]), 5)

    def test_get_loan(self) -> None:
        status, data = self._request("POST", "/books", {"title": "Book", "author": "Author"})
        self.assertEqual(status, 201)
        book_id = data["id"]
        status, data = self._request("POST", "/members", {"name": "Member", "email": "m@example.com"})
        self.assertEqual(status, 201)
        member_id = data["id"]
        status, data = self._request("POST", "/loans/borrow", {"book_id": book_id, "member_id": member_id})
        self.assertEqual(status, 201)
        loan_id = data["id"]
        status, data = self._request("GET", f"/loans/{loan_id}")
        self.assertEqual(status, 200)
        self.assertEqual(data["id"], loan_id)

    def test_get_loan_not_found(self) -> None:
        status, data = self._request("GET", "/loans/99999")
        self.assertEqual(status, 404)
        self.assertIn("error", data)

    def test_invalid_id(self) -> None:
        status, data = self._request("GET", "/books/abc")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_invalid_page(self) -> None:
        status, data = self._request("GET", "/books?page=abc")
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_not_found_endpoint(self) -> None:
        status, data = self._request("GET", "/nonexistent")
        self.assertEqual(status, 404)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
