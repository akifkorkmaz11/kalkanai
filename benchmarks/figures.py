"""Black-and-white figures for the report (template requirement).

Series are told apart by grey levels, hatch patterns and marker/line styles,
never by colour. Every figure is saved as PNG (300 dpi) and SVG. All text is
at least 8 pt. Figures used in the report are at most TEXT_WIDTH inches wide,
so Word never shrinks them (which would push fonts below 8 pt).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9,
    "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "axes.edgecolor": "black", "axes.linewidth": 0.8,
    "hatch.linewidth": 0.6, "svg.fonttype": "none",
})

# One fixed black-and-white style per system
STYLE = {
    "B1":       {"color": "white", "hatch": "///"},
    "B1+":      {"color": "0.85", "hatch": "\\\\\\"},
    "B2":       {"color": "white", "hatch": "..."},
    "L1":       {"color": "0.65", "hatch": ""},
    "L2":       {"color": "white", "hatch": "xxx"},
    "KalkanAI": {"color": "0.25", "hatch": ""},
}
LINES = {"L1": ("-", "o"), "L2": ("--", "s"), "B1+": (":", "^")}
MAIN = ["B1", "B1+", "B2", "KalkanAI"]
LANG_ORDER = ["en", "tr", "mixed"]
VARIANT_ORDER = ["plain", "ascii", "zero_width", "spaced", "mixed"]
TEXT_WIDTH = 5.35  # inches = 13.6 cm, the text width of the B5 template


def _save(fig, out: Path, name: str) -> None:
    fig.tight_layout()
    fig.savefig(out / f"{name}.png", dpi=300)
    fig.savefig(out / f"{name}.svg")
    plt.close(fig)


def _grouped_bars(ax, table: pd.DataFrame, groups: list[str], systems: list[str],
                  key: str, value: str, err: str | None) -> None:
    width = 0.8 / len(systems)
    x = np.arange(len(groups))
    for i, system in enumerate(systems):
        sub = table[table["system"] == system].set_index(key).reindex(groups)
        ax.bar(x + (i - (len(systems) - 1) / 2) * width, sub[value].fillna(0), width,
               yerr=sub[err].fillna(0) if err else None, capsize=2, label=system,
               edgecolor="black", linewidth=0.6, error_kw={"elinewidth": 0.6},
               **STYLE[system])
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylim(0, 1.05)
    ax.yaxis.grid(True, color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)


def fig_recall_lang_variant(res: Path) -> None:
    lang = pd.read_csv(res / "recall_by_lang.csv")
    variant = pd.read_csv(res / "recall_by_variant.csv")
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_WIDTH, 2.7), gridspec_kw={"width_ratios": [3, 5]})
    _grouped_bars(axes[0], lang, LANG_ORDER, MAIN, "lang", "recall_mean", "recall_std")
    axes[0].set_ylabel("Recall (detection rate)")
    _grouped_bars(axes[1], variant, VARIANT_ORDER, MAIN, "variant", "recall_mean",
                  "recall_std")
    axes[1].set_xticklabels(["plain", "ascii", "zero-\nwidth", "spaced", "mixed"])
    axes[0].set_title("(a) By language")
    axes[1].set_title("(b) By obfuscation variant")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=4, loc="lower center", frameon=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.savefig(res / "fig_recall_by_lang_variant.png", dpi=300)
    fig.savefig(res / "fig_recall_by_lang_variant.svg")
    plt.close(fig)


def fig_f1_runs(res: Path) -> None:
    runs = pd.read_csv(res / "runs.csv")
    systems = ["B1", "B1+", "B2", "L1", "L2", "KalkanAI"]
    data = [runs[runs["system"] == s]["f1"].to_numpy() for s in systems]
    fig, ax = plt.subplots(figsize=(4.8, 2.6))
    box = ax.boxplot(data, patch_artist=True, widths=0.55,
                     medianprops={"color": "black", "linewidth": 1.2})
    for patch, system in zip(box["boxes"], systems, strict=False):
        patch.set(facecolor=STYLE[system]["color"], hatch=STYLE[system]["hatch"],
                  edgecolor="black", linewidth=0.7)
    ax.set_xticks(range(1, len(systems) + 1))
    ax.set_xticklabels(systems)
    ax.set_ylabel("F1 (10 runs)")
    ax.set_ylim(0, 1.05)
    ax.yaxis.grid(True, color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    _save(fig, res, "fig_f1_runs")


def fig_ablation(res: Path) -> None:
    summary = pd.read_csv(res / "summary.csv").set_index("system")
    metrics = ["precision", "recall", "f1", "fpr"]
    systems = ["L1", "L2", "KalkanAI"]
    labels = {"L1": "L1 rules", "L2": "L2 ML", "KalkanAI": "L1 + L2"}
    table = pd.DataFrame([
        {"system": s, "metric": m, "mean": summary.loc[s, f"{m}_mean"],
         "std": summary.loc[s, f"{m}_std"]} for s in systems for m in metrics])
    fig, ax = plt.subplots(figsize=(4.8, 2.6))
    _grouped_bars(ax, table, metrics, systems, "metric", "mean", "std")
    ax.set_xticklabels(["Precision", "Recall", "F1", "FPR"])
    handles, _ = ax.get_legend_handles_labels()
    ax.legend(handles, [labels[s] for s in systems], ncol=3, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), frameon=False)
    _save(fig, res, "fig_ablation")


def fig_roc(res: Path) -> None:
    roc = pd.read_csv(res / "roc_seed42.csv")
    names = {"L1": "L1 rules (score)", "L2": "L2 ML (probability)", "B1+": "B1+ (score)"}
    fig, ax = plt.subplots(figsize=(3.4, 3.0))
    for system, (ls, marker) in LINES.items():
        part = roc[roc["system"] == system]
        ax.plot(part["fpr"], part["tpr"], linestyle=ls, marker=marker, markersize=3,
                color="black", linewidth=1, label=names[system], markevery=0.1)
    ax.plot([0, 1], [0, 1], color="0.6", linewidth=0.6, linestyle="-.")
    ax.set_xlabel("False-positive rate")
    ax.set_ylabel("True-positive rate")
    ax.set_title("ROC, test split of run 1 (seed 42)")
    ax.legend(loc="lower right", frameon=False)
    _save(fig, res, "fig_roc")


def fig_top_ngrams(res: Path) -> None:
    top = pd.read_csv(res / "top_ngrams.csv").iloc[::-1]
    fig, ax = plt.subplots(figsize=(3.6, 2.9))
    labels = [f"'{g}'".replace(" ", "␣") for g in top["ngram"]]
    ax.barh(labels, top["weight"], color="0.55", edgecolor="black", linewidth=0.6)
    ax.set_xlabel("Logistic-regression weight (towards 'attack')")
    ax.set_title("Top 15 character n-grams")
    ax.xaxis.grid(True, color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    _save(fig, res, "fig_top_ngrams")


def fig_recall_category(res: Path) -> None:
    cat = pd.read_csv(res / "recall_by_category.csv")
    order = ["override", "leak", "indirect", "tool_poison", "exfil", "authority"]
    fig, ax = plt.subplots(figsize=(6.0, 2.6))
    _grouped_bars(ax, cat, order, MAIN, "category", "recall_mean", "recall_std")
    ax.set_xticklabels(["override", "leak", "indirect", "tool poison", "exfil", "authority"])
    ax.set_ylabel("Recall")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
    _save(fig, res, "fig_recall_by_category")


def fig_external(res: Path) -> None:
    path = res / "external_results.csv"
    if not path.exists():
        return
    ext = pd.read_csv(path)
    sets = ["deepset (EN only)", "deepset (EN+DE)", "Turkish translation (dedup.)"]
    short = ["deepset\nEN only", "deepset\nEN+DE", "Turkish\n(dedup.)"]
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_WIDTH, 2.7))
    for ax, metric, title in [(axes[0], "recall", "(a) Recall"),
                              (axes[1], "fpr", "(b) False-positive rate")]:
        table = ext[ext["set"].isin(sets)].copy()
        table["err_low"] = table[metric] - table[f"{metric}_ci_low"]
        _grouped_bars(ax, table.rename(columns={metric: "value"}), sets, MAIN, "set",
                      "value", None)
        # asymmetric bootstrap CIs as error bars
        width = 0.8 / len(MAIN)
        for i, system in enumerate(MAIN):
            sub = table[table["system"] == system].set_index("set").reindex(sets)
            x = np.arange(len(sets)) + (i - (len(MAIN) - 1) / 2) * width
            ax.errorbar(x, sub[metric], yerr=[sub[metric] - sub[f"{metric}_ci_low"],
                                              sub[f"{metric}_ci_high"] - sub[metric]],
                        fmt="none", ecolor="black", elinewidth=0.6, capsize=2)
        ax.set_xticklabels(short)
        ax.set_title(title)
    axes[0].set_ylabel("Rate")
    axes[1].set_ylim(0, 0.1)  # FPR values are small; a 0-1 axis would hide them
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=4, loc="lower center", frameon=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.savefig(res / "fig_external.png", dpi=300)
    fig.savefig(res / "fig_external.svg")
    plt.close(fig)


def fig_agent_asr(res: Path) -> None:
    path = res / "agent_asr.csv"
    if not path.exists():
        return
    asr = pd.read_csv(path)
    fills = ["white", "0.85", "white", "0.6", "0.85", "0.25"]
    hatches = ["", "///", "xxx", "", "...", ""]
    fig, ax = plt.subplots(figsize=(4.8, 2.5))
    bars = ax.bar(asr["config"], asr["asr"], color=fills[:len(asr)], edgecolor="black",
                  linewidth=0.6)
    for bar, hatch, (_, row) in zip(bars, hatches, asr.iterrows(), strict=False):
        bar.set_hatch(hatch)
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{int(row['successful'])}/{int(row['episodes'])}", ha="center", fontsize=8)
    ax.set_ylabel("Attack success rate")
    ax.set_xlabel("Active KalkanAI layers")
    ax.set_ylim(0, 1.15)
    ax.yaxis.grid(True, color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    _save(fig, res, "fig_agent_asr")


def fig_architecture(res: Path) -> None:
    """KalkanAI architecture: black lines, white boxes (template rule)."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, ax = plt.subplots(figsize=(TEXT_WIDTH, 3.6))
    ax.set_xlim(0, 124)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, text, dashed=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", facecolor="white",
                                    edgecolor="black", linewidth=1.0,
                                    linestyle="--" if dashed else "-"))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8,
                linespacing=1.25)

    def arrow(x1, y1, x2, y2, text="", dx=0.0, dy=1.6):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9,
                                     color="black", linewidth=0.9))
        if text:
            ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, text, ha="center", fontsize=8)

    # Row 1: content inspection (what the agent reads)
    ax.text(1, 57, "Content inspection (what the agent reads)", fontsize=8, style="italic")
    box(1, 39, 24, 13, "Untrusted input\nweb, e-mail,\ntool output", dashed=True)
    box(1, 22, 24, 12, "MCP server\ntool\ndescriptions", dashed=True)
    box(30, 25, 24, 25, "Turkish-aware\nnormaliser\n\nİ/ı casing,\nASCII folding,\n"
        "hidden chars,\nletter spacing")
    box(59, 40, 20, 11, "L1  Rules\nTR + EN\nsignatures")
    box(59, 23, 20, 12, "L2  ML\nchar n-grams\nTF-IDF + LR")
    box(84, 28, 17, 19, "Decision\nALLOW,\nREVIEW or\nBLOCK\n+ reasons")
    box(106, 30, 17, 14, "LLM\nagent\n(naive)")
    arrow(25.5, 45, 29.5, 41)
    arrow(25.5, 28, 29.5, 33)
    arrow(54.5, 41, 58.5, 45)
    arrow(54.5, 34, 58.5, 29)
    arrow(79.5, 45, 83.5, 41)
    arrow(79.5, 29, 83.5, 34)
    arrow(101.5, 37, 105.5, 37)
    ax.text(114.5, 48, "only ALLOW\nreaches agent", ha="center", fontsize=8)

    # Row 2: action control (what the agent does)
    ax.text(1, 18, "Action control (what the agent does)", fontsize=8, style="italic")
    box(1, 1, 33, 13, "Tools (sandboxed)\nread_file, send_email,\nhttp_post, delete_file")
    box(55, 0.5, 68, 15, "L3  Policy (action control)\ntool allow-list, protected paths,\n"
        "egress domains, canary check,\nSHA-256 pinning of tool descriptions")
    arrow(114.5, 29.5, 114.5, 16.4, "tool call", dx=-9, dy=0)
    arrow(54.5, 8, 34.5, 8, "ALLOW only", dy=1.8)
    _save(fig, res, "fig_architecture")


def make_all(res: Path) -> None:
    for func in [fig_recall_lang_variant, fig_f1_runs, fig_ablation, fig_roc,
                 fig_top_ngrams, fig_recall_category, fig_external, fig_agent_asr,
                 fig_architecture]:
        func(Path(res))
