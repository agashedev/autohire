#!/usr/bin/env python3
"""Phase 1 — Candidate profile manager.

Keeps the resume-derived profile and user-selected preferences SEPARATE
(§3.1). Maintains multiple resume versions per candidate, tracks which profile
version generated each evaluation, and invalidates dependent evaluations when a
resume changes (§9: changing a resume invalidates its previous evaluations).

Storage: SQLite in scripts/.taskstore/autohire.db (shared with the task store).
The HMAC-keyed resume hash is the public candidate identifier — raw resume
hashes are never exposed in logs or public IDs (§7 privacy).
"""
import json, sqlite3, time, hashlib, pathlib
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "scripts" / ".taskstore" / "autohire.db"
DB.parent.mkdir(parents=True, exist_ok=True)
CACHE = ROOT / "scripts" / ".eval_cache"

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidates (
  candidate_id TEXT PRIMARY KEY, name TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS candidate_resumes (
  candidate_id TEXT, resume_hash TEXT, uploaded_at TEXT,
  PRIMARY KEY(candidate_id, resume_hash));
CREATE TABLE IF NOT EXISTS candidate_prefs (
  candidate_id TEXT PRIMARY KEY, prefs_json TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS eval_deps (
  eval_key TEXT PRIMARY KEY, candidate_id TEXT, resume_hash TEXT, jd_hash TEXT, created_at TEXT);
"""

def init_db():
    """Run schema + WAL once. DDL per connection deadlocks under concurrent writes."""
    c = sqlite3.connect(str(DB), timeout=10)
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=5000")
        c.executescript(SCHEMA)
        c.commit()
    finally:
        c.close()

@contextmanager
def _conn():
    """Open, yield, commit-on-success, close. No DDL here (see init_db)."""
    c = sqlite3.connect(str(DB), timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=5000")
    try:
        yield c
    except Exception:
        c.rollback()
        raise
    else:
        c.commit()
    finally:
        c.close()

def _candidate_id(name: str, resume_hash: str) -> str:
    """Stable candidate ID from name + first resume hash seen (HMAC'd)."""
    import hmac
    base = f"{name or 'anon'}|{resume_hash[:12]}"
    return "cand_" + hmac.new(b"autohire-cand-id", base.encode(), hashlib.sha256).hexdigest()[:16]

# ── public API ──────────────────────────────────────────────────────────────
def register(name: str, resume_hash: str) -> str:
    """Register or fetch a candidate; link this resume version. Returns candidate_id."""
    cid = _candidate_id(name, resume_hash)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO candidates(candidate_id,name,created_at) VALUES(?,?,?)", (cid, name, now))
        c.execute("INSERT OR IGNORE INTO candidate_resumes(candidate_id,resume_hash,uploaded_at) VALUES(?,?,?)", (cid, resume_hash, now))
    return cid

def get_resumes(candidate_id: str) -> list:
    with _conn() as c:
        return [r["resume_hash"] for r in c.execute("SELECT resume_hash FROM candidate_resumes WHERE candidate_id=? ORDER BY uploaded_at", (candidate_id,))]

def set_preferences(candidate_id: str, prefs: dict) -> None:
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    with _conn() as c:
        c.execute("INSERT INTO candidate_prefs(candidate_id,prefs_json,updated_at) VALUES(?,?,?) ON CONFLICT(candidate_id) DO UPDATE SET prefs_json=excluded.prefs_json, updated_at=excluded.updated_at",
                  (candidate_id, json.dumps(prefs), now))

def get_preferences(candidate_id: str) -> dict:
    with _conn() as c:
        r = c.execute("SELECT prefs_json FROM candidate_prefs WHERE candidate_id=?", (candidate_id,)).fetchone()
        return json.loads(r["prefs_json"]) if r else {"targetTitles": [], "locations": [], "workModes": [], "excludeRoles": [], "salaryFloor": None}

def record_eval(candidate_id: str, resume_hash: str, jd_hash: str) -> str:
    """Track that an evaluation depends on this resume_hash (for invalidation)."""
    key = f"{resume_hash}_{jd_hash}"
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO eval_deps(eval_key,candidate_id,resume_hash,jd_hash,created_at) VALUES(?,?,?,?,?)",
                  (key, candidate_id, resume_hash, jd_hash, time.strftime("%Y-%m-%dT%H:%M:%S")))
    return key

def invalidate_resume(resume_hash: str) -> int:
    """When a resume changes, delete all cached evaluations that depended on the
    OLD resume_hash. Returns count invalidated. (A new resume gets a new hash, so
    old evals are naturally stale; this explicitly purges them.)"""
    n = 0
    with _conn() as c:
        rows = c.execute("SELECT eval_key FROM eval_deps WHERE resume_hash=?", (resume_hash,)).fetchall()
        for r in rows:
            # delete cache files matching this resume_hash
            for f in CACHE.glob(f"eval_{resume_hash}_*.json"):
                try: f.unlink(); n += 1
                except OSError: pass
        c.execute("DELETE FROM eval_deps WHERE resume_hash=?", (resume_hash,))
    return n

def list_candidates() -> list:
    with _conn() as c:
        rows = c.execute("SELECT candidate_id, name, created_at FROM candidates ORDER BY created_at DESC").fetchall()
        out = []
        for r in rows:
            resumes = get_resumes(r["candidate_id"])
            out.append({"candidate_id": r["candidate_id"], "name": r["name"], "created_at": r["created_at"], "resume_versions": len(resumes)})
        return out

if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for c in list_candidates(): print(f"  {c['candidate_id']}  {c['name']:<20}  resumes={c['resume_versions']}  {c['created_at']}")
    else:
        print("commands: list")
