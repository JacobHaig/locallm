import json
import sqlite3
import threading
import unittest
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from uuid import uuid4

DB_PATH = "library.db"
MAX_LOANS = 3
DUE_DAYS = 14


def init_db(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, available INTEGER NOT NULL DEFAULT 1)")
    conn.execute("CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS loans (id TEXT PRIMARY KEY, book_id TEXT NOT NULL, member_id TEXT NOT NULL, due_date TEXT NOT NULL, returned INTEGER NOT NULL DEFAULT 0, FOREIGN KEY(book_id) REFERENCES books(id), FOREIGN KEY(member_id) REFERENCES members(id))")
    conn.commit()
    conn.close()


def now_iso():
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def due_iso():
    return (datetime.utcnow() + timedelta(days=DUE_DAYS)).replace(microsecond=0).isoformat() + "Z"


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def get_conn(path=DB_PATH):
    return sqlite3.connect(path)


def row_to_dict(row):
    return dict(row)


def query_all(conn, sql, params=()):
    conn.row_factory = sqlite3.Row
    return [row_to_dict(r) for r in conn.execute(sql, params).fetchall()]


def query_one(conn, sql, params=()):
    conn.row_factory = sqlite3.Row
    r = conn.execute(sql, params).fetchone()
    return row_to_dict(r) if r else None


