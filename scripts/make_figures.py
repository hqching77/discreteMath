"""Generate publication-grade scientific figures for the exam scheduling graph coloring study.

Reads matched 8-algorithm benchmark data from results/exact/comparison.csv and
results/exact/summary.csv, and produces high-DPI (300 DPI) academic figures in
results/figures/.
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "results" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Academic typography & clean publication styling
plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans", "Arial"],
    "axes.unicode_minus": False,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.12,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.labelsize": 10.5,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.2,
    "legend.frameon": True,
    "legend.facecolor": "#FFFFFF",
    "legend.edgecolor": "#CBD5E1",
    "legend.framealpha": 0.95,
    "grid.color": "#CBD5E1",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "grid.alpha": 0.6,
})

ALGS = ["G", "WP", "DS", "G_CCE", "WP_CCE", "DS_CCE", "BT_dynamic", "BT_fixed"]
LABELS = {
    "G": "Greedy (G)",
    "WP": "Welsh–Powell (WP)",
    "DS": "DSATUR (DS)",
    "G_CCE": "G + CCE",
    "WP_CCE": "WP + CCE",
    "DS_CCE": "DS + CCE",
    "BT_dynamic": "BT-Dynamic (Exact χ)",
    "BT_fixed": "BT-Fixed (限时 1 s)",
}
SHORT = {
    "G": "G",
    "WP": "WP",
    "DS": "DS",
    "G_CCE": "G+CCE",
    "WP_CCE": "WP+CCE",
    "DS_CCE": "DS+CCE",
    "BT_dynamic": "BT-Dyn",
    "BT_fixed": "BT-Fix",
}

# Okabe-Ito inspired colorblind-safe academic palette
STYLE = {
    "G":          dict(color="#1D4ED8", ls="-",  marker="o", ms=5.5, lw=1.8, zorder=3),
    "G_CCE":      dict(color="#60A5FA", ls="--", marker="o", ms=5.0, lw=1.6, mfc="white", mew=1.4, zorder=4),
    "WP":         dict(color="#047857", ls="-",  marker="s", ms=5.2, lw=1.8, zorder=3),
    "WP_CCE":     dict(color="#34D399", ls="--", marker="s", ms=4.8, lw=1.6, mfc="white", mew=1.4, zorder=4),
    "DS":         dict(color="#C2410C", ls="-",  marker="^", ms=6.0, lw=1.9, zorder=5),
    "DS_CCE":     dict(color="#F59E0B", ls="--", marker="^", ms=5.5, lw=1.7, mfc="white", mew=1.4, zorder=6),
    "BT_dynamic": dict(color="#0F172A", ls="-",  marker="D", ms=5.5, lw=2.2, zorder=8),
    "BT_fixed":   dict(color="#9333EA", ls="-.", marker="X", ms=6.0, lw=1.8, zorder=7),
}

SIZES = [10, 30, 60]
PROBS = [0.1, 0.3, 0.5, 0.7]


def load_data():
    rows = []
    with (ROOT / "results" / "exact" / "comparison.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "graph_id": r["graph_id"],
                "n": int(r["n"]),
                "p": float(r["p"]),
                "alg": r["algorithm"],
                "chi": int(r["chi"]),
                "slots": int(r["slots"]),
                "gap": int(r["gap"]),
                "hit": int(r["hit"]),
                "completed": int(r["completed"]),
                "cpu_us": float(r["cpu_us"]) if r["cpu_us"] else None,
                "first_wall_us": float(r["first_wall_us"]) if r["first_wall_us"] else None,
            })
    by_group = defaultdict(list)
    by_graph = defaultdict(dict)
    for r in rows:
        by_group[(r["n"], r["p"], r["alg"])].append(r)
        by_graph[r["graph_id"]][r["alg"]] = r
    return rows, by_group, by_graph


def ci95(vals):
    arr = np.asarray(vals, dtype=float)
    if len(arr) <= 1:
        return 0.0
    return 1.96 * np.std(arr, ddof=1) / math.sqrt(len(arr))


def clean_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)


def fig1_quality_and_gap(by_group):
    """2x3 figure: Top = Optimality Gap (k - chi) with 95% CI; Bottom = Mean Slots (non-zero zoomed y-axis)."""
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.6), sharex=True)
    fig.subplots_adjust(hspace=0.22, wspace=0.22, top=0.84)

    x = np.arange(len(PROBS))
    xlabels = [f"{p:.1f}" for p in PROBS]

    for col, n in enumerate(SIZES):
        # Row 0: Optimality Gap k - chi
        ax_gap = axes[0, col]
        clean_ax(ax_gap)
        ax_gap.set_title(f"n = {n} 门课程", pad=10)
        for alg in ALGS:
            st = STYLE[alg]
            means, errs = [], []
            for p in PROBS:
                vals = [r["gap"] for r in by_group[(n, p, alg)]]
                means.append(mean(vals))
                errs.append(ci95(vals))
            ax_gap.errorbar(
                x, means, yerr=errs if alg != "BT_dynamic" else None,
                label=LABELS[alg], capsize=2.8, elinewidth=1.0, capthick=0.9,
                **st
            )
        ax_gap.axhline(0, color="#0F172A", lw=0.8, alpha=0.35)
        ax_gap.set_ylim(bottom=-0.12 if n == 10 else (-0.18 if n == 30 else -0.3))
        if col == 0:
            ax_gap.set_ylabel("平均最优差距  k − χ(G)（时段）")
        if n == 60:
            ax_gap.annotate(
                "BT-Fixed 超时\n(0/50 完成)",
                xy=(2, 1.68), xytext=(0.45, 4.35),
                fontsize=8.2, color="#7E22CE", fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#7E22CE", lw=1.0),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FAF5FF", ec="#C084FC", lw=0.8),
            )

        # Row 1: Mean Exam Slots (zoomed / non-zero y-axis so differences are visible)
        ax_sl = axes[1, col]
        clean_ax(ax_sl)
        all_y = []
        for alg in ALGS:
            st = STYLE[alg]
            means = [mean(r["slots"] for r in by_group[(n, p, alg)]) for p in PROBS]
            all_y.extend(means)
            ax_sl.plot(x, means, label=LABELS[alg], **st)
        ymin, ymax = min(all_y), max(all_y)
        pad = (ymax - ymin) * 0.08
        # Explicitly do NOT start at 0 — start near actual min so curves separate clearly
        ax_sl.set_ylim(max(0.5, ymin - pad), ymax + pad)
        ax_sl.set_xticks(x)
        ax_sl.set_xticklabels(xlabels)
        ax_sl.set_xlabel("冲突概率 p")
        if col == 0:
            ax_sl.set_ylabel("平均考试时段数 k（非零起点缩放）")
        # Annotate exact spread at p=0.7
        g_val = mean(r["slots"] for r in by_group[(n, 0.7, "G")])
        chi_val = mean(r["slots"] for r in by_group[(n, 0.7, "BT_dynamic")])
        ds_val = mean(r["slots"] for r in by_group[(n, 0.7, "DS_CCE")])
        ax_sl.annotate(
            f"p=0.7:\nG={g_val:.2f}\nDS+CCE={ds_val:.2f}\nχ={chi_val:.2f}",
            xy=(3, chi_val), xytext=(0.12, 0.66),
            textcoords="axes fraction", fontsize=8.0,
            color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.3", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
        )

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), columnspacing=1.4)
    fig.suptitle("八种算法的排程最优差距与平均考试时段数对比（600 张图，含 95% 置信区间）", y=0.995, fontsize=12.2, fontweight="bold")
    fig.savefig(FIG_DIR / "colors.png")
    plt.close(fig)


def fig2_cce_delta(by_graph):
    """2x3 figure fixing delta.png: Top = Mean slots removed by CCE (with 95% CI); Bottom = Improvement vs Newly-Optimal rate."""
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.6), sharex=True)
    fig.subplots_adjust(hspace=0.24, wspace=0.22, top=0.79)

    pairs = [("G", "G_CCE", "Greedy + CCE", "#1D4ED8", "#93C5FD"),
             ("WP", "WP_CCE", "WP + CCE", "#047857", "#6EE7B7"),
             ("DS", "DS_CCE", "DSATUR + CCE", "#C2410C", "#FCD34D")]
    x = np.arange(len(PROBS))
    width = 0.25

    for col, n in enumerate(SIZES):
        ax_top = axes[0, col]
        ax_bot = axes[1, col]
        clean_ax(ax_top)
        clean_ax(ax_bot)
        ax_top.set_title(f"n = {n} 门课程", pad=10)

        for idx, (base, cce, lbl, c_main, c_light) in enumerate(pairs):
            offset = (idx - 1) * width
            deltas_mean, deltas_ci = [], []
            imp_rates, new_opt_rates = [], []
            for p in PROBS:
                gs = [g for g in by_graph.values() if g[base]["n"] == n and g[base]["p"] == p]
                ds = [g[base]["slots"] - g[cce]["slots"] for g in gs]
                deltas_mean.append(mean(ds))
                deltas_ci.append(ci95(ds))
                imp_rates.append(100.0 * mean(d > 0 for d in ds))
                new_opt_rates.append(100.0 * mean((g[base]["hit"] == 0 and g[cce]["hit"] == 1) for g in gs))

            bars = ax_top.bar(
                x + offset, deltas_mean, width=width * 0.92, yerr=deltas_ci,
                color=c_main, alpha=0.88, capsize=2.5, error_kw=dict(lw=0.9, ecolor="#334155"),
                label=lbl if col == 0 else None,
            )
            for b, v, e in zip(bars, deltas_mean, deltas_ci):
                if v >= 0.04:
                    pad_y = 0.015 if n == 10 else (0.03 if n == 30 else 0.045)
                    ax_top.text(b.get_x() + b.get_width() / 2, v + e + pad_y, f"{v:.2f}",
                                ha="center", va="bottom", fontsize=7.0, color="#1E293B")

            # Bottom row: total improvement rate (light bar) + newly optimal rate (solid overlay)
            ax_bot.bar(
                x + offset, imp_rates, width=width * 0.92,
                color=c_light, edgecolor=c_main, linewidth=0.9,
                label=f"{lbl}（改善率）" if col == 0 else None,
            )
            ax_bot.bar(
                x + offset, new_opt_rates, width=width * 0.92,
                color=c_main, alpha=0.92,
                label=f"{lbl}（转为最优）" if col == 0 else None,
            )

        ax_top.set_ylim(0, 0.56 if n == 10 else (1.55 if n == 30 else 2.25))
        ax_bot.set_ylim(0, 105)
        ax_bot.set_xticks(x)
        ax_bot.set_xticklabels([f"{p:.1f}" for p in PROBS])
        ax_bot.set_xlabel("冲突概率 p")
        if col == 0:
            ax_top.set_ylabel("CCE 平均节省时段数 Δk")
            ax_bot.set_ylabel("改善比例 / 转为精确最优比例 (%)")

    h1, l1 = axes[0, 0].get_legend_handles_labels()
    fig.legend(h1, l1, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.945), title="下图：浅色=改善率 (Δk≥1)，深色=经 CCE 首次达到精确最优 χ(G)")
    fig.suptitle("颜色类消除（CCE）后处理效果：平均节省时段数与改善/转优比例", y=0.995, fontsize=12.2, fontweight="bold")
    fig.savefig(FIG_DIR / "delta.png")
    plt.close(fig)


def fig3_cpu_log(by_group):
    """1x3 log-scale CPU time figure across ALL 8 algorithms (including BT-Dynamic & BT-Fixed with IQR bands)."""
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 5.2), sharex=True, sharey=True)
    fig.subplots_adjust(wspace=0.12, top=0.73)

    x = np.arange(len(PROBS))
    for col, n in enumerate(SIZES):
        ax = axes[col]
        clean_ax(ax)
        ax.set_title(f"n = {n} 门课程", pad=10)
        ax.set_yscale("log")

        for alg in ALGS:
            st = STYLE[alg]
            meds, q25, q75 = [], [], []
            timeout_pts = []
            for idx, p in enumerate(PROBS):
                rows = by_group[(n, p, alg)]
                vals = [r["cpu_us"] for r in rows if r["cpu_us"] is not None]
                if vals:
                    arr = np.asarray(vals, dtype=float)
                    meds.append(float(np.median(arr)))
                    q25.append(float(np.percentile(arr, 25)))
                    q75.append(float(np.percentile(arr, 75)))
                else:
                    # All timed out at ~1s cap (1e6 us)
                    meds.append(1e6)
                    q25.append(1e6)
                    q75.append(1e6)
                    timeout_pts.append(idx)

            ax.plot(x, meds, label=LABELS[alg], **st)
            if alg in ("BT_dynamic", "BT_fixed", "DS_CCE"):
                ax.fill_between(x, q25, q75, color=st["color"], alpha=0.12, linewidth=0)
            if timeout_pts:
                ax.scatter(timeout_pts, [1e6] * len(timeout_pts), color="#DC2626", marker="X", s=65, zorder=10)

        # Reference horizontal lines for human scale
        ax.axhline(1e6, color="#DC2626", ls=":", lw=1.2, alpha=0.75)
        ax.axhline(1e3, color="#64748B", ls=":", lw=0.8, alpha=0.5)
        if col == 2:
            ax.text(0.05, 1.35e6, "BT-Fixed 限时上限 (1 s)", fontsize=8.0, color="#DC2626", fontweight="bold")
            ax.text(0.05, 1.25e3, "1 ms", fontsize=7.8, color="#64748B")
            ax.annotate("全部超时\n(0/50)", xy=(2, 1e6), xytext=(1.55, 8e4),
                        fontsize=8.0, color="#DC2626", fontweight="bold",
                        arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.0))

        ax.set_xticks(x)
        ax.set_xticklabels([f"{p:.1f}" for p in PROBS])
        ax.set_xlabel("冲突概率 p")
        if col == 0:
            ax.set_ylabel("单图 CPU 时间中位数（μs，对数坐标；阴影为 IQR）")

    axes[0].set_ylim(0.1, 3e6)
    axes[0].yaxis.set_major_locator(mticker.LogLocator(base=10, numticks=9))

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.935), columnspacing=1.3)
    fig.suptitle("八种算法单图 CPU 计算耗时对比（对数坐标，展示多项式启发式与指数回溯的尺度差异）", y=0.995, fontsize=12.0, fontweight="bold")
    fig.savefig(FIG_DIR / "cpu.png")
    plt.close(fig)


def fig4_hitrate_and_pareto(by_group, rows):
    """2x2 figure: (a)-(c) Exact Optimality Hit Rate (%) for n=10, 30, 60; (d) 600-Graph Quality-Speed Pareto Frontier."""
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.2))
    fig.subplots_adjust(hspace=0.30, wspace=0.22, top=0.86)
    x = np.arange(len(PROBS))

    panel_axes = [axes[0, 0], axes[0, 1], axes[1, 0]]
    panel_tags = ["(a) n = 10 门课程", "(b) n = 30 门课程", "(c) n = 60 门课程"]

    for ax, n, tag in zip(panel_axes, SIZES, panel_tags):
        clean_ax(ax)
        ax.set_title(tag, pad=8)
        for alg in ALGS:
            st = STYLE[alg]
            rates = [100.0 * mean(r["hit"] for r in by_group[(n, p, alg)]) for p in PROBS]
            ax.plot(x, rates, label=LABELS[alg], **st)
        ax.set_xticks(x)
        ax.set_xticklabels([f"{p:.1f}" for p in PROBS])
        ax.set_xlabel("冲突概率 p")
        ax.set_ylabel("精确最优命中率 (%)")
        # Non-zero zoom for n=10 so differences between 64% and 100% are clearly readable!
        if n == 10:
            ax.set_ylim(58, 103)
        else:
            ax.set_ylim(-3, 105)

    # Panel (d): 600-graph Pareto frontier (Mean CPU us vs Mean Optimality Gap)
    ax_p = axes[1, 1]
    clean_ax(ax_p)
    ax_p.set_title("(d) 全样本 600 图：计算耗时–最优差距帕累托前沿", pad=8)
    ax_p.set_xscale("log")

    pts = {}
    for alg in ALGS:
        sub = [r for r in rows if r["alg"] == alg]
        gap = mean(r["gap"] for r in sub)
        # Include 1s (1e6 us) timeout floor for timed-out graphs to avoid survivor bias
        cpu = mean(r["cpu_us"] if r["cpu_us"] is not None else 1e6 for r in sub)
        pts[alg] = (cpu, gap)
        st = STYLE[alg]
        ax_p.scatter(cpu, gap, color=st["color"], marker=st["marker"], s=85,
                     edgecolors="#0F172A", linewidths=0.9, zorder=6)

    # Pareto frontier: G -> WP -> DS -> DS_CCE -> BT_dynamic
    frontier = ["G", "WP", "DS", "DS_CCE", "BT_dynamic"]
    fx = [pts[a][0] for a in frontier]
    fy = [pts[a][1] for a in frontier]
    ax_p.plot(fx, fy, color="#0F172A", ls="--", lw=1.3, alpha=0.65, zorder=4, label="Pareto 前沿")

    offsets = {
        "G":          (8, 4),
        "WP":         (-22, 10),
        "DS":         (-14, -18),
        "G_CCE":      (8, -2),
        "WP_CCE":     (8, 2),
        "DS_CCE":     (8, -12),
        "BT_dynamic": (-54, 14),
        "BT_fixed":   (-115, 10),
    }
    for alg, (cx, gy) in pts.items():
        dx, dy = offsets[alg]
        lbl = SHORT[alg] + (" (≥223 ms, 120超时)" if alg == "BT_fixed" else "")
        ax_p.annotate(lbl, xy=(cx, gy), xytext=(dx, dy), textcoords="offset points",
                      fontsize=8.3, fontweight="bold" if alg in frontier else "normal",
                      color=STYLE[alg]["color"])

    ax_p.set_xlabel("全样本平均 CPU 耗时（μs，对数坐标；超时按 1 s 下界计入）")
    ax_p.set_ylabel("全样本平均最优差距 k − χ(G)")
    ax_p.set_ylim(-0.15, 2.05)
    ax_p.set_xlim(1.0, 5e5)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.955), columnspacing=1.3)
    fig.suptitle("不同规模与密度下的精确最优命中率及全样本帕累托前沿", y=0.995, fontsize=12.2, fontweight="bold")
    fig.savefig(FIG_DIR / "hit_rate.png")
    plt.close(fig)


def fig5_case_and_p6():
    """High-resolution vector-crisp diagrams for Case Study (n010_p030_r014) and P6 Counterexample."""
    # Case study: n010_p030_r014
    coords = np.array([
        [0.41, 0.50], [0.12, 0.82], [0.43, 0.86], [0.87, 0.73], [0.10, 0.39],
        [0.29, 0.14], [0.80, 0.22], [0.64, 0.65], [0.68, 0.90], [0.57, 0.29]
    ])
    edges = [tuple(map(int, line.split())) for line in (ROOT / "data" / "graphs" / "n010_p030_r014.txt").read_text().splitlines()[1:]]
    # Greedy initial vs Greedy+CCE
    c_init = [0, 0, 1, 0, 1, 2, 1, 2, 0, 3]
    c_cce  = [0, 0, 2, 0, 2, 1, 1, 1, 0, 2]
    slot_colors = ["#93C5FD", "#6EE7B7", "#FDBA74", "#D8B4FE"]
    slot_edges  = ["#1D4ED8", "#047857", "#C2410C", "#7E22CE"]

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3))
    fig.subplots_adjust(wspace=0.14, top=0.84)
    titles = ["(a) Greedy 初排：4 个时段（J 被迫开第 4 场）", "(b) 经 CCE 消除时段 2 后：3 个时段（达到 χ=3）"]
    for ax, cols, title in zip(axes, [c_init, c_cce], titles):
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        for u, v in edges:
            # Highlight clique A-E-F (0, 4, 5)
            is_clq = {u, v}.issubset({0, 4, 5})
            ax.plot([coords[u, 0], coords[v, 0]], [coords[u, 1], coords[v, 1]],
                    color="#DC2626" if is_clq else "#94A3B8",
                    lw=2.0 if is_clq else 1.2, ls="-", zorder=1, alpha=0.9 if is_clq else 0.75)
        for i, (px, py) in enumerate(coords):
            c = cols[i]
            moved = (c_init[i] == 1) and (cols is c_cce)
            ax.scatter(px, py, s=620, color=slot_colors[c],
                       edgecolors="#DC2626" if moved else slot_edges[c],
                       linewidths=2.4 if moved else 1.8, zorder=3)
            ax.text(px, py, f"{chr(65+i)}\n({c+1})", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color="#0F172A", zorder=4)
        ax.set_xlim(0.0, 0.98)
        ax.set_ylim(0.02, 1.0)
        ax.axis("off")

    fig.text(0.5, 0.02, "注：括号内为考试时段编号；红边标出 3-团 {A, E, F}（证明 χ(G) ≥ 3）；右图红框顶点 {C, E, G} 为原时段 2 中被重排的课程。",
             ha="center", fontsize=8.8, color="#475569")
    fig.savefig(FIG_DIR / "case_study.png")
    plt.close(fig)

    # P6 Counterexample
    fig, axes = plt.subplots(2, 1, figsize=(9.2, 3.0))
    fig.subplots_adjust(hspace=0.45)
    p6_titles = [
        "(a) 3-色 b-着色局部最优：CCE 无法消除任何颜色类（顶点 2、3、4 均被另两色封锁）",
        r"(b) 精确最优 2-着色（$\chi(P_6) = 2$）：需跨类同步重排，而非单类消除"
    ]
    p6_cols = [[0, 1, 2, 0, 1, 2], [0, 1, 0, 1, 0, 1]]
    xs = np.linspace(0.08, 0.92, 6)
    for ax, cols, title in zip(axes, p6_cols, p6_titles):
        ax.set_title(title, fontsize=9.8, fontweight="bold", loc="left", pad=4)
        ax.plot(xs, [0.5] * 6, color="#64748B", lw=2.2, zorder=1)
        for i, (px, c) in enumerate(zip(xs, cols)):
            blocked = (cols is p6_cols[0]) and i in (1, 2, 3)
            ax.scatter(px, 0.5, s=680, color=slot_colors[c],
                       edgecolors="#DC2626" if blocked else slot_edges[c],
                       linewidths=2.4 if blocked else 1.8, zorder=3)
            ax.text(px, 0.5, f"v{i+1}\n(色{c+1})", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color="#0F172A", zorder=4)
            if blocked:
                ax.text(px, 0.14, "已封锁", ha="center", va="center", fontsize=7.8, color="#DC2626", fontweight="bold")
        ax.set_xlim(0, 1)
        ax.set_ylim(0.0, 0.9)
        ax.axis("off")
    fig.savefig(FIG_DIR / "p6_counterexample.png")
    plt.close(fig)


def main():
    rows, by_group, by_graph = load_data()
    fig1_quality_and_gap(by_group)
    fig2_cce_delta(by_graph)
    fig3_cpu_log(by_group)
    fig4_hitrate_and_pareto(by_group, rows)
    fig5_case_and_p6()
    print("Generated all 5 publication-grade figures in", FIG_DIR)


if __name__ == "__main__":
    main()
