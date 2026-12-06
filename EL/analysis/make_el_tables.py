"""EL's tables, written into EL/src/tables. Never touches paper/.

EL owns its tables because the EL manuscript makes a different headline claim from the
repository's earlier manuscript -- it reports the warranted benchmark alongside the observed
slope -- and because the earlier submission's own table layout must not be disturbed to serve
a different venue.

Five tables, differing from the repository's in four ways, each answering a defect the
the decision letter named ("several tables and figures are incomplete or poorly
presented"):

  * **Table 1 reports observed / warranted / excess.** The warranted benchmark is EL's
    central contribution and belongs in the headline table. Swing, D:U, the
    real-fundamentals coefficient and the epoch drift move to the appendix to make room
    without overflowing the measure.
  * **Two floats, not two panels.** The repository's Table 1 puts the per-model
    coefficients and the macro-factor decomposition in one eight-column spec; Panel A's
    wide CI column leaves a visible gap in Panel B and an entirely empty trailing column
    on every Panel B row. Here they are separate tables with their own column specs.
  * **No blank cells.** A missing value renders as an em-dash with the reason in the
    notes, so a reader can tell "not measured" from "measured as zero".
  * **Notes below the table body**, which is what Elsevier asks for, instead of a caption
    that runs to eleven lines before the reader reaches a number.

Reads the repository's frozen artifacts read-only and writes only under EL/.

  .venv/bin/python EL/analysis/make_el_tables.py
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
ROOT = EL.parent
OUT = EL / "src" / "tables"

DISP = {"gemini_pro": "Gemini Pro", "openai_astra": "GPT-6 Astra",
        "gemini_flash": "Gemini Flash", "gemini_flash_lite": "Gemini Flash-Lite",
        "openai_4o": "GPT-4o", "openai_41_mini": "GPT-4.1-mini",
        "openai_4o_mini": "GPT-4o-mini"}
ORDER = ["gemini_pro", "openai_astra", "gemini_flash", "gemini_flash_lite",
         "openai_4o", "openai_41_mini", "openai_4o_mini"]
OFAT_ORDER = ["openai_4o_mini", "openai_4o", "gemini_flash", "openai_astra"]
FACTORS = ["gdp", "unemp", "spread", "deflt", "standards"]

EMPTY = r"\textemdash"


def _minus(t: str) -> str:
    """Real minus sign, never a hyphen, and never a signed zero."""
    if t.startswith(("-", "+")) and float(t) == 0.0:
        t = t.lstrip("-+")
    return ("$-$" + t[1:]) if t.startswith("-") else t


def n(x, nd=3):
    return EMPTY if x is None else _minus(f"{x:.{nd}f}")


def ci_str(lo, hi):
    return "" if lo is None else " [" + _minus(f"{lo:.2f}") + ", " + _minus(f"{hi:.2f}") + "]"


def notes(items) -> list[str]:
    """Notes block BELOW the tabular, inside the float (Elsevier's rule). A minipage so
    the text wraps to the measure rather than to the widest column."""
    body = " ".join(i for i in items if i)
    return [r"\par\medskip",
            r"\begin{minipage}{\linewidth}\footnotesize", body, r"\end{minipage}"]


def write(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def jload(rel):
    p = ROOT / rel
    return json.loads(p.read_text()) if p.exists() else None


def el_load(rel):
    p = EL / rel
    return json.loads(p.read_text()) if p.exists() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims", default=str(ROOT / "claims_revision.json"))
    a = ap.parse_args()

    cpath = Path(a.claims)
    if not cpath.exists():
        cpath = ROOT / "claims.json"
    c = json.loads(cpath.read_text())["per_model_variant"]
    rev = jload("results/reviewer_revision.json") or {}
    real = jload("results/real_arm.json") or {}
    ofat = (jload("results/ofat.json") or {}).get("models", {})
    ep = jload("results/epochs.json") or jload("results/seeds_epochs.json") or {}
    war = (el_load("results/warranted.json") or {}).get("per_model")
    if war is None:
        print("[el-tables] EL/results/warranted.json missing -- run "
              "EL/analysis/make_warranted_claims.py first", file=sys.stderr)
        return 2

    # ── Table 1: observed / warranted / excess + the TTC response ────────────
    L = [r"\begin{table}[t]\centering\small",
         r"\caption{Economic cyclicality across AI models: baseline and "
         r"TTC-instructed assessments.}",
         r"\label{tab:permodel}",
         r"\begin{tabular}{lrrrrr}", r"\toprule",
         # The two renamed headings are wider than the abbreviations they replaced and
         # pushed the table 16.8pt past the measure (caught by tools/check_layout.py).
         # Stacked onto two lines rather than re-abbreviated: the readable names were the
         # point of the rename.
         r"Model & Observed $\beta$ & \shortstack[r]{PIT\\benchmark} & "
         r"\shortstack[r]{PIT\\deviation} & \shortstack[r]{TTC-instructed\\$\beta$} & "
         r"\shortstack[r]{PD\\retention} \\", r"\midrule"]
    n_gap = 0
    for m in ORDER:
        t = c.get(f"{m}|v_terse", {})
        ttc = c.get(f"{m}|v_ttc", {})
        w = war.get(m)
        if not t or not w:
            continue
        cis = t.get("cyclicality_ci95") or [None, None]
        beta = n(t.get("cyclicality_notch_per_step")) + ci_str(cis[0], cis[1])
        wb = (w.get("warranted_beta_pit") or {}).get("point")
        exc = w.get("excess_beta_pit") or {}
        excs = n(exc.get("point")) + ci_str(exc.get("ci_low"), exc.get("ci_high"))
        rb = ttc.get("cyclicality_notch_per_step")
        rci = ttc.get("cyclicality_ci95") or [None, None]
        if rb is None:
            resid = EMPTY; n_gap += 1
        else:
            resid = n(rb) + ci_str(rci[0], rci[1])
        pdr = ttc.get("pd_retention_vs_terse")
        if pdr is None:
            pdrs = EMPTY; n_gap += 1
        else:
            pdrs = n(pdr, 2)
        L.append(" & ".join([DISP[m], beta, n(wb), excs, resid, pdrs]) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    L += notes([
        r"\textit{Notes.} Observed $\beta$ $=$ notches of downgrade per $+1$ "
        r"macroeconomic-severity step, with firm-clustered bootstrap 95\% CI.",
        r"\textbf{PIT benchmark} $=$ the same sensitivity for a structurally calibrated "
        r"point-in-time rater, derived from the economy-wide default rate stated in each "
        r"macroeconomic block via the Basel single-factor model and anchored at each "
        r"firm's own neutral-state rating (Appendix~\ref{app:robust}).",
        r"\textbf{PIT deviation} $=$ observed $-$ benchmark, differenced within firm; "
        r"negative means the model changes the rating \emph{less} than the stated "
        r"deterioration in systematic risk implies.",
        r"Under a through-the-cycle discipline the benchmark sensitivity is zero by "
        r"construction, so the whole observed slope is the deviation; both disciplines "
        r"are reported because the reading depends on which is intended.",
        r"\textbf{TTC-instructed $\beta$} and \textbf{PD retention} $=$ the sensitivity "
        r"and the retained fraction of the log-odds PD slope under the through-the-cycle "
        r"instruction.",
        (r"\textemdash\ $=$ not estimable for that model." if n_gap else ""),
        r"Additional measures of cyclical behaviour appear in "
        r"Table~\ref{tab:secondary}.",
    ])
    L += [r"\end{table}"]
    write(OUT / "table1_per_model.tex", L)

    # ── Table 2: instruction gradient ────────────────────────────────────────
    pooled = json.loads(cpath.read_text()).get("per_variant_pooled", {})
    VORDER = [("v_pit", "Point-in-time"), ("v_terse", "Terse"),
              ("v_stable", "``Be stable''"), ("v_ttc", "Through-the-cycle")]
    G = [r"\begin{table}[t]\centering",
         r"\caption{Cyclical sensitivity by instruction framing.}",
         r"\label{tab:gradient}",
         r"\begin{tabular}{lrr}", r"\toprule",
         r"Framing & Pooled $\beta$ & 95\% CI \\", r"\midrule"]
    for key, lab in VORDER:
        p = pooled.get(key)
        if not p:
            continue
        lo, hi = (p.get("pooled_cyclicality_ci95") or [None, None])[:2]
        # No "excludes 0" column: every row said Yes and the interval already
        # carries that information.
        G.append(" & ".join([
            lab, n(p.get("pooled_cyclicality_notch_per_step")),
            "" if lo is None else "[" + _minus(f"{lo:.2f}") + ", " + _minus(f"{hi:.2f}") + "]"])
            + r" \\")
    G += [r"\bottomrule", r"\end{tabular}"]
    G += notes([
        r"\textit{Notes.} Notches per severity step with firm-clustered bootstrap 95\% "
        r"CIs, pooled across the five non-frontier models, whose four framings form the "
        r"original confirmatory grid. The two frontier models' framing gradients are "
        r"reported in the replication archive because their arms were added in revision."])
    G += [r"\end{table}"]
    write(OUT / "table2_instruction_gradient.tex", G)

    # ── Table A.2: alternative estimators ────────────────────────────────────
    R = [r"\begin{table}[t]\centering\small",
         r"\caption{Alternative estimators for the terse-framing coefficient.}",
         r"\label{tab:robust}",
         r"\begin{tabular}{lrrrrr}", r"\toprule",
         r"Model & $\beta$ & Net & Exp-n. terse & Exp-n. TTC & Probit \\", r"\midrule"]
    for m in ORDER:
        t = c.get(f"{m}|v_terse", {})
        tt = c.get(f"{m}|v_ttc", {})
        if not t:
            continue
        R.append(" & ".join([
            DISP[m], n(t.get("cyclicality_notch_per_step")),
            n(t.get("net_cyclicality_notch_per_step")),
            n(t.get("expected_notch_cyclicality_per_step")),
            n(tt.get("expected_notch_cyclicality_per_step")),
            n((t.get("ordered_probit") or {}).get("notch_per_step"))]) + r" \\")
    R += [r"\bottomrule", r"\end{tabular}"]
    R += notes([
        r"\textit{Notes.} \textbf{Net} $=$ placebo-adjusted coefficient: the macro slope "
        r"minus the slope on the matched credit-irrelevant axis.",
        r"\textbf{Exp-n.} $=$ expected-notch slope recovered from rating-token "
        r"log-probabilities, reported under both framings because the claim it supports "
        r"is the change between them; it never reads a stated probability, so it "
        r"corroborates the anchoring result independently of the verbalised PDs.",
        r"The expected-notch estimator corroborates the stabilisation of the "
        r"\emph{rating} under the through-the-cycle instruction; it does not "
        r"independently establish the suppression of the stated default probabilities.",
        r"\textbf{Probit} $=$ Amato--Furfine ordered-probit estimate, converted from the "
        r"latent scale to notches per step.",
        r"\textemdash\ $=$ not computable: neither Gemini nor GPT-6 Astra returns "
        r"rating-token log-probabilities, so no capture could supply this column for them."])
    R += [r"\end{table}"]
    write(OUT / "table3_robustness.tex", R)

    # ── Table A.3: macro-factor decomposition, its own float ─────────────────
    if ofat:
        n_dag = 0
        M = [r"\begin{table}[t]\centering\small",
             r"\caption{Macro-indicator decomposition: one indicator moved across the "
             r"$-2\ldots+2$ range with the other four held neutral.}",
             r"\label{tab:ofat}",
             r"\begin{tabular}{lrrrrrr}", r"\toprule",
             r"Model & GDP & Unem. & Spread & Default & Standards & $\Sigma/\beta$ \\",
             r"\midrule"]
        for m in OFAT_ORDER:
            r = ofat.get(m)
            if not r:
                continue
            cells = []
            for f in FACTORS:
                d = r["factors"][f]
                mark = "" if d["excludes_zero"] else r"$^{\dagger}$"
                n_dag += bool(mark)
                cells.append(_minus(f"{d['slope']:.3f}") + mark)
            M.append(" & ".join([DISP[m]] + cells +
                                [_minus(f"{r['additivity_ratio_sum_over_joint']:.2f}")])
                     + r" \\")
        M += [r"\bottomrule", r"\end{tabular}"]
        M += notes([
            r"\textit{Notes.} Each column is a slope in notches per severity step and is "
            r"directly comparable to $\beta$ observed in Table~\ref{tab:permodel}.",
            r"$\Sigma/\beta$ sums the five single-indicator slopes and divides by the "
            r"joint slope; below one means the indicators reinforce one another.",
            r"Only the four models carrying this arm are shown.",
            (r"$^{\dagger}$ interval includes zero." if n_dag else "")])
        M += [r"\end{table}"]
        write(OUT / "table4_macro_factors.tex", M)

    # ── Table A.4: secondary quantities and stability ────────────────────────
    S = [r"\begin{table}[t]\centering\small",
         r"\caption{Additional measures of cyclical behaviour, terse framing.}",
         r"\label{tab:secondary}",
         r"\begin{tabular}{lrrrrr}", r"\toprule",
         r"Model & Swing & D:U & Noise SD & $\beta$ real & "
         r"$\delta_{\mathrm{epoch}}$ \\", r"\midrule"]
    hs = rev.get("half_slopes", {})
    repl = (real.get("replication") or {})
    epm = (ep.get("models") or {})
    for m in ORDER:
        t = c.get(f"{m}|v_terse", {})
        if not t:
            continue
        du = ((hs.get(m) or {}).get("ratio_down_over_up") or {}).get("point")
        rb = (repl.get(m) or {}).get("real_beta")
        em = epm.get(m)
        drift = (em["beta_september"] - em["beta_july"]) if em and "beta_july" in em else None
        S.append(" & ".join([
            DISP[m], n(t.get("endpoint_swing_notches"), 2), n(du, 1),
            n(t.get("noise_floor_notch_sd"), 3), n(rb),
            EMPTY if drift is None else _minus(f"{drift:+.3f}")]) + r" \\")
    S += [r"\bottomrule", r"\end{tabular}"]
    S += notes([
        r"\textit{Notes.} \textbf{Swing} $=$ measured boom$\to$severe-recession notches. "
        r"It is not $4\beta$: the endpoint ratio runs $3.96$--$4.39$ across models, and "
        r"that spread is curvature the fitted slope discards.",
        r"\textbf{D:U} $=$ the ratio of the downside half-slope "
        r"(neutral$\to$severe recession) to the upside half-slope (boom$\to$neutral); "
        r"every interval excludes one, but they overlap across models and so order no two "
        r"of them. Fig.~\ref{fig:asym} plots both half-slopes with their intervals.",
        r"\textbf{Noise SD} $=$ mean within-cell notch standard deviation across "
        r"replicate seeds; Gemini Flash-Lite's $0.000$ is exact, not rounded.",
        r"\textbf{$\beta$ real} $=$ the same coefficient on the real-fundamentals "
        r"battery. \textbf{$\delta_{\mathrm{epoch}}$} $=$ the change in that coefficient "
        r"when the same experimental condition was repeated 2.5 months later, a measure "
        r"of drift across evaluated model versions. It is distinct from "
        r"$\Delta\beta$ in Section~\ref{sec:benchmark}, which is the deviation from the "
        r"benchmark rather than a change over time.",
        r"\textemdash\ $=$ the model was not carried in that arm."])
    S += [r"\end{table}"]
    write(OUT / "table5_secondary.tex", S)

    # Table A.1 (the firm-generation specification) is not EL-specific: it is emitted
    # from capture/build_firms._TIER_PROFILE by the repository's own generator, so EL
    # generates it here rather than keeping a stale copy. Same for the verbatim prompt
    # appendix. Both write into EL only.
    for script, out, label in (
        ("make_firm_table.py", OUT / "table0_firm_profiles.tex", "table A.1"),
        ("make_prompts.py", EL / "src" / "appendix_prompts.tex", "prompt appendix"),
    ):
        src = ROOT / "analysis" / script
        if not src.exists():
            print(f"[el-tables] {script} absent; keeping existing {out.name}",
                  file=sys.stderr)
            continue
        r = subprocess.run([sys.executable, str(src), "--out", str(out)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"[el-tables] {script} failed: {r.stderr[-300:]}", file=sys.stderr)
            return 1
        print(f"[el-tables] {label} regenerated -> {out.relative_to(ROOT)}")

    print(f"[el-tables] 5 tables -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
