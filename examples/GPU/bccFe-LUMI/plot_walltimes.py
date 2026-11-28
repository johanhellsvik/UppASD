#!/usr/bin/env python3
"""Plot UppASD walltime per temperature for bccFePrimN<N>CPU and bccFePrimN<N>GPU.

Each run directory may hold several slurm-*.out files (e.g. the original
temperature sweep and a supplementary run). For each file the walltime is
taken from the 'real' line that `time -p` writes, and the number of
temperatures from the distinct 'Temp:' lines. Walltimes and temperature
counts are summed over all files, giving the walltime per temperature.

A run that is still going has no 'real' line. Its walltime is then
estimated as the time from 'Script initiated at' to the last write of the
slurm file (when the latest temperature finished). Such points are drawn
with open markers.
"""
import glob
import os
import re
import sys
from datetime import datetime

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter, ScalarFormatter

CELL_SIZES = [20, 30, 40, 50, 60]
ARCHS = ["CPU", "GPU"]
COLORS = {"CPU": "#eb6834", "GPU": "#2a78d6"}
MARKERS = {"CPU": "s", "GPU": "o"}

REAL_RE = re.compile(r"^real\s+([0-9.]+)", re.MULTILINE)
TEMP_RE = re.compile(r"^Temp:\s+(\S+)", re.MULTILINE)
START_RE = re.compile(r"^Script initiated at (.+?) on ", re.MULTILINE)


#Dardel-bccFe$ tail -n 1 bccFePrimN20CPU/slurm-26650978.out
#Script finished at Sun Oct 18 11:46:54 PM CEST 2026 on nid001007
#LUMI-bccFe$ tail -n 1 CPUN20/slurm-23342441.out
#Script finished at Sat Oct 31 15:12:59 EET 2026 on nid007795


def parse_start(text):
    """Return the 'Script initiated at' time as a naive local datetime."""
    match = START_RE.search(text)
    if not match:
        return None
    # e.g. 'Wed Oct 21 03:19:09 PM CEST 2026'; drop the time zone name
    fields = match.group(1).split()
    stamp = " ".join(fields[:4] + fields[5:])
    print("stamp", stamp)
    return datetime.strptime(stamp, "%a %b %d %I:%M:%S %Y")
#    stamp = " ".join(fields[:5] + fields[6:])
#    return datetime.strptime(stamp, "%a %b %d %I:%M:%S %p %Y")


def read_run(outfile):
    """Return (walltime in s, number of temperatures, finished) for one slurm file."""
    with open(outfile) as f:
        text = f.read()
    ntemps = len(set(TEMP_RE.findall(text)))
    real = REAL_RE.findall(text)
    if real:
        return float(real[-1]), ntemps, True
    start = parse_start(text)
    if start is None or ntemps == 0:
        return 0.0, 0, False
    last_write = datetime.fromtimestamp(os.path.getmtime(outfile))
    return (last_write - start).total_seconds(), ntemps, False


def read_walltime(rundir):
    """Return (walltime per temperature in s, total temperatures, finished) or None."""
    total, ntemps, finished = 0.0, 0, True
    for outfile in sorted(glob.glob(os.path.join(rundir, "slurm-*.out"))):
        t, n, done = read_run(outfile)
        total += t
        ntemps += n
        finished &= done
    if ntemps == 0:
        return None
    return total / ntemps, ntemps, finished


def collect(basedir):
    """Return {arch: (N array, s/temperature array, finished bool array)}."""
    data = {}
    for arch in ARCHS:
        sizes, times, finished = [], [], []
        for n in CELL_SIZES:
            rundir = os.path.join(basedir, f"{arch}N{n}")
#            rundir = os.path.join(basedir, f"bccFePrimN{n}{arch}")
            result = read_walltime(rundir) if os.path.isdir(rundir) else None
            name = os.path.basename(rundir)
            if result is None:
                print(f"  {name:18s} no completed temperatures")
                continue
            t, ntemps, done = result
            status = "finished" if done else "running, estimate"
            print(f"  {name:18s} {t:9.1f} s/temperature = {t / 60:7.1f} min"
                  f"  ({ntemps} temperatures, {status})")
            sizes.append(n)
            times.append(t)
            finished.append(done)
        data[arch] = (np.array(sizes), np.array(times), np.array(finished, dtype=bool))
    return data


def plot(data, outfile):
    fig, ax = plt.subplots(figsize=(7, 4.8))

    for arch in ARCHS:
        sizes, times, finished = data[arch]
        if sizes.size == 0:
            continue
        minutes = times / 60.0
        ax.plot(sizes, minutes, color=COLORS[arch], linewidth=2, zorder=2)
        # Filled markers for finished runs, open markers for estimates
        for mask, face, label in ((finished, COLORS[arch], arch),
                                  (~finished, "white", f"{arch} (running, estimate)")):
            if mask.any():
                ax.plot(sizes[mask], minutes[mask], linestyle="none",
                        marker=MARKERS[arch], markersize=8,
                        markerfacecolor=face, markeredgecolor=COLORS[arch],
                        markeredgewidth=1.5, label=label, zorder=3)
        for n, m in zip(sizes, minutes):
            ax.annotate(f"{m:.0f} min" if m >= 10 else f"{m:.1f} min", (n, m),
                        textcoords="offset points", xytext=(0, 9), ha="center",
                        fontsize=9, color="#52514e")

    # GPU speedup over CPU for the cell sizes where both are available
    (nc, tc, fc), (ng, tg, fg) = data["CPU"], data["GPU"]
    for n in np.intersect1d(nc, ng):
        speedup = tc[nc == n][0] / tg[ng == n][0]
        approx = "" if fc[nc == n][0] and fg[ng == n][0] else "≈"
        print(f"  N={n}: GPU speedup over CPU = {approx}{speedup:.1f}x")
        ax.annotate(f"GPU {approx}{speedup:.0f}×", (n, tc[nc == n][0] / 60.0),
                    textcoords="offset points", xytext=(0, -16), ha="center",
                    fontsize=9, color="#52514e")

    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.margins(y=0.15)
    ax.set_xticks(CELL_SIZES)
    ax.set_xticklabels([f"{n}\n({n**3:,} spins)" for n in CELL_SIZES])
    ax.set_xlim(CELL_SIZES[0] - 5, CELL_SIZES[-1] + 5)
    ax.set_xlabel("Cell size N  (N×N×N primitive bcc cell)")
    ax.set_ylabel("Walltime per temperature (minutes)")
    ax.set_title("bccFe UppASD walltime per temperature, CPU vs GPU", loc="left")
    ax.grid(True, which="major", color="#e0dfdc", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color("black")
    ax.legend(frameon=False, loc="lower right")

    fig.tight_layout()
    fig.savefig(outfile, dpi=150)
    print(f"Saved {outfile}")
    return fig


def main():
    basedir = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    print(f"Reading walltimes from {basedir}")
    data = collect(basedir)
    plot(data, os.path.join(basedir, "walltimes.png"))
    plt.show()


if __name__ == "__main__":
    main()
