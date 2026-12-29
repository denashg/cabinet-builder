# streamlit_cutting_list.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import unit_library

unit_library.init_db()

# -----------------------------------------------------------------
# Dataclass – now carries a stable uid so the layout editor can
# track each row (edit / delete / replace) reliably.
# -----------------------------------------------------------------
@dataclass
class Cabinet:
    name: str
    width: float
    height: float
    depth: float
    material: str = "Plywood"
    cabinet_type: str = "custom"
    library_id: Optional[int] = None
    uid: Optional[int] = None


# -----------------------------------------------------------------
# Session state
# -----------------------------------------------------------------
if "cabinets" not in st.session_state:
    st.session_state.cabinets: List[Cabinet] = []
if "next_uid" not in st.session_state:
    st.session_state.next_uid = 1
if "lib_msg" not in st.session_state:
    st.session_state.lib_msg = None


def add_to_layout(cabs: List[Cabinet]) -> None:
    """Append cabinets to the session layout, assigning fresh uids."""
    for c in cabs:
        c.uid = st.session_state.next_uid
        st.session_state.next_uid += 1
        st.session_state.cabinets.append(c)


def cabinet_from_standard(unit_dict: dict, quantity: int = 1) -> List[Cabinet]:
    return [
        Cabinet(
            name=unit_dict["name"],
            width=float(unit_dict["width"]),
            height=float(unit_dict["height"]),
            depth=float(unit_dict["depth"]),
            material=unit_dict.get("material") or "Plywood",
            cabinet_type=unit_dict.get("cabinet_type") or "standard",
            library_id=unit_dict.get("id"),
        )
        for _ in range(int(quantity))
    ]


# -----------------------------------------------------------------
# Cutting-list maths (unchanged – thickness aware)
# -----------------------------------------------------------------
def calculate_cutting_pieces(cabinet: Cabinet,
                             material_thickness: float = 16.0) -> List[Dict[str, Any]]:
    w, h, d = cabinet.width, cabinet.height, cabinet.depth
    t = material_thickness

    def entry(part: str, qty: int, **kw) -> Dict[str, Any]:
        base = {"part": part, "quantity": qty}
        base.update(kw)
        return base

    top_width = w - 2 * t
    top_depth = d - t
    pieces = [
        entry("top", 1, width=top_width, depth=top_depth,
              note=f"Top panel ({top_width:.0f} mm x {top_depth:.0f} mm)."),
        entry("cleat", 2, width=w - 2 * t, depth=t,
              note=f"Cleat ({w - 2 * t:.0f} mm x {t:.0f} mm). Two required."),
        entry("bottom", 1, width=w - 2 * t, depth=d,
              note=f"Bottom panel ({w - 2 * t:.0f} mm x {d:.0f} mm)."),
        entry("back_panel", 1, width=w - 2 * t, height=h - 2 * t,
              note=f"Back panel ({w - 2 * t:.0f} mm x {h - 2 * t:.0f} mm)."),
        entry("left_side", 1, height=h - 2 * t, depth=d - t,
              note=f"Left side ({h - 2 * t:.0f} mm x {d - t:.0f} mm)."),
        entry("right_side", 1, height=h - 2 * t, depth=d - t,
              note=f"Right side ({h - 2 * t:.0f} mm x {d - t:.0f} mm)."),
        entry("shelves", 2, width=w - 2 * t, depth=d - t,
              note=f"Shelf ({w - 2 * t:.0f} mm x {d - t:.0f} mm)."),
    ]
    return pieces


# -----------------------------------------------------------------
# Layout table helpers (single source of truth = st.session_state.cabinets)
# -----------------------------------------------------------------
LAYOUT_COLS = ["uid", "name", "width", "height", "depth", "material", "cabinet_type"]


def build_layout_df(cabs: List[Cabinet]) -> pd.DataFrame:
    if not cabs:
        return pd.DataFrame(columns=LAYOUT_COLS)
    return pd.DataFrame([
        {"uid": c.uid, "name": c.name, "width": c.width, "height": c.height,
         "depth": c.depth, "material": c.material, "cabinet_type": c.cabinet_type}
        for c in cabs
    ])[LAYOUT_COLS]


def _signature(cabs: List[Cabinet]):
    return [
        (c.uid, c.name, round(c.width, 2), round(c.height, 2),
         round(c.depth, 2), c.material, c.cabinet_type)
        for c in cabs
    ]


