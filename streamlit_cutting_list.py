# -------------------------------------------------
# streamlit_cutting_list.py   (full Streamlit UI)
# -------------------------------------------------
import streamlit as st
import csv
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, Any
import sqlite3
import os

# ---------- Standard‑unit library ----------
import unit_library
unit_library.init_db()                # create / seed the DB once

# ---------- Dataclass (shared) ----------
@dataclass
class Cabinet:
    name: str
    width: float          # mm
    height: float         # mm
    depth: float          # mm
    material: str = "Plywood"
    cabinet_type: str = "custom"


# ---------- Helper: turn a DB row into a Cabinet ----------
def cabinet_from_standard(unit_dict: dict, quantity: int = 1) -> List[Cabinet]:
    """Return `quantity` copies of a Cabinet built from the DB row."""
    cabinets = []
    for _ in range(quantity):
        cab = Cabinet(
            name=unit_dict["name"],
            width=unit_dict["width"],
            height=unit_dict["height"],
            depth=unit_dict["depth"],
            material=unit_dict.get("material", "Plywood"),
            cabinet_type=unit_dict.get("cabinet_type", "standard"),
        )
        cabinets.append(cab)
    return cabinets


# ---------- Thickness‑aware cutting list ----------
def calculate_cutting_pieces(cabinet: Cabinet,
                             material_thickness: float = 16.0) -> List[Dict[str, Any]]:
    """
    Generate default cutting pieces based on cabinet dimensions.
    The list respects the supplied material thickness (default 16 mm)
    so that every part already has the ‘cleat/shelf’ offsets built‑in.
    """
    w, h, d = cabinet.width, cabinet.height, cabinet.depth
    t = material_thickness

    def entry(part: str, qty: int, **kw) -> Dict[str, Any]:
        base = {"part": part, "quantity": qty}
        base.update(kw)
        return base

    # -----------------------------------------------------------------
    # 1️⃣ Top panel + two cleats
    # -----------------------------------------------------------------
    top_width   = w - 2 * t          # panel width after cleat clearance
    top_depth   = d - t              # panel depth (one thickness removed)
    cleat_len   = w - 2 * t          # cleat length = reduced top width
    cleat_depth = t                  # cleat “height” = material thickness
    pieces = [
        entry("top", 1, width=top_width, depth=top_depth,
              note=f"Top panel ({top_width:.0f} mm × {top_depth:.0f} mm)."),
        entry("cleat", 2, width=cleat_len, depth=cleat_depth,
              note=f"Cleat ({cleat_len:.0f} mm × {cleat_depth:.0f} mm). Two required."),
    ]

    # -----------------------------------------------------------------
    # 2️⃣ Bottom panel
    # -----------------------------------------------------------------
    bottom_width = w - 2 * t
    pieces += [
        entry("bottom", 1, width=bottom_width, depth=d,
              note=f"Bottom panel ({bottom_width:.0f} mm × {d:.0f} mm)."),
    ]

    # -----------------------------------------------------------------
    # 3️⃣ Back panel
    # -----------------------------------------------------------------
    pieces += [
        entry("back_panel", 1, width=bottom_width, height=h - 2 * t,
              note=f"Back panel ({bottom_width:.0f} mm × {h - 2 * t:.0f} mm)."),
    ]

    # -----------------------------------------------------------------
    # 4️⃣ Side panels (left & right)
    # -----------------------------------------------------------------
    side_height = h - 2 * t
    side_depth  = d - t
    pieces += [
        entry("left_side", 1, height=side_height, depth=side_depth,
              note=f"Left side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
        entry("right_side", 1, height=side_height, depth=side_depth,
              note=f"Right side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
    ]

    # -----------------------------------------------------------------
    # 5️⃣ Shelves (default 2)
    # -----------------------------------------------------------------
    shelf_width  = w - 2 * t
    shelf_depth  = d - t
    pieces += [
        entry("shelves", 2, width=shelf_width, depth=shelf_depth,
              note=f"Shelf ({shelf_width:.0f} mm × {shelf_depth:.0f} mm). Adjust count."),
    ]

    return pieces


# -------------------------------------------------
# Streamlit UI
# -------------------------------------------------
st.set_page_config(page_title="Kitchen Cutting List", layout="wide")
st.title("🪑 Kitchen Cutting List Generator")
st.caption("Create cutting lists for a full kitchen layout")

# Initialise session state
if "cabinets" not in st.session_state:
    st.session_state.cabinets = []

# -------------------------------------------------
# Load sample kitchen (first run only)
# -------------------------------------------------
if not st.session_state.cabinets:
    if st.button("🛠️ Load sample kitchen (5 base + 3 drawer + 4 wall + 1 corner)"):
        st.session_state.cabinets = unit_library.expand_kitchen_layout(
            n_base=5, n_drawer=3, n_wall=4, n_corner=1)
        st.success("✅ Sample kitchen loaded")
        st.experimental_rerun()

# -------------------------------------------------
# Sidebar – standard‑unit library
# -------------------------------------------------
st.sidebar.header("📚 Standard Unit Library")
units = unit_library.get_all_units()          # list of dicts

selected_name = st.sidebar.selectbox(
    "Choose a cabinet type",
    options=[u["name"] for u in units],
    format_func=lambda x: x,
)

qty = st.sidebar.number_input("Quantity", min_value=1, step=1, value=1)

if st.sidebar.button("➕ Add selected units"):
    added = cabinet_from_standard(
        next(u for u in units if u["name"] == selected_name), qty)
    if "cabinets" not in st.session_state:
        st.session_state.cabinets = []
    st.session_state.cabinets.extend(added)
    st.sidebar.success(f"Added {qty} × {selected_name}")

# -------------------------------------------------
# Manual add‑a‑cabinet form (ad‑hoc cabinets)
# -------------------------------------------------
with st.form(key="cabinet_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Cabinet name")
        width = st.number_input("Width (mm)", min_value=0.1, step=10.0, value=600.0)
        height = st.number_input("Height (mm)", min_value=0.1, step=10.0, value=800.0)
    with col2:
        depth = st.number_input("Depth (mm)", min_value=0.1, step=10.0, value=500.0)
        material = st.text_input("Material", value="Plywood")
        ctype = st.selectbox("Cabinet type", ["custom", "standard"])
    submit = st.form_submit_button("Add Custom Cabinet")

if submit and name.strip():
    cab = Cabinet(
        name=name.strip(),
        width=width,
        height=height,
        depth=depth,
        material=material.strip() or "Plywood",
        cabinet_type=ctype,
    )
    st.session_state.cabinets.append(cab)
    st.success(f"✅ '{name}' added")

# -------------------------------------------------
# Generate cutting list
# -------------------------------------------------
if st.session_state.cabinets:
    thickness = st.number_input(
        "Material thickness (mm)", min_value=0.1, step=1.0, value=16.0,
        help="Standard plywood/melamine is usually 15–19 mm."
    )

    if st.button("📋 Generate Cutting List", type="primary"):
        all_pieces: List[Dict[str, Any]] = []
        for cab in st.session_state.cabinets:
            pieces = calculate_cutting_pieces(cab, material_thickness=thickness)
            for p in pieces:
                entry = {
                    "cabinet_name": cab.name,
                    "material": cab.material,
                    "cabinet_type": cab.cabinet_type,
                    **p,
                }
                all_pieces.append(entry)

        df = pd.DataFrame(all_pieces)

        if "note" in df.columns:
            st.info(df["note"].iloc[0])

        st.dataframe(df, use_container_width=True, height=450)

        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_bytes,
            file_name="kitchen_cutting_list.csv",
            mime="text/csv",
        )

    st.caption(f"Total cabinets in session: {len(st.session_state.cabinets)}")
else:
    st.info("Add cabinets (standard or custom) using the form or the standard‑unit library.")