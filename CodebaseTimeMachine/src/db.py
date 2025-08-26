from __future__ import annotations
import os, sqlite3, json
from typing import Iterable

DB_PATH = os.getenv('DB_PATH', 'ctm.db')
DDL = '''
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS repos (
  id TEXT PRIMARY KEY, remote_url TEXT, default_branch TEXT, last_indexed_at TEXT
);
CREATE TABLE IF NOT EXISTS commits (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, author_name TEXT, author_email TEXT,
  authored_date TEXT, committed_date TEXT, message TEXT, insertions INTEGER, deletions INTEGER
);
CREATE TABLE IF NOT EXISTS commit_files (
  commit_id TEXT NOT NULL, path TEXT NOT NULL, change_type TEXT, lines_added INTEGER, lines_deleted INTEGER
);
CREATE TABLE IF NOT EXISTS summaries (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, level TEXT NOT NULL, text TEXT, topics TEXT
);
CREATE TABLE IF NOT EXISTS vectors (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, kind TEXT NOT NULL, text TEXT, embedding TEXT
);
'''

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(conn):
    conn.executescript(DDL); conn.commit()

def upsert_commit(conn, doc: dict):
    conn.execute('''
      INSERT INTO commits (id, repo_id, author_name, author_email, authored_date, committed_date, message, insertions, deletions)
      VALUES (:id, :repo_id, :author_name, :author_email, :authored_date, :committed_date, :message, :insertions, :deletions)
      ON CONFLICT(id) DO UPDATE SET
        repo_id=excluded.repo_id, author_name=excluded.author_name, author_email=excluded.author_email,
        authored_date=excluded.authored_date, committed_date=excluded.committed_date, message=excluded.message,
        insertions=excluded.insertions, deletions=excluded.deletions
    ''', doc)

def upsert_commit_files(conn, commit_id: str, files: Iterable[dict]):
    conn.execute('DELETE FROM commit_files WHERE commit_id=?', (commit_id,))
    conn.executemany('''
      INSERT INTO commit_files (commit_id, path, change_type, lines_added, lines_deleted)
      VALUES (:commit_id, :path, :change_type, :lines_added, :lines_deleted)
    ''', [{**f, 'commit_id': commit_id} for f in files])

def upsert_vector(conn, meta: dict, embedding: list[float]):
    conn.execute('''
      INSERT INTO vectors (id, repo_id, kind, text, embedding)
      VALUES (:id, :repo_id, :kind, :text, :embedding)
      ON CONFLICT(id) DO UPDATE SET repo_id=excluded.repo_id, kind=excluded.kind, text=excluded.text, embedding=excluded.embedding
    ''', {**meta, 'embedding': json.dumps(embedding)})