def paginate(items, page, per_page):
    total = len(items)
    start = (page - 1) * per_page
    return {"items": items[start:start + per_page], "total": total, "page": page, "per_page": per_page, "pages": (total + per_page - 1) // per_page if total else 0}


def search_books(conn, q, page, per_page):
    rows = query_all(conn, "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY title", (f"%{q}%", f"%{q}%"))
    return paginate(rows, page, per_page)


def search_members(conn, q, page, per_page):
    rows = query_all(conn, "SELECT * FROM members WHERE name LIKE ? OR email LIKE ? ORDER BY name", (f"%{q}%", f"%{q}%"))
    return paginate(rows, page, per_page)


def list_books(conn, page, per_page):
    rows = query_all(conn, "SELECT * FROM books ORDER BY title")
    return paginate(rows, page, per_page)


def list_members(conn, page, per_page):
    rows = query_all(conn, "SELECT * FROM members ORDER BY name")
    return paginate(rows, page, per_page)


def list_loans(conn, page, per_page, member_id=None, returned=None):
    sql = "SELECT * FROM loans"
    params = []
    if member_id:
        sql += " WHERE member_id = ?"
        params.append(member_id)
    if returned is not None:
        sql += (" AND " if member_id else " WHERE ") + "returned = ?"
        params.append(1 if returned else 0)
    sql += " ORDER BY due_date"
    rows = query_all(conn, sql, tuple(params))
    return paginate(rows, page, per_page)


def create_book(conn, data):
    title = (data.get("title") or "").strip()
    author = (data.get("author") or "").strip()
    if not title or not author:
        raise APIError(400, "title and author are required")
    bid = str(uuid4())
    conn.execute("INSERT INTO books (id, title, author, available) VALUES (?, ?, ?, 1)", (bid, title, author))
    conn.commit()
    return query_one(conn, "SELECT * FROM books WHERE id = ?", (bid,))


def get_book(conn, bid):
    b = query_one(conn, "SELECT * FROM books WHERE id = ?", (bid,))
    if not b:
        raise APIError(404, "book not found")
    return b


def update_book(conn, bid, data):
    b = get_book(conn, bid)
    title = data.get("title", b["title"]).strip() if data.get("title") is not None else b["title"]
    author = data.get("author", b["author"]).strip() if data.get("author") is not None else b["author"]
    if not title or not author:
        raise APIError(400, "title and author must be non-empty")
    conn.execute("UPDATE books SET title = ?, author = ? WHERE id = ?", (title, author, bid))
    conn.commit()
    return get_book(conn, bid)


def delete_book(conn, bid):
    get_book(conn, bid)
    open_loans = query_one(conn, "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND returned = 0", (bid,))
    if open_loans["c"] > 0:
        raise APIError(409, "book has open loans")
    conn.execute("DELETE FROM books WHERE id = ?", (bid,))
    conn.commit()
    return {"deleted": True, "id": bid}


def create_member(conn, data):
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    if not name or not email:
        raise APIError(400, "name and email are required")
    if "@" not in email:
        raise APIError(400, "email must contain @")
    mid = str(uuid4())
    conn.execute("INSERT INTO members (id, name, email) VALUES (?, ?, ?)", (mid, name, email))
    conn.commit()
    return query_one(conn, "SELECT * FROM members WHERE id = ?", (mid,))


def get_member(conn, mid):
    m = query_one(conn, "SELECT * FROM members WHERE id = ?", (mid,))
    if not m:
        raise APIError(404, "member not found")
    return m


def update_member(conn, mid, data):
    m = get_member(conn, mid)
    name = data.get("name", m["name"]).strip() if data.get("name") is not None else m["name"]
    email = data.get("email", m["email"]).strip() if data.get("email") is not None else m["email"]
    if not name or not email:
        raise APIError(400, "name and email must be non-empty")
    if "@" not in email:
        raise APIError(400, "email must contain @")
    conn.execute("UPDATE members SET name = ?, email = ? WHERE id = ?", (name, email, mid))
    conn.commit()
    return get_member(conn, mid)


def delete_member(conn, mid):
    get_member(conn, mid)
    open_loans = query_one(conn, "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned = 0", (mid,))
    if open_loans["c"] > 0:
        raise APIError(409, "member has open loans")
    conn.execute("DELETE FROM members WHERE id = ?", (mid,))
    conn.commit()
    return {"deleted": True, "id": mid}


def borrow(conn, data):
    book_id = data.get("book_id")
    member_id = data.get("member_id")
    if not book_id or not member_id:
        raise APIError(400, "book_id and member_id are required")
    b = get_book(conn, book_id)
    m = get_member(conn, member_id)
    if b["available"] != 1:
        raise APIError(409, "book is not available")
    open_count = query_one(conn, "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND returned = 0", (member_id,))["c"]
    if open_count >= MAX_LOANS:
        raise APIError(409, f"member has reached the limit of {MAX_LOANS} open loans")
    lid = str(uuid4())
    due = due_iso()
    conn.execute("INSERT INTO loans (id, book_id, member_id, due_date, returned) VALUES (?, ?, ?, ?, 0)", (lid, book_id, member_id, due))
    conn.execute("UPDATE books SET available = 0 WHERE id = ?", (book_id,))
    conn.commit()
    return query_one(conn, "SELECT * FROM loans WHERE id = ?", (lid,))


def return_loan(conn, loan_id):
    loan = query_one(conn, "SELECT * FROM loans WHERE id = ?", (loan_id,))
    if not loan:
        raise APIError(404, "loan not found")
    if loan["returned"]:
        raise APIError(409, "loan already returned")
    conn.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
    conn.execute("UPDATE books SET available = 1 WHERE id = ?", (loan["book_id"],))
    conn.commit()
    return query_one(conn, "SELECT * FROM loans WHERE id = ?", (loan_id,))


def parse_int(value, name, default, minimum=1, maximum=100):
    if value is None:
        return default
    try:
        n = int(value)
    except ValueError:
        raise APIError(400, f"{name} must be an integer")
    if n < minimum or n > maximum:
        raise APIError(400, f"{name} must be between {minimum} and {maximum}")
    return n


class Handler(BaseHTTPRequestHandler):
    db_path = DB_PATH

    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        self._send(status, {"error": message})

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise APIError(400, "invalid Content-Length")
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise APIError(400, "invalid JSON body")
        if not isinstance(data, dict):
            raise APIError(400, "JSON body must be an object")
        return data

    def _route(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)
        page = parse_int(qs.get("page", ["1"])[0], "page", 1)
        per_page = parse_int(qs.get("per_page", ["20"])[0], "per_page", 20, 1, 100)
        q = (qs.get("q", [""])[0] or "").strip()

        conn = get_conn(self.db_path)
        try:
            if self.method == "GET":
                if path == "/books":
                    if q:
                        return 200, search_books(conn, q, page, per_page)
                    return 200, list_books(conn, page, per_page)
                if path == "/books/search":
                    if not q:
                        raise APIError(400, "q is required")
                    return 200, search_books(conn, q, page, per_page)
                if path.startswith("/books/"):
                    bid = path.split("/", 2)[2]
                    return 200, get_book(conn, bid)
                if path == "/members":
                    if q:
                        return 200, search_members(conn, q, page, per_page)
                    return 200, list_members(conn, page, per_page)
                if path == "/members/search":
                    if not q:
                        raise APIError(400, "q is required")
                    return 200, search_members(conn, q, page, per_page)
                if path.startswith("/members/"):
                    mid = path.split("/", 2)[2]
                    return 200, get_member(conn, mid)
                if path == "/loans":
                    member_id = qs.get("member_id", [None])[0]
                    returned = qs.get("returned", [None])[0]
                    returned_flag = None
                    if returned is not None:
                        if returned.lower() not in ("true", "false", "1", "0"):
                            raise APIError(400, "returned must be true or false")
                        returned_flag = returned.lower() in ("true", "1")
                    return 200, list_loans(conn, page, per_page, member_id, returned_flag)
                if path.startswith("/loans/"):
                    lid = path.split("/", 2)[2]
                    loan = query_one(conn, "SELECT * FROM loans WHERE id = ?", (lid,))
                    if not loan:
                        raise APIError(404, "loan not found")
                    return 200, loan
                raise APIError(404, "not found")

            if self.method == "POST":
                data = self._read_json()
                if path == "/books":
                    return 201, create_book(conn, data)
                if path == "/members":
                    return 201, create_member(conn, data)
                if path == "/loans":
                    return 201, borrow(conn, data)
                if path == "/loans/borrow":
                    return 201, borrow(conn, data)
                raise APIError(404, "not found")

            if self.method == "PUT":
                data = self._read_json()
                if path.startswith("/books/"):
                    bid = path.split("/", 2)[2]
                    return 200, update_book(conn, bid, data)
                if path.startswith("/members/"):
                    mid = path.split("/", 2)[2]
                    return 200, update_member(conn, mid, data)
                raise APIError(404, "not found")

            if self.method == "DELETE":
                if path.startswith("/books/"):
                    bid = path.split("/", 2)[2]
                    return 200, delete_book(conn, bid)
                if path.startswith("/members/"):
                    mid = path.split("/", 2)[2]
                    return 200, delete_member(conn, mid)
                raise APIError(404, "not found")

            if self.method == "POST" and path.startswith("/loans/") and path.endswith("/return"):
                lid = path.split("/", 3)[2]
                return 200, return_loan(conn, lid)

            raise APIError(405, "method not allowed")
        finally:
            conn.close()

    def do_GET(self):
        try:
            status, payload = self._route()
            self._send(status, payload)
        except APIError as e:
            self._error(e.status, e.message)
        except Exception as e:
            self._error(500, f"internal error: {e}")

    def do_POST(self):
        try:
            status, payload = self._route()
            self._send(status, payload)
        except APIError as e:
            self._error(e.status, e.message)
        except Exception as e:
            self._error(500, f"internal error: {e}")

    def do_PUT(self):
        try:
            status, payload = self._route()
            self._send(status, payload)
        except APIError as e:
            self._error(e.status, e.message)
        except Exception as e:
            self._error(500, f"internal error: {e}")

    def do_DELETE(self):
        try:
            status, payload = self._route()
            self._send(status, payload)
        except APIError as e:
            self._error(e.status, e.message)
        except Exception as e:
            self._error(500, f"internal error: {e}")

    def log_message(self, format, *args):
        pass


def make_server(db_path, port=0):
    init_db(db_path)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    Handler.db_path = db_path
    return server


def run_server(db_path, port=0):
    server = make_server(db_path, port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


class LibraryAPITests(unittest.TestCase):
    def setUp(self):
        import tempfile, os
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "test.db")
        self.server, self.thread = run_server(self.db)
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def req(self, method, path, body=None):
        import urllib.request, urllib.error
        url = self.base + path
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_full_flow(self):
        # create book
        s, b = self.req("POST", "/books", {"title": "Dune", "author": "Herbert"})
        self.assertEqual(s, 201)
        self.assertEqual(b["title"], "Dune")
        bid = b["id"]

        # create member
        s, m = self.req("POST", "/members", {"name": "Ada", "email": "ada@example.com"})
        self.assertEqual(s, 201)
        mid = m["id"]

        # list books
        s, lst = self.req("GET", "/books?page=1&per_page=10")
        self.assertEqual(s, 200)
        self.assertEqual(lst["total"], 1)

        # search books
        s, res = self.req("GET", "/books/search?q=dune")
        self.assertEqual(s, 200)
        self.assertEqual(res["total"], 1)

        # get book
        s, got = self.req("GET", f"/books/{bid}")
        self.assertEqual(s, 200)
        self.assertEqual(got["id"], bid)

        # update book
        s, upd = self.req("PUT", f"/books/{bid}", {"author": "Frank Herbert"})
        self.assertEqual(s, 200)
        self.assertEqual(upd["author"], "Frank Herbert")

        # borrow
        s, loan = self.req("POST", "/loans", {"book_id": bid, "member_id": mid})
        self.assertEqual(s, 201)
        self.assertEqual(loan["returned"], 0)
        lid = loan["id"]

        # list loans
        s, loans = self.req("GET", f"/loans?member_id={mid}")
        self.assertEqual(s, 200)
        self.assertEqual(loans["total"], 1)

        # get loan
        s, got_loan = self.req("GET", f"/loans/{lid}")
        self.assertEqual(s, 200)
        self.assertEqual(got_loan["id"], lid)

        # return loan
        s, ret = self.req("POST", f"/loans/{lid}/return")
        self.assertEqual(s, 200)
        self.assertEqual(ret["returned"], 1)

        # update member
        s, m2 = self.req("PUT", f"/members/{mid}", {"email": "ada@new.com"})
        self.assertEqual(s, 200)
        self.assertEqual(m2["email"], "ada@new.com")

        # search members
        s, mres = self.req("GET", "/members/search?q=ada")
        self.assertEqual(s, 200)
        self.assertEqual(mres["total"], 1)

        # delete member (no open loans)
        s, d = self.req("DELETE", f"/members/{mid}")
        self.assertEqual(s, 200)
        self.assertTrue(d["deleted"])

        # delete book
        s, d = self.req("DELETE", f"/books/{bid}")
        self.assertEqual(s, 200)
        self.assertTrue(d["deleted"])

    def test_validation_and_errors(self):
        # missing fields
        s, e = self.req("POST", "/books", {"title": ""})
        self.assertEqual(s, 400)
        s, e = self.req("POST", "/members", {"name": "X"})
        self.assertEqual(s, 400)

        # invalid JSON
        import urllib.request, urllib.error
        url = self.base + "/books"
        r = urllib.request.Request(url, data=b"not-json", method="POST", headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(r)
            self.fail("expected 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)

        # not found
        s, e = self.req("GET", "/books/nope")
        self.assertEqual(s, 404)
        s, e = self.req("GET", "/members/nope")
        self.assertEqual(s, 404)
        s, e = self.req("GET", "/loans/nope")
        self.assertEqual(s, 404)

        # bad pagination
        s, e = self.req("GET", "/books?page=0")
        self.assertEqual(s, 400)
        s, e = self.req("GET", "/books?per_page=0")
        self.assertEqual(s, 400)

        # search requires q
        s, e = self.req("GET", "/books/search")
        self.assertEqual(s, 400)

        # borrow with missing fields
        s, e = self.req("POST", "/loans", {"book_id": "x"})
        self.assertEqual(s, 400)

        # borrow nonexistent book
        s, e = self.req("POST", "/loans", {"book_id": "x", "member_id": "y"})
        self.assertEqual(s, 404)

        # method not allowed
        s, e = self.req("PATCH", "/books")
        self.assertEqual(s, 405)

    def test_loan_limit_and_availability(self):
        s, b = self.req("POST", "/books", {"title": "B1", "author": "A"})
        bid = b["id"]
        s, m = self.req("POST", "/members", {"name": "M", "email": "m@x.com"})
        mid = m["id"]

        # borrow 3 times (need 3 books)
        book_ids = []
        for i in range(3):
            s, b = self.req("POST", "/books", {"title": f"B{i}", "author": "A"})
            book_ids.append(b["id"])
        for bid2 in book_ids:
            s, loan = self.req("POST", "/loans", {"book_id": bid2, "member_id": mid})
            self.assertEqual(s, 201)

        # 4th borrow fails
        s, e = self.req("POST", "/loans", {"book_id": bid, "member_id": mid})
        self.assertEqual(s, 409)

        # return one, then borrow again works
        s, loans = self.req("GET", f"/loans?member_id={mid}&returned=false")
        lid = loans["items"][0]["id"]
        s, ret = self.req("POST", f"/loans/{lid}/return")
        self.assertEqual(s, 200)

        s, loan = self.req("POST", "/loans", {"book_id": bid, "member_id": mid})
        self.assertEqual(s, 201)

        # double return fails
        s, e = self.req("POST", f"/loans/{lid}/return")
        self.assertEqual(s, 409)

        # delete member with open loans fails
        s, e = self.req("DELETE", f"/members/{mid}")
        self.assertEqual(s, 409)

        # delete book with open loan fails
        s, e = self.req("DELETE", f"/books/{bid}")
        self.assertEqual(s, 409)

        # return the last loan then delete member works
        s, loans = self.req("GET", f"/loans?member_id={mid}&returned=false")
        for loan in loans["items"]:
            self.req("POST", f"/loans/{loan['id']}/return")
        s, d = self.req("DELETE", f"/members/{mid}")
        self.assertEqual(s, 200)


if __name__ == "__main__":
    unittest.main()
