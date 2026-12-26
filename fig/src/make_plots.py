#!/usr/bin/env python3
# Generates the evaluation plots of the report from the cache sweep results.
# Usage: make_plots.py [cache_eval dir] [output dir] [preview dir]

import csv
import glob
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, ticker

EVAL = sys.argv[1] if len(sys.argv) > 1 else "/scratch/sem26h32/croc/cache_eval"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..")
PREVIEW = sys.argv[3] if len(sys.argv) > 3 else None

PHASES = ["init", "stream", "copy", "stride", "random", "chase", "capabilities", "code"]
DATA_SWEEP = "20261125_171714"
INSTR_SWEEP = "20261225_133248"
FINAL = (16, 64)
ICACHE_FINAL = (8, 128)

# Area of the IHP SRAM macro RM_IHPSG13_1P_2048x64 (16 KiB) from its liberty file
MACRO_2048X64_UM2 = 491633.616
# Best case: 2 x 256 KiB SRAM banks plus one tag bit per 32-bit word
# Worst case: 128 KiB tag SRAM for 4 MiB of HyperRAM
BOUNDS = {
    "best": ("cheriot-base", 32 + 1),
    "worst": ("cheriot-tag-sram", 8),
}

C_OURS = "#4a7fb5"
C_FINAL = "#1f3f66"
C_BEST = "#5a9e5a"
C_WORST = "#c8553d"
C_GRAY = "#9a9a9a"
C_SRAM = "#ec6a35"
C_STDCELL = "#2a78d6"
PHASE_COLORS = ["#2a78d6", "#e8683a", "#1bab84", "#eba10b", "#e87ba3", "#0a8a0a", "#6a52d6",
                "#e04848"]

for path in glob.glob("/scratch/sem26h32/texlive/current/texmf-dist/fonts/opentype/public/lm/lmroman10-*.otf"):
    font_manager.fontManager.addfont(path)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Latin Modern Roman", "DejaVu Serif"],
    "mathtext.fontset": "cm",
    "font.size": 10,
    "axes.labelsize": 10,
    "legend.fontsize": 9,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e3e3e3",
    "grid.linewidth": 0.5,
    "axes.axisbelow": True,
    "legend.frameon": False,
    "pdf.fonttype": 42,
})


def read_csv(path):
    with open(path, newline="") as f:
        return [{k.strip(): v.strip() for k, v in r.items()} for r in csv.DictReader(f)]


def load_sweep(name, cache):
    rows = [r for r in read_csv(os.path.join(EVAL, name, "summary.csv"))
            if r["cache"] == cache and r["perf_status"] == "ok"]
    for r in rows:
        for k in ("sets", "line_bytes", "cache_bytes"):
            r[k] = int(r[k])
        for k in ["total_um2", "stdcell_um2", "sram_um2", "total_cycles"] + PHASES:
            r[k] = float(r[k])
    return rows


def load_bounds():
    bounds = {}
    for key, (name, macros) in BOUNDS.items():
        path = sorted(glob.glob(os.path.join(EVAL, "bounds", name + "_*", "performance.csv")))[-1]
        row = read_csv(path)[0]
        bounds[key] = {k: float(row[k]) for k in ["total_cycles"] + PHASES}
        bounds[key]["total_um2"] = macros * MACRO_2048X64_UM2
    return bounds


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight", pad_inches=0.02)
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name + ".png"), bbox_inches="tight", dpi=150)
    plt.close(fig)


def plain_log(axis, subs=(1, 2, 5)):
    axis.set_major_locator(ticker.LogLocator(subs=subs))
    axis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    axis.set_minor_locator(ticker.NullLocator())


def kib(n):
    return f"{n // 1024} KiB" if n >= 1024 else f"{n} B"


def grouped(sweep):
    rows = sorted(sweep, key=lambda r: (r["cache_bytes"], r["sets"]))
    xs, groups, x = [], [], 0
    for i, r in enumerate(rows):
        if i and r["cache_bytes"] != rows[i - 1]["cache_bytes"]:
            x += 1
        if not groups or groups[-1][0] != r["cache_bytes"]:
            groups.append([r["cache_bytes"], x, x])
        groups[-1][2] = x
        xs.append(x)
        x += 1
    return rows, xs, groups


