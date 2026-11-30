"""Figure 1: how the rescue works, shown on one simulated mirror.

(a) The coating, drawn to scale, with the three groups of layers.
(b) Thickness error of each layer for one mirror of design E3 (independent errors,
    sigma = 2%, perfect measurement, k = 4): made as designed vs rescued.
(c, d) Transmission near 1064 nm and 532 nm: design, that mirror without rescue,
    and the same mirror rescued. Shaded: the pass windows.

The mirror is the first one (seed [0, 2000, i] as in the main runs) that fails
without rescue and passes with it. Run: python3 scripts/make_rescue_example.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from OptimalBragg.layers import trans

sys.path.insert(0, ".")
import rescue  # noqa: E402

OUT = Path("paper/figures")
BLUE, ORANGE, AQUA, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#a9a8a3"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "font.family": "sans-serif"})

L0 = rescue.load_reference("designs/robust_seed9_t2.5.npy")
DEP, K = 0.02, 4
for i in range(200):
    out = []
    for k in (0, K):
        rng = np.random.default_rng([0, int(round(DEP * 1e5)), i])
        rng_m = np.random.default_rng([0, int(round(DEP * 1e5)), 1, i])
        out.append(rescue.trial(L0, k, DEP, 0.0, rng, rng_meas=rng_m, return_stack=True))
    if not out[0][0] and out[1][0]:
        break
L_no, L_res = out[0][2], out[1][2]


def spectrum(L, lams):
    st = dict(rescue.STACK)
    st["Ls"] = L
    return np.array([float(trans(l, st)) for l in lams])


fig = plt.figure(figsize=(7.2, 4.8))
gs = fig.add_gridspec(2, 3, width_ratios=[0.55, 1.3, 1.3], hspace=0.55, wspace=0.45)

# (a) schematic, drawn to scale (top of the coating at the top)
ax = fig.add_subplot(gs[:, 0])
ax.grid(False)
for s in ("left", "bottom"):
    ax.spines[s].set_visible(False)
ax.set_xticks([]); ax.set_yticks([])
y = 0.0
for j in range(len(L0) - 1, -1, -1):          # substrate side first
    h = L0[j] * 1e9
    col = GREY if j > K else (ORANGE if j >= 1 else AQUA)
    shade = 1.0 if rescue.IS_H[j] else 0.55
    ax.add_patch(plt.Rectangle((0, y), 1, h, color=col, alpha=shade, lw=0))
    y += h
ax.set_xlim(-0.05, 1.05); ax.set_ylim(-150, y + 150)
ax.add_patch(plt.Rectangle((0, -150), 1, 150, color="#d9d8d3", lw=0))
ax.text(0.5, -75, "substrate", ha="center", va="center", fontsize=7, color=INK2)
ax.set_title("(a) the coating", fontsize=9, loc="left")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=AQUA, label="cap (fixed)"),
                   Patch(color=ORANGE, label="layers 1-4: re-designed"),
                   Patch(color=GREY, label="layers 5-39: deposited,\nthen measured")],
          loc="upper center", bbox_to_anchor=(0.5, -0.02), fontsize=6.5, frameon=False,
          handlelength=1.0)

# (b) thickness errors, in deposition order (layer 39 first)
ax = fig.add_subplot(gs[0, 1:])
idx = np.arange(len(L0))
err_no = (L_no / L0 - 1) * 100
err_res = (L_res / L0 - 1) * 100
ax.axhline(0, color=INK2, lw=0.6)
ax.plot(idx, err_no, "o", ms=3.5, color=BLUE, label="made as designed")
ax.plot(idx[1:K + 1], err_res[1:K + 1], "s", ms=4.5, color=ORANGE, label="rescued (layers 1-4)")
ax.set_xlim(40, -1)
ax.set_xlabel("layer (39 = first deposited, 0 = cap)")
ax.set_ylabel("thickness vs design (%)")
ax.set_title("(b) one mirror of design E3, $\\sigma_{\\mathrm{dep}}$ = 2%", fontsize=9, loc="left")
ax.legend(fontsize=7, frameon=False, loc="lower left", ncol=2)

# (c, d) spectra
for col, (lam0, half, unit, lo, hi, title) in enumerate([
        (1064e-9, 12e-9, 1e6, 4, 6, "(c) near 1064 nm"),
        (532e-9, 6e-9, 100, 1, 4, "(d) near 532 nm")]):
    ax = fig.add_subplot(gs[1, 1 + col])
    lams = np.linspace(lam0 - half, lam0 + half, 121)
    ax.axhspan(lo, hi, color=AQUA, alpha=0.12, lw=0)
    ax.axvline(lam0 * 1e9, color=INK2, lw=0.6, ls=":")
    for L, c, lab in [(L0, INK2, "design"), (L_no, BLUE, "no rescue"), (L_res, ORANGE, "rescued")]:
        ax.plot(lams * 1e9, spectrum(L, lams) * unit, color=c, lw=1.4, label=lab,
                ls="--" if lab == "design" else "-")
    ax.set_xlabel("wavelength (nm)")
    ax.set_ylabel("transmission (ppm)" if unit == 1e6 else "transmission (%)")
    ax.set_title(title, fontsize=9, loc="left")
    if col == 1:
        ax.set_ylim(0, 8)
    if col == 0:
        ax.legend(fontsize=7, frameon=False)

T_no, T_res = rescue.transmissions(L_no), rescue.transmissions(L_res)
fig.savefig(OUT / "fig_rescue_example.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig_rescue_example.png", dpi=200, bbox_inches="tight")
print(f"mirror {i}: no rescue T1064 = {T_no[0]*1e6:.2f} ppm, T532 = {T_no[1]*100:.2f}%; "
      f"rescued T1064 = {T_res[0]*1e6:.2f} ppm, T532 = {T_res[1]*100:.2f}%")
