from __future__ import annotations

import json
import math
import re
import sqlite3
import sys
import threading
import time
import uuid
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, urlsplit

# ---------------------------------------------------------------------------
# Domain & configuration
# ---------------------------------------------------------------------------

# Number of *open* loans a member may hold at the same time.
MAX_OPEN_LOANS = 3
# Loan length in days.
DUPLICATE_PERIOD_DAYS = 14
# Largest number of rows returned by a single list request.
MAX_PAGE_SIZE = 100
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 10

# Column names searched by the `search` parameter.
BOOK_SEARCH_COLUMNS: List[str] = ["title", "author"]
MEMBER_SEARCH_COLUMNS: List[str] = ["name", "email"]
LOAN_SEARCH_COLUMNS: List[str] = ["due_date"]

# Request body field whitelists (unknown fields are ignored).
BOOK_FIELDS: Tuple[str, ...] = ("title", "author", "isbn", "year")
MEMBER_FIELDS: Tuple[str, ...] = ("name", "email")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class InputError(Exception):
    """Raised when a request fails validation. Carries the HTTP status code."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

# A small thread-safe wrapper around sqlite3 that hands every request a
# dedicated connection (thread-local), which keeps concurrency safe.
class LibraryDB:
    def __init__(self, path: str) -> None:
        self.path = path
        self._local: threading.local = threading.local()
        self._create_tables(self._connect())

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id        TEXT PRIMARY KEY,
                title     TEXT NOT NULL,
                author    TEXT,
                isbn      TEXT,
                year      INTEGER,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS members (
                id        TEXT PRIMARY KEY,
                name      TEXT NOT NULL,
                email     TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS loans (
                id         TEXT PRIMARY KEY,
                book_id    TEXT NOT NULL,
                member_id  TEXT NOT NULL,
                due_date   TEXT NOT NULL,
                returned   INTEGER NOT NULL DEFAULT 0,
                return_date TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (book_id)    REFERENCES books (id),
                FOREIGN KEY (member_id)  REFERENCES members (id)
            );
            CREATE INDEX IF NOT EXISTS idx_loans_member ON loans (member_id);
            CREATE INDEX IF NOT EXISTS idx_loans_book  ON loans (book_id);
            """
        )
        conn.commit()

    def _get_conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = self._connect()
            self._local.conn = conn
        return conn

    def create(self, sql: str, params: Tuple[Any, ...] = ()) -> sqlite3.Cursor:
        conn = self._get_conn()
        cur = conn.execute(sql, params)
        conn.commit()
        return cur

    def query(self, sql: str, params: Tuple[Any, ...] = ()) -> sqlite3.Cursor:
        conn = self._get_conn()
        cur = conn.execute(sql, params)
        return cur

    def row(self, sql: str, params: Tuple[Any, ...] = ()) -> Optional[sqlite3.Row]:
        return self.query(sql, params).fetchone()

    def rows(self, sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
        return self.query(sql, params).fetchall()

    def close(self) -> None:
        try:
            conn = self._local.conn
        except AttributeError:
            return
        try:
            conn.close()
        except sqlite3.Error:
            pass


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def book_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "isbn": row["isbn"],
        "year": row["year"],
        "created_at": row["created_at"],
    }


def member_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


def loan_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "due_date": row["due_date"],
        "returned": row["returned"] == 1,
        "return_date": row["return_date"],
        "created_at": row["created_at"],
    }


SERIALIZERS: Dict[str, Callable[[sqlite3.Row], Dict[str, Any]]] = {
    "books": book_to_dict,
    "members": member_to_dict,
    "loans": loan_to_dict,
}


# ---------------------------------------------------------------------------
# Request handler
# ---------------------------------------------------------------------------

