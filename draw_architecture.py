"""Render the full hybrid classical-quantum model architecture:
input features -> classical encoder -> quantum circuit -> classical readout.

Matches build_hybrid_model() / hybrid_forward_batch() in
gpu_predictions2-rerun.py exactly:
    Z      = tanh(X @ W.T + b)          # classical linear + nonlinearity
    angles = pi * Z
    <H>    = quantum_layer(angles, theta)   # AngleEmbedding + 6x StronglyEntanglingLayers
    y_hat  = s * <H> + c                # classical scale + shift

Edit the constants below and run: python draw_architecture.py
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

N_FEATURES = 10
N_QUBITS = 10
N_LAYERS = 6

FEATURE_NAMES = [
    "Amb.Temp", "Irradiance", "Mod.Temp", "Amb.Temp_nwp", "cloud_cover_nwp",
    "R0", "hour_sin", "hour_cos", "day_sin", "day_cos",
]

SAVE_PATH = "architecture.png"

CLASSICAL_COLOR = "#cfe3f7"
QUANTUM_COLOR = "#f3d9f7"
QUANTUM_BORDER = "#8e44ad"
OUTPUT_COLOR = "#d9f2d0"
EDGE_COLOR = "#333333"


def box(ax, x, y, w, h, text, facecolor, fontsize=10.5, fontweight="bold", edgecolor=EDGE_COLOR, zorder=3):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.6, edgecolor=edgecolor, facecolor=facecolor, zorder=zorder,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
             fontsize=fontsize, fontweight=fontweight, zorder=zorder + 1, linespacing=1.6)
    return patch


def arrow(ax, x0, y, x1, label=None, label_dy=0.28):
    ax.add_patch(FancyArrowPatch(
        (x0, y), (x1, y), arrowstyle="-|>", mutation_scale=16,
        linewidth=1.6, color=EDGE_COLOR, zorder=2,
    ))
    if label:
        ax.text((x0 + x1) / 2, y + label_dy, label, ha="center", va="bottom",
                 fontsize=9, style="italic", color="#444444")


def main():
    fig, ax = plt.subplots(figsize=(21.5, 6.5))
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 6.5)
    ax.axis("off")

    y_mid = 3.6
    h = 1.7

    # 1. Input features
    x1, w1 = 0.3, 2.6
    feat_text = "Input Features\n" + "\n".join(FEATURE_NAMES)
    box(ax, x1, y_mid - h / 2, w1, h, "", CLASSICAL_COLOR)
    ax.text(x1 + w1 / 2, y_mid + h / 2 - 0.22, f"Input Features  (x $\\in$ $\\mathbb{{R}}^{{{N_FEATURES}}}$)",
            ha="center", va="top", fontsize=10, fontweight="bold")
    ax.text(x1 + w1 / 2, y_mid - 0.15, "\n".join(FEATURE_NAMES), ha="center", va="top", fontsize=7.3, linespacing=1.5)

    # 2. Classical encoder
    x2, w2 = x1 + w1 + 1.0, 3.2
    box(ax, x2, y_mid - h / 2, w2, h,
        "Classical Encoder\n$Z = \\tanh(XW^T + b)$\n$\\theta = \\pi Z$",
        CLASSICAL_COLOR, fontsize=10)
    ax.text(x2 + w2 / 2, y_mid - h / 2 - 0.22, "trainable: $W \\in \\mathbb{R}^{10\\times10}$, $b \\in \\mathbb{R}^{10}$",
            ha="center", va="top", fontsize=8.3, color="#555555")

    arrow(ax, x1 + w1, y_mid, x2, label=f"{N_FEATURES}-dim")

    # 3. Quantum device (dashed outer box containing 3 sub-stages)
    x3, w3 = x2 + w2 + 1.0, 7.4
    qy0, qh = y_mid - h / 2 - 0.55, h + 1.1
    ax.add_patch(FancyBboxPatch(
        (x3, qy0), w3, qh,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        linewidth=1.8, edgecolor=QUANTUM_BORDER, facecolor="none", linestyle="--", zorder=1,
    ))
    ax.text(x3 + w3 / 2, qy0 + qh + 0.18, f"Quantum Device  ({N_QUBITS} qubits)",
            ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=QUANTUM_BORDER)

    sub_h = h
    sub_y = y_mid - sub_h / 2
    pad = 0.35
    sub_w = (w3 - 2 * pad - 2 * 0.5) / 3

    sx1 = x3 + pad
    box(ax, sx1, sub_y, sub_w, sub_h, "Angle\nEmbedding\n$RY(\\theta_i)$", QUANTUM_COLOR, fontsize=9.5)

    sx2 = sx1 + sub_w + 0.5
    box(ax, sx2, sub_y, sub_w, sub_h, f"Strongly\nEntangling\nLayers  x{N_LAYERS}", QUANTUM_COLOR, fontsize=9.5)
    ax.text(sx2 + sub_w / 2, sub_y - 0.22, "trainable: $\\Phi \\in \\mathbb{R}^{6\\times10\\times3}$",
            ha="center", va="top", fontsize=8.3, color="#555555")

    sx3 = sx2 + sub_w + 0.5
    box(ax, sx3, sub_y, sub_w, sub_h, "Measurement\n$\\langle H \\rangle$\n$H=\\frac{1}{n}\\sum_i Z_i$", QUANTUM_COLOR, fontsize=9.5)

    arrow(ax, sx1 + sub_w, y_mid, sx2)
    arrow(ax, sx2 + sub_w, y_mid, sx3)
    arrow(ax, x2 + w2, y_mid, x3 + pad, label=f"{N_QUBITS} angles")

    # 4. Classical readout
    x4, w4 = x3 + w3 + 1.0, 2.6
    box(ax, x4, y_mid - h / 2, w4, h, "Classical Readout\n$\\hat{y} = s\\langle H \\rangle + c$", CLASSICAL_COLOR, fontsize=10)
    ax.text(x4 + w4 / 2, y_mid - h / 2 - 0.22, "trainable: $s$, $c$", ha="center", va="top", fontsize=8.3, color="#555555")

    arrow(ax, x3 + w3, y_mid, x4, label="scalar")

    # 5. Output
    x5, w5 = x4 + w4 + 1.0, 1.7
    box(ax, x5, y_mid - h / 2, w5, h, "Predicted\nkW", OUTPUT_COLOR, fontsize=10.5)
    arrow(ax, x4 + w4, y_mid, x5)

    legend_elems = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=CLASSICAL_COLOR, markeredgecolor=EDGE_COLOR, markersize=14, label="Classical"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=QUANTUM_COLOR, markeredgecolor=EDGE_COLOR, markersize=14, label="Quantum"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=OUTPUT_COLOR, markeredgecolor=EDGE_COLOR, markersize=14, label="Output"),
    ]
    ax.legend(handles=legend_elems, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.06), fontsize=9.5)

    fig.suptitle("Hybrid Classical-Quantum Model Architecture", fontsize=13, fontweight="bold", y=0.98)

    if SAVE_PATH:
        fig.savefig(SAVE_PATH, dpi=250, bbox_inches="tight")
        print(f"Saved to {SAVE_PATH}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
