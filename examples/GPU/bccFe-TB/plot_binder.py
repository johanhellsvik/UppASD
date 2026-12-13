#!/usr/bin/env python3
"""Plot Binder cumulants U(T) for the bccFePrimN<N>GPU runs.

Temperature and Binder cumulant are read from columns 1 and 3 of
thermal.norm.dat. Runs without that file are skipped. For finite-size
scaling the curves for different N should cross near Tc.
"""
import os
import sys

import numpy as np
import matplotlib.pyplot as plt

CELL_SIZES = [20, 30, 40, 50, 60]
ARCH = "GPU"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
MARKERS = ["o", "s", "^", "D", "v"]
ZOOM = (790, 960)


def collect(basedir):
    """Return list of (N, T array, U array) for runs with thermal.norm.dat."""
    data = []
    for n in CELL_SIZES:
        fname = os.path.join(basedir, f"{ARCH}N{n}", "thermal.norm.dat")
#        fname = os.path.join(basedir, f"bccFePrimN{n}{ARCH}", "thermal.norm.dat")
        if not os.path.isfile(fname):
            print(f"  {fname}: missing, skipped")
            continue
        table = np.loadtxt(fname, comments="#")
        temp, binder = table[:, 0], table[:, 2]
        print(f"  N={n}: {temp.size} temperatures, {temp.min():.0f}-{temp.max():.0f} K")
        data.append((n, temp, binder))
    return data


def plot(data, outfile):
    fig, (ax_full, ax_zoom) = plt.subplots(2, 1, figsize=(7, 8.5),
                                         facecolor="white")

    for i, (n, temp, binder) in enumerate(data):
        for ax in (ax_full, ax_zoom):
            ax.plot(temp, binder, color=COLORS[i], marker=MARKERS[i],
                    markersize=6, linewidth=1.5, markeredgecolor="white",
                    markeredgewidth=1, label=f"N={n} ({n**3:,} spins)")

    for ax in (ax_full, ax_zoom):
        # Ordered (2/3) and Gaussian paramagnetic (4/9) limits for a
        # three-component order parameter
        for level, text in ((2 / 3, "2/3"), (4 / 9, "4/9")):
            ax.axhline(level, color="#8a8984", linewidth=0.8, linestyle="--", zorder=0)
            ax.annotate(text, (1, level), xycoords=("axes fraction", "data"),
                        xytext=(3, 0), textcoords="offset points", va="center",
                        fontsize=9, color="#52514e")
        ax.set_xlabel("Temperature (K)")
        ax.grid(False, which="both")
        ax.set_facecolor("white")
        ax.set_ylabel("Binder cumulant $U_4$")
        for spine in ax.spines.values():
            spine.set_color("black")

    ax_full.axvspan(*ZOOM, color="#f0efec", zorder=-1)
    ax_full.legend(frameon=False, loc="lower left")

    ax_zoom.set_xlim(*ZOOM)

    fig.tight_layout()
    fig.savefig(outfile, dpi=150, facecolor="white")
    print(f"Saved {outfile}")
    return fig


def main():
    basedir = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    print(f"Reading Binder cumulants from {basedir}")
    data = collect(basedir)
    plot(data, os.path.join(basedir, "binder_gpu.png"))
    plt.show()


if __name__ == "__main__":
    main()
