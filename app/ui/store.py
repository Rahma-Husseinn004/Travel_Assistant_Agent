"""Saved itineraries: a small SQLite table next to the agent's checkpoints. A plan is saved when it is approved."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid

from egypt_travel.config import settings

SCHEMA = """CREATE TABLE IF NOT EXISTS trips (
  id TEXT PRIMARY KEY, name TEXT, cities TEXT, dates TEXT, days INTEGER, cost INTEGER, budget REAL,
  status TEXT, updated REAL, plan_md TEXT, itinerary TEXT)"""


def _db():
    con = sqlite3.connect(str(settings.saved_trips_db))
    con.row_factory = sqlite3.Row
    con.execute(SCHEMA)
    return con


def save_trip(itinerary: dict, plan_md: str, requirements: dict, dates: str = "") -> str:
    tid = uuid.uuid4().hex[:8]
    cities = list(dict.fromkeys(d.get("base_city", "") for d in itinerary.get("days", [])))
    with _db() as con:
        con.execute("INSERT INTO trips VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (tid, itinerary.get("title") or "My Egypt trip", ", ".join(cities), dates,
                     len(itinerary.get("days", [])), (itinerary.get("cost") or {}).get("total_usd", 0),
                     requirements.get("budget_usd"), "approved", time.time(), plan_md, json.dumps(itinerary)))
    return tid


def list_trips() -> list[dict]:
    with _db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM trips ORDER BY updated DESC")]


def duplicate_trip(tid: str):
    with _db() as con:
        r = con.execute("SELECT * FROM trips WHERE id=?", (tid,)).fetchone()
        if r:
            r = dict(r)
            r.update(id=uuid.uuid4().hex[:8], name=r["name"] + " (copy)", updated=time.time())
            con.execute("INSERT INTO trips VALUES (?,?,?,?,?,?,?,?,?,?,?)", tuple(r.values()))


def delete_trip(tid: str):
    with _db() as con:
        con.execute("DELETE FROM trips WHERE id=?", (tid,))


def when(ts: float) -> str:
    d = time.time() - ts
    if d < 3600 * 20:
        return "Today, " + time.strftime("%H:%M", time.localtime(ts))
    if d < 3600 * 44:
        return "Yesterday"
    return time.strftime("%d %b", time.localtime(ts))