def sync_layout(edited: pd.DataFrame) -> bool:
    """Rebuild session cabinets from the edited table. Returns True if changed."""
    existing = {c.uid: c for c in st.session_state.cabinets if c.uid is not None}

    rows = edited.copy()
    rows["name"] = rows["name"].astype("string").str.strip()
    rows = rows[rows["name"].notna() & (rows["name"] != "")]
    rows = rows.dropna(subset=["width", "height", "depth"])

    rebuilt: List[Cabinet] = []
    for r in rows.itertuples(index=False):
        uid = int(r.uid) if pd.notna(r.uid) else None
        if uid is None or uid not in existing:
            uid = st.session_state.next_uid
            st.session_state.next_uid += 1
        src = existing.get(uid)
        mat = str(r.material).strip() if pd.notna(r.material) else ""
        rebuilt.append(Cabinet(
            name=str(r.name),
            width=float(r.width),
            height=float(r.height),
            depth=float(r.depth),
            material=mat or "Plywood",
            cabinet_type=str(r.cabinet_type) if pd.notna(r.cabinet_type) else "custom",
            library_id=src.library_id if src else None,
            uid=uid,
        ))

    if _signature(rebuilt) != _signature(st.session_state.cabinets):
        st.session_state.cabinets = rebuilt
        return True
    return False


# -----------------------------------------------------------------
# Diagram (fixed: x offset is passed in, labels sit inside each box)
# -----------------------------------------------------------------
def _box_colour(cab: Cabinet) -> str:
    n = cab.name.lower()
    if "corner" in n:
        return "#c9d6ea"
    if "wall" in n:
        return "#d8ecd4"
    if "drawer" in n:
        return "#f3e2c7"
    return "#dddddd"


def draw_layout_cabinet(cab: Cabinet, ax: plt.Axes, x_offset: float) -> None:
    ax.add_patch(plt.Rectangle(
        (x_offset, 0), cab.width, cab.depth,
        edgecolor="#222222", facecolor=_box_colour(cab), linewidth=1.2))

    cx = x_offset + cab.width / 2
    cy = cab.depth / 2
    fontsize = 8 if cab.width >= 260 else 6.5
    ax.text(cx, cy, f"{cab.name}\n{int(round(cab.width))} x {int(round(cab.depth))} mm",
            ha="center", va="center", fontsize=fontsize, color="#111111")
    ax.text(cx, 6, f"H {int(round(cab.height))}", ha="center", va="bottom",
            fontsize=6, color="#555555")


def draw_layout(cabinets: List[Cabinet]) -> plt.Figure:
    total_width = sum(c.width for c in cabinets)
    max_depth = max(c.depth for c in cabinets)

    fig_w = min(18.0, max(8.0, total_width / 70))
    fig, ax = plt.subplots(figsize=(fig_w, max(3.0, max_depth / 140)))
    ax.set_aspect("equal")

    x_offset = 0.0
    ticks, labels = [], []
    for cab in cabinets:
        draw_layout_cabinet(cab, ax, x_offset)
        ticks.append(x_offset)
        labels.append(f"{int(round(x_offset))}")
        x_offset += cab.width
    ticks.append(x_offset)
    labels.append(f"{int(round(x_offset))} mm")

    ax.set_xlim(-20, total_width + 20)
    ax.set_ylim(-20, max_depth + 60)
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_yticks([])
    ax.set_title(f"Kitchen layout - top view (run width {int(round(total_width))} mm)",
                 fontsize=10)
    ax.spines[["top", "right", "left"]].set_visible(False)
    return fig


# =================================================================
# UI
# =================================================================
st.set_page_config(page_title="Kitchen Cutting List", layout="wide")
st.title("🪑 Kitchen Cutting List Generator")
st.caption("Create cutting lists for a full kitchen layout")

# ---------------- Sidebar: standard unit library ----------------
st.sidebar.header("📚 Standard Unit Library")
if st.session_state.lib_msg:
    st.sidebar.success(st.session_state.lib_msg)
    st.session_state.lib_msg = None

units = unit_library.get_all_units()
library_action = st.sidebar.radio(
    "Action", ["View & Add Units", "Add New Unit", "Edit / Delete Unit"])

if library_action == "View & Add Units":
    if not units:
        st.sidebar.warning("Library is empty – use 'Add New Unit' first.")
    else:
        selected_name = st.sidebar.selectbox(
            "Choose a cabinet type", options=[u["name"] for u in units])
        qty = st.sidebar.number_input("Quantity", min_value=1, step=1, value=1)
        if st.sidebar.button("➕ Add selected units to layout"):
            unit = next(u for u in units if u["name"] == selected_name)
            add_to_layout(cabinet_from_standard(unit, qty))
            st.sidebar.success(f"Added {qty} x {selected_name} to the layout")

