"""V3 tables live in the same SQLite file as the rest of EZLA."""
from memory import database as db

db.run("CREATE TABLE IF NOT EXISTS agent_schedules(id INTEGER PRIMARY KEY, agent TEXT NOT NULL, task TEXT NOT NULL, every_min INTEGER NOT NULL, next_run REAL NOT NULL, enabled INTEGER DEFAULT 1)")
db.run("CREATE TABLE IF NOT EXISTS agent_runs(id INTEGER PRIMARY KEY, agent TEXT, task TEXT, status TEXT, output TEXT, ts REAL)")
db.run("CREATE TABLE IF NOT EXISTS monitor_state(topic TEXT PRIMARY KEY, last_digest TEXT, ts REAL)")
db.run("CREATE TABLE IF NOT EXISTS doc_files(path TEXT PRIMARY KEY, mtime REAL, chunks INTEGER)")
try:
    db.run("CREATE VIRTUAL TABLE IF NOT EXISTS doc_chunks USING fts5(path UNINDEXED, chunk)")
    FTS = True
except Exception:  # SQLite built without FTS5: fall back to a plain table + LIKE
    db.run("CREATE TABLE IF NOT EXISTS doc_chunks(path TEXT, chunk TEXT)")
    FTS = False
