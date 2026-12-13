#!/usr/bin/env python3
"""Plot UppASD walltime per temperature for the bccFe GPU and CPU cell sweeps.

Run directories: GPUN<N> (GPU) and CPUt64N<N> (CPU, 64 OpenMP threads).

Each temperature T is simulated in two phases by runme.sh, an initial phase
in IT<T>/ and a measurement phase in MT<T>/. UppASD writes its own timing
report at the end of each out.log ('Time total'). The walltime for
temperature T is taken as

    t(T) = Time total (IT<T>/out.log) + Time total (MT<T>/out.log)

and only temperatures where both phases finished are counted. This works
also for the CPU runs that hit the slurm walltime limit: the temperature
that was running when the job was cancelled has an empty or missing out.log
and is skipped. (For finished runs, the sum over all temperatures agrees
with the 'real' line from `time -p` in the slurm file.)

Two panels are drawn:
  (a) mean walltime per temperature vs cell size N, CPU vs GPU, with the GPU
      speedup. Open markers mark CPU/GPU runs where not all temperatures
      finished, so the mean is over a subset of temperatures.
  (b) walltime for each temperature vs T, one line per cell size.
"""
import glob
import os
import re
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter, ScalarFormatter

CELL_SIZES = [20, 30, 40, 50, 60]
ARCHS = ["CPU", "GPU"]
DIRNAME = {"CPU": "CPUt64N{n}", "GPU": "GPUN{n}"}
LABEL = {"CPU": "CPU (64 threads)", "GPU": "GPU"}
COLORS = {"CPU": "#f47230", "GPU": "#257de0"}
# Ordinal light->dark steps of the same hue, one per cell size (panel b)
RAMPS = {
    "CPU": ["#f9a77d", "#f68a52", "#f47230", "#d25a1c", "#a8440f"],
    "GPU": ["#6aabf1", "#338ced", "#257de0", "#1b64be", "#0f4a96"],
}
MARKERS = {"CPU": "s", "GPU": "o"}
TEXT = "#52514e"

TOTAL_RE = re.compile(r"Time total\s*:\s*([0-9.]+)")
PHASE_RE = re.compile(r"^(IT|MT)(\d+)$")


def read_phase_time(logfile):
    """Return the 'Time total' in s from an UppASD out.log, or None."""
    try:
        with open(logfile) as f:
            match = TOTAL_RE.search(f.read())
    except OSError:
        return None
    return float(match.group(1)) if match else None


def all_temperatures(rundir):
    """Temperatures in the 'for Temp in ...' loop of runme.sh."""
    try:
        with open(os.path.join(rundir, "runme.sh")) as f:
            match = re.search(r"for\s+Temp\s+in\s+([0-9 ]+)", f.read())
        return [int(t) for t in match.group(1).split()]
    except (OSError, AttributeError):
        return []


def read_rundir(rundir):
    """Return ({T: walltime in s}, number of planned temperatures)."""
    phases = {}
    for path in glob.glob(os.path.join(rundir, "[IM]T*")):
        match = PHASE_RE.match(os.path.basename(path))
        if match:
            t = read_phase_time(os.path.join(path, "out.log"))
            if t is not None:
                phases[(match.group(1), int(match.group(2)))] = t
    times = {T: phases[("IT", T)] + phases[("MT", T)]
             for (kind, T) in phases if kind == "MT" and ("IT", T) in phases}
    planned = all_temperatures(rundir)
    return dict(sorted(times.items())), len(planned) or len(times)


def collect(basedir):
    """Return {arch: {N: ({T: s}, n_planned)}} for the directories found."""
    data = {}
    for arch in ARCHS:
        data[arch] = {}
        for n in CELL_SIZES:
            rundir = os.path.join(basedir, DIRNAME[arch].format(n=n))
            name = os.path.basename(rundir)
            if not os.path.isdir(rundir):
                print(f"  {name:12s} missing")
                continue
            times, planned = read_rundir(rundir)
            if not times:
                print(f"  {name:12s} no completed temperatures")
                continue
            mean = np.mean(list(times.values()))
            print(f"  {name:12s} {mean:9.1f} s/temperature = {mean / 60:7.1f} min"
                  f"  ({len(times)}/{planned} temperatures, "
                  f"T = {min(times)}-{max(times)} K)")
            data[arch][n] = (times, planned)
    return data


def style_log_axis(ax):
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.grid(False, which="both")
    ax.set_facecolor("white")


