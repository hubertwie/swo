import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

maszyny = ["Laptop 1\nCPU", "Laptop 1\nGPU", "Laptop 2\nCPU", "Laptop 2\nGPU", "Colab\nT4"]
dane = {
    "q4_0": {"przew": [24, 180, 143, 143, 300], "pomiar": [16.8, 120.7, 83.9, 116.5, 164.0]},
    "q8_0": {"przew": [13.5, 100, 81, 81, 170], "pomiar": [9.6, 78.7, 49.0, 74.0, 105.6]},
}


def liczba(x):
    return f"{x:g}".replace(".", ",")


fig, osie = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
x = np.arange(len(maszyny))
w = 0.38
for ax, (nazwa, d) in zip(osie, dane.items()):
    ax.bar(x - w / 2, d["przew"], w, label="przewidywanie (O)", color="#c9ced6")
    ax.bar(x + w / 2, d["pomiar"], w, label="pomiar (Z)", color="#2f6fb3")
    for xi, p, m in zip(x, d["przew"], d["pomiar"]):
        ax.text(xi - w / 2, p + 4, liczba(p), ha="center", va="bottom", fontsize=8, color="#555555")
        ax.text(xi + w / 2, m + 4, liczba(m), ha="center", va="bottom", fontsize=8, color="#1f4f85")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{mach}\n{100 * m / p:.0f}%" for mach, p, m in zip(maszyny, d["przew"], d["pomiar"])],
                       fontsize=9)
    ax.set_title(nazwa)
    ax.set_ylim(0, 340)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

osie[0].set_ylabel("tokeny/s")
osie[0].legend(frameon=False, loc="upper left")
fig.suptitle("Generowanie (tg128): przewidywanie vs pomiar", fontsize=12)
fig.text(0.5, 0.01, "Procent pod nazwą maszyny = pomiar / przewidywanie", ha="center", fontsize=8, color="#555555")
fig.tight_layout(rect=(0, 0.04, 1, 0.95))
fig.savefig("wykres_tg128.png", dpi=200)
print("zapisano wykres_tg128.png")