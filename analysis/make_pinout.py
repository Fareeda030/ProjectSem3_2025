"""Draw the 40-pin header of the Raspberry Pi 5 with the pins used here highlighted."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

FIG = Path(__file__).resolve().parent.parent / "figures"

LABELS = {
    1: "3V3", 2: "5V", 3: "GPIO2 (SDA)", 4: "5V", 5: "GPIO3 (SCL)", 6: "GND",
    7: "GPIO4", 8: "GPIO14 (TXD)", 9: "GND", 10: "GPIO15 (RXD)",
    11: "GPIO17", 12: "GPIO18", 13: "GPIO27", 14: "GND",
    15: "GPIO22", 16: "GPIO23", 17: "3V3", 18: "GPIO24",
    19: "GPIO10 (MOSI)", 20: "GND", 21: "GPIO9 (MISO)", 22: "GPIO25",
    23: "GPIO11 (SCLK)", 24: "GPIO8 (CE0)", 25: "GND", 26: "GPIO7",
    27: "GPIO0", 28: "GPIO1", 29: "GPIO5", 30: "GND",
    31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND",
    35: "GPIO19", 36: "GPIO16", 37: "GPIO26", 38: "GPIO20",
    39: "GND", 40: "GPIO21",
}
USED = {1: "#e74c3c", 3: "#2b6cb0", 5: "#2b6cb0", 6: "#1a202c", 9: "#1a202c", 14: "#1a202c", 17: "#e74c3c"}


def main():
    fig, ax = plt.subplots(figsize=(9, 11))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 22)
    ax.axis("off")
    ax.set_title("Raspberry Pi 5 - 40-pin header (pins used in this project highlighted)",
                 fontsize=12, pad=16)

    for row in range(20):
        odd = 2 * row + 1
        even = 2 * row + 2
        y = 20.6 - row
        for num, x in ((odd, 0.3), (even, 5.4)):
            color = USED.get(num, "#9aa5b1")
            face = "#fff5f5" if num in (1, 17) else ("#ebf4ff" if num in (3, 5)
                                                       else ("#f0f0f0" if num in (6, 9, 14) else "white"))
            ax.add_patch(Rectangle((x, y), 4.2, 0.82, facecolor=face,
                                   edgecolor=color, linewidth=2.2 if num in USED else 1))
            ax.text(x + 0.22, y + 0.41, str(num), fontsize=10, va="center", ha="left",
                    fontweight="bold", color=color if num in USED else "#333333")
            ax.text(x + 0.75, y + 0.41, LABELS[num], fontsize=10, va="center", ha="left",
                    color=color if num in USED else "#333333")

    fig.text(0.5, 0.035,
             "Red: 3.3 V power   Blue: I2C (SDA / SCL)   Black: ground",
             ha="center", fontsize=10)
    fig.savefig(FIG / "pi5_pinout.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("saved", FIG / "pi5_pinout.png")


if __name__ == "__main__":
    main()