def config_axes(ax, rows, xs, groups, final):
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{r['sets']}s_{r['line_bytes']}b" for r in rows], rotation=90,
                       fontsize=6.5)
    for label, r in zip(ax.get_xticklabels(), rows):
        if (r["sets"], r["line_bytes"]) == final:
            label.set_fontweight("bold")
    ax.set_xlim(xs[0] - 0.8, xs[-1] + 0.8)
    ax.grid(axis="x", visible=False)
    trans = ax.get_xaxis_transform()
    for i, (cap, lo, hi) in enumerate(groups):
        ax.text((lo + hi) / 2, 1.01, kib(cap), transform=trans, ha="center", va="bottom",
                fontsize=8)
        if i:
            ax.axvline(lo - 1, color="#d6d6d6", linewidth=0.6)
    ax.set_xlabel("Configuration (s = number of sets, b = data bytes per line)")


def mark_final(ax, rows, xs, final):
    i = next(i for i, r in enumerate(rows) if (r["sets"], r["line_bytes"]) == final)
    ax.axvspan(xs[i] - 0.5, xs[i] + 0.5, color="#e4e4e4", linewidth=0, zorder=0)


def phase_sweep(sweep):
    rows, xs, groups = grouped(sweep)
    fig, ax = plt.subplots(figsize=(6.3, 3.2))
    bottom = [0.0] * len(rows)
    for phase, color in zip(PHASES, PHASE_COLORS):
        ys = [r[phase] / 1e6 for r in rows]
        ax.bar(xs, ys, 0.62, bottom=bottom, color=color, edgecolor="white", linewidth=0.3,
               label=phase.capitalize())
        bottom = [b + y for b, y in zip(bottom, ys)]
    mark_final(ax, rows, xs, FINAL)
    config_axes(ax, rows, xs, groups, FINAL)
    ax.set_ylabel("Cycles (millions)")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper right", ncol=2, fontsize=8,
              handlelength=1.0, columnspacing=1.0)
    save(fig, "eval_phases")


def area_sweep(sweep, final, name):
    rows, xs, groups = grouped(sweep)
    fig, ax = plt.subplots(figsize=(6.3, 3.2))
    std = [r["stdcell_um2"] / 1e6 for r in rows]
    sram = [r["sram_um2"] / 1e6 for r in rows]
    ax.bar(xs, std, 0.62, color=C_STDCELL, edgecolor="white", linewidth=0.3,
           label="Standard cells")
    ax.bar(xs, sram, 0.62, bottom=std, color=C_SRAM, edgecolor="white", linewidth=0.3,
           label="SRAM macros")
    mark_final(ax, rows, xs, final)
    config_axes(ax, rows, xs, groups, final)
    ax.set_ylabel("Area (mm$^2$)")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper left", fontsize=8, handlelength=1.0)
    save(fig, name)


