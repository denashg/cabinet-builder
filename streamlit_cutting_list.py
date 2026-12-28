# streamlit_cutting_list.py
import streamlit as st
import csv
import pandas as pd
from dataclasses import dataclass
from typing import List

@dataclass
class Cabinet:
    name: str
    width: float          # in mm
    height: float         # in mm
    depth: float          # in mm
    material: str = "Plywood"
    cabinet_type: str = "custom"  # "standard" or "custom"


def calculate_cutting_pieces(cabinet: Cabinet) -> List[dict]:
    """Generate default cutting pieces based on cabinet dimensions."""
    w, h, d = cabinet.width, cabinet.height, cabinet.depth
    return [
        {"part": "top", "width": w, "depth": d, "quantity": 1},
        {"part": "bottom", "width": w, "depth": d, "quantity": 1},
        {"part": "back_panel", "width": w, "height": h, "quantity": 1},
        {"part": "left_side", "height": h, "depth": d, "quantity": 1},
        {"part": "right_side", "height": h, "depth": d, "quantity": 1},
        {"part": "shelves", "width": w, "depth": d, "quantity": 2,
         "note": "Adjust shelf count per design; custom cabinets may have more/less"},
    ]


def generate_cutting_list(cabinets: List[Cabinet]) -> List[dict]:
    """Aggregate pieces from all cabinets into one list."""
    all_pieces = []
    for cab in cabinets:
        pieces = calculate_cutting_pieces(cab)
        for p in pieces:
            entry = {
                "cabinet_name": cab.name,
                "material": cab.material,
                "cabinet_type": cab.cabinet_type,
                **p,
            }
            all_pieces.append(entry)
    return all_pieces


# ------------------------------------------------
# Streamlit UI
# ------------------------------------------------
st.set_page_config(page_title="Cutting List Generator", layout="wide")

st.title("🪑 Cutting List Generator")
st.caption("Create cutting lists from standardised & custom cabinets")

# Session state to persist cabinets across runs
if "cabinets" not in st.session_state:
    st.session_state.cabinets = []

with st.form(key="cabinet_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        # FIXED: placeholder="Base 60" instead of placeholdere.g.
        name = st.text_input("Cabinet name", placeholder="Base 60")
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

# ------------------------------------------------
# Generate & display
# ------------------------------------------------
if st.session_state.cabinets:
    if st.button("📋 Generate Cutting List", type="primary"):
        pieces = generate_cutting_list(st.session_state.cabinets)
        df = pd.DataFrame(pieces)

        # Clean up: expand the 'note' column if present for readability
        if "note" in df.columns:
            st.info(df["note"].iloc[0])  # show first note as a hint

        st.dataframe(df, use_container_width=True, height=400)

        # CSV export
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_bytes,
            file_name="cutting_list.csv",
            mime="text/csv",
        )

    st.caption(f"Total cabinets in session: {len(st.session_state.cabinets)}")
else:
    st.info("Add cabinet dimensions using the form on the left to get started.")