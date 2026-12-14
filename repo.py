"""Database layer: SQLite (built into Python, one file, nothing to install)."""
import json
import sqlite3
from contextlib import closing

import config
import seed_data


def _strip(doc, *hide):
    return None if doc is None else {k: v for k, v in doc.items() if k not in hide}


class SqliteRepo:
    def __init__(self, path):
        self.path = path
        self._exec("CREATE TABLE IF NOT EXISTS docs ("
                   "id INTEGER PRIMARY KEY AUTOINCREMENT, col TEXT NOT NULL, key TEXT, body TEXT NOT NULL)")
        self._exec("CREATE UNIQUE INDEX IF NOT EXISTS ux_docs ON docs(col, key)")

    def _exec(self, sql, args=()):
        with closing(sqlite3.connect(self.path, timeout=10)) as con:     # new connection per call = thread safe
            rows = con.execute(sql, args).fetchall()
            con.commit()
            return rows

    def _put(self, col, key, doc):
        self._exec("INSERT OR REPLACE INTO docs(col, key, body) VALUES (?,?,?)", (col, key, json.dumps(doc, ensure_ascii=False)))

    def _all(self, col):
        return [json.loads(r[0]) for r in self._exec("SELECT body FROM docs WHERE col=? ORDER BY id", (col,))]

    def _one(self, col, key):
        r = self._exec("SELECT body FROM docs WHERE col=? AND key=?", (col, key))
        return json.loads(r[0][0]) if r else None

    # ---- setup ----
    def ping(self):
        self._exec("SELECT 1")

    def ensure_seeded(self):
        if not self._all("college"):
            self.reseed()

    def reseed(self, include_demo=True):
        """Reload college info, courses, schemes and map pins from seed_data.py."""
        self._exec("DELETE FROM docs WHERE col IN ('college','courses','schemes','locations')")
        self._put("college", "main", seed_data.COLLEGE)
        for i, c in enumerate(seed_data.COURSES):
            self._put("courses", f"{i:03d}", c)
        for i, s in enumerate(seed_data.SCHEMES):
            self._put("schemes", f"{i:03d}", s)
        for loc in seed_data.LOCATIONS:
            self._put("locations", loc["id"], loc)
        if include_demo:
            self.remove_demo()
            for s in seed_data.STUDENTS:
                self.upsert_student(s)
            for r in seed_data.RESULTS:
                self.upsert_result(r)
        print("Database ready:", self.path)

    # ---- public info ----
    def college(self):
        return self._one("college", "main") or {}

    def courses(self):
        return self._all("courses")

    def schemes(self):
        return self._all("schemes")

    def locations(self):
        return self._all("locations")

    # ---- students / results ----
    def student(self, roll_no):
        return _strip(self._one("students", roll_no.upper()), "password_hash")

    def student_with_hash(self, roll_no):
        return self._one("students", roll_no.upper())

    def result(self, roll_no, semester):
        return self._one("results", f"{roll_no.upper()}|{int(semester)}")

    def results_for(self, roll_no):
        rows = self._exec("SELECT body FROM docs WHERE col='results' AND key LIKE ?", (roll_no.upper() + "|%",))
        return sorted((json.loads(r[0]) for r in rows), key=lambda d: d["semester"])

    # ---- writes (used by import_data.py) ----
    def upsert_student(self, doc):
        self._put("students", doc["roll_no"].upper(), doc)

    def upsert_result(self, doc):
        self._put("results", f"{doc['roll_no'].upper()}|{int(doc['semester'])}", doc)

    def remove_demo(self):
        counts = []
        for col in ("students", "results"):
            n = 0
            for key, body in self._exec("SELECT key, body FROM docs WHERE col=?", (col,)):
                if json.loads(body).get("demo"):
                    self._exec("DELETE FROM docs WHERE col=? AND key=?", (col, key))
                    n += 1
            counts.append(n)
        return tuple(counts)


def make_repo():
    return SqliteRepo(config.SQLITE_PATH)
