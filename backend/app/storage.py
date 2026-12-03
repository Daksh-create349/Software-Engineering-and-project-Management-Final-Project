"""Versioned SQLite schema and transactional storage."""
from pathlib import Path
import os
from sqlalchemy import create_engine, event

ROOT = Path(os.environ.get("CERTISEVA_DATA", Path(__file__).resolve().parents[1] / "data"))
ROOT.mkdir(parents=True, exist_ok=True)
engine = create_engine("sqlite:///" + str(ROOT / "certiseva.sqlite3"), connect_args={"timeout": 20})

@event.listens_for(engine, "connect")
def configure(db, _):
    db.execute("PRAGMA foreign_keys=ON")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('citizen','centre','talathi','tehsildar','admin')),
 active INTEGER NOT NULL DEFAULT 1, recovery TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
 digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expiry INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS applications (
 ref TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
 assigned INTEGER REFERENCES users(id), details TEXT NOT NULL, state TEXT NOT NULL,
 tracking TEXT NOT NULL, updated TEXT NOT NULL, submitted TEXT, comment TEXT,
 recommendation TEXT, issued_days INTEGER
);
CREATE INDEX IF NOT EXISTS by_assignment ON applications(assigned,state);
CREATE INDEX IF NOT EXISTS by_owner ON applications(owner);
CREATE TABLE IF NOT EXISTS documents (
 ref TEXT REFERENCES applications(ref), kind TEXT, media TEXT NOT NULL,
 extension TEXT NOT NULL, content BLOB NOT NULL, PRIMARY KEY(ref,kind)
);
CREATE TABLE IF NOT EXISTS payments (
 id TEXT PRIMARY KEY, ref TEXT NOT NULL REFERENCES applications(ref),
 idempotency TEXT NOT NULL, outcome TEXT NOT NULL, amount INTEGER NOT NULL,
 created TEXT NOT NULL, UNIQUE(ref,idempotency)
);
CREATE UNIQUE INDEX IF NOT EXISTS paid_once ON payments(ref) WHERE outcome='success';
CREATE TABLE IF NOT EXISTS certificates (
 number TEXT PRIMARY KEY, ref TEXT UNIQUE NOT NULL REFERENCES applications(ref),
 issued TEXT NOT NULL, pdf BLOB NOT NULL, signature BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
 id INTEGER PRIMARY KEY, ref TEXT REFERENCES applications(ref),
 actor INTEGER NOT NULL REFERENCES users(id), action TEXT NOT NULL,
 state TEXT, stamp TEXT NOT NULL, note TEXT
);
PRAGMA user_version=1;
"""

def setup():
    with engine.begin() as conn:
        db = conn.connection.driver_connection
        if db.execute("PRAGMA user_version").fetchone()[0] not in (0, 1):
            raise RuntimeError("Unsupported database schema")
        db.executescript(SCHEMA)

def query(db, sql, *args):
    return db.exec_driver_sql(sql, args)

def one(db, sql, *args):
    row = query(db, sql, *args).mappings().first()
    return dict(row) if row else None

def all_rows(db, sql, *args):
    return [dict(row) for row in query(db, sql, *args).mappings()]

def lock(db):
    query(db, "BEGIN IMMEDIATE")