def pareto(sweep, bounds):
    pts = sorted((r["total_um2"] / 1e6, r["total_cycles"] / 1e6) for r in sweep)
    front, best = [], float("inf")
    for a, c in pts:
        if c < best:
            front.append((a, c))
            best = c
    final = next(r for r in sweep if (r["sets"], r["line_bytes"]) == FINAL)

    fig, ax = plt.subplots(figsize=(6.0, 3.0))
    ax.scatter(*zip(*pts), s=12, color=C_GRAY, alpha=0.6, linewidths=0, label="Data cache sweep")
    ax.step(*zip(*front), where="post", color=C_OURS, linewidth=1.2, label="Pareto front")
    ax.scatter(*zip(*front), s=14, color=C_OURS, zorder=3)
    xy = (final["total_um2"] / 1e6, final["total_cycles"] / 1e6)
    ax.plot([xy[0], xy[0], 0.1], [1, xy[1], xy[1]], color=C_FINAL, linewidth=0.7,
            linestyle=(0, (3, 2)), zorder=2)
    ax.scatter(*xy, s=34, color=C_FINAL, zorder=4,
               label=f"Selected configuration ({FINAL[0]}s_{FINAL[1]}b)")
    ax.scatter(bounds["best"]["total_um2"] / 1e6, bounds["best"]["total_cycles"] / 1e6, s=45,
               marker="x", linewidths=1.6, color=C_BEST, zorder=4,
               label="Best case (on-chip SRAM)")
    ax.scatter(bounds["worst"]["total_um2"] / 1e6, bounds["worst"]["total_cycles"] / 1e6, s=45,
               marker="x", linewidths=1.6, color=C_WORST, zorder=4,
               label="Worst case (uncached HyperRAM)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.14, 22)
    ax.set_ylim(2, 90)
    plain_log(ax.xaxis)
    plain_log(ax.yaxis)
    ax.set_xlabel("On-chip memory area (mm$^2$)")
    ax.set_ylabel("Total cycles (millions)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handletextpad=0.4,
              columnspacing=1.2)
    save(fig, "eval_pareto")


AREA_BLOCKS = [("ibex", "Ibex"), ("dcache", "Data cache"), ("icache", "Instruction cache"),
               ("revocation", "Revocation"), ("hyperbus", "HyperBus"), ("debug", "Debug"),
               ("periph", "Peripherals"), ("other", "Other")]


def area_blocks():
    area = {}
    for r in read_csv(os.path.join(os.path.dirname(__file__), "area_blocks.csv")):
        if r["kind"] != "physical":
            area[r["block"]] = area.get(r["block"], 0.0) + float(r["um2"]) / 1e6
    total = sum(area[b] for b, _ in AREA_BLOCKS)
    fig, ax = plt.subplots(figsize=(6.3, 1.5))
    left = 0.0
    for (block, label), color in zip(AREA_BLOCKS, PHASE_COLORS):
        a = area[block]
        ax.barh(0, a, 0.5, left=left, color=color, edgecolor="white", linewidth=0.6, label=label)
        ax.text(left + a / 2, 0, f"{a:.2f}\n({a / total * 100:.0f}%)", ha="center", va="center",
                fontsize=6.5, color="white")
        left += a
    ax.text(left + 0.01, 0, f"{total:.2f} mm$^2$", ha="left", va="center", fontsize=8)
    ax.set_yticks([])
    ax.set_xlim(0, 1.4)
    ax.set_ylim(-0.4, 0.4)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Area (mm$^2$)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, handlelength=1.0,
              columnspacing=1.0)
    save(fig, "eval_area_blocks")
    for block, label in AREA_BLOCKS:
        print(f"{label}: {area[block]:.3f} mm2 ({area[block] / total * 100:.1f}%)")


LAYOUT_COLORS = {"ibex": "#33c4c4", "dcache": "#e0a526", "icache": "#3ec43e",
                 "revocation": "#d8457a", "hyperbus": "#8c3fd1", "debug": "#3f6fe0",
                 "periph": "#d8452f", "other": "#2a9d75"}
LAYOUT_LABELS = {"ibex": "Ibex", "hyperbus": "HyperBus", "debug": "Debug",
                 "periph": "Peripherals", "other": "Other", "dcache": "D-cache",
                 "icache": "I-cache"}
# The UART of the peripherals sits next to its pads, away from the other peripherals
LAYOUT_LABEL_COUNT = {"periph": 2}
MACRO_LABELS = {"dcache": "D-cache", "icache": "I-cache",
                "revocation": "Revocation bitmap"}


