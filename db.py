"""SQLite storage, so the tracker and memory survive restarts."""
import sqlite3

STATUSES = ["new", "contacted", "replied", "meeting", "confirmed", "declined"]
EDITABLE = {"status", "assignee", "amount", "email", "contact_source", "subject", "draft"}


def connect(path="data/sponsors.db"):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS sponsors (
        id INTEGER PRIMARY KEY, name TEXT, area TEXT, category TEXT, website TEXT,
        email TEXT, contact_source TEXT DEFAULT '', score INTEGER, reason TEXT,
        subject TEXT, draft TEXT, status TEXT DEFAULT 'new',
        assignee TEXT DEFAULT '', amount REAL DEFAULT 0, UNIQUE(name, area))""")
    return con


def exists(con, c):
    return con.execute("SELECT 1 FROM sponsors WHERE name=? AND area=?",
                       (c["name"], c["area"])).fetchone() is not None


def add(con, c):
    keys = ["name", "area", "category", "website", "email", "contact_source",
            "score", "reason", "subject", "draft"]
    with con:
        con.execute(f"INSERT OR IGNORE INTO sponsors ({','.join(keys)}) "
                    f"VALUES ({','.join('?' * len(keys))})", [c.get(k, "") for k in keys])


def update(con, row_id, **fields):
    if not fields or not set(fields) <= EDITABLE:
        raise ValueError("field not editable")
    with con:
        con.execute(f"UPDATE sponsors SET {','.join(k + '=?' for k in fields)} WHERE id=?",
                    [*fields.values(), row_id])


def history(con):
    rows = con.execute("""SELECT category, SUM(status='confirmed') yes, SUM(status='declined') no
                          FROM sponsors GROUP BY category HAVING yes + no > 0""")
    return {r["category"]: {"yes": r["yes"], "no": r["no"]} for r in rows}


def bonus(category, past):
    """-3 to +3 from past outcomes; 0 when there is no data."""
    h = past.get(category, {"yes": 0, "no": 0})
    return round(6 * (h["yes"] + 1) / (h["yes"] + h["no"] + 2) - 3)


def ranked(con):
    past = history(con)
    rows = [dict(r) for r in con.execute("SELECT * FROM sponsors")]
    for r in rows:
        r["bonus"] = bonus(r["category"], past)
    return sorted(rows, key=lambda r: r["score"] + r["bonus"], reverse=True)


def raised(con):
    return con.execute("SELECT COALESCE(SUM(amount),0) FROM sponsors WHERE status='confirmed'").fetchone()[0]
