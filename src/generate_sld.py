from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment


def setup_layers(doc: ezdxf.document.Drawing) -> None:
    """Create standard P&C CAD layers with AutoCAD Color Index (ACI) values."""
    layers = [
        ("BUS_69KV", 1),  # Red
        ("BUS_12KV", 3),  # Green
        ("EQUIPMENT", 4),  # Cyan
        ("PROTECTION", 2),  # Yellow
        ("TEXT", 7),  # White / Black on white background
    ]
    for name, color in layers:
        if name not in doc.layers:
            doc.layers.add(name=name, color=color)


def draw_breaker(msp, x: float, y: float, label: str, size: float = 4.0) -> None:
    half = size / 2.0
    points = [
        (x - half, y - half),
        (x + half, y - half),
        (x + half, y + half),
        (x - half, y + half),
        (x - half, y - half),
    ]
    msp.add_lwpolyline(points, dxfattribs={"layer": "EQUIPMENT"})
    msp.add_text(label, height=1.8, dxfattribs={"layer": "TEXT"}).set_placement(
        (x - half - 1.5, y), align=TextEntityAlignment.MIDDLE_RIGHT
    )


def draw_ct(msp, x: float, y: float, ratio_label: str, radius: float = 1.2) -> None:
    msp.add_circle((x, y), radius=radius, dxfattribs={"layer": "EQUIPMENT"})
    msp.add_text(ratio_label, height=1.5, dxfattribs={"layer": "TEXT"}).set_placement(
        (x - radius - 1.5, y), align=TextEntityAlignment.MIDDLE_RIGHT
    )


def draw_relay(
    msp,
    x_relay: float,
    y_relay: float,
    x_ct: float,
    y_ct: float,
    x_cb: float,
    y_cb: float,
    device_code: str,
    radius: float = 3.2,
) -> None:
    msp.add_circle(
        (x_relay, y_relay), radius=radius, dxfattribs={"layer": "PROTECTION"}
    )
    msp.add_text(device_code, height=1.4, dxfattribs={"layer": "TEXT"}).set_placement(
        (x_relay, y_relay), align=TextEntityAlignment.MIDDLE_CENTER
    )
    # Solid sensing wire: CT -> Relay
    msp.add_line(
        (x_ct + 1.2, y_ct),
        (x_relay - radius, y_relay),
        dxfattribs={"layer": "PROTECTION"},
    )
    # Dashed trip signal: Relay -> Breaker
    msp.add_line(
        (x_relay, y_relay + radius),
        (x_relay, y_cb),
        dxfattribs={"layer": "PROTECTION", "linetype": "DASHED"},
    )
    msp.add_line(
        (x_relay, y_cb),
        (x_cb + 2.0, y_cb),
        dxfattribs={"layer": "PROTECTION", "linetype": "DASHED"},
    )


def draw_transformer(msp, x: float, y: float, label: str, radius: float = 4.0) -> None:
    offset = radius * 0.65
    msp.add_circle((x, y + offset), radius=radius, dxfattribs={"layer": "EQUIPMENT"})
    msp.add_circle((x, y - offset), radius=radius, dxfattribs={"layer": "EQUIPMENT"})
    msp.add_text(label, height=1.8, dxfattribs={"layer": "TEXT"}).set_placement(
        (x + radius + 2.0, y), align=TextEntityAlignment.MIDDLE_LEFT
    )


def build_sld(
    output_path: str | Path = "generated_schematics/substation_sld.dxf",
) -> None:
    doc = ezdxf.new("R2010")
    doc.linetypes.add("DASHED", pattern=[0.6, 0.4, -0.2])
    setup_layers(doc)
    msp = doc.modelspace()

    # 1. 69 kV High-Voltage Bus & Primary Protection
    msp.add_line((-25, 100), (25, 100), dxfattribs={"layer": "BUS_69KV"})
    msp.add_text(
        "69 kV TRANSMISSION BUS", height=2.2, dxfattribs={"layer": "TEXT"}
    ).set_placement((-25, 102.5), align=TextEntityAlignment.BOTTOM_LEFT)
    msp.add_line((0, 100), (0, 68.6), dxfattribs={"layer": "BUS_69KV"})
    draw_breaker(msp, 0, 88, "52-P")
    draw_ct(msp, 0, 78, "300:5 CT")
    draw_relay(msp, 16, 78, 0, 78, 0, 88, "51-P")

    # 2. 20 MVA Power Transformer
    draw_transformer(msp, 0, 62, "T1: 20 MVA, 69/12.47 kV, Z=7.5%")

    # 3. 12.47 kV Main Secondary & Bus
    msp.add_line((0, 55.4), (0, 34), dxfattribs={"layer": "BUS_12KV"})
    draw_ct(msp, 0, 48, "1200:5 CT")
    draw_breaker(msp, 0, 40, "52-M")
    draw_relay(msp, 16, 48, 0, 48, 0, 40, "51-M")
    msp.add_line((-25, 34), (25, 34), dxfattribs={"layer": "BUS_12KV"})
    msp.add_text(
        "12.47 kV MAIN BUS (12,345 A 3-PH FAULT)",
        height=2.0,
        dxfattribs={"layer": "TEXT"},
    ).set_placement((-25, 35.8), align=TextEntityAlignment.BOTTOM_LEFT)

    # 4. Outgoing Distribution Feeder 1
    msp.add_line((0, 34), (0, 6), dxfattribs={"layer": "BUS_12KV"})
    draw_breaker(msp, 0, 24, "52-F1")
    draw_ct(msp, 0, 15, "600:5 CT")
    draw_relay(msp, 16, 15, 0, 15, 0, 24, "50/51-F1")
    msp.add_text(
        "FEEDER 1 TO LOAD", height=1.8, dxfattribs={"layer": "TEXT"}
    ).set_placement((0, 3.0), align=TextEntityAlignment.TOP_CENTER)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(output_path)
    print(f"Saved Single-Line Diagram to {output_path}")


if __name__ == "__main__":
    build_sld()