def layout_blocks():
    from matplotlib import patheffects
    from matplotlib.collections import PolyCollection
    cells, macros, core = {}, [], None
    for r in read_csv(os.path.join(os.path.dirname(__file__), "cells.csv")):
        x0, y0, x1, y1 = (float(r[k]) for k in ("x0", "y0", "x1", "y1"))
        if r["kind"] == "core":
            core = (x0, y0, x1, y1)
        elif r["kind"] == "macro":
            macros.append((x0, y0, x1, y1, r["block"]))
        else:
            cells.setdefault(r["block"], []).append((x0, y0, x1, y1))
    label_style = dict(color="white", fontsize=8.5, fontweight="bold", family="DejaVu Sans Mono",
                       ha="center", va="center",
                       path_effects=[patheffects.withStroke(linewidth=2.0, foreground="black")])
    fig, ax = plt.subplots(figsize=(5.0, 5.0))
    cx0, cy0, cx1, cy1 = core
    ax.add_patch(plt.Rectangle((cx0, cy0), cx1 - cx0, cy1 - cy0, facecolor="black",
                               edgecolor="none"))
    for block, boxes in cells.items():
        ax.add_collection(PolyCollection(
            [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in boxes],
            facecolors=LAYOUT_COLORS[block], linewidths=0, rasterized=True))
    for x0, y0, x1, y1, block in macros:
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=LAYOUT_COLORS[block],
                                   edgecolor="white", linewidth=0.5, alpha=0.85))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, MACRO_LABELS[block], **label_style)
    bin_um, mx, my = 120, 170, 60
    for block, label in LAYOUT_LABELS.items():
        counts = {}
        for a, b, c, d in cells[block]:
            key = (int((a - cx0) // bin_um), int((b - cy0) // bin_um))
            x, y = cx0 + (key[0] + 0.5) * bin_um, cy0 + (key[1] + 0.5) * bin_um
            if any(m[0] - mx < x < m[2] + mx and m[1] - my < y < m[3] + my
                   for m in macros):
                continue
            counts[key] = counts.get(key, 0) + 1
        placed = []
        for bx, by in sorted(counts, key=counts.get, reverse=True):
            if len(placed) == LAYOUT_LABEL_COUNT.get(block, 1):
                break
            if all(abs(bx - px) + abs(by - py) >= 5 for px, py in placed):
                placed.append((bx, by))
                y = min(max(cy0 + (by + 0.5) * bin_um, cy0 + 40), cy1 - 40)
                ax.text(cx0 + (bx + 0.5) * bin_um, y, label, **label_style)
    ax.set_xlim(cx0, cx1)
    ax.set_ylim(cy0, cy1)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, "eval_layout_blocks")


def bounds_bars(ours, bounds):
    keys = PHASES + ["total_cycles"]
    systems = [("Best case", bounds["best"], C_BEST), ("This work", ours, C_OURS),
               ("Worst case", bounds["worst"], C_WORST)]
    width = 0.26
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    for i, (label, data, color) in enumerate(systems):
        xs = [k + (i - 1) * width for k in range(len(keys))]
        ys = [data[k] / ours[k] for k in keys]
        ax.bar(xs, ys, width, color=color, edgecolor="white", linewidth=0.3, label=label)
        for x, y in zip(xs, ys):
            ax.text(x, y * 1.08, f"{y:.2f}×" if y < 1 else f"{y:.1f}×", ha="center",
                    va="bottom", fontsize=6.5, rotation=90)
    ax.set_yscale("log")
    ax.set_ylim(0.1, 100)
    plain_log(ax.yaxis, subs=(1,))
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([k.capitalize() for k in PHASES] + ["Total"], fontsize=8)
    ax.set_xlim(-0.6, len(keys) - 0.4)
    ax.axvline(len(PHASES) - 0.5, color="#d6d6d6", linewidth=0.6)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Normalized cycles (this work = 1.0)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.0)
    save(fig, "eval_bounds")


if __name__ == "__main__":
    sweep = load_sweep(DATA_SWEEP, "data")
    bounds = load_bounds()
    phase_sweep(sweep)
    area_sweep(sweep, FINAL, "eval_area")
    icache = load_sweep(INSTR_SWEEP, "instruction")
    area_sweep(icache, ICACHE_FINAL, "eval_icache_area")
    pareto(sweep, bounds)
    area_blocks()
    layout_blocks()
    bounds_bars(next(r for r in icache if (r["sets"], r["line_bytes"]) == ICACHE_FINAL), bounds)
    for key, b in bounds.items():
        print(f"{key}: {b['total_um2'] / 1e6:.2f} mm2, {b['total_cycles']:.0f} cycles")
