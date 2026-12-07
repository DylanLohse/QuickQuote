"""
db.py - Data tier for QuickQuote (SQLite).
 
Every SQL statement uses ? placeholders instead of string formatting,
so user input can never be run as SQL (prevents SQL injection).
"""
 
import os
import sqlite3
from datetime import datetime
 
# Always store the database next to this file, no matter which folder
# the app is started from. Otherwise a different working directory
# would create a new, empty database and saved quotes would seem to vanish.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("DATABASE_PATH") or "quickquote.db"
if not os.path.isabs(DB_PATH):
    DB_PATH = os.path.join(BASE_DIR, DB_PATH) 
SCHEMA = """
CREATE TABLE IF NOT EXISTS quotes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT    NOT NULL,
    customer_name   TEXT    NOT NULL,
    customer_email  TEXT,
    address         TEXT,
    room_length     REAL    NOT NULL,
    room_width      REAL    NOT NULL,
    wall_height     REAL    NOT NULL,
    num_doors       INTEGER NOT NULL,
    num_windows     INTEGER NOT NULL,
    coats           INTEGER NOT NULL,
    paint_grade     TEXT    NOT NULL,
    prep_level      TEXT    NOT NULL,
    include_ceiling INTEGER NOT NULL,
    paint_area      REAL    NOT NULL,
    gallons         INTEGER NOT NULL,
    paint_cost      REAL    NOT NULL,
    supplies_cost   REAL    NOT NULL,
    labor_hours     REAL    NOT NULL,
    labor_cost      REAL    NOT NULL,
    subtotal        REAL    NOT NULL,
    markup          REAL    NOT NULL,
    tax             REAL    NOT NULL,
    total           REAL    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'Draft'
);
"""
 
# Column order used for INSERT and CSV export
FIELDS = [
    "customer_name", "customer_email", "address", "room_length", "room_width",
    "wall_height", "num_doors", "num_windows", "coats", "paint_grade",
    "prep_level", "include_ceiling", "paint_area", "gallons", "paint_cost",
    "supplies_cost", "labor_hours", "labor_cost", "subtotal", "markup", "tax", "total",
]
 
 
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # rows behave like dicts: row["total"]
    return conn
 
 
def init_db():
    """Create the table the first time the app runs."""
    with get_connection() as conn:
        conn.execute(SCHEMA)
 
 
def create_quote(details, estimate):
    """CREATE: save a new quote and return its id."""
    record = {**details, **estimate}
    record["include_ceiling"] = 1 if record["include_ceiling"] else 0
    columns = ", ".join(["created_at"] + FIELDS)
    placeholders = ", ".join(["?"] * (len(FIELDS) + 1))
    values = [datetime.now().strftime("%Y-%m-%d %H:%M")] + [record[f] for f in FIELDS]
    with get_connection() as conn:
        cur = conn.execute(f"INSERT INTO quotes ({columns}) VALUES ({placeholders})", values)
        return cur.lastrowid
 
 
def get_quote(quote_id):
    """READ one quote, or None if it doesn't exist."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM quotes WHERE id = ?", (quote_id,)).fetchone()
    return dict(row) if row else None
 
 
def list_quotes():
    """READ all quotes, newest first."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM quotes ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]
 
 
def update_status(quote_id, status):
    """UPDATE a quote's status. Returns True if a row was changed."""
    with get_connection() as conn:
        cur = conn.execute("UPDATE quotes SET status = ? WHERE id = ?", (status, quote_id))
        return cur.rowcount > 0