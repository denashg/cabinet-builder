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


def get_all_units() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, width, height, depth, material, cabinet_type FROM standard_units"
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "name": r[1],
            "width": r[2],
            "height": r[3],
            "depth": r[4],
            "material": r[5],
            "cabinet_type": r[6],
        }
        for r in rows
    ]


# -----------------------------------------------------------------
# Helper to expand a full kitchen layout (used on first run)
# -----------------------------------------------------------------
def expand_kitchen_layout(
    n_base: int = 5,
    n_drawer: int = 3,
    n_wall: int = 4,
    n_corner: int = 1,
) -> List[Cabinet]:
    """
    Return a list of Cabinet objects that represent a full kitchen.
    Uses the preset dimensions defined in the module.
    """
    from unit_library import (
        BASE_PRESET,
        BASE_DRAWER_PRESET,
        WALL_PRESET,
        CORNER_FLOOR_PRESET,
    )  # imported lazily to avoid circular import at module‑load time

    cabinets: List[Cabinet] = []
    for i in range(1, n_base + 1):
        cabinets.append(Cabinet(
            name=f"Base-{i:02d}",
            width=BASE_PRESET.width,
            height=BASE_PRESET.height,
            depth=BASE_PRESET.depth,
            material=BASE_PRESET.material,
            cabinet_type=BASE_PRESET.cabinet_type,
        ))
    for i in range(1, n_drawer + 1):
        cabinets.append(Cabinet(
            name=f"Drawer-Base-{i:02d}",
            width=BASE_DRAWER_PRESET.width,
            height=BASE_DRAWER_PRESET.height,
            depth=BASE_DRAWER_PRESET.depth,
            material=BASE_DRAWER_PRESET.material,
            cabinet_type=BASE_DRAWER_PRESET.cabinet_type,
        ))
    for i in range(1, n_wall + 1):
        cabinets.append(Cabinet(
            name=f"Wall-{i:02d}",
            width=WALL_PRESET.width,
            height=WALL_PRESET.height,
            depth=WALL_PRESET.depth,
            material=WALL_PRESET.material,
            cabinet_type=WALL_PRESET.cabinet_type,
        ))
    cabinets.append(Cabinet(
        name=CORNER_FLOOR_PRESET.name,
        width=CORNER_FLOOR_PRESET.width,
        height=CORNER_FLOOR_PRESET.height,
        depth=CORNER_FLOOR_PRESET.depth,
        material=CORNER_FLOOR_PRESET.material,
        cabinet_type=CORNER_FLOOR_PRESET.cabinet_type,
    ))
    return cabinets