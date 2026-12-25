import json
import sqlite3
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

DATABASE_URL = "library.db"


class Database:
    def __init__(self, path: str = DATABASE_URL) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS books (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        author TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS members (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS loans (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        book_id INTEGER NOT NULL,
                        member_id INTEGER NOT NULL,
                        borrow_date TEXT NOT NULL,
                        due_date TEXT NOT NULL,
                        returned INTEGER NOT NULL DEFAULT 0,
                        FOREIGN KEY (book_id) REFERENCES books(id),
                        FOREIGN KEY (member_id) REFERENCES members(id)
                    );
                    """
                )
                conn.commit()

    @contextmanager
    def transaction(self):
        with self._lock:
            conn = self._connect()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def seed(self) -> None:
        with self.transaction() as conn:
            conn.execute("DELETE FROM loans")
            conn.execute("DELETE FROM members")
            conn.execute("DELETE FROM books")
            conn.executemany(
                "INSERT INTO books (title, author) VALUES (?, ?)",
                [
                    ("The Great Gatsby", "F. Scott Fitzgerald"),
                    ("To Kill a Mockingbird", "Harper Lee"),
                    ("1984", "George Orwell"),
                ],
            )
            conn.executemany(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                [
                    ("Alice", "alice@example.com"),
                    ("Bob", "bob@example.com"),
                ],
            )
            conn.commit()


class LibraryHandler(BaseHTTPRequestHandler):
    database: Database = None  # type: ignore[assignment]

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    # --- helpers ---------------------------------------------------------
    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    def _read_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            self._error(400, "Invalid JSON body")
            raise ValueError("invalid json")
        if not isinstance(data, dict):
            self._error(400, "JSON body must be an object")
            raise ValueError("not an object")
        return data

    def _get_query(self) -> Dict[str, Any]:
        query = {}
        for key, value in self.headers.items():
            if key.lower() == "content-length":
                continue
            if key.lower().startswith("x-"):
                continue
            if key.lower() in ("accept", "user-agent", "host"):
                continue
            query[key] = value
        return query

    def _parse_int(self, value: Optional[str], field: str) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            self._error(400, f"Field '{field}' must be an integer")
            raise ValueError(f"invalid {field}")

    def _validate_book(self, data: Dict[str, Any]) -> Dict[str, Any]:
        title = data.get("title")
        author = data.get("author")
        if not isinstance(title, str) or not title.strip():
            self._error(400, "Field 'title' is required and must be a non-empty string")
            raise ValueError("invalid title")
        if not isinstance(author, str) or not author.strip():
            self._error(400, "Field 'author' is required and must be a non-empty string")
            raise ValueError("invalid author")
        return {"title": title.strip(), "author": author.strip()}

    def _validate_member(self, data: Dict[str, Any]) -> Dict[str, Any]:
        name = data.get("name")
        email = data.get("email")
        if not isinstance(name, str) or not name.strip():
            self._error(400, "Field 'name' is required and must be a non-empty string")
            raise ValueError("invalid name")
        if not isinstance(email, str) or not email.strip():
            self._error(400, "Field 'email' is required and must be a non-empty string")
            raise ValueError("invalid email")
        return {"name": name.strip(), "email": email.strip()}

    def _validate_loan(self, data: Dict[str, Any]) -> Dict[str, Any]:
        book_id = data.get("book_id")
        member_id = data.get("member_id")
        if not isinstance(book_id, int) or book_id <= 0:
            self._error(400, "Field 'book_id' is required and must be a positive integer")
            raise ValueError("invalid book_id")
        if not isinstance(member_id, int) or member_id <= 0:
            self._error(400, "Field 'member_id' is required and must be a positive integer")
            raise ValueError("invalid member_id")
        return {"book_id": book_id, "member_id": member_id}

    def _check_open_loans(self, member_id: int) -> None:
        with self.database.transaction() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM loans WHERE member_id = ? AND returned = 0",
                (member_id,),
            ).fetchone()
        if row["cnt"] >= 3:
            self._error(409, "Member has reached the maximum of three open loans")
            raise ValueError("max loans reached")

    def _parse_page(self, query: Dict[str, Any]) -> int:
        page = query.get("page")
        if page is None:
            return 1
        try:
            page = int(page)
        except (TypeError, ValueError):
            self._error(400, "Field 'page' must be an integer")
            raise ValueError("invalid page")
        if page < 1:
            self._error(400, "Field 'page' must be >= 1")
            raise ValueError("invalid page")
        return page

    def _parse_per_page(self, query: Dict[str, Any]) -> int:
        per_page = query.get("per_page")
        if per_page is None:
            return 20
        try:
            per_page = int(per_page)
        except (TypeError, ValueError):
            self._error(400, "Field 'per_page' must be an integer")
            raise ValueError("invalid per_page")
        if per_page < 1:
            self._error(400, "Field 'per_page' must be >= 1")
            raise ValueError("invalid per_page")
        return per_page

    # --- routing ---------------------------------------------------------
    def _route(self) -> None:
        path = self.path.split("?")[0]
        method = self.command
        try:
            if path == "/books":
                if method == "GET":
                    self._list_books()
                elif method == "POST":
                    self._create_book()
                else:
                    self._error(405, "Method not allowed")
            elif path.startswith("/books/") and method == "GET":
                self._get_book(path)
            elif path.startswith("/books/") and method == "PUT":
                self._update_book(path)
            elif path.startswith("/books/") and method == "DELETE":
                self._delete_book(path)
            elif path == "/members":
                if method == "GET":
                    self._list_members()
                elif method == "POST":
                    self._create_member()
                else:
                    self._error(405, "Method not allowed")
            elif path.startswith("/members/") and method == "GET":
                self._get_member(path)
            elif path.startswith("/members/") and method == "PUT":
                self._update_member(path)
            elif path.startswith("/members/") and method == "DELETE":
                self._delete_member(path)
            elif path == "/loans":
                if method == "GET":
                    self._list_loans()
                elif method == "POST":
                    self._create_loan()
                else:
                    self._error(405, "Method not allowed")
            elif path.startswith("/loans/") and method == "GET":
                self._get_loan(path)
            elif path.startswith("/loans/") and method == "DELETE":
                self._delete_loan(path)
            else:
                self._error(404, "Not found")
        except ValueError:
            self._error(400, "Bad request")
        except sqlite3.IntegrityError as exc:
            self._error(409, f"Conflict: {exc}")
        except sqlite3.OperationalError as exc:
            self._error(500, f"Database error: {exc}")
        except BrokenPipeError:
            pass

    def do_GET(self) -> None:
        self._route()

    def do_POST(self) -> None:
        self._route()

    def do_PUT(self) -> None:
        self._route()

    def do_DELETE(self) -> None:
        self._route()

    # --- books -----------------------------------------------------------
    def _list_books(self) -> None:
        query = self._get_query()
        title = query.get("title")
        author = query.get("author")
        page = self._parse_page(query)
        per_page = self._parse_per_page(query)
        offset = (page - 1) * per_page
        with self.database.transaction() as conn:
            where = []
            params: List[Any] = []
            if title:
                where.append("LOWER(title) LIKE ?")
                params.append(f"%{title.lower()}%")
            if author:
                where.append("LOWER(author) LIKE ?")
                params.append(f"%{author.lower()}%")
            where_sql = (" WHERE " + " AND ".join(where)) if where else ""
            total = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM books{where_sql}", params
            ).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM books{where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()
        self._send_json(
            200,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page,
            },
        )

    def _create_book(self) -> None:
        data = self._read_body()
        validated = self._validate_book(data)
        with self.database.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO books (title, author) VALUES (?, ?)",
                (validated["title"], validated["author"]),
            )
            book_id = cursor.lastrowid
        self._send_json(201, {"id": book_id, **validated})

    def _get_book(self, path: str) -> None:
        book_id = self._parse_int(path.split("/")[-1], "book_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            self._error(404, "Book not found")
            return
        self._send_json(200, dict(row))

    def _update_book(self, path: str) -> None:
        book_id = self._parse_int(path.split("/")[-1], "book_id")
        data = self._read_body()
        validated = self._validate_book(data)
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return
            conn.execute(
                "UPDATE books SET title = ?, author = ? WHERE id = ?",
                (validated["title"], validated["author"], book_id),
            )
        self._send_json(200, {"id": book_id, **validated})

    def _delete_book(self, path: str) -> None:
        book_id = self._parse_int(path.split("/")[-1], "book_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if row is None:
                self._error(404, "Book not found")
                return
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self._send_json(204, {})

    # --- members ---------------------------------------------------------
    def _list_members(self) -> None:
        query = self._get_query()
        name = query.get("name")
        email = query.get("email")
        page = self._parse_page(query)
        per_page = self._parse_per_page(query)
        offset = (page - 1) * per_page
        with self.database.transaction() as conn:
            where = []
            params: List[Any] = []
            if name:
                where.append("LOWER(name) LIKE ?")
                params.append(f"%{name.lower()}%")
            if email:
                where.append("LOWER(email) LIKE ?")
                params.append(f"%{email.lower()}%")
            where_sql = (" WHERE " + " AND ".join(where)) if where else ""
            total = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM members{where_sql}", params
            ).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM members{where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()
        self._send_json(
            200,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page,
            },
        )

    def _create_member(self) -> None:
        data = self._read_body()
        validated = self._validate_member(data)
        with self.database.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO members (name, email) VALUES (?, ?)",
                (validated["name"], validated["email"]),
            )
            member_id = cursor.lastrowid
        self._send_json(201, {"id": member_id, **validated})

    def _get_member(self, path: str) -> None:
        member_id = self._parse_int(path.split("/")[-1], "member_id")
        with self.database.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
        if row is None:
            self._error(404, "Member not found")
            return
        self._send_json(200, dict(row))

    def _update_member(self, path: str) -> None:
        member_id = self._parse_int(path.split("/")[-1], "member_id")
        data = self._read_body()
        validated = self._validate_member(data)
        with self.database.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                self._error(404, "Member not found")
                return
            conn.execute(
                "UPDATE members SET name = ?, email = ? WHERE id = ?",
                (validated["name"], validated["email"], member_id),
            )
        self._send_json(200, {"id": member_id, **validated})

    def _delete_member(self, path: str) -> None:
        member_id = self._parse_int(path.split("/")[-1], "member_id")
        with self.database.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if row is None:
                self._error(404, "Member not found")
                return
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self._send_json(204, {})

    # --- loans -----------------------------------------------------------
    def _list_loans(self) -> None:
        query = self._get_query()
        book_id = query.get("book_id")
        member_id = query.get("member_id")
        page = self._parse_page(query)
        per_page = self._parse_per_page(query)
        offset = (page - 1) * per_page
        with self.database.transaction() as conn:
            where = []
            params: List[Any] = []
            if book_id:
                where.append("loans.book_id = ?")
                params.append(book_id)
            if member_id:
                where.append("loans.member_id = ?")
                params.append(member_id)
            where_sql = (" WHERE " + " AND ".join(where)) if where else ""
            total = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM loans{where_sql}", params
            ).fetchone()["cnt"]
            rows = conn.execute(
                f"SELECT * FROM loans{where_sql} ORDER BY id LIMIT ? OFFSET ?",
                params + [per_page, offset],
            ).fetchall()
        self._send_json(
            200,
            {
                "items": [dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page,
            },
        )

    def _create_loan(self) -> None:
        data = self._read_body()
        validated = self._validate_loan(data)
        with self.database.transaction() as conn:
            from datetime import datetime, timedelta

            borrow_date = datetime.now().isoformat()
            due_date = (datetime.now() + timedelta(days=14)).isoformat()
            conn.execute(
                "INSERT INTO loans (book_id, member_id, borrow_date, due_date, returned) "
                "VALUES (?, ?, ?, ?, 0)",
                (validated["book_id"], validated["member_id"], borrow_date, due_date),
            )
        self._send_json(201, {"message": "Loan created"})

    def _get_loan(self, path: str) -> None:
        loan_id = self._parse_int(path.split("/")[-1], "loan_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if row is None:
            self._error(404, "Loan not found")
            return
        self._send_json(200, dict(row))

    def _delete_loan(self, path: str) -> None:
        loan_id = self._parse_int(path.split("/")[-1], "loan_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return
            if row["returned"]:
                self._error(409, "Loan has already been returned")
                return
            conn.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
        self._send_json(200, {"message": "Loan returned"})

    def _borrow(self, path: str) -> None:
        loan_id = self._parse_int(path.split("/")[-1], "loan_id")
        data = self._read_body()
        member_id = data.get("member_id")
        if not isinstance(member_id, int) or member_id <= 0:
            self._error(400, "Field 'member_id' is required and must be a positive integer")
            raise ValueError("invalid member_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return
            if row["returned"]:
                self._error(409, "Loan has already been returned")
                return
            member_row = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if member_row is None:
                self._error(404, "Member not found")
                return
            self._check_open_loans(member_id)
            conn.execute(
                "UPDATE loans SET returned = 0 WHERE id = ?", (loan_id,)
            )
        self._send_json(200, {"message": "Loan borrowed"})

    def _return_loan(self, path: str) -> None:
        loan_id = self._parse_int(path.split("/")[-1], "loan_id")
        with self.database.transaction() as conn:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if row is None:
                self._error(404, "Loan not found")
                return
            if row["returned"]:
                self._error(409, "Loan has already been returned")
                return
            conn.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
        self._send_json(200, {"message": "Loan returned"})

    def _route_loans(self) -> None:
        path = self.path.split("?")[0]
        method = self.command
        try:
            if path == "/loans":
                if method == "GET":
                    self._list_loans()
                elif method == "POST":
                    self._create_loan()
                else:
                    self._error(405, "Method not allowed")
            elif path.startswith("/loans/"):
                loan_id = self._parse_int(path.split("/")[-1], "loan_id")
                if method == "GET":
                    self._get_loan(path)
                elif method == "PUT":
                    self._borrow(path)
                elif method == "DELETE":
                    self._return_loan(path)
                else:
                    self._error(405, "Method not allowed")
            else:
                self._error(404, "Not found")
        except ValueError:
            self._error(400, "Bad request")
        except sqlite3.IntegrityError as exc:
            self._error(409, f"Conflict: {exc}")
        except sqlite3.OperationalError as exc:
            self._error(500, f"Database error: {exc}")
        except BrokenPipeError:
            pass


def make_handler(database: Database) -> type[LibraryHandler]:
    handler = LibraryHandler
    handler.database = database
    return handler


class Server:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(database))

    @property
    def port(self) -> int:
        return self.httpd.server_address[1]

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def start(self) -> None:
        self.httpd.serve_forever()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def start_server(database: Database) -> Server:
    server = Server(database)
    threading.Thread(target=server.start, daemon=True).start()
    return server


def free_port() -> int:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


class LibraryTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.port = free_port()
        self.database = Database(":memory:")
        self.database.seed()
        self.server = Server(self.database)
        self.server.start()

    def tearDown(self) -> None:
        self.server.stop()

    def get(self, path: str, **params: Any) -> Tuple[int, Any]:
        query = ""
        if params:
            query = "?" + "&".join(f"{k}={v}" for k, v in params.items())
        response = self.urlopen(self.server.url(path + query), method="GET")
        return response

    def post(self, path: str, body: Any) -> Tuple[int, Any]:
        data = json.dumps(body).encode("utf-8")
        request = self.urlopen(
            self.server.url(path),
            method="POST",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        return request

    def put(self, path: str, body: Any) -> Tuple[int, Any]:
        data = json.dumps(body).encode("utf-8")
        request = self.urlopen(
            self.server.url(path),
            method="PUT",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        return request

    def delete(self, path: str) -> Tuple[int, Any]:
        request = self.urlopen(self.server.url(path), method="DELETE")
        return request

    def urlopen(self, url: str, method: str, data: Any = None, headers: Any = None) -> Any:
        import http.client

        parsed = urlsplit(url)
        headers = headers or {}
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        body = None
        if data is not None:
            if isinstance(data, (dict, list)):
                body = json.dumps(data).encode("utf-8")
            elif isinstance(data, str):
                body = data.encode("utf-8")
            else:
                body = data
        conn.request(method, parsed.path, body=body, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        status = response.status
        conn.close()
        if raw:
            try:
                return status, json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                return status, raw
        return status, None


def urlsplit(url: str) -> Any:
    from urllib.parse import urlsplit as _urlsplit

    return _urlsplit(url)


class BooksTest(LibraryTestBase):
    def test_list_all(self) -> None:
        status, body = self.get("/books")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(body["total"], 3)

    def test_list_paging(self) -> None:
        status, body = self.get("/books", page=1, per_page=2)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["page"], 1)
        self.assertEqual(body["per_page"], 2)
        self.assertEqual(body["total_pages"], 2)

    def test_list_paging_page2(self) -> None:
        status, body = self.get("/books", page=2, per_page=2)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["page"], 2)

    def test_search_title(self) -> None:
        status, body = self.get("/books", title="1984")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["title"], "1984")

    def test_search_author(self) -> None:
        status, body = self.get("/books", author="Orwell")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["author"], "George Orwell")

    def test_search_combined(self) -> None:
        status, body = self.get("/books", title="great", author="fitzgerald")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)

    def test_create_book(self) -> None:
        status, body = self.post("/books", {"title": "Dune", "author": "Frank Herbert"})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Dune")
        self.assertEqual(body["author"], "Frank Herbert")
        self.assertIn("id", body)

    def test_create_book_missing_fields(self) -> None:
        status, body = self.post("/books", {"title": "Only Title"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_empty_title(self) -> None:
        status, body = self.post("/books", {"title": "   ", "author": "Nobody"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_type(self) -> None:
        status, body = self.post("/books", {"title": 123, "author": "x"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_book_invalid_json(self) -> None:
        status, body = self.post(
            "/books",
            b"{not valid json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_get_book(self) -> None:
        status, body = self.get("/books/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "The Great Gatsby")

    def test_get_book_not_found(self) -> None:
        status, body = self.get("/books/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_get_book_invalid_id(self) -> None:
        status, body = self.get("/books/abc")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_update_book(self) -> None:
        status, body = self.put("/books/1", {"title": "Gatsby Revisited", "author": "F. Scott Fitzgerald"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "Gatsby Revisited")

    def test_update_book_not_found(self) -> None:
        status, body = self.put("/books/999", {"title": "New", "author": "Author"})
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_update_book_invalid(self) -> None:
        status, body = self.put("/books/1", {"title": "", "author": "x"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_delete_book(self) -> None:
        status, body = self.delete("/books/2")
        self.assertEqual(status, 204)
        status, body = self.get("/books/2")
        self.assertEqual(status, 404)

    def test_delete_book_not_found(self) -> None:
        status, body = self.delete("/books/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_method_not_allowed(self) -> None:
        status, body = self.get("/books/1", method="DELETE")
        self.assertEqual(status, 405)
        self.assertIn("error", body)

    def test_not_found(self) -> None:
        status, body = self.get("/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", body)


class MembersTest(LibraryTestBase):
    def test_list_all(self) -> None:
        status, body = self.get("/members")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["total"], 2)

    def test_list_paging(self) -> None:
        status, body = self.get("/members", page=1, per_page=1)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["total_pages"], 2)

    def test_search_name(self) -> None:
        status, body = self.get("/members", name="Alice")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["name"], "Alice")

    def test_search_email(self) -> None:
        status, body = self.get("/members", email="bob@example.com")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["email"], "bob@example.com")

    def test_create_member(self) -> None:
        status, body = self.post(
            "/members", {"name": "Carol", "email": "carol@example.com"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Carol")
        self.assertIn("id", body)

    def test_create_member_missing_fields(self) -> None:
        status, body = self.post("/members", {"name": "No Email"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_member_invalid_type(self) -> None:
        status, body = self.post("/members", {"name": "x", "email": 123})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_get_member(self) -> None:
        status, body = self.get("/members/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice")

    def test_get_member_not_found(self) -> None:
        status, body = self.get("/members/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_update_member(self) -> None:
        status, body = self.put("/members/1", {"name": "Alice Smith", "email": "alice@example.com"})
        self.assertEqual(status, 200)
        self.assertEqual(body["name"], "Alice Smith")

    def test_update_member_not_found(self) -> None:
        status, body = self.put("/members/999", {"name": "New", "email": "x@y.com"})
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_delete_member(self) -> None:
        status, body = self.delete("/members/2")
        self.assertEqual(status, 204)
        status, body = self.get("/members/2")
        self.assertEqual(status, 404)

    def test_delete_member_not_found(self) -> None:
        status, body = self.delete("/members/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)


class LoansTest(LibraryTestBase):
    def test_list_all(self) -> None:
        status, body = self.get("/loans")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 0)
        self.assertEqual(body["total"], 0)

    def test_list_paging(self) -> None:
        status, body = self.get("/loans", page=1, per_page=5)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 0)
        self.assertEqual(body["total"], 0)

    def test_search_book_id(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.get("/loans", book_id=1)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["book_id"], 1)

    def test_search_member_id(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.get("/loans", member_id=1)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["member_id"], 1)

    def test_create_loan(self) -> None:
        status, body = self.post("/loans", {"book_id": 1, "member_id": 1})
        self.assertEqual(status, 201)
        self.assertIn("message", body)

    def test_create_loan_invalid_book(self) -> None:
        status, body = self.post("/loans", {"book_id": 999, "member_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_loan_invalid_member(self) -> None:
        status, body = self.post("/loans", {"book_id": 1, "member_id": 999})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_create_loan_invalid_types(self) -> None:
        status, body = self.post("/loans", {"book_id": "1", "member_id": 1})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_get_loan(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.get("/loans/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["book_id"], 1)
        self.assertEqual(body["returned"], 0)
        self.assertIn("due_date", body)

    def test_get_loan_not_found(self) -> None:
        status, body = self.get("/loans/999")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_get_loan_invalid_id(self) -> None:
        status, body = self.get("/loans/abc")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_borrow(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.put("/loans/1", {"member_id": 1})
        self.assertEqual(status, 200)
        self.assertIn("message", body)

    def test_borrow_not_found(self) -> None:
        status, body = self.put("/loans/999", {"member_id": 1})
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    def test_borrow_invalid_member(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.put("/loans/1", {"member_id": 999})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_borrow_already_returned(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        self.delete("/loans/1")
        status, body = self.put("/loans/1", {"member_id": 1})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_return_loan(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        status, body = self.delete("/loans/1")
        self.assertEqual(status, 200)
        self.assertIn("message", body)

    def test_return_already_returned(self) -> None:
        self.post("/loans", {"book_id": 1, "member_id": 1})
        self.delete("/loans/1")
        status, body = self.delete("/loans/1")
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_max_open_loans(self) -> None:
        for i in range(3):
            self.post("/loans", {"book_id": i + 1, "member_id": 1})
        status, body = self.post("/loans", {"book_id": 4, "member_id": 1})
        self.assertEqual(status, 409)
        self.assertIn("error", body)

    def test_method_not_allowed(self) -> None:
        status, body = self.get("/loans/1", method="POST")
        self.assertEqual(status, 405)
        self.assertIn("error", body)


if __name__ == "__main__":
    unittest.main()

