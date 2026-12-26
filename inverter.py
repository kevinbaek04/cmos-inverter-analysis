"""Estimate the DC switching point of a CMOS inverter from paired voltages."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


def read_pairs(path):
    """Accept vin,vout or a two-channel oscilloscope export with a preamble."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        for row in rows:
            keys = [cell.strip().lower() for cell in row]
            for vin, vout in (("vin", "vout"), ("1 (volt)", "2 (volt)")):
                if vin in keys and vout in keys:
                    i, j = keys.index(vin), keys.index(vout)
                    break
            else:
                continue
            break
        else:
            raise ValueError("Expected vin,vout or 1 (VOLT),2 (VOLT) headers")
        for row in rows:
            if not any(field.strip() for field in row):
                continue
            try:
                yield float(row[i]), float(row[j])
            except (IndexError, ValueError) as exc:
                raise ValueError(f"Invalid sample at line {rows.line_num}") from exc


def transfer_curve(samples):
    """Combine repeated input levels from a single, quasi-static sweep."""
    bins = defaultdict(list)
    for x, y in samples:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Voltages must be finite")
        bins[x].append(y)
    if len(bins) < 2:
        raise ValueError("Need at least two distinct input voltages")
    return [(x, median(bins[x])) for x in sorted(bins)]


def switching_point(curve):
    """Find one falling crossing of Vout - Vin, interpolating between samples."""
    differences = [(x, y - x) for x, y in curve]
    if not (differences[0][1] > 0 > differences[-1][1]):
        raise ValueError("Sweep does not bracket a falling crossing")
    roots = [x for x, d in differences if d == 0]
    for (x0, d0), (x1, d1) in zip(differences, differences[1:]):
        if (d0 > 0 > d1) or (d0 < 0 < d1):
            roots.append(x0 + (x1 - x0) * d0 / (d0 - d1))
    if len(roots) != 1:
        raise ValueError("Ambiguous crossing. Separate sweeps or check noise.")
    return roots[0]


def demo():
    """Generate an illustrative logistic transfer curve, with repeated samples."""
    for i in range(101):
        x = i / 20
        y = 5 / (1 + math.exp((x - 2.22) / 0.12))
        for error in (-0.01, 0.0, 0.02):
            yield x, y + error


def plot(curve, vm, vdd, output, synthetic):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")
    ax.set_axisbelow(True)
    ax.grid(color="#e0e7ec", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.plot(*zip(*curve), color="#006e70", linewidth=2.7, label="Transfer curve")
    ax.plot([0, vdd], [0, vdd], "--", color="#738298", label="Vout = Vin")
    ax.scatter(vm, vm, s=78, color="#bd4515", zorder=4)
    ax.annotate(f"Switching point  {vm:.3f} V", (vm, vm),
                xytext=(28, -35), textcoords="offset points", color="#9e3a10",
                arrowprops={"arrowstyle": "-", "color": "#bd4515"})
    ax.set(xlabel="Input voltage (V)", ylabel="Output voltage (V)")
    title = "CMOS inverter transfer curve"
    ax.set_title(title + ("  /  Synthetic example" if synthetic else ""),
                 loc="left", fontweight="bold", pad=14)
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.89, 1))
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--csv", type=Path)
    parser.add_argument("--vdd", type=float, default=5.0, help="Supply in volts")
    parser.add_argument("--plot", type=Path, help="Optional PNG output (Matplotlib)")
    args = parser.parse_args()
    if not math.isfinite(args.vdd) or args.vdd <= 0:
        parser.error("Supply must be finite and positive")
    if args.demo and args.vdd != 5:
        parser.error("The synthetic example uses a fixed 5 V supply")
    if args.plot and args.plot.suffix.lower() != ".png":
        parser.error("Use a .png path for the plot")
    try:
        curve = transfer_curve(demo() if args.demo else read_pairs(args.csv))
        vm = switching_point(curve)
        if not 0 < vm < args.vdd:
            raise ValueError("Switching point outside supply rails")
        if args.plot:
            plot(curve, vm, args.vdd, args.plot, args.demo)
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))
    print(f"Switching point  {vm:.3f} V")
    print(f"Offset from half supply  {1000 * (vm - args.vdd / 2):+.0f} mV")


if __name__ == "__main__":
    main()
