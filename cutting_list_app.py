# -------------------------------------------------
# cutting_list_app.py   (CLI version – included for reference)
# -------------------------------------------------
import csv
from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class Cabinet:
    name: str
    width: float          # in mm
    height: float         # in mm
    depth: float          # in mm
    material: str = "Plywood"
    cabinet_type: str = "custom"  # "standard" or "custom"


def calculate_cutting_pieces(cabinet: Cabinet) -> List[Dict[str, Any]]:
    """Generate default cutting pieces based on cabinet dimensions.
    Works for both standard and custom cabinets."""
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


def generate_cutting_list(cabinets: List[Cabinet]) -> List[Dict[str, Any]]:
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


def export_to_csv(pieces: List[Dict[str, Any]], filename: str = "cutting_list.csv"):
    if not pieces:
        print("⚠️  No pieces to export.")
        return
    fieldnames = ["cabinet_name", "material", "cabinet_type", "part", "width", "depth", "height", "quantity"]
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(pieces)
    print(f"✅ Cutting list exported to {filename}")


# --- Example Usage ---
if __name__ == "__main__":
    cabinets = [
        Cabinet(name="IKEA Base 60", width=600, height=800, depth=500,
                material="Melamine", cabinet_type="standard"),
        Cabinet(name="Bespoke Pantry", width=300, height=2100, depth=300,
                material="Oak", cabinet_type="custom"),
    ]

    cutting_list = generate_cutting_list(cabinets)
    export_to_csv(cutting_list)