def plot_vs_size(ax, data):
    means = {}
    for arch in ARCHS:
        sizes = np.array(sorted(data[arch]))
        if sizes.size == 0:
            continue
        minutes = np.array([np.mean(list(data[arch][n][0].values())) / 60 for n in sizes])
        complete = np.array([len(data[arch][n][0]) == data[arch][n][1] for n in sizes])
        means[arch] = dict(zip(sizes, minutes))
        ax.plot(sizes, minutes, color=COLORS[arch], linewidth=2, zorder=2)
        for mask, face, label in ((complete, COLORS[arch], LABEL[arch]),
                                  (~complete, "white",
                                   f"{LABEL[arch]}, subset of temperatures")):
            if mask.any():
                ax.plot(sizes[mask], minutes[mask], linestyle="none",
                        marker=MARKERS[arch], markersize=8,
                        markerfacecolor=face, markeredgecolor=COLORS[arch],
                        markeredgewidth=1.5, label=label, zorder=3)
        for n, m in zip(sizes, minutes):
            ntemps, planned = len(data[arch][n][0]), data[arch][n][1]
            text = f"{m:.0f} min" if m >= 10 else f"{m:.1f} min"
            if ntemps < planned:
                text += f"\n({ntemps}/{planned} T)"
            ax.annotate(text, (n, m), textcoords="offset points",
                        xytext=(0, 9), ha="center", va="bottom",
                        fontsize=8.5, color=TEXT)

    # GPU speedup over CPU, using only temperatures finished on both
    if "CPU" in means and "GPU" in means:
        for n in sorted(set(means["CPU"]) & set(means["GPU"])):
            tc, tg = data["CPU"][n][0], data["GPU"][n][0]
            common = sorted(set(tc) & set(tg))
            if not common:
                continue
            speedup = sum(tc[T] for T in common) / sum(tg[T] for T in common)
            print(f"  N={n}: GPU speedup over CPU = {speedup:.1f}x"
                  f" (over {len(common)} common temperatures)")
            ax.annotate(f"GPU {speedup:.0f}×", (n, means["GPU"][n]),
                        textcoords="offset points", xytext=(0, -12),
                        ha="center", va="top", fontsize=9, color=TEXT)

    style_log_axis(ax)
    ax.margins(y=0.25)
    ax.set_xticks(CELL_SIZES)
    ax.set_xticklabels([f"{n}\n({n**3:,} spins)" for n in CELL_SIZES])
    ax.set_xlim(CELL_SIZES[0] - 5, CELL_SIZES[-1] + 5)
    ax.set_xlabel("Cell size N  (N×N×N primitive bcc cell)")
    ax.set_ylabel("Mean walltime per temperature (minutes)")
    ax.set_title("(a) Mean walltime per temperature", loc="left")
    ax.legend(frameon=False, loc="upper left", fontsize=9)


def plot_vs_temperature(ax, data):
    tmax = None
    for arch in ARCHS:
        for i, n in enumerate(CELL_SIZES):
            if n not in data[arch]:
                continue
            times = data[arch][n][0]
            temps = np.array(list(times))
            minutes = np.array(list(times.values())) / 60
            ax.plot(temps, minutes, color=RAMPS[arch][i], linewidth=2,
                    marker=MARKERS[arch], markersize=5, zorder=2)
            ax.annotate(f"N={n}", (temps[-1], minutes[-1]),
                        textcoords="offset points", xytext=(5, 0),
                        va="center", fontsize=8, color=TEXT)
            tmax = max(tmax or temps[-1], temps[-1])
    # Legend entries for the two architectures (line shade = cell size)
    for arch in ARCHS:
        ax.plot([], [], color=COLORS[arch], linewidth=2, marker=MARKERS[arch],
                markersize=5, label=f"{LABEL[arch]} (darker = larger N)")
    style_log_axis(ax)
    if tmax is not None:
        ax.set_xlim(right=tmax + 20)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Walltime per temperature (minutes)")
    ax.set_title("(b) Walltime for each temperature", loc="left")
    ax.legend(frameon=False, loc="upper left", fontsize=9, ncol=2)
    ax.margins(y=0.15)


def plot(data, outfile):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2),
                                   facecolor="white")
    plot_vs_size(ax1, data)
    plot_vs_temperature(ax2, data)
    fig.suptitle("bccFe UppASD walltime per temperature (IT + MT phase), CPU vs GPU",
                 x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(outfile, dpi=150, facecolor="white")
    print(f"Saved {outfile}")
    return fig


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    basedir = args[0] if args else os.path.dirname(os.path.abspath(__file__))
    print(f"Reading walltimes from {basedir}")
    data = collect(basedir)
    plot(data, os.path.join(basedir, "walltimes.png"))
    if "--no-show" not in sys.argv:
        plt.show()


if __name__ == "__main__":
    main()