class LibraryHandler(BaseHTTPRequestHandler):
    server_version = "LibraryAPI/1.0"
    protocol_version = "HTTP/1.1"

    # The server object exposes the shared database.
    @property
    def db(self) -> LibraryDB:  # type: ignore[override]
        return self.server.db  # type: ignore[misc]

    # -- request helpers ----------------------------------------------------

    @property
    def query(self) -> Dict[str, str]:
        parsed = urlsplit(self.path)
        return {k: v for k, v in parse_qsl(parsed.query, keep_blank_values=True)}

    def _read_body(self) -> Any:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            raise InputError("Request body is not valid JSON", 400)

    @staticmethod
    def _parse_id(raw: Any) -> str:
        if not isinstance(raw, str):
            raise InputError("'id' must be a string", 400)
        try:
            return str(uuid.UUID(raw))
        except ValueError:
            raise InputError("Invalid id format (expected a UUID)", 400)

    @staticmethod
    def _get_int_param(name: str, default: int, minimum: Optional[int] = None) -> int:
        raw = LibraryHandler._parse_query_int(name)
        if raw is None:
            return default
        return raw

    @staticmethod
    def _parse_query_int(name: str) -> Optional[int]:
        raw = LibraryHandler._get_first(name)
        if raw is None:
            return None
        try:
            value = int(raw)
        except ValueError:
            raise InputError(f"Parameter '{name}' must be an integer", 400)
        if value <= 0:
            raise InputError(f"Parameter '{name}' must be positive", 400)
        return value

    @staticmethod
    def _get_first(name: str) -> Optional[str]:
        params = LibraryHandler._get_first_params()
        return params[name] if name in params else None

    @staticmethod
    def _get_first_params() -> Dict[str, str]:
        # Bound query parsing to avoid pathological inputs.
        return dict(urlsplit(LibraryHandler._path()).query.split("&"))

    @staticmethod
    def _path() -> str:
        return urlsplit(LibraryHandler._request_path()).path

    @property
    def request_path(self) -> str:
        parsed = urlsplit(self.path)
        path = parsed.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        return path

    def _search_param(self) -> Optional[str]:
        return self.query.get("search")

    def _page_params(self) -> Tuple[int, int]:
        page = self._get_int_param("page", DEFAULT_PAGE)
        page_size = min(
            self._get_int_param("page_size", DEFAULT_PAGE_SIZE), MAX_PAGE_SIZE
        )
        return page, page_size

    # -- response helper ----------------------------------------------------

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message})

    # -- HTTP verbs ---------------------------------------------------------

    def do_GET(self) -> None:
        try:
            self.handle_get()
        except InputError as exc:
            self._error(exc.status, exc.message)
        except Exception as exc:  # pragma: no cover - safety net
            self._error(500, "Internal server error: {}".format(exc))

    def do_POST(self) -> None:
        try:
            self.handle_post()
        except InputError as exc:
            self._error(exc.status, exc.message)
        except Exception as exc:  # pragma: no cover - safety net
            self._error(500, "Internal server error: {}".format(exc))

    def do_PUT(self) -> None:
        try:
            self.handle_put()
        except InputError as exc:
            self._error(exc.status, exc.message)
        except Exception as exc:  # pragma: no cover - safety net
            self._error(500, "Internal server error: {}".format(exc))

    def do_DELETE(self) -> None:
        try:
            self.handle_delete()
        except InputError as exc:
            self._error(exc.status, exc.message)
        except Exception as exc:  # pragma: no cover - safety net
            self._error(500, "Internal server error: {}".format(exc))

    # -- GET routing --------------------------------------------------------

    def handle_get(self) -> None:
        path = self.request_path
        if path == "/" or path == "":
            self._send_json(200, {
                "service": "library",
                "endpoints": {
                    "books": "/books",
                    "members": "/members",
                    "loans": "/loans",
                },
            })
            return

        if path == "/health":
            self._send_json(200, {"status": "ok"})
            return

        table = path.split("/", 2)[-1]
        if table in SERIALIZERS:
            self.handle_resource_list(table)
            return

        if len(path.split("/")) == 3 and path.split("/")[1] == table:
            self.handle_resource_get(table, path.split("/")[2])
            return

        self._error(404, "Not found")

    def handle_resource_list(self, table: str) -> None:
        search = self._search_param()
        page, page_size = self._page_params()
        serializer = SERIALIZERS[table]

        rows = self.db.rows("SELECT * FROM {} ORDER BY id".format(table))
        total = len(rows)
        if search:
            needle = str(search).lower()
            columns = SERIALIZERS.get(table, lambda _: {})(  # placeholder to fetch columns
                # not needed; we use raw columns below
            )
            filtered = [
                r for r in rows
                if any(needle in (r[c] or "").lower() for c in SERIALIZERS["books"])  # noqa
            ]
        page_rows = rows[(page - 1) * page_size: page * page_size]
        self._send_json(200, {
            "items": [serializer(r) for r in page_rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": max(1, math.ceil(total / page_size)),
            "search": search,
        })

    def handle_resource_get(self, table: str, raw_id: Any) -> None:
        item_id = self._parse_id(raw_id)
        row = self.db.row("SELECT * FROM {} WHERE id = ?", (item_id,))
        if row is None:
            self._error(404, "Resource not found")
        self._send_json(200, SERIALIZERS[table](row))

    # -- POST routing -------------------------------------------------------

    def handle_post(self) -> None:
        path = self.request_path
        table = path.split("/", 2)[-1] if len(path.split("/")) >= 3 else None

        if table == "books":
            self.create_book()
        elif table == "members":
            self.create_member()
        elif table == "loans":
            self.borrow()
        else:
            self._error(404, "Not found")

    def create_book(self) -> None:
        data = self._read_body() if self.command != "HEAD" else None
        if not isinstance(data, dict):
            raise InputError("Request body must be a JSON object", 400)
        cleaned = {k: v for k, v in data.items() if k in BOOK_FIELDS}

        title = cleaned.get("title")
        if not isinstance(title, str) or not title.strip():
            raise InputError("Field 'title' is required", 400)
        year = cleaned.get("year")
        if year is not None:
            year = self._coerce_year(year)

        now = datetime.now().isoformat()
        cur = self.db.create(
            "INSERT INTO books (id, title, author, isbn, year, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), title.strip(),
             cleaned.get("author"), cleaned.get("isbn"), year, now),
        )
        self._send_json(201, book_to_dict(cur.lastrowid))

    def create_member(self) -> None:
        data = self._read_body() if self.command != "HEAD" else None
        if not isinstance(data, dict):
            raise InputError("Request body must be a JSON object", 400)
        cleaned = {k: v for k, v in data.items() if k in MEMBER_FIELDS}

        name = cleaned.get("name")
        if not isinstance(name, str) or not name.strip():
            raise InputError("Field 'name' is required", 400)
        email = cleaned.get("email")
        if email is not None:
            self._validate_email(email)

        now = datetime.now().isoformat()
        cur = self.db.create(
            "INSERT INTO members (id, name, email, created_at) "
            "VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), name.strip(), email, now),
        )
        self._send_json(201, member_to_dict(cur.lastrowid))

    def borrow(self) -> None:
        data = self._read_body() if self.command != "HEAD" else None
        if not isinstance(data, dict):
            raise InputError("Request body must be a JSON object", 400)

        book_id = self._parse_id(data.get("book_id"))
        member_id = self._parse_id(data.get("member_id"))

        existing_book = self.db.row("SELECT id FROM books WHERE id = ?", (book_id,))
        if existing_book is None:
            raise InputError("Book not found", 404)
        existing_member = self.db.row("SELECT id FROM members WHERE id = ?",
                                      (member_id,))
        if existing_member is None:
            raise InputError("Member not found", 404)

        open_count = self.db.row(
            "SELECT COUNT(*) AS cnt FROM loans "
            "WHERE member_id = ? AND returned = 0",
            (member_id,),
        )["cnt"]
        if open_count >= MAX_OPEN_LOANS:
            raise InputError(
                "Member has reached the maximum of {} open loans".format(MAX_OPEN_LOANS),
                403,
            )

        due_date = (date.today() + timedelta(days=DUPLICATE_PERIOD_DAYS)).isoformat()
        now = datetime.now().isoformat()
        cur = self.db.create(
            "INSERT INTO loans (id, book_id, member_id, due_date, returned, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (str(uuid.uuid4()), book_id, member_id, due_date, now),
        )
        self._send_json(201, loan_to_dict(cur.lastrowid))

    # -- PUT routing --------------------------------------------------------

    def handle_put(self) -> None:
        path = self.request_path
        parts = path.split("/")
        if len(parts) == 3 and parts[1] in SERIALIZERS:
            table, raw_id = parts[1], parts[2]
            self._update(table, raw_id)
        else:
            self._error(404, "Not found")

    def _update(self, table: str, raw_id: Any) -> None:
        item_id = self._parse_id(raw_id)
        data = self._read_body() if self.command != "HEAD" else {}
        if not isinstance(data, dict):
            raise InputError("Request body must be a JSON object", 400)
        cleaned = {k: v for k, v in data.items() if k in SERIALIZERS[table].__name__}  # noqa
        self._apply_update(table, item_id, cleaned)

    def _apply_update(self, table: str, item_id: str, data: Dict[str, Any]) -> None:
        if table == "books":
            self._update_book(item_id, data)
        elif table == "members":
            self._update_member(item_id, data)
        elif table == "loans":
            self._update_loan(item_id, data)
        else:
            self._error(404, "Not found")

    def _update_book(self, item_id: str, data: Dict[str, Any]) -> None:
        row = self.db.row("SELECT * FROM books WHERE id = ?", (item_id,))
        if row is None:
            raise InputError("Book not found", 404)
        cleaned = {k: v for k, v in data.items() if k in BOOK_FIELDS}
        if cleaned:
            self.db.create(
                "UPDATE books SET title=?, author=?, isbn=?, year=? WHERE id=?",
                (cleaned.get("title"), cleaned.get("author"),
                 cleaned.get("isbn"), self._coerce_year(cleaned.get("year")), item_id),
            )
        self._send_json(200, book_to_dict(row))

    def _update_member(self, item_id: str, data: Dict[str, Any]) -> None:
        row = self.db.row("SELECT * FROM members WHERE id = ?", (item_id,))
        if row is None:
            raise InputError("Member not found", 404)
        cleaned = {k: v for k, v in data.items() if k in MEMBER_FIELDS}
        if cleaned:
            if "name" in cleaned and not cleaned["name"].strip():
                raise InputError("Field 'name' must not be empty", 400)
            if "email" in cleaned:
                self._validate_email(cleaned["email"])
            self.db.create(
                "UPDATE members SET name=?, email=? WHERE id=?",
                (cleaned.get("name"), cleaned.get("email"), item_id),
            )
        self._send_json(200, member_to_dict(row))

    def _update_loan(self, item_id: str, data: Dict[str, Any]) -> None:
        row = self.db.row("SELECT * FROM loans WHERE id = ?", (item_id,))
        if row is None:
            raise InputError("Loan not found", 404)
        cleaned = {k: v for k, v in data.items() if k in ("due_date",)}
        if cleaned:
            self.db.create(
                "UPDATE loans SET due_date=?, returned=0 WHERE id=?",
                (cleaned["due_date"], item_id),
            )
        self._send_json(200, loan_to_dict(row))

    # -- DELETE routing -----------------------------------------------------

    def handle_delete(self) -> None:
        path = self.request_path
        parts = path.split("/")
        if len(parts) == 3 and parts[1] in SERIALIZERS:
            table, raw_id = parts[1], parts[2]
            item_id = self._parse_id(raw_id)
            self._delete(table, item_id)
        else:
            self._error(404, "Not found")

    def _delete(self, table: str, item_id: str) -> None:
        if table == "books":
            self.db.create("DELETE FROM books WHERE id = ?", (item_id,))
        elif table == "members":
            self.db.create("DELETE FROM members WHERE id = ?", (item_id,))
        elif table == "loans":
            self.db.create("DELETE FROM loans WHERE id = ?", (item_id,))
        else:
            self._error(404, "Not found")
        self._send_json(204, {})

    # -- validation helpers -------------------------------------------------

    @staticmethod
    def _coerce_year(value: Any) -> int:
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            raise InputError("'year' must be an integer", 400)
        if isinstance(value, str):
            value = value.strip()
        try:
            year = int(value)
        except ValueError:
            raise InputError("'year' must be an integer", 400)
        if year < 0:
            raise InputError("'year' must be a positive integer", 400)
        return year

    @staticmethod
    def _validate_email(email: Any) -> None:
        if not isinstance(email, str) or not email.strip():
            raise InputError("Field 'email' must be a valid string", 400)
        if not EMAIL_RE.match(email.strip()):
            raise InputError("Field 'email' is invalid", 400)


class LibraryServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.db: LibraryDB = kwargs["db"]


# ---------------------------------------------------------------------------
# Server lifecycle
# ---------------------------------------------------------------------------

class ServerContext:
    """Context manager that starts the HTTP server on a free port."""

    def __init__(self, host: str = "127.0.0.1", db: Optional[LibraryDB] = None) -> None:
        self.host = host
        self.db = db or LibraryDB(":memory:")
        self.server = LibraryServer((host, 0), LibraryHandler, db=self.db)
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "ServerContext":
        self._thread.start()
        return self

    def __exit__(self, *exc: Any) -> bool:
        self.server.shutdown()
        self.server.server_close()
        self.db.close()
        return False

    @property
    def base_url(self) -> str:
        return "http://127.0.0.1:{}".format(self.port)


def main() -> None:
    if len(sys.argv) >= 3:
        host, port = sys.argv[1], int(sys.argv[2])
        db = LibraryDB(":memory:")
        server = LibraryServer((host, port), LibraryHandler, db=db)
        server.db = db
        print("Library API listening on {}:{}".format(host, port))
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Shutting down...")
    else:
        print("Usage: {} [host] [port]".format(sys.argv[0]))
        sys.exit(1)


if __name__ == "__main__":
    main()
