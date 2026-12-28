# -------------------------------------------------
# unit_library.py   (SQLite‑backed standard‑unit library)
# -------------------------------------------------
import sqlite3
from dataclasses import dataclass
from typing import List, Dict, Any

DB_PATH = "unit_library.db"


def init_db():
    """Create the table if it does not exist and seed a few common sizes."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS standard_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            width REAL NOT NULL,
            height REAL NOT NULL,
            depth REAL NOT NULL,
            material TEXT DEFAULT 'Plywood',
            cabinet_type TEXT DEFAULT 'standard'
        )
        """
    )
    seed_rows = [
        ("Base‑600", 600, 860, 560, "Plywood", "standard"),
        ("Base‑600‑Drawer", 600, 200, 560, "Plywood", "standard"),
        ("Wall‑300", 300, 720, 300, "Plywood", "standard"),
        ("Wall‑300‑Tall", 300, 1200, 300, "Plywood", "standard"),
        ("Corner‑Floor‑600", 600, 860, 600, "Plywood", "standard"),
        ("Tall‑Pantry‑300", 300, 2100, 300, "Plywood", "standard"),
    ]
    cur.execute("SELECT COUNT(*) FROM standard_units")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO standard_units (name, width, height, depth, material, cabinet_type) VALUES (?,?,?,?,?,?)",
            seed_rows,
        )
    conn.commit()
    conn.close()


# -----------------------------------------------------------------
# CRUD helpers
# -----------------------------------------------------------------
def add_standard_unit(
    name: str,
    width: float,
    height: float,
    depth: float,
    material: str = "Plywood",
    cabinet_type: str = "standard",
) -> int:
    """Insert a new unit and return its auto‑generated id."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO standard_units (name, width, height, depth, material, cabinet_type) VALUES (?,?,?,?,?,?)",
        (name, width, height, depth, material, cabinet_type),
    )
    unit_id = cur.lastrowid
    conn.commit()
    conn.close()
    return unit_id


def update_standard_unit(
    unit_id: int,
    name: str,
    width: float,
    height: float,
    depth: float,
    material: str,
    cabinet_type: str,
) -> None:
    """Update an existing unit."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE standard_units SET name=?, width=?, height=?, depth=?, material=?, cabinet_type=? WHERE id=?",
        (name, width, height, depth, material, cabinet_type, unit_id),
    )
    conn.commit()
    conn.close()


def delete_standard_unit(unit_id: int) -> None:
    """Remove a unit from the library."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM standard_units WHERE id=?", (unit_id,))
    conn.commit()
    conn.close()


def get_all_units() -> List[Dict[str, Any]]:
    """Return every unit as a list of dicts (including the auto‑id)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, name, width, height, depth, material, cabinet_type FROM standard_units")
    rows = cur.fetchall()
    conn.close()
    return [
        {"id": r[0], "name": r[1], "width": r[2], "height": r[3], "depth": r[4],
         "material": r[5], "cabinet_type": r[6]}
        for r in rows
    ]