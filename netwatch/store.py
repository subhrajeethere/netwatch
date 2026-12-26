"""SQLite storage and reporting."""
import sqlite3
import time
from contextlib import closing

FAILS_FOR_DOWN = 3  # consecutive failures before a target counts as DOWN


class Store:
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS results"
                       "(ts REAL, name TEXT, ok INTEGER, ms REAL, detail TEXT)")
            db.execute("CREATE INDEX IF NOT EXISTS by_name ON results(name, ts)")

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def add(self, name, ok, ms, detail, ts=None):
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO results VALUES (?,?,?,?,?)",
                       (ts or time.time(), name, int(ok), ms, detail))

    def rows(self, name, limit=500):
        """Newest `limit` results, oldest first."""
        with closing(self.connect()) as db:
            found = db.execute("SELECT ts, ok, ms, detail FROM results WHERE name=?"
                               " ORDER BY ts DESC LIMIT ?", (name, limit)).fetchall()
        return found[::-1]

    def summary(self, name):
        rows = self.rows(name)
        if not rows:
            return {"name": name, "status": "NO DATA", "history": []}
        times = [r[2] for r in rows if r[2] is not None]
        recent = rows[-FAILS_FOR_DOWN:]
        if rows[-1][1]:
            status = "UP"
        elif len(recent) == FAILS_FOR_DOWN and not any(r[1] for r in recent):
            status = "DOWN"
        else:
            status = "WARNING"
        jumps = [abs(b - a) for a, b in zip(times, times[1:])]
        return {
            "name": name,
            "status": status,
            "detail": rows[-1][3],
            "checks": len(rows),
            "loss_pct": round(100 * sum(not r[1] for r in rows) / len(rows), 1),
            "avg_ms": round(sum(times) / len(times), 1) if times else None,
            "jitter_ms": round(sum(jumps) / len(jumps), 1) if jumps else None,
            "history": [r[2] for r in rows[-60:]],
        }

    def export(self, writer):
        writer.writerow(["time", "name", "ok", "latency_ms", "detail"])
        with closing(self.connect()) as db:
            for ts, *rest in db.execute("SELECT * FROM results ORDER BY ts"):
                writer.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)), *rest])
