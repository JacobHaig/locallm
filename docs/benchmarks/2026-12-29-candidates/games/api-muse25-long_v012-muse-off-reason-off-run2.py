import json
import re
import sqlite3
import threading
import unittest
import urllib.request
import urllib.error
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, parse_qs, unquote


DB_LOCK = threading.Lock()
DB_PATH = ":memory:"
_conn: Optional[sqlite3.Connection] = None


def get_db() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        init_db(_conn)
    return _conn


def init_db(conn: sqlite3.Connection) -> None:
    with DB_LOCK:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT,
            year INTEGER,
            copies INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            member_id INTEGER NOT NULL REFERENCES members(id),
            loan_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_date TEXT,
            status TEXT NOT NULL DEFAULT 'borrowed'
        );
        """)
        conn.commit()


def reset_db() -> None:
    conn = get_db()
    with DB_LOCK:
        conn.executescript("DELETE FROM loans; DELETE FROM books; DELETE FROM members; DELETE FROM sqlite_sequence WHERE name IN ('books','members','loans');")
        conn.commit()


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return dict(row)


def parse_pagination(query: Dict[str, List[str]]) -> Tuple[int, int]:
    try:
        page = int(query.get("page", ["1"])[0])
        per_page = int(query.get("per_page", ["20"])[0])
    except (ValueError, TypeError):
        raise ValueError("page and per_page must be integers")
    if page < 1:
        raise ValueError("page must be >= 1")
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100")
    return page, per_page


def paginate(items: List[Dict[str, Any]], page: int, per_page: int) -> Dict[str, Any]:
    total = len(items)
    start = (page - 1) * per_page
    return {
        "data": items[start:start + per_page],
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": (total + per_page - 1) // per_page if total else 0,
    }


def validate_book(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    out: Dict[str, Any] = {}
    if not partial or "title" in data:
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            raise ValueError("title is required and must be a non-empty string")
        out["title"] = data["title"].strip()
    if not partial or "author" in data:
        if not isinstance(data.get("author"), str) or not data["author"].strip():
            raise ValueError("author is required and must be a non-empty string")
        out["author"] = data["author"].strip()
    if "isbn" in data:
        if data["isbn"] is not None and not isinstance(data["isbn"], str):
            raise ValueError("isbn must be a string or null")
        out["isbn"] = data["isbn"]
    if "year" in data:
        if data["year"] is not None and (not isinstance(data["year"], int) or isinstance(data["year"], bool)):
            raise ValueError("year must be an integer or null")
        out["year"] = data["year"]
    if "copies" in data:
        if not isinstance(data["copies"], int) or isinstance(data["copies"], bool) or data["copies"] < 1:
            raise ValueError("copies must be an integer >= 1")
        out["copies"] = data["copies"]
    return out


def validate_member(data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    out: Dict[str, Any] = {}
    if not partial or "name" in data:
        if not isinstance(data.get("name"), str) or not data["name"].strip():
            raise ValueError("name is required and must be a non-empty string")
        out["name"] = data["name"].strip()
    if not partial or "email" in data:
        if not isinstance(data.get("email"), str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", data["email"]):
            raise ValueError("email is required and must be a valid email address")
        out["email"] = data["email"].strip()
    if "phone" in data:
        if data["phone"] is not None and not isinstance(data["phone"], str):
            raise ValueError("phone must be a string or null")
        out["phone"] = data["phone"]
    return out


def validate_loan(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object")
    if not isinstance(data.get("book_id"), int) or isinstance(data.get("book_id"), bool):
        raise ValueError("book_id is required and must be an integer")
    if not isinstance(data.get("member_id"), int) or isinstance(data.get("member_id"), bool):
        raise ValueError("member_id is required and must be an integer")
    out: Dict[str, Any] = {"book_id": data["book_id"], "member_id": data["member_id"]}
    if "due_date" in data and data["due_date"] is not None:
        try:
            date.fromisoformat(str(data["due_date"]))
        except ValueError:
            raise ValueError("due_date must be an ISO date YYYY-MM-DD")
        out["due_date"] = str(data["due_date"])
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            raise ValueError("Request body is required")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("Invalid JSON")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def handle_error(self, exc: Exception) -> None:
        if isinstance(exc, ValueError):
            self.send_json(400, {"error": str(exc)})
        elif isinstance(exc, KeyError):
            self.send_json(404, {"error": "Not found"})
        elif isinstance(exc, PermissionError):
            self.send_json(409, {"error": str(exc)})
        else:
            self.send_json(500, {"error": "Internal server error"})

    def do_GET(self) -> None:
        try:
            self.route_get()
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)

    def do_POST(self) -> None:
        try:
            self.route_post()
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)

    def do_PUT(self) -> None:
        try:
            self.route_put()
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)

    def do_DELETE(self) -> None:
        try:
            self.route_delete()
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)

    def parse_path(self) -> Tuple[List[str], Dict[str, List[str]]]:
        parsed = urlparse(self.path)
        parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
        return parts, parse_qs(parsed.query)

    def route_get(self) -> None:
        parts, query = self.parse_path()
        if not parts:
            self.send_json(404, {"error": "Not found"}); return
        resource = parts[0]
        if resource == "books":
            if len(parts) == 1:
                page, per_page = parse_pagination(query)
                q = query.get("q", [None])[0]
                title = query.get("title", [None])[0]
                author = query.get("author", [None])[0]
                conn = get_db()
                with DB_LOCK:
                    rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
                items = [row_to_dict(r) for r in rows]
                if q:
                    items = [b for b in items if q.lower() in b["title"].lower() or q.lower() in b["author"].lower()]
                if title:
                    items = [b for b in items if title.lower() in b["title"].lower()]
                if author:
                    items = [b for b in items if author.lower() in b["author"].lower()]
                self.send_json(200, paginate(items, page, per_page)); return
            if len(parts) == 2:
                conn = get_db()
                with DB_LOCK:
                    row = conn.execute("SELECT * FROM books WHERE id=?", (parts[1],)).fetchone()
                if not row:
                    self.send_json(404, {"error": "Book not found"}); return
                self.send_json(200, row_to_dict(row)); return
        elif resource == "members":
            if len(parts) == 1:
                page, per_page = parse_pagination(query)
                conn = get_db()
                with DB_LOCK:
                    rows = conn.execute("SELECT * FROM members ORDER BY id").fetchall()
                self.send_json(200, paginate([row_to_dict(r) for r in rows], page, per_page)); return
            if len(parts) == 2:
                conn = get_db()
                with DB_LOCK:
                    row = conn.execute("SELECT * FROM members WHERE id=?", (parts[1],)).fetchone()
                if not row:
                    self.send_json(404, {"error": "Member not found"}); return
                self.send_json(200, row_to_dict(row)); return
        elif resource == "loans":
            if len(parts) == 1:
                page, per_page = parse_pagination(query)
                conn = get_db()
                with DB_LOCK:
                    rows = conn.execute("SELECT * FROM loans ORDER BY id").fetchall()
                items = [row_to_dict(r) for r in rows]
                if "member_id" in query:
                    items = [x for x in items if str(x["member_id"]) == query["member_id"][0]]
                if "book_id" in query:
                    items = [x for x in items if str(x["book_id"]) == query["book_id"][0]]
                if "status" in query:
                    items = [x for x in items if x["status"] == query["status"][0]]
                self.send_json(200, paginate(items, page, per_page)); return
            if len(parts) == 2:
                conn = get_db()
                with DB_LOCK:
                    row = conn.execute("SELECT * FROM loans WHERE id=?", (parts[1],)).fetchone()
                if not row:
                    self.send_json(404, {"error": "Loan not found"}); return
                self.send_json(200, row_to_dict(row)); return
        self.send_json(404, {"error": "Not found"})

    def route_post(self) -> None:
        parts, _ = self.parse_path()
        if parts == ["books"]:
            data = validate_book(self.read_json())
            conn = get_db()
            with DB_LOCK:
                cur = conn.execute("INSERT INTO books(title,author,isbn,year,copies) VALUES(?,?,?,?,?)",
                                   (data.get("title"), data.get("author"), data.get("isbn"), data.get("year"), data.get("copies", 1)))
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id=?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row)); return
        if parts == ["members"]:
            data = validate_member(self.read_json())
            conn = get_db()
            with DB_LOCK:
                try:
                    cur = conn.execute("INSERT INTO members(name,email,phone) VALUES(?,?,?)",
                                       (data.get("name"), data.get("email"), data.get("phone")))
                    conn.commit()
                except sqlite3.IntegrityError:
                    self.send_json(409, {"error": "Email already exists"}); return
                row = conn.execute("SELECT * FROM members WHERE id=?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row)); return
        if parts == ["loans"]:
            data = validate_loan(self.read_json())
            conn = get_db()
            with DB_LOCK:
                if not conn.execute("SELECT 1 FROM books WHERE id=?", (data["book_id"],)).fetchone():
                    self.send_json(404, {"error": "Book not found"}); return
                if not conn.execute("SELECT 1 FROM members WHERE id=?", (data["member_id"],)).fetchone():
                    self.send_json(404, {"error": "Member not found"}); return
                open_count = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND status='borrowed'", (data["member_id"],)).fetchone()[0]
                if open_count >= 3:
                    self.send_json(409, {"error": "Member has reached the limit of 3 open loans"}); return
                book_open = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND status='borrowed'", (data["book_id"],)).fetchone()[0]
                if book_open >= 1:
                    self.send_json(409, {"error": "Book is already borrowed"}); return
                today = date.today()
                due = data.get("due_date") or (today + timedelta(days=14)).isoformat()
                cur = conn.execute("INSERT INTO loans(book_id,member_id,loan_date,due_date,status) VALUES(?,?,?,?, 'borrowed')",
                                   (data["book_id"], data["member_id"], today.isoformat(), due))
                conn.commit()
                row = conn.execute("SELECT * FROM loans WHERE id=?", (cur.lastrowid,)).fetchone()
            self.send_json(201, row_to_dict(row)); return
        if len(parts) == 3 and parts[0] == "loans" and parts[2] == "return":
            conn = get_db()
            with DB_LOCK:
                row = conn.execute("SELECT * FROM loans WHERE id=?", (parts[1],)).fetchone()
                if not row:
                    self.send_json(404, {"error": "Loan not found"}); return
                if row["status"] == "returned":
                    self.send_json(409, {"error": "Loan already returned"}); return
                conn.execute("UPDATE loans SET status='returned', returned_date=? WHERE id=?", (date.today().isoformat(), parts[1]))
                conn.commit()
                row = conn.execute("SELECT * FROM loans WHERE id=?", (parts[1],)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        self.send_json(404, {"error": "Not found"})

    def route_put(self) -> None:
        parts, _ = self.parse_path()
        if len(parts) == 2 and parts[0] == "books":
            data = validate_book(self.read_json(), partial=True)
            if not data:
                raise ValueError("No valid fields to update")
            conn = get_db()
            with DB_LOCK:
                if not conn.execute("SELECT 1 FROM books WHERE id=?", (parts[1],)).fetchone():
                    self.send_json(404, {"error": "Book not found"}); return
                sets = ", ".join(f"{k}=?" for k in data)
                conn.execute(f"UPDATE books SET {sets} WHERE id=?", (*data.values(), parts[1]))
                conn.commit()
                row = conn.execute("SELECT * FROM books WHERE id=?", (parts[1],)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        if len(parts) == 2 and parts[0] == "members":
            data = validate_member(self.read_json(), partial=True)
            if not data:
                raise ValueError("No valid fields to update")
            conn = get_db()
            with DB_LOCK:
                if not conn.execute("SELECT 1 FROM members WHERE id=?", (parts[1],)).fetchone():
                    self.send_json(404, {"error": "Member not found"}); return
                try:
                    sets = ", ".join(f"{k}=?" for k in data)
                    conn.execute(f"UPDATE members SET {sets} WHERE id=?", (*data.values(), parts[1]))
                    conn.commit()
                except sqlite3.IntegrityError:
                    self.send_json(409, {"error": "Email already exists"}); return
                row = conn.execute("SELECT * FROM members WHERE id=?", (parts[1],)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        if len(parts) == 2 and parts[0] == "loans":
            data = self.read_json()
            allowed = {"due_date"}
            if not set(data.keys()).issubset(allowed) or "due_date" not in data:
                raise ValueError("Only due_date can be updated")
            try:
                date.fromisoformat(str(data["due_date"]))
            except ValueError:
                raise ValueError("due_date must be an ISO date YYYY-MM-DD")
            conn = get_db()
            with DB_LOCK:
                if not conn.execute("SELECT 1 FROM loans WHERE id=?", (parts[1],)).fetchone():
                    self.send_json(404, {"error": "Loan not found"}); return
                conn.execute("UPDATE loans SET due_date=? WHERE id=?", (data["due_date"], parts[1]))
                conn.commit()
                row = conn.execute("SELECT * FROM loans WHERE id=?", (parts[1],)).fetchone()
            self.send_json(200, row_to_dict(row)); return
        self.send_json(404, {"error": "Not found"})

    def route_delete(self) -> None:
        parts, _ = self.parse_path()
        if len(parts) == 2 and parts[0] in ("books", "members", "loans"):
            conn = get_db()
            with DB_LOCK:
                row = conn.execute(f"SELECT 1 FROM {parts[0]} WHERE id=?", (parts[1],)).fetchone()
                if not row:
                    self.send_json(404, {"error": f"{parts[0][:-1].capitalize()} not found"}); return
                conn.execute(f"DELETE FROM {parts[0]} WHERE id=?", (parts[1],))
                conn.commit()
            self.send_no_content(); return
        self.send_json(404, {"error": "Not found"})


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    get_db()
    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    server = create_server("127.0.0.1", 8000)
    print(f"Listening on http://127.0.0.1:8000")
    server.serve_forever()


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server()
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        reset_db()

    def request(self, method: str, path: str, data: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        url = self.base + path
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, (json.loads(raw) if raw else None)

    def make_book(self, title: str = "Dune", author: str = "Frank Herbert") -> Dict[str, Any]:
        status, body = self.request("POST", "/books", {"title": title, "author": author, "year": 1965})
        self.assertEqual(status, 201)
        return body

    def make_member(self, email: str = "a@example.com") -> Dict[str, Any]:
        status, body = self.request("POST", "/members", {"name": "Alice", "email": email})
        self.assertEqual(status, 201)
        return body

    def test_books_crud(self) -> None:
        book = self.make_book()
        status, body = self.request("GET", f"/books/{book['id']}")
        self.assertEqual((status, body["title"]), (200, "Dune"))
        status, body = self.request("PUT", f"/books/{book['id']}", {"title": "Dune Messiah"})
        self.assertEqual((status, body["title"]), (200, "Dune Messiah"))
        status, _ = self.request("DELETE", f"/books/{book['id']}")
        self.assertEqual(status, 204)
        status, body = self.request("GET", f"/books/{book['id']}")
        self.assertEqual((status, body["error"]), (404, "Book not found"))

    def test_books_list_paging_search(self) -> None:
        self.make_book("Dune", "Frank Herbert")
        self.make_book("Foundation", "Isaac Asimov")
        self.make_book("Dune Messiah", "Frank Herbert")
        status, body = self.request("GET", "/books?page=1&per_page=2")
        self.assertEqual((status, body["total"], len(body["data"])), (200, 3, 2))
        status, body = self.request("GET", "/books?q=dune")
        self.assertEqual(len(body["data"]), 2)
        status, body = self.request("GET", "/books?author=asimov")
        self.assertEqual(len(body["data"]), 1)
        status, body = self.request("GET", "/books?title=foundation")
        self.assertEqual(len(body["data"]), 1)

    def test_books_validation(self) -> None:
        status, body = self.request("POST", "/books", {"author": "X"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)
        status, _ = self.request("POST", "/books", {"title": "", "author": "X"})
        self.assertEqual(status, 400)
        status, _ = self.request("GET", "/books?page=0")
        self.assertEqual(status, 400)

    def test_members_crud(self) -> None:
        member = self.make_member()
        status, body = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 200)
        status, body = self.request("PUT", f"/members/{member['id']}", {"name": "Alice Smith"})
        self.assertEqual((status, body["name"]), (200, "Alice Smith"))
        status, body = self.request("GET", "/members")
        self.assertEqual(body["total"], 1)
        status, _ = self.request("DELETE", f"/members/{member['id']}")
        self.assertEqual(status, 204)
        status, _ = self.request("GET", f"/members/{member['id']}")
        self.assertEqual(status, 404)

    def test_members_validation_duplicate(self) -> None:
        self.make_member()
        status, _ = self.request("POST", "/members", {"name": "Bob", "email": "a@example.com"})
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/members", {"name": "Bob", "email": "bad"})
        self.assertEqual(status, 400)

    def test_loans_borrow_return(self) -> None:
        book = self.make_book()
        member = self.make_member()
        status, loan = self.request("POST", "/loans", {"book_id": book["id"], "member_id": member["id"]})
        self.assertEqual(status, 201)
        self.assertEqual(loan["status"], "borrowed")
        self.assertIn("due_date", loan)
        status, body = self.request("GET", f"/loans/{loan['id']}")
        self.assertEqual(status, 200)
        status, body = self.request("GET", "/loans")
        self.assertEqual(body["total"], 1)
        status, body = self.request("PUT", f"/loans/{loan['id']}", {"due_date": "2030-01-01"})
        self.assertEqual((status, body["due_date"]), (200, "2030-01-01"))
        status, body = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual((status, body["status"]), (200, "returned"))
        status, _ = self.request("POST", f"/loans/{loan['id']}/return", {})
        self.assertEqual(status, 409)
        status, _ = self.request("DELETE", f"/loans/{loan['id']}")
        self.assertEqual(status, 204)

    def test_loan_limit_and_errors(self) -> None:
        member = self.make_member()
        books = [self.make_book(f"Book{i}", "Author") for i in range(4)]
        for b in books[:3]:
            status, _ = self.request("POST", "/loans", {"book_id": b["id"], "member_id": member["id"]})
            self.assertEqual(status, 201)
        status, _ = self.request("POST", "/loans", {"book_id": books[3]["id"], "member_id": member["id"]})
        self.assertEqual(status, 409)
        status, _ = self.request("POST", "/loans", {"book_id": 9999, "member_id": member["id"]})
        self.assertEqual(status, 404)
        status, _ = self.request("POST", "/loans", {"book_id": books[0]["id"]})
        self.assertEqual(status, 400)

    def test_not_found_routes(self) -> None:
        status, _ = self.request("GET", "/unknown")
        self.assertEqual(status, 404)
        status, _ = self.request("GET", "/books/9999")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
