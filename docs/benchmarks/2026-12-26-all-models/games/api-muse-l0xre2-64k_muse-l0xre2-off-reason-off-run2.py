import json
import os
import re
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socket import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DB_PATH = os.environ.get("LIBRARY_DB", "library.db")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_db()
    try:
        conn.executescript("""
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
                email TEXT UNIQUE NOT NULL
            );
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL REFERENCES books(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                borrowed_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                returned_date TEXT
            );
        """)
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def parse_paging(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["20"])[0])
    except ValueError:
        raise ValueError("page and per_page must be integers")
    if page < 1 or per_page < 1 or per_page > 100:
        raise ValueError("page must be >= 1 and per_page must be between 1 and 100")
    return page, per_page


def is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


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

    def read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            raise ValueError("Request body is required")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode())
        except Exception:
            raise ValueError("Invalid JSON")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        self.handle_request("GET")

    def do_POST(self) -> None:
        self.handle_request("POST")

    def do_PUT(self) -> None:
        self.handle_request("PUT")

    def do_DELETE(self) -> None:
        self.handle_request("DELETE")

    def handle_request(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            parts = [p for p in parsed.path.split("/") if p]
            query = parse_qs(parsed.query)
            if not parts:
                return self.send_error_json(404, "Not found")
            resource = parts[0]
            if resource not in ("books", "members", "loans"):
                return self.send_error_json(404, "Not found")
            if len(parts) > 3:
                return self.send_error_json(404, "Not found")
            if len(parts) == 3:
                if parts[1] != "loans" or parts[2] != "return":
                    return self.send_error_json(404, "Not found")
                if method != "POST":
                    return self.send_error_json(405, "Method not allowed")
                return self.return_loan(parts[0])
            if len(parts) == 2:
                try:
                    item_id = int(parts[1])
                except ValueError:
                    return self.send_error_json(400, "Invalid id")
                if method == "GET":
                    return self.get_one(resource, item_id)
                if method == "PUT":
                    return self.update_one(resource, item_id)
                if method == "DELETE":
                    return self.delete_one(resource, item_id)
                return self.send_error_json(405, "Method not allowed")
            # collection
            if method == "GET":
                return self.list_items(resource, query)
            if method == "POST":
                return self.create_item(resource)
            return self.send_error_json(405, "Method not allowed")
        except ValueError as exc:
            self.send_error_json(400, str(exc))
        except Exception:
            self.send_error_json(500, "Internal server error")

    def list_items(self, resource: str, query: Dict[str, List[str]]) -> None:
        try:
            page, per_page = parse_paging(query)
        except ValueError as exc:
            return self.send_error_json(400, str(exc))
        offset = (page - 1) * per_page
        conn = get_db()
        try:
            if resource == "books":
                q = query.get("q", [""])[0].strip()
                if q:
                    rows = conn.execute(
                        "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY id LIMIT ? OFFSET ?",
                        (f"%{q}%", f"%{q}%", per_page, offset),
                    ).fetchall()
                    total = conn.execute(
                        "SELECT COUNT(*) FROM books WHERE title LIKE ? OR author LIKE ?",
                        (f"%{q}%", f"%{q}%"),
                    ).fetchone()[0]
                else:
                    rows = conn.execute(
                        "SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (per_page, offset)
                    ).fetchall()
                    total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            elif resource == "members":
                rows = conn.execute(
                    "SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?", (per_page, offset)
                ).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            else:
                rows = conn.execute(
                    "SELECT * FROM loans ORDER BY id LIMIT ? OFFSET ?", (per_page, offset)
                ).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
            self.send_json(200, {
                "items": [row_to_dict(r) for r in rows],
                "page": page,
                "per_page": per_page,
                "total": total,
            })
        finally:
            conn.close()

    def get_one(self, resource: str, item_id: int) -> None:
        conn = get_db()
        try:
            row = conn.execute(f"SELECT * FROM {resource} WHERE id = ?", (item_id,)).fetchone()
            if not row:
                return self.send_error_json(404, f"{resource[:-1]} not found")
            self.send_json(200, row_to_dict(row))
        finally:
            conn.close()

    def create_item(self, resource: str) -> None:
        try:
            data = self.read_json()
        except ValueError as exc:
            return self.send_error_json(400, str(exc))
        conn = get_db()
        try:
            if resource == "books":
                if not is_nonempty_str(data.get("title")) or not is_nonempty_str(data.get("author")) or not is_nonempty_str(data.get("isbn")):
                    return self.send_error_json(400, "title, author and isbn are required")
                year = data.get("year")
                if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0 or year > 9999):
                    return self.send_error_json(400, "year must be a valid integer")
                try:
                    cur = conn.execute(
                        "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
                        (data["title"].strip(), data["author"].strip(), data["isbn"].strip(), year),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "isbn already exists")
                row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
                return self.send_json(201, row_to_dict(row))
            if resource == "members":
                if not is_nonempty_str(data.get("name")) or not is_nonempty_str(data.get("email")):
                    return self.send_error_json(400, "name and email are required")
                if not EMAIL_RE.match(data["email"].strip()):
                    return self.send_error_json(400, "Invalid email")
                try:
                    cur = conn.execute(
                        "INSERT INTO members (name, email) VALUES (?, ?)",
                        (data["name"].strip(), data["email"].strip()),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "email already exists")
                row = conn.execute("SELECT * FROM members WHERE id = ?", (cur.lastrowid,)).fetchone()
                return self.send_json(201, row_to_dict(row))
            # loans: borrow
            book_id = data.get("book_id")
            member_id = data.get("member_id")
            if not isinstance(book_id, int) or isinstance(book_id, bool) or not isinstance(member_id, int) or isinstance(member_id, bool):
                return self.send_error_json(400, "book_id and member_id are required integers")
            if not conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone():
                return self.send_error_json(404, "Book not found")
            if not conn.execute("SELECT 1 FROM members WHERE id = ?", (member_id,)).fetchone():
                return self.send_error_json(404, "Member not found")
            if conn.execute(
                "SELECT 1 FROM loans WHERE book_id = ? AND returned_date IS NULL", (book_id,)
            ).fetchone():
                return self.send_error_json(409, "Book is already on loan")
            open_count = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_date IS NULL", (member_id,)
            ).fetchone()[0]
            if open_count >= 3:
                return self.send_error_json(409, "Member has reached the limit of 3 open loans")
            today = date.today()
            cur = conn.execute(
                "INSERT INTO loans (book_id, member_id, borrowed_date, due_date) VALUES (?, ?, ?, ?)",
                (book_id, member_id, today.isoformat(), (today + timedelta(days=14)).isoformat()),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (cur.lastrowid,)).fetchone()
            return self.send_json(201, row_to_dict(row))
        finally:
            conn.close()

    def update_one(self, resource: str, item_id: int) -> None:
        try:
            data = self.read_json()
        except ValueError as exc:
            return self.send_error_json(400, str(exc))
        conn = get_db()
        try:
            if not conn.execute(f"SELECT 1 FROM {resource} WHERE id = ?", (item_id,)).fetchone():
                return self.send_error_json(404, f"{resource[:-1]} not found")
            if resource == "books":
                if not is_nonempty_str(data.get("title")) or not is_nonempty_str(data.get("author")) or not is_nonempty_str(data.get("isbn")):
                    return self.send_error_json(400, "title, author and isbn are required")
                year = data.get("year")
                if year is not None and (not isinstance(year, int) or isinstance(year, bool) or year < 0 or year > 9999):
                    return self.send_error_json(400, "year must be a valid integer")
                try:
                    conn.execute(
                        "UPDATE books SET title = ?, author = ?, isbn = ?, year = ? WHERE id = ?",
                        (data["title"].strip(), data["author"].strip(), data["isbn"].strip(), year, item_id),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "isbn already exists")
            elif resource == "members":
                if not is_nonempty_str(data.get("name")) or not is_nonempty_str(data.get("email")):
                    return self.send_error_json(400, "name and email are required")
                if not EMAIL_RE.match(data["email"].strip()):
                    return self.send_error_json(400, "Invalid email")
                try:
                    conn.execute(
                        "UPDATE members SET name = ?, email = ? WHERE id = ?",
                        (data["name"].strip(), data["email"].strip(), item_id),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "email already exists")
            else:  # loans update: only returned_date allowed via return endpoint; allow due_date change
                if "due_date" not in data or not isinstance(data["due_date"], str):
                    return self.send_error_json(400, "due_date is required")
                try:
                    date.fromisoformat(data["due_date"])
                except ValueError:
                    return self.send_error_json(400, "due_date must be ISO date")
                conn.execute("UPDATE loans SET due_date = ? WHERE id = ?", (data["due_date"], item_id))
                conn.commit()
            row = conn.execute(f"SELECT * FROM {resource} WHERE id = ?", (item_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
        finally:
            conn.close()

    def delete_one(self, resource: str, item_id: int) -> None:
        conn = get_db()
        try:
            if not conn.execute(f"SELECT 1 FROM {resource} WHERE id = ?", (item_id,)).fetchone():
                return self.send_error_json(404, f"{resource[:-1]} not found")
            if resource in ("books", "members"):
                fk = "book_id" if resource == "books" else "member_id"
                if conn.execute(f"SELECT 1 FROM loans WHERE {fk} = ? LIMIT 1", (item_id,)).fetchone():
                    return self.send_error_json(409, "Cannot delete: related loans exist")
            conn.execute(f"DELETE FROM {resource} WHERE id = ?", (item_id,))
            conn.commit()
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
        finally:
            conn.close()

    def return_loan(self, loan_id_str: str) -> None:
        try:
            loan_id = int(loan_id_str)
        except ValueError:
            return self.send_error_json(400, "Invalid id")
        conn = get_db()
        try:
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if not row:
                return self.send_error_json(404, "Loan not found")
            if row["returned_date"]:
                return self.send_error_json(409, "Loan already returned")
            conn.execute(
                "UPDATE loans SET returned_date = ? WHERE id = ?", (date.today().isoformat(), loan_id)
            )
            conn.commit()
            row = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            self.send_json(200, row_to_dict(row))
        finally:
            conn.close()


def create_server() -> ThreadingHTTPServer:
    with socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    init_db()
    server = ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("Listening on port 8000")
    server.serve_forever()


# ---------------- Tests ----------------
import unittest


def request(method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    url = f"http://127.0.0.1:{PORT}{path}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, json.loads(raw) if raw else None


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global PORT
        cls.db_file = "test_library.db"
        if os.path.exists(cls.db_file):
            os.remove(cls.db_file)
        import __main__ as _m
        _m.DB_PATH = cls.db_file
        init_db()
        cls.server = create_server()
        PORT = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        if os.path.exists(cls.db_file):
            os.remove(cls.db_file)

    def test_books_crud_and_search(self) -> None:
        status, book = request("POST", "/books", {"title": "Dune", "author": "Frank Herbert", "isbn": "111", "year": 1965})
        self.assertEqual(status, 201)
        bid = book["id"]
        status, got = request("GET", f"/books/{bid}")
        self.assertEqual((status, got["title"]), (200, "Dune"))
        status, updated = request("PUT", f"/books/{bid}", {"title": "Dune Messiah", "author": "Frank Herbert", "isbn": "111", "year": 1969})
        self.assertEqual((status, updated["title"]), (200, "Dune Messiah"))
        status, listing = request("GET", "/books?q=Herbert")
        self.assertEqual(status, 200)
        self.assertEqual(listing["total"], 1)
        status, _ = request("DELETE", f"/books/{bid}")
        self.assertEqual(status, 204)
        status, _ = request("GET", f"/books/{bid}")
        self.assertEqual(status, 404)

    def test_books_validation_and_paging(self) -> None:
        status, _ = request("POST", "/books", {"title": "", "author": "X", "isbn": "222"})
        self.assertEqual(status, 400)
        status, _ = request("GET", "/books?page=0")
        self.assertEqual(status, 400)
        status, listing = request("GET", "/books?page=1&per_page=1")
        self.assertEqual(status, 200)
        self.assertLessEqual(len(listing["items"]), 1)

    def test_members_crud(self) -> None:
        status, member = request("POST", "/members", {"name": "Alice", "email": "alice@example.com"})
        self.assertEqual(status, 201)
        mid = member["id"]
        status, _ = request("POST", "/members", {"name": "Bad", "email": "not-email"})
        self.assertEqual(status, 400)
        status, updated = request("PUT", f"/members/{mid}", {"name": "Alice Smith", "email": "alice@example.com"})
        self.assertEqual((status, updated["name"]), (200, "Alice Smith"))
        status, listing = request("GET", "/members")
        self.assertEqual(status, 200)
        status, _ = request("DELETE", f"/members/{mid}")
        self.assertEqual(status, 204)

    def test_loans_borrow_return_and_limit(self) -> None:
        _, member = request("POST", "/members", {"name": "Bob", "email": "bob@example.com"})
        mid = member["id"]
        book_ids = []
        for i in range(4):
            _, b = request("POST", "/books", {"title": f"Book {i}", "author": "Author", "isbn": f"loan-{i}"})
            book_ids.append(b["id"])
        loans = []
        for bid in book_ids[:3]:
            status, loan = request("POST", "/loans", {"book_id": bid, "member_id": mid})
            self.assertEqual(status, 201)
            self.assertIn("due_date", loan)
            loans.append(loan["id"])
        status, _ = request("POST", "/loans", {"book_id": book_ids[3], "member_id": mid})
        self.assertEqual(status, 409)  # limit 3
        status, loan = request("GET", f"/loans/{loans[0]}")
        self.assertEqual(status, 200)
        status, returned = request("POST", f"/loans/{loans[0]}/return")
        self.assertEqual(status, 200)
        self.assertTrue(returned["returned_date"])
        status, _ = request("POST", f"/loans/{loans[0]}/return")
        self.assertEqual(status, 409)
        status, listing = request("GET", "/loans")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(listing["total"], 3)
        status, _ = request("POST", "/loans", {"book_id": 99999, "member_id": mid})
        self.assertEqual(status, 404)


PORT = 0

if __name__ == "__main__":
    if len(os.sys.argv) > 1 and os.sys.argv[1] == "test":
        unittest.main(argv=[os.sys.argv[0]])
    else:
        main()
