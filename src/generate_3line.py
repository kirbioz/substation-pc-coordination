from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment


def setup_layers(doc: ezdxf.document.Drawing) -> None:
    """Create standard P&C CAD layers with AutoCAD Color Index (ACI) values."""
    layers = [
        ("BUS_69KV", 1),  # Red
        ("EQUIPMENT", 4),  # Cyan
        ("PROTECTION", 2),  # Yellow
        ("CONTROL_DC", 6),  # Magenta (125 V DC trip circuit)
        ("TEXT", 7),  # White / Black on white background
    ]
    for name, color in layers:
        if name not in doc.layers:
            doc.layers.add(name=name, color=color)


def draw_breaker_pole(
    msp, x: float, y: float, label: str = "", size: float = 3.2
) -> None:
    half = size / 2.0
    points = [
        (x - half, y - half),
        (x + half, y - half),
        (x + half, y + half),
        (x - half, y + half),
        (x - half, y - half),
    ]
    msp.add_lwpolyline(points, dxfattribs={"layer": "EQUIPMENT"})
    if label:
        msp.add_text(label, height=1.6, dxfattribs={"layer": "TEXT"}).set_placement(
            (x - half - 1.5, y), align=TextEntityAlignment.MIDDLE_RIGHT
        )


def draw_dc_trip_circuit(msp, x: float, y_top: float = 52.0) -> None:
    """Draw the 125 V DC trip circuit: +DC -> 51-P Contact -> 52a Aux -> 52TC Coil -> -DC."""
    y_bot = y_top - 36.0

    msp.add_text(
        "125V DC TRIP CIRCUIT (52-P)", height=1.8, dxfattribs={"layer": "TEXT"}
    ).set_placement((x, y_top + 6.0), align=TextEntityAlignment.BOTTOM_CENTER)

    # Top (+DC) and Bottom (-DC) rails
    msp.add_line((x - 10, y_top), (x + 10, y_top), dxfattribs={"layer": "CONTROL_DC"})
    msp.add_text("+125V DC", height=1.4, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + 11, y_top), align=TextEntityAlignment.MIDDLE_LEFT
    )
    msp.add_line((x - 10, y_bot), (x + 10, y_bot), dxfattribs={"layer": "CONTROL_DC"})
    msp.add_text("-125V DC", height=1.4, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + 11, y_bot), align=TextEntityAlignment.MIDDLE_LEFT
    )

    # Vertical wire down to 51-P contact
    msp.add_line((x, y_top), (x, y_top - 7.0), dxfattribs={"layer": "CONTROL_DC"})

    # Normally Open 51-P Relay Contact
    y_51 = y_top - 9.0
    msp.add_line(
        (x - 2.0, y_51 + 2.0), (x + 2.0, y_51 + 2.0), dxfattribs={"layer": "PROTECTION"}
    )
    msp.add_line(
        (x - 2.0, y_51 - 2.0), (x + 2.0, y_51 - 2.0), dxfattribs={"layer": "PROTECTION"}
    )
    msp.add_text("51-P", height=1.5, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + 3.5, y_51), align=TextEntityAlignment.MIDDLE_LEFT
    )

    # Wire from 51-P to 52a
    msp.add_line((x, y_51 - 2.0), (x, y_top - 18.0), dxfattribs={"layer": "CONTROL_DC"})

    # 52a Breaker Auxiliary Contact (closed when breaker is closed)
    y_52a = y_top - 20.0
    msp.add_line(
        (x - 2.0, y_52a + 2.0),
        (x + 2.0, y_52a + 2.0),
        dxfattribs={"layer": "EQUIPMENT"},
    )
    msp.add_line(
        (x - 2.0, y_52a - 2.0),
        (x + 2.0, y_52a - 2.0),
        dxfattribs={"layer": "EQUIPMENT"},
    )
    msp.add_line(
        (x - 1.5, y_52a - 2.0),
        (x + 1.5, y_52a + 2.0),
        dxfattribs={"layer": "EQUIPMENT"},
    )
    msp.add_text("52a (AUX)", height=1.4, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + 3.5, y_52a), align=TextEntityAlignment.MIDDLE_LEFT
    )

    # Wire from 52a to Trip Coil 52TC
    msp.add_line(
        (x, y_52a - 2.0), (x, y_top - 28.0), dxfattribs={"layer": "CONTROL_DC"}
    )

    # 52TC Trip Coil Circle
    y_tc = y_top - 30.5
    msp.add_circle((x, y_tc), radius=2.5, dxfattribs={"layer": "CONTROL_DC"})
    msp.add_text("52TC", height=1.2, dxfattribs={"layer": "TEXT"}).set_placement(
        (x, y_tc), align=TextEntityAlignment.MIDDLE_CENTER
    )
    msp.add_text("TRIP COIL", height=1.4, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + 3.5, y_tc), align=TextEntityAlignment.MIDDLE_LEFT
    )

    # Return wire to -DC rail
    msp.add_line((x, y_tc - 2.5), (x, y_bot), dxfattribs={"layer": "CONTROL_DC"})


