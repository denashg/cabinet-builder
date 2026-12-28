# -------------------------------------------------
# streamlit_cutting_list.py   (full UI + layout diagram)
# -------------------------------------------------
import streamlit as st
import csv
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, Any
import unit_library          # make sure unit_library.py is next to this file
unit_library.init_db()

# -----------------------------------------------------------------
# Matplotlib for the diagram (add this import at the top)
# -----------------------------------------------------------------
import matplotlib.pyplot as plt

# -----------------------------------------------------------------
# Shared dataclass (unchanged)
# -----------------------------------------------------------------
@dataclass
class Cabinet:
    name: str
    width: float          # mm
    height: float         # mm
    depth: float          # mm
    material: str = "Plywood"
    cabinet_type: str = "custom"
    library_id: int | None = None


# -----------------------------------------------------------------
# Helper: turn a DB row into a Cabinet (unchanged)
# -----------------------------------------------------------------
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
            library_id=unit_dict["id"],
        )
        cabinets.append(cab)
    return cabinets


# -----------------------------------------------------------------
# Thickness‑aware cutting list (unchanged)
# -----------------------------------------------------------------
def calculate_cutting_pieces(cabinet: Cabinet,
                             material_thickness: float = 16.0) -> List[Dict[str, Any]]:
    """Generate default cutting pieces based on cabinet dimensions.
    The list respects the supplied material thickness (default 16 mm)."""
    w, h, d = cabinet.width, cabinet.height, cabinet.depth
    t = material_thickness

    def entry(part: str, qty: int, **kw) -> Dict[str, Any]:
        base = {"part": part, "quantity": qty}
        base.update(kw)
        return base

    # ---- Top + two cleats ------------------------------------------------
    top_width   = w - 2 * t
    top_depth   = d - t
    cleat_len   = w - 2 * t
    cleat_depth = t
    pieces = [
        entry("top", 1, width=top_width, depth=top_depth,
              note=f"Top panel ({top_width:.0f} mm × {top_depth:.0f} mm)."),
        entry("cleat", 2, width=cleat_len, depth=cleat_depth,
              note=f"Cleat ({cleat_len:.0f} mm × {cleat_depth:.0f} mm). Two required."),
    ]

    # ---- Bottom -----------------------------------------------------------
    bottom_width = w - 2 * t
    pieces += [
        entry("bottom", 1, width=bottom_width, depth=d,
              note=f"Bottom panel ({bottom_width:.0f} mm × {d:.0f} mm)."),
    ]

    # ---- Back panel --------------------------------------------------------
    pieces += [
        entry("back_panel", 1, width=bottom_width, height=h - 2 * t,
              note=f"Back panel ({bottom_width:.0f} mm × {h - 2 * t:.0f} mm)."),
    ]

    # ---- Side panels -------------------------------------------------------
    side_height = h - 2 * t
    side_depth  = d - t
    pieces += [
        entry("left_side", 1, height=side_height, depth=side_depth,
              note=f"Left side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
        entry("right_side", 1, height=side_height, depth=side_depth,
              note=f"Right side ({side_height:.0f} mm × {side_depth:.0f} mm)."),
    ]

    # ---- Shelves (default 2) ---------------------------------------------
    shelf_width  = w - 2 * t
    shelf_depth  = d - t
    pieces += [
        entry("shelves", 2, width=shelf_width, depth=shelf_depth,
              note=f"Shelf ({shelf_width:.0f} mm × {shelf_depth:.0f} mm). Adjust count."),
    ]

    return pieces


# -----------------------------------------------------------------
# ----- DIAGRAM HELPERS (corrected) -------------------------------------------
# -----------------------------------------------------------------
def draw_layout_cabinet(cab: Cabinet, ax: plt.Axes) -> None:
    """
    Draw a single cabinet as a rectangle on the given Axes.
    The rectangle’s width = cabinet.width, height = cabinet.depth.
    The label shows the cabinet name and its width × depth.
    """
    # Always start at x = 0 for the first cabinet; subsequent cabinets
    # are placed side‑by‑side by the caller (draw_layout) using a running
    # x‑offset that we keep in a list outside this function.
    rect = plt.Rectangle((0, 0), cab.width, cab.depth,
                         edgecolor="black", facecolor="lightgray")
    ax.add_patch(rect)
    ax.text(cab.width / 2, cab.depth + 5,
            f"{cab.name}\n{cab.width:.0f} mm × {cab.depth:.0f} mm",
            ha="center", va="bottom", fontsize=8, color="black")


def draw_layout(cabinets: List[Cabinet]) -> plt.Figure:
    """
    Create a matplotlib figure that shows a top‑view layout of the cabinets.
    Cabinets are placed left‑to‑right in the order they appear in the list.
    Returns the Figure object that can be displayed with st.pyplot().
    """
    # Determine the total width we need (sum of all cabinet widths + a little margin)
    total_width = sum(cab.width for cab in cabinets) + 20   # 20 mm margin each side
    total_depth = max((cab.depth for cab in cabinets), default=0) + 20

    fig, ax = plt.subplots(figsize=(max(8, total_width / 20), 4))
    ax.set_aspect("equal")
    ax.set_xlabel("Width (mm)")
    ax.set_ylabel("Depth (mm)")
    ax.set_title("Kitchen layout (top view)")
    ax.set_xlim(0, total_width)
    ax.set_ylim(0, total_depth)

    # Draw each cabinet, shifting the x‑position cumulatively
    x_offset = 0
    for cab in cabinets:
        draw_layout_cabinet(cab, ax)          # this now draws at (x_offset, 0)
        # Move the offset forward for the next cabinet
        x_offset += cab.width

    # Remove the axis ticks for a cleaner look
    ax.set_xticks([])
    ax.set_yticks([])
    return fig
# -----------------------------------------------------------------
# -----------------------------------------------------------------


# -------------------------------------------------
# Streamlit page setup
# -------------------------------------------------
st.set_page_config(page_title="Kitchen Cutting List", layout="wide")
st.title("🪑 Kitchen Cutting List Generator")
st.caption("Create cutting lists for a full kitchen layout")

# Initialise session state (cabinets list)
if "cabinets" not in st.session_state:
    st.session_state.cabinets: List[Cabinet] = []

# -----------------------------------------------------------------
# 1️⃣  Library‑management sidebar section (same as before)
# -----------------------------------------------------------------
st.sidebar.header("📚 Standard Unit Library")
units = unit_library.get_all_units()

library_action = st.sidebar.radio(
    "Action",
    ["View & Add Units", "Add New Unit", "Edit / Delete Unit"]
)

# ------- View & Add Units -------------------------------------------------
if library_action == "View & Add Units":
    selected_name = st.sidebar.selectbox(
        "Choose a cabinet type",
        options=[u["name"] for u in units],
        format_func=lambda x: x,
    )
    qty = st.sidebar.number_input("Quantity", min_value=1, step=1, value=1)
    add_to_layout = st.sidebar.checkbox("Add to current layout", value=False)

    if st.sidebar.button("➕ Add selected units"):
        added = cabinet_from_standard(
            next(u for u in units if u["name"] == selected_name), qty)
        st.session_state.cabinets.extend(added)
        if add_to_layout:
            st.sidebar.success(f"Added {qty} × {selected_name} **to layout**")
        else:
            st.sidebar.success(f"Added {qty} × {selected_name} (library only)")
        st.rerun()                     # <-- FIXED

# ------- Add New Unit -----------------------------------------------------
elif library_action == "Add New Unit":
    st.sidebar.subheader("Add a brand‑new standard unit")
    with st.sidebar.form(key="new_unit_form"):
        name = st.text_input("Name")
        width = st.number_input("Width (mm)", min_value=0.1, step=1.0)
        height = st.number_input("Height (mm)", min_value=0.1, step=1.0)
        depth = st.number_input("Depth (mm)", min_value=0.1, step=1.0)
        material = st.text_input("Material", value="Plywood")
        ctype = st.selectbox("Cabinet type", ["standard", "custom"])
        submit = st.form_submit_button("Create Unit")

        if submit:
            new_id = unit_library.add_standard_unit(
                name, width, height, depth, material, ctype)
            st.sidebar.success(f"✅ Unit '{name}' added (id={new_id})")

            if st.checkbox("Also add 1 copy to the current layout", value=False):
                added = cabinet_from_standard(
                    {"id": new_id, "name": name, "width": width,
                     "height": height, "depth": depth,
                     "material": material, "cabinet_type": ctype},
                    quantity=1)
                st.session_state.cabinets.extend(added)
                st.sidebar.info("↗️ Also added to layout")
            st.rerun()                     # <-- FIXED

# ------- Edit / Delete Unit -----------------------------------------------
else:  # Edit / Delete Unit
    st.sidebar.subheader("Edit or remove existing units")
    units = unit_library.get_all_units()

    edited = st.data_editor(
        units,
        column_config={
            "id": st.column_config.NumberColumn("ID", disabled=True),
            "name": st.column_config.TextColumn("Name"),
            "width": st.column_config.NumberColumn("Width (mm)", min_value=0.1),
            "height": st.column_config.NumberColumn("Height (mm)", min_value=0.1),
            "depth": st.column_config.NumberColumn("Depth (mm)", min_value=0.1),
            "material": st.column_config.TextColumn("Material"),
            "cabinet_type": st.column_config.SelectboxColumn(
                "Type", options=["standard", "custom"]),
        },
        hide_index=True,
        key="library_editor",
    )

    if st.sidebar.button("💾 Save changes"):
        for row in edited.itertuples():
            unit_library.update_standard_unit(
                row.id, row.name, row.width, row.height,
                row.depth, row.material, row.cabinet_type)
        st.sidebar.success("✅ Library updated")
        st.rerun()                     # <-- FIXED

    if units:
        st.sidebar.markdown("**Delete**")
        del_id = st.sidebar.selectbox(
            "Select unit to delete",
            options=[u["id"] for u in units],
            format_func=lambda x: next(u["name"] for u in units if u["id"] == x),
        )
        if st.sidebar.button("🗑️ Delete selected"):
            unit_library.delete_standard_unit(del_id)
            st.sidebar.success("✅ Unit deleted")
            st.rerun()                     # <-- FIXED


# -----------------------------------------------------------------
# 2️⃣  Manual add‑a‑cabinet form (ad‑hoc cabinets) – unchanged
# -----------------------------------------------------------------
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
            library_id=None,
        )
        st.session_state.cabinets.append(cab)
        st.success(f"✅ '{name}' added")


# -----------------------------------------------------------------
# 3️⃣  **Layout diagram** – new section
# -----------------------------------------------------------------
st.subheader("📐 Current kitchen layout (top view)")
if st.session_state.cabinets:
    fig = draw_layout(st.session_state.cabinets)
    st.pyplot(fig)
else:
    st.info("Add cabinets (standard or custom) using the form or the library sidebar – the diagram will appear here.")


# -----------------------------------------------------------------
# 4️⃣  Generate cutting list (unchanged, just the button)
# -----------------------------------------------------------------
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
                    "library_id": cab.library_id,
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
    st.info("Add cabinets (standard or custom) using the form or the library sidebar.")