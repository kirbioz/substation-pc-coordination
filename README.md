# 69 kV / 12.47 kV (20 MVA) Substation Protection & Control Design

Automated overcurrent relay coordination, commissioning schedule export, and CAD schematic generation for a 20 MVA utility distribution substation using Python (`numpy`, `pandas`, `matplotlib`, `ezdxf`).

## System Parameters & Design Basis
* **Transformer (`T1`):** 20 MVA, 69 kV (Primary) / 12.47 kV (Secondary), $Z = 7.5\%$
* **Full-Load Currents:** 167.35 A (69 kV) / 925.98 A (12.47 kV)
* **Max 3-Phase Bus Fault (12.47 kV):** 12,345 A (infinite 69 kV source basis)
* **Protection Stack:** Feeder (`50/51-F1`), Main Secondary (`51-M`), and Transformer Primary (`51-P`)
* **Standards & Criteria:**
  * IEEE C37.112 Very Inverse (`VI`) time-overcurrent curves
  * Coordination Time Interval (CTI) $\ge 0.30\text{ s}$ across all fault levels
  * ANSI C57.109 transformer through-fault thermal damage curve
  * Magnetizing inrush check at $8\times$ FLC (7,408 A referred to 12.47 kV) at $0.10\text{ s}$

---

## Deliverables

### Time-Current Coordination Curve (TCC)
![Time-Current Coordination Curve](outputs/tcc_coordination_curve.png)

### Single-Line Diagram (SLD)
![Single-Line Diagram](outputs/sld_preview.png)

### 3-Line CT Wiring & 125 V DC Trip Circuit
![3-Line Diagram](outputs/3line_preview.png)

---

## Commissioning Relay Settings Schedule

Generated automatically in `outputs/relay_settings_schedule.csv`:

| ANSI Device | Location | Voltage Base (kV) | CT Ratio | Curve Type | 51 Pickup (Primary A) | 51 Pickup (Secondary A) | TDS | 50 Pickup (Primary A) | 50 Pickup (Secondary A) | Trip @ 12,345 A (s) | CTI @ Bus Fault (s) | CTI @ 4,499 A (s) | Status |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **50/51-F1** | 12.47 kV Feeder 1 Breaker | 12.47 | 600:5 | IEEE VI (C37.112) | 400.0 | 3.33 | 1.50 | 4500.0 | 37.5 | 0.050 | N/A (Primary) | N/A (Primary) | BASELINE |
| **51-M** | 12.47 kV Main Secondary Breaker | 12.47 | 1200:5 | IEEE VI (C37.112) | 1200.0 | 5.00 | 0.65 | Disabled | Disabled | 0.441 | 0.391 | 0.325 | PASS |
| **51-P** | 69 kV Transformer Primary Breaker | 69.00 | 300:5 | IEEE VI (C37.112) | 270.0 | 4.50 | 0.95 | Disabled | Disabled | 0.743 | 0.303 | N/A | PASS |

---

## Repository Structure

```text
├── src/
│   ├── relay_coordination.py       # IEEE C37.112/C57.109 solver, TCC plot, CSV export
│   ├── generate_sld.py             # ezdxf Single-Line Diagram generator
│   ├── generate_3line.py           # ezdxf 3-Line CT & 125V DC trip circuit generator
│   └── dxf_to_png.py               # ezdxf dxf to png converter 
├── outputs/
│   ├── relay_settings_schedule.csv # Field commissioning settings table
│   ├── tcc_coordination_curve.png  # Log-log TCC verification plot
│   ├── sld_preview.png             # Exported SLD preview
│   └── 3line_preview.png           # Exported 3-Line preview
├── generated_schematics/
│   ├── substation_sld.dxf          # Python Generated Substation SLD DXF File
│   └── substation_3line.dxf        # Python Generated Substation 3Line DXF File
├── cad/
│   ├── substation_sld.dxf          # Layered CAD Single-Line Diagram
│   └── substation_3line.dxf        # Layered CAD 3-Line Diagram
├── requirements.txt
└── README.md