def build_3line(
    output_path: str | Path = "generated_schematics/substation_3line.dxf",
) -> None:
    """3-Line AC CT Wiring & DC Trip Coil Schematic (69 kV Primary Bay)."""
    doc = ezdxf.new("R2010")
    doc.linetypes.add("DASHED", pattern=[0.6, 0.4, -0.2])
    setup_layers(doc)
    msp = doc.modelspace()

    msp.add_text(
        "69 kV PRIMARY BAY — 3-LINE CT & DC TRIP SCHEMATIC",
        height=2.4,
        dxfattribs={"layer": "TEXT"},
    ).set_placement((0, 62), align=TextEntityAlignment.BOTTOM_LEFT)

    # 1. Three-Phase AC Conductors (A, B, C) & 300:5 CTs
    phases = [("A", 6), ("B", 18), ("C", 30)]
    y_ct = 38.0
    relay_x = 50.0

    for label, x_p in phases:
        msp.add_line((x_p, 56), (x_p, 12), dxfattribs={"layer": "BUS_69KV"})
        msp.add_text(
            f"PH {label}", height=1.6, dxfattribs={"layer": "TEXT"}
        ).set_placement((x_p, 57.5), align=TextEntityAlignment.BOTTOM_CENTER)
        draw_breaker_pole(msp, x_p, 48, "52-P" if label == "A" else "")
        msp.add_circle((x_p, y_ct), radius=1.5, dxfattribs={"layer": "EQUIPMENT"})
        msp.add_circle(
            (x_p, y_ct + 2.2), radius=0.35, dxfattribs={"layer": "TEXT"}
        )  # Polarity dot

    msp.add_text(
        "300:5 CTs (WYE)", height=1.5, dxfattribs={"layer": "TEXT"}
    ).set_placement((6, y_ct - 4.0), align=TextEntityAlignment.TOP_CENTER)

    # 2. Relay 51-P Current Inputs Box
    msp.add_lwpolyline(
        [
            (relay_x, 22),
            (relay_x + 14, 22),
            (relay_x + 14, 44),
            (relay_x, 44),
            (relay_x, 22),
        ],
        dxfattribs={"layer": "PROTECTION"},
    )
    msp.add_text("51-P RELAY", height=1.7, dxfattribs={"layer": "TEXT"}).set_placement(
        (relay_x + 7, 45.2), align=TextEntityAlignment.BOTTOM_CENTER
    )

    lead_y = {"A": 40, "B": 35, "C": 30}
    for label, x_p in phases:
        y_in = lead_y[label]
        msp.add_line(
            (x_p + 1.5, y_ct), (x_p + 1.5, y_in), dxfattribs={"layer": "PROTECTION"}
        )
        msp.add_line(
            (x_p + 1.5, y_in), (relay_x, y_in), dxfattribs={"layer": "PROTECTION"}
        )
        msp.add_text(
            f"I{label}", height=1.3, dxfattribs={"layer": "TEXT"}
        ).set_placement((relay_x + 1.2, y_in), align=TextEntityAlignment.MIDDLE_LEFT)

    # Common Neutral Return (IN) to Ground
    msp.add_line((4.5, 25), (relay_x, 25), dxfattribs={"layer": "PROTECTION"})
    msp.add_text("IN", height=1.3, dxfattribs={"layer": "TEXT"}).set_placement(
        (relay_x + 1.2, 25), align=TextEntityAlignment.MIDDLE_LEFT
    )
    for _, x_p in phases:
        msp.add_line(
            (x_p - 1.5, y_ct), (x_p - 1.5, 25), dxfattribs={"layer": "PROTECTION"}
        )

    # Ground symbol on neutral bus
    msp.add_line((4.5, 25), (4.5, 21), dxfattribs={"layer": "PROTECTION"})
    msp.add_line((2.5, 21), (6.5, 21), dxfattribs={"layer": "PROTECTION"})
    msp.add_line((3.2, 20), (5.8, 20), dxfattribs={"layer": "PROTECTION"})

    # 3. DC Trip Coil Circuit
    draw_dc_trip_circuit(msp, x=88, y_top=52.0)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(output_path)
    print(f"Saved 3-Line Diagram to {output_path}")


if __name__ == "__main__":
    build_3line()
