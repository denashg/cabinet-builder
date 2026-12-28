# -------------------------------------------------
# streamlit_cutting_list.py  (full minimal version)
# -------------------------------------------------
import streamlit as st
import csv
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, Any

# -------------------- Dataclass & presets --------------------
@dataclass
class Cabinet:
    name: str
    width: float          # mm
    height: float         # mm
    depth: float          # mm
    material: str = "Plywood"
    cabinet_type: str = "custom"

# Preset sizes (adjust once to match your catalogue)
BASE_PRESET = Cabinet(name="Base-600", width=600, height=860, depth=560)
BASE_DRAWER_PRESET = Cabinet(name="Base-Drawer-600", width=600, height=200, depth=560)
WALL_PRESET = Cabinet(name="Wall-300", width=300, height=720, depth=300)
CORNER_FLOOR_PRESET = Cabinet(name="Corner-Floor-600", width=600, height=860, depth=600)

# -------------------- Helper to build a kitchen --------------------
def expand_kitchen_layout(
    n_base: int = 5,
    n_drawer: int = 3,
    n_wall: int = 4,
    n_corner: int = 1,
) -> List[Cabinet]:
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

# -------------------- Thickness‑aware cutting list --------------------
def calculate_cutting_pieces(cabinet: Cabinet,
                             material_thickness: float = 16.0) -> List[Dict[str, Any]]:
    w, h, d = cabinet.width, cabinet.height, cabinet.depth
    t = material_thickness

    def entry(part: str, qty: int, **kw) -> Dict[str, Any]:
        base = {"part": part, "quantity": qty}
        base.update(kw)
        return base

    # Top + cleats
    top_width = w - 2 * t
    top_depth = d - t
    cleat_len = w - 2 * t
    cleat_depth = t
    pieces = [
        entry("top", 1, width=top_width, depth=top_depth,
              note=f"Top panel ({top_width:.0f} mm × {top_depth:.0f} mm)."),
        entry("cleat", 2, width=cleat_len, depth=cleat_depth,
              note=f"Cleat ({cleat_len:.0f} mm × {cleat_depth:.0f} mm). Two required."),
    ]

    # Bottom
    bottom_width = w - 2 * t
    pieces += [
        entry("bottom", 1, width=bottom_width, depth=d,
              note=f"Bottom panel ({bottom_width:.0f} mm × {d:.0f} mm)."),
    ]

    # Back panel
    pieces += [
        entry("back_panel", 1, width=bottom_width, height=h - 2 * t,
              note=f"Back panel ({bottom_width:.0f} mm × {h - 2 * t:.0f} mm)."),
    ]

    # Side panels
    side_height = h - 2 * t
    side_depth = d - t
    pieces += [
        entry("left_side", 1, height=side_height, depth=side_depth,
              note=f"Left side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
        entry("right_side", 1, height=side_height, depth=side_depth,
              note=f"Right side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
    ]

    # Shelves (default 2)
    shelf_width = w - 2 * t
    shelf_depth = d - t
    pieces += [
        entry("shelves", 2, width=shelf_width, depth=shelf_depth,
              note=f"Shelf ({shelf_width:.0f} mm × {shelf_depth:.0f} mm). Adjust count."),
    ]

    return pieces

# -------------------- Streamlit UI --------------------
st.set_page_config(page_title="Kitchen Cutting List", layout="wide")
st.title("🪑 Kitchen Cutting List Generator")
st.caption("Create cutting lists for a full kitchen layout")

# Initialise session state
if "cabinets" not in st.session_state:
    st.session_state.cabinets = []

# ------- Load sample kitchen (first run only) -------
if not st.session_state.cabinets:
    if st.button("🛠️ Load sample kitchen (5 base + 3 drawer + 4 wall + 1 corner)"):
        st.session_state.cabinets = expand_kitchen_layout(
            n_base=5, n_drawer=3, n_wall=4, n_corner=1)
        st.success("✅ Sample kitchen loaded")
        st.experimental_rerun()

# ------- Manual add‑a‑cabinet form -------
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
    submit = st.form_submit_button("Add Cabinet")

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

# ------- Generate cutting list -------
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
    st.info("Click **Load sample kitchen** (or add cabinets) to get started.")