"""Merges the per-module results into results/results.csv, fits the growth of
every algorithm and draws one log-log plot per experiment.

    python -m src.plots

Fits (results/fits.csv): least squares on log(time) against log(size), with
the slope, its 95% confidence interval, R^2 and the largest relative error
between the fit and the measurements. matplotlib is used only for drawing.
"""

import csv
import glob
import os

from . import bench

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
SIZE_LABEL = {"A": "crates n", "B": "locations V", "C": "windows n", "D": "alarms m"}


def read_rows():
    rows = []
    for path in sorted(glob.glob(os.path.join(RESULTS, "results_*.csv"))):
        with open(path, newline="", encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    return rows


def series(rows):
    """{(module, experiment): {algorithm: [(size, time_s, iqr), ...]}} for OK runs."""
    out = {}
    for r in rows:
        if r["status"] != "OK":
            continue
        out.setdefault((r["module"], r["experiment"]), {}).setdefault(r["algorithm"], []).append(
            (int(r["size"]), float(r["time_s"]), float(r["time_iqr_s"])))
    return out


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = read_rows()
    with open(os.path.join(RESULTS, "results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=bench.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    fits = []
    os.makedirs(os.path.join(RESULTS, "plots"), exist_ok=True)
    for (module, experiment), algorithms in sorted(series(rows).items()):
        fig, ax = plt.subplots(figsize=(7, 4.6))
        for algorithm, points in sorted(algorithms.items()):
            points.sort()
            sizes = [p[0] for p in points]
            times = [p[1] for p in points]
            label, fit = algorithm, None
            if len(points) >= 3 and len(set(sizes)) == len(sizes):
                fit = bench.fit_power(sizes, times)
                fits.append({"module": module, "experiment": experiment, "algorithm": algorithm,
                             "points": len(points), "slope": round(fit["slope"], 3),
                             "ci95_low": round(fit["ci95"][0], 3), "ci95_high": round(fit["ci95"][1], 3),
                             "r2": round(fit["r2"], 4),
                             "max_rel_error": round(max(abs(e) for e in fit["rel_error"]), 3)})
                label += f"  (slope {fit['slope']:.2f}, R² {fit['r2']:.3f})"
            bars = ax.errorbar(sizes, times, yerr=[p[2] / 2 for p in points], marker="o", capsize=3, label=label)
            if fit:
                ax.plot(sizes, fit["predicted"], linestyle="--", linewidth=1, color=bars.lines[0].get_color())
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(f"input size: {SIZE_LABEL.get(module, 'size')} (count, log scale)")
        ax.set_ylabel("median running time (seconds, log scale)")
        ax.set_title(f"Module {module}, {experiment}")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=8)
        fig.text(0.01, 0.01, f"Median of 5 runs after one warm-up; bars show the IQR; dashed lines are "
                             f"log-log least-squares fits. Data: master_release_v1.", fontsize=7)
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        name = f"{module}_{experiment.split()[0]}.png"
        fig.savefig(os.path.join(RESULTS, "plots", name), dpi=150)
        plt.close(fig)
        print(f"plot results/plots/{name}")

    if fits:
        with open(os.path.join(RESULTS, "fits.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(fits[0]))
            writer.writeheader()
            writer.writerows(fits)
    for fit in fits:
        print(f"{fit['module']} {fit['experiment']:22} {fit['algorithm']:30} slope {fit['slope']:5} "
              f"[{fit['ci95_low']}, {fit['ci95_high']}]  R2 {fit['r2']}  max rel error {fit['max_rel_error']}")
    print(f"merged {len(rows)} rows into results/results.csv")


if __name__ == "__main__":
    main()