elif library_action == "Add New Unit":
    with st.sidebar.form(key="new_unit_form", clear_on_submit=True):
        name = st.text_input("Name")
        width = st.number_input("Width (mm)", min_value=1.0, step=1.0)
        height = st.number_input("Height (mm)", min_value=1.0, step=1.0)
        depth = st.number_input("Depth (mm)", min_value=1.0, step=1.0)
        material = st.text_input("Material", value="Plywood")
        ctype = st.selectbox("Cabinet type", ["standard", "custom"])
        also_add = st.checkbox("Also add 1 copy to the layout", value=True)
        submit = st.form_submit_button("Create Unit")

    if submit:
        if not name.strip():
            st.sidebar.error("Name is required")
        else:
            new_id = unit_library.add_standard_unit(
                name.strip(), width, height, depth, material.strip() or "Plywood", ctype)
            if also_add:
                add_to_layout(cabinet_from_standard(
                    {"id": new_id, "name": name.strip(), "width": width,
                     "height": height, "depth": depth,
                     "material": material.strip() or "Plywood",
                     "cabinet_type": ctype}, 1))
            st.session_state.lib_msg = f"Unit '{name.strip()}' created"
            st.rerun()

else:  # Edit / Delete Unit
    if not units:
        st.sidebar.info("Library is empty.")
    else:
        edited_lib = st.sidebar.data_editor(
            pd.DataFrame(units),
            hide_index=True,
            key="library_editor",
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True, width="small"),
                "name": st.column_config.TextColumn("Name", required=True),
                "width": st.column_config.NumberColumn("Width (mm)", min_value=1.0),
                "height": st.column_config.NumberColumn("Height (mm)", min_value=1.0),
                "depth": st.column_config.NumberColumn("Depth (mm)", min_value=1.0),
                "material": st.column_config.TextColumn("Material"),
                "cabinet_type": st.column_config.SelectboxColumn(
                    "Type", options=["standard", "custom"]),
            },
        )
        if st.sidebar.button("💾 Save library changes"):
            for row in edited_lib.itertuples(index=False):
                unit_library.update_standard_unit(
                    int(row.id), str(row.name), float(row.width), float(row.height),
                    float(row.depth), str(row.material), str(row.cabinet_type))
            st.session_state.lib_msg = "Library updated"
            st.rerun()

        del_id = st.sidebar.selectbox(
            "Select unit to delete", options=[u["id"] for u in units],
            format_func=lambda x: next(u["name"] for u in units if u["id"] == x))
        if st.sidebar.button("🗑️ Delete selected unit"):
            unit_library.delete_standard_unit(del_id)
            st.session_state.lib_msg = "Unit deleted"
            st.rerun()

# ---------------- Units in the current layout ----------------
st.subheader("🧱 Units in this layout")
st.caption("Edit any cell to resize/replace a unit. Select a row and use the bin "
           "icon to remove it. Use the ➕ row at the bottom to add a one-off custom unit.")

if st.session_state.cabinets:
    edited_layout = st.data_editor(
        build_layout_df(st.session_state.cabinets),
        hide_index=True,
        use_container_width=True,
        num_rows="dynamic",
        key="layout_editor",
        column_config={
            "uid": st.column_config.NumberColumn("ID", disabled=True, width="small"),
            "name": st.column_config.TextColumn("Name", required=True),
            "width": st.column_config.NumberColumn("Width (mm)", min_value=1.0, step=1.0, required=True),
            "height": st.column_config.NumberColumn("Height (mm)", min_value=1.0, step=1.0, required=True),
            "depth": st.column_config.NumberColumn("Depth (mm)", min_value=1.0, step=1.0, required=True),
            "material": st.column_config.TextColumn("Material"),
            "cabinet_type": st.column_config.SelectboxColumn("Type", options=["standard", "custom"]),
        },
    )
    sync_layout(edited_layout)

    c1, c2 = st.columns([1, 4])
    if c1.button("🗑️ Clear layout"):
        st.session_state.cabinets = []
        st.rerun()
    c2.caption(f"Total units: {len(st.session_state.cabinets)}  |  "
               f"Run width: {int(sum(c.width for c in st.session_state.cabinets))} mm")
else:
    st.info("No units yet – add some from the sidebar library.")

# ---------------- Diagram ----------------
st.subheader("📐 Layout diagram (top view)")
if st.session_state.cabinets:
    fig = draw_layout(st.session_state.cabinets)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
else:
    st.info("The diagram appears here once you add units.")

# ---------------- Cutting list ----------------
if st.session_state.cabinets:
    thickness = st.number_input(
        "Material thickness (mm)", min_value=0.1, step=1.0, value=16.0,
        help="Standard plywood/melamine is usually 15-19 mm.")

    if st.button("📋 Generate Cutting List", type="primary"):
        all_pieces: List[Dict[str, Any]] = []
        for cab in st.session_state.cabinets:
            for p in calculate_cutting_pieces(cab, material_thickness=thickness):
                all_pieces.append({
                    "cabinet_name": cab.name,
                    "material": cab.material,
                    "cabinet_type": cab.cabinet_type,
                    "library_id": cab.library_id,
                    **p,
                })
        df = pd.DataFrame(all_pieces)
        st.dataframe(df, use_container_width=True, height=450)
        st.download_button(
            "⬇️ Download CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="kitchen_cutting_list.csv",
            mime="text/csv",
        )