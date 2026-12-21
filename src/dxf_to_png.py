from pathlib import Path

import ezdxf
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend


def dxf_to_png(dxf_path: str | Path, png_path: str | Path, dpi: int = 300) -> None:
    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()

    fig = plt.figure(figsize=(10, 8), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ctx = RenderContext(doc)
    out = MatplotlibBackend(ax)
    Frontend(ctx, out).draw_layout(msp, finalize=True)

    png_path = Path(png_path)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight", facecolor="#1e2228")
    plt.close(fig)
    print(f"Exported {png_path}")


if __name__ == "__main__":
    dxf_to_png("cad/substation_sld.dxf", "outputs/sld_preview.png")
    dxf_to_png("cad/substation_3line.dxf", "outputs/3line_preview.png")
