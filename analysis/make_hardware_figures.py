"""Build the hardware figures: sensor photo composite and system block diagram."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
ATT = Path(r"C:\Users\19101\.dsh\attachments\v1\objects")

PROBE = ATT / "96" / "965583add0309b1e56f5d9ab55d19a3858c4e5d43dc89e9a7093dac50a5303c3"
MODULE = ATT / "7f" / "7fd61f6b7a14f59af059f33507994499ce04c9bb7e0e2db1e67b284260caa06f"
ADS = ATT / "b8" / "b81c34c4210116cc046362e85b085a4c780b424cda6e50db0ce26f5b9942c75c"


def composite(paths, out, height=1000, gap=30):
    imgs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        ratio = height / im.height
        imgs.append(im.resize((int(im.width * ratio), height)))
    width = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    canvas = Image.new("RGB", (width, height), "white")
    x = 0
    for im in imgs:
        canvas.paste(im, (x, 0))
        x += im.width + gap
    canvas.save(out, quality=90)
    print("saved", out, canvas.size)


def block_diagram(out):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    def box(x, y, w, h, title, sub, color="#eef3fb", edge="#3b5b92"):
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                               linewidth=1.6, edgecolor=edge, facecolor=color)
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold")
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=8.6,
                color="#333333")

    def arrow(x1, y1, x2, y2, text="", tx=None, ty=None, ha="center"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#444444"))
        if text:
            ax.text(tx if tx is not None else (x1 + x2) / 2,
                    ty if ty is not None else (y1 + y2) / 2,
                    text, ha=ha, va="center", fontsize=8.5, color="#333333")

    box(0.2, 3.3, 2.0, 1.3, "House plant", "soil + probe")
    box(2.7, 3.3, 2.1, 1.3, "YL-69 / FC-28\nprobe (AO)", "analog voltage", "#fdf3e7", "#a86a2c")
    box(5.3, 3.3, 2.2, 1.3, "ADS1115", "16-bit ADC, I2C 0x48")
    box(8.0, 3.3, 1.8, 1.3, "microSD", "data/raw.csv")
    box(5.3, 0.7, 2.2, 1.3, "Open-Meteo API", "air temperature (HTTPS)", "#eaf6ec", "#2f7a3e")
    box(8.0, 0.7, 1.8, 1.3, "PC analysis", "preprocess, LR, LSTM", "#f3eaf9", "#6b3fa0")

    arrow(2.25, 3.95, 2.65, 3.95, "AO", ty=4.75)
    arrow(4.85, 3.95, 5.25, 3.95, "I2C", ty=4.75)
    arrow(7.55, 3.95, 7.95, 3.95, "30 min", ty=4.75)
    arrow(6.4, 2.05, 6.4, 3.25, "HTTPS", tx=6.52, ty=2.65, ha="left")
    arrow(8.9, 3.25, 8.9, 2.05, "CSV", tx=9.02, ty=2.65, ha="left")

    ax.text(5.0, 4.95, "System architecture", ha="center", va="center",
            fontsize=12, fontweight="bold")
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("saved", out)


if __name__ == "__main__":
    composite([PROBE, MODULE], FIG / "fig3_sensor_photos.jpg")
    Image.open(ADS).convert("RGB").save(FIG / "fig3_ads1115.jpg", quality=90)
    block_diagram(FIG / "fig3_system.png")
