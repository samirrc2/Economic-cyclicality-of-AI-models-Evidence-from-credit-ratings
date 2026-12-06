"""EL's figures, written into EL/src/figures. Never touches paper/.

EL owns its artwork because two Elsevier artwork rules are broken by the repository's
own Figure 2 and fixing them in `analysis/make_revision_figures.py` would have meant
editing the earlier submission:

  * **In-figure title.** The repository's Figure 2 carries the sentence "Asymmetry with
    95% firm-clustered bootstrap CIs: every model downgrades faster than it upgrades"
    inside the artwork, duplicating the caption. Elsevier states the caption's title
    must not be displayed on the figure itself. Dropped here.
  * **Type 3 font.** `make_revision_figures.py` never sets `pdf.fonttype`, so the Figure 2
    it writes embeds a Type 3 font while Figure 1 (from `make_figures.py`, which does set
    it) embeds TrueType. Elsevier requires vector artwork with the font embedded. Set
    below, which is why EL's Figure 2 is Type0.

Figure 1 is generated here rather than by the repository's make_figures.py so that its
panel titles and axis label use this paper's terminology; panel (a) is otherwise the same
plain forest plot.

  .venv/bin/python EL/analysis/make_el_figures.py
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np                # noqa: E402

# Embed TrueType, never Type 3.
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42})

EL = Path(__file__).resolve().parent.parent
ROOT = EL.parent
OUT = EL / "src" / "figures"
REV = ROOT / "results" / "reviewer_revision.json"

DISP = {"openai_4o_mini": "GPT-4o-mini", "openai_41_mini": "GPT-4.1-mini",
        "openai_4o": "GPT-4o", "gemini_flash_lite": "Gemini Flash-Lite",
        "gemini_flash": "Gemini Flash", "gemini_pro": "Gemini Pro",
        "openai_astra": "GPT-6 Astra"}
ORDER = ["openai_4o_mini", "openai_41_mini", "openai_4o",
         "gemini_flash_lite", "gemini_flash", "openai_astra", "gemini_pro"]


ORDER_F1 = ["gemini_pro", "openai_astra", "gemini_flash", "gemini_flash_lite",
            "openai_4o", "openai_41_mini", "openai_4o_mini"]
VLAB = {"v_pit": "Point-\nin-time", "v_terse": "Terse",
        "v_stable": "Generic\nstability", "v_ttc": "Through-\nthe-cycle"}


def figure1(claims: dict, war: dict, out: Path) -> None:
    """Panel (a) is the plain forest of observed sensitivity against the zero line.

    An earlier revision added each model's point-in-time benchmark as a second marker,
    with a connector showing the gap. Reverted at the authors' request: the benchmark
    comparison is carried by Table 1, and the forest reads more cleanly without it.
    `war` is still accepted so the signature is stable if the benchmark overlay is ever
    wanted back.
    """
    pm = claims["per_model_variant"]
    models = [m for m in ORDER_F1 if f"{m}|v_terse" in pm and m in war]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.2),
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    ys = list(range(len(models)))[::-1]
    for m, y in zip(models, ys):
        d = pm[f"{m}|v_terse"]
        b = d["cyclicality_notch_per_step"]
        lo, hi = d["cyclicality_ci95"]
        ax1.plot([lo, hi], [y, y], color="#333", lw=1.4, zorder=2)
        ax1.plot([b], [y], "o", color="#1f4e79", ms=6, zorder=3)
    ax1.axvline(0, color="#999", lw=0.8, ls="--")
    ax1.set_yticks(ys)
    ax1.set_yticklabels([DISP[m] for m in models])
    ax1.set_xlabel("Cyclical sensitivity $\\beta$  (notches / severity step)")
    ax1.set_title("(a) Cyclical sensitivity across models", fontsize=9, loc="left")
    ax1.margins(y=0.15)

    order = ["v_pit", "v_terse", "v_stable", "v_ttc"]
    xs = list(range(len(order)))
    bs, los, his = [], [], []
    for v in order:
        d = claims["per_variant_pooled"][v]
        bs.append(d["pooled_cyclicality_notch_per_step"])
        lo, hi = d["pooled_cyclicality_ci95"]
        los.append(lo); his.append(hi)
    ax2.errorbar(xs, bs,
                 yerr=[[b - l for b, l in zip(bs, los)],
                       [h - b for b, h in zip(bs, his)]],
                 fmt="o-", color="#1f4e79", ecolor="#333", capsize=3, lw=1.4, ms=6)
    ax2.axhline(0, color="#999", lw=0.8, ls="--")
    ax2.set_xticks(xs)
    ax2.set_xticklabels([VLAB[v] for v in order])
    ax2.set_ylabel("Pooled $\\beta$  (notches / step)")
    ax2.set_title("(b) Sensitivity to instruction framing", fontsize=9, loc="left")
    ax2.set_ylim(bottom=0)
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"Figure_1.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Figure_1: {len(models)} models, forest of observed sensitivity")


def figure2(rev: dict, out: Path) -> None:
    hs = rev["half_slopes"]
    models = [m for m in ORDER if m in hs]
    x = np.arange(len(models))
    w = 0.38
    dn = [hs[m]["down"]["point"] for m in models]
    up = [hs[m]["up"]["point"] for m in models]
    dnerr = np.array([[hs[m]["down"]["point"] - hs[m]["down"]["ci95"][0] for m in models],
                      [hs[m]["down"]["ci95"][1] - hs[m]["down"]["point"] for m in models]])
    uperr = np.array([[hs[m]["up"]["point"] - hs[m]["up"]["ci95"][0] for m in models],
                      [hs[m]["up"]["ci95"][1] - hs[m]["up"]["point"] for m in models]])
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.bar(x - w / 2, dn, w, yerr=dnerr, capsize=3,
           label="Downside (neutral$\\to$severe recession)",
           color="#8c2d04", error_kw={"lw": 0.9, "ecolor": "0.25"})
    ax.bar(x + w / 2, up, w, yerr=uperr, capsize=3,
           label="Upside (boom$\\to$neutral)",
           color="#4292c6", error_kw={"lw": 0.9, "ecolor": "0.25"})
    labels = []
    for m in models:
        t = rev["temperature_by_model"].get(m, 0.0)
        labels.append(DISP[m] + ("\n(t=1)" if t and float(t) != 0.0 else ""))
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("Half-slope  (notches / severity step)")
    ax.axhline(0, color="0.4", lw=0.8)
    # No ax.set_title: the caption carries the title, per Elsevier's artwork rules.
    ax.legend(frameon=False, fontsize=7.5, loc="upper right")
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"Figure_2.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    lo = min(hs[m]["ratio_down_over_up"]["ci95"][0] for m in models)
    print(f"  Figure_2: {len(models)} models, no in-figure title, TrueType embedded; "
          f"every D:U CI excludes 1 = {lo > 1.0} (lowest bound {lo:.2f})")


def main() -> int:
    if not REV.exists():
        print(f"[el-fig] {REV} missing", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)

    cl = ROOT / "claims_revision.json"
    if not cl.exists():
        cl = ROOT / "claims.json"
    wp = EL / "results" / "warranted.json"
    if not wp.exists():
        print(f"[el-fig] {wp} missing -- run make_warranted_claims.py", file=sys.stderr)
        return 2
    figure1(json.loads(cl.read_text()),
            json.loads(wp.read_text())["per_model"], OUT)

    figure2(json.loads(REV.read_text()), OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
