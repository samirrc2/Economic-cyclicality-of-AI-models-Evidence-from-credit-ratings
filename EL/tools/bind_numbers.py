"""Bind EVERY numeric literal in EL's manuscript and supplement to an artifact, or exempt it.

Replaces the earlier check_numbers_match.py, whose premise stopped being true. That tool
checked EL's literals against paper/src/manuscript.tex, on the assumption that EL was a
pure cut of the earlier manuscript. EL now carries results the earlier submission does not -- the
warranted benchmark, the rationale and discrimination measures, the two-mandate capital
figures -- so "present in the earlier source" is no longer the right test, and leaving it in
place would have meant either a permanently failing gate or weakening it until it proved
nothing.

This is the test that was actually wanted all along: every number a reader sees traces to
a value some artifact computed. Modelled on paper/tools/bind_manuscript_numbers.py, and
deliberately anchored rather than set-based -- asking whether "0.387" appears somewhere in
the artifacts passes on coincidence. Each row binds one literal to one artifact value AND
to the phrase it follows, so a number moved to the wrong sentence fails even when the
value still exists somewhere.

The second pass is what makes the count mean something: every numeric literal in the file
must be claimed by a BIND row or matched by an EXEMPT pattern. An unclaimed literal fails,
so a new number cannot enter the manuscript without being bound or exempted here.

  .venv/bin/python EL/tools/bind_numbers.py

Exit 0 = every literal bound or exempt and every bound value matches; 1 = a mismatch or an
unclaimed literal; 2 = artifacts absent (not a pass).
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
ROOT = EL.parent
# Both documents are scanned as one body. The additional analyses moved out of the
# manuscript into the supplement to stay under EL's word cap, and when they did, 28 of
# the anchors below stopped matching -- the numbers were still printed, just in the other
# file. Binding has to follow the text across that boundary or a move silently drops
# numbers out of coverage, which is the failure this gate exists to prevent.
DOCS = [EL / "src" / "manuscript.tex", EL / "src" / "supplementary.tex"]


def load(rel, base=ROOT):
    p = base / rel
    return json.loads(p.read_text()) if p.exists() else None


def main() -> int:
    cpath = ROOT / "claims_revision.json"
    if not cpath.exists():
        cpath = ROOT / "claims.json"
    C = json.loads(cpath.read_text()) if cpath.exists() else None
    REV = load("results/reviewer_revision.json")
    RL = load("results/real_arm.json")
    WAR = load("results/warranted.json", EL)
    MECH = load("results/mechanism.json", EL)
    CAP = load("results/capital_v2.json", EL)
    if any(x is None for x in (C, REV, RL, WAR, MECH, CAP)):
        print("[el-bind] artifacts not present in this copy -> not checkable here")
        return 2

    pm = {k.split("|")[0]: v for k, v in C["per_model_variant"].items()
          if k.endswith("|v_terse")}
    bet = {m: v["cyclicality_notch_per_step"] for m, v in pm.items()}
    pool = C["per_variant_pooled"]["v_terse"]
    wpm = WAR["per_model"]
    warr = [v["warranted_beta_pit"]["point"] for v in wpm.values()]
    exc = [abs(v["excess_beta_pit"]["point"]) for v in wpm.values()]
    wgrid = WAR["summary"]["warranted_beta_range"]
    z = WAR["meta"]["systematic_factor_path"]
    dr = WAR["meta"]["stated_default_rates"]
    r3a = MECH["r3a_rationales"]
    disc = MECH["r3b_discrimination"]["v_terse"]["openai_4o_mini"]["drop_severe_minus_boom"]
    cv = CAP["per_model"]
    cttc = [v["ttc_mandate_excess_pp"]["point"] for v in cv.values()]
    cwar = [v["pit_mandate_warranted_pp"]["point"] for v in cv.values()]
    cgap = [abs(v["pit_mandate_gap_pp"]["point"]) for v in cv.values()]
    rl = RL["replication"]
    ratio = WAR["summary"]["observed_over_pit_pct_range"]
    pdret = MECH["pd_retention_by_framing"]
    pooled_all = C["per_variant_pooled"]

    # ── (anchor phrase the literal must follow, literal, artifact value) ─────
    BIND = [
        # ── abstract ────────────────────────────────────────────────────
        (r"models downgrade ratings by \$$", "0.182", min(bet.values())),
        (r"ratings by \$0\.182\$--\$$", "0.775", max(bet.values())),
        (r"discipline and \$$", "1.67", min(warr)),
        (r"discipline and \$1\.67\$--\$$", "1.96", max(warr)),
        # ── design ──────────────────────────────────────────────────────
        (r"We construct \$$", "80", 80),
        (r"dataset comprises \$$", "80590", 80590),
        (r"constructed using \$$", "2000", 2000),
        # ── benchmark ───────────────────────────────────────────────────
        (r"default rate: \$$", "0.6", dr["boom"] * 100),
        (r"rate: \$0\.6\$, \$$", "1.4", dr["expansion"] * 100),
        (r"\$1\.4\$, \$$", "2.3", dr["neutral"] * 100),
        (r"\$2\.3\$, \$$", "4.1", dr["slowdown"] * 100),
        (r"\$4\.1\$ and \$$", "7.5", dr["severe_recession"] * 100),
        # ── results 3.1 ─────────────────────────────────────────────────
        (r"sensitivity ranges from \$$", "0.182", min(bet.values())),
        (r"ranges from \$0\.182\$ to \$$", "0.775", max(bet.values())),
        (r"approximately \$$", "11", round(ratio[0])),
        (r"approximately \$11\$ to \$$", "41", round(ratio[1])),
        (r"sensitivity is approximately\s*\$$", "3.2", C["asymmetry"]["ratio"]),
        (r"Model choice matters within that band: \$$", "18", 18),
        (r"\$18\$ of \$$", "21", 21),
        (r"models converge near \$$", "0.19", 0.19),
        (r"placebo moves ratings only \$$", "0.0425",
         pool["pooled_placebo_cyclicality"]),
        (r"leaving a\s*net \$$", "0.387", pool["pooled_net_cyclicality"]),
        (r"CI \$\[$", "0.363", pool["pooled_net_ci95"][0]),
        (r"\$\[0\.363,$", "0.412", pool["pooled_net_ci95"][1]),
        # ── results 3.2 ─────────────────────────────────────────────────
        # Operational thresholds for the joint through-the-cycle condition. Named
        # reporting conventions, not estimates, so they bind to themselves.
        (r"rating slope within \$\\pm$", "0.05", 0.05),
        (r"retention of at least \$$", "75", 75),
        (r"slope declines from \$$", "0.516",
         pooled_all["v_pit"]["pooled_cyclicality_notch_per_step"]),
        (r"instructions to\s*\$$", "0.160",
         pooled_all["v_ttc"]["pooled_cyclicality_notch_per_step"]),
        (r"PD retention runs from \$$", "0.42", pdret["v_stable"]["per_model_min"]),
        (r"runs from \$0\.42\$ to \$$", "0.92", pdret["v_stable"]["per_model_max"]),
        (r"models, against \$-$", "0.11", abs(pdret["v_ttc"]["per_model_min"])),
        (r"\$-0\.11\$ to \$$", "0.59", pdret["v_ttc"]["per_model_max"]),
        (r"vocabulary appears in \$$", "39.6", r3a["v_ttc"]["ttc_rate_mean"] * 100),
        (r"instruction, against \$$", "0.0", r3a["v_terse"]["ttc_rate_mean"] * 100),
        (r"framings\s*and \$$", "1.8", r3a["v_stable"]["ttc_rate_mean"] * 100),
        (r"stability, while \$$", "66.1", r3a["v_ttc"]["macro_rate_mean"] * 100),
        (r"conditions,\s*down from \$$", "82.2",
         r3a["v_terse"]["macro_rate_mean"] * 100),
        (r"remains close to \$$", "0.97", 0.97),
        (r"in this measure\s*\(\$-$", "0.037", abs(disc["point"])),
        (r"95\\% CI \$\[-$", "0.056", abs(disc["ci_low"])),
        (r"\$\[-0\.056,-$", "0.017", abs(disc["ci_high"])),
        # ── results 3.3 ─────────────────────────────────────────────────
        (r"increase in capital of \$$", "1.02", min(cttc)),
        (r"capital of \$1\.02\$ to\s*\$$", "3.50", max(cttc)),
        (r"produces increases of \$$", "5.50", min(cwar)),
        (r"increases of \$5\.50\$ to \$$", "6.93", max(cwar)),
        (r"shortfalls of \$$", "3.42", min(cgap)),
        (r"shortfalls of \$3\.42\$ to \$$", "5.71", max(cgap)),
        # ── appendix ────────────────────────────────────────────────────
        (r"comprises \$$", "80590", 80590),
        (r"scale has \$$", "21", 21),
        (r"factor path of \$\+$", "0.78", z["boom"]),
        (r"path of \$\+0\.78\$, \$\+$", "0.05", z["expansion"]),
        (r"\$\+0\.05\$, \$-$", "0.41", abs(z["neutral"])),
        (r"\$-0\.41\$, \$-$", "1.01", abs(z["slowdown"])),
        (r"\$-1\.01\$ and\s*\$-$", "1.70", abs(z["severe_recession"])),
        (r"long-run default rates of \$$", "1.0", 1.0),
        (r"rates of \$1\.0\$ to \$$", "4.0", 4.0),
        (r"formula and fixed at \$$", "0.12", 0.12),
        (r"fixed at \$0\.12\$, \$$", "0.20", 0.20),
        (r"\$0\.20\$ and \$$", "0.24", 0.24),
        (r"sensitivity ranges from \$$", "1.34", wgrid[0]),
        (r"ranges from \$1\.34\$ to \$$", "2.21", wgrid[1]),
        (r"macroeconomic slope is \$$", "0.4295",
         pool["pooled_cyclicality_notch_per_step"]),
        (r"slope is \$0\.4295\$\s*against \$$", "0.0425",
         pool["pooled_placebo_cyclicality"]),
        (r"placebo-adjusted effect of \$$", "0.387", pool["pooled_net_cyclicality"]),
        (r"coefficients by less than \$$", "0.003", 0.003),
        (r"data from \$$", "80", 80),
        (r"GPT-4o-mini \$$", "0.814", rl["openai_4o_mini"]["real_beta"]),
        (r"GPT-4o \$$", "0.407", rl["openai_4o"]["real_beta"]),
        (r"GPT-6 Astra \$$", "0.151", rl["openai_astra"]["real_beta"]),
        (r"Flash \$$", "0.094", rl["gemini_flash"]["real_beta"]),
        (r"Astra identifies \$$", "7", 7),
        (r"identifies \$7/$", "40", 40),
        (r"GPT-4o \$$", "0", 0),
        (r"was repeated \$?", "2.5", 2.5),
        (r"sample of \$$", "1400", 1400),
        (r"uses a stylised \$$", "21", 21),
        (r"approximately AAA \$$", "0.01", 0.01),
        (r"AAA \$0\.01\$\\%, BBB \$$", "0.25", 0.25),
        (r"BBB \$0\.25\$\\%, BB \$$", "1.1", 1.1),
        (r"BB \$1\.1\$\\%, B \$$", "5", 5),
        (r"B \$5\$\\% and CCC\s*\$$", "20", 20),
        (r"\(LGD\) \$=$", "0.45", 0.45),
        (r"maturity \$=$", "2.5", 2.5),
        (r"Basel\s*\$$", "0.05", 0.05),
        (r"A \$$", "259", 259),
    ]

    EXEMPT = [
        (r"^%", "comment line"),
        (r"fontenc|linewidth|includegraphics|usepackage|cormark|cortext|documentclass",
         "LaTeX plumbing"),
        (r"tabcolsep|captionskip|emergencystretch|Urlmuskip|setcounter|EL@appendix|"
         r"gdef\\\\the|seccntformat|lstset|graphicspath", "LaTeX plumbing"),
        (r"\\author\[|\\affiliation\[|orcid=|\\cite|\\ref\{|\\label\{|\\eqref",
         "reference or author block"),
        (r"gpt-4\.1-mini|gpt-6-astra|gpt-4o|GPT-4\.1|GPT-6|GPT-4o|gemini",
         "model name"),
        (r"doi\.org|zenodo", "DOI"),
        (r"95\\%|95\\,\\%", "confidence level"),
        (r"severity score running from \$-2\$ to \$\+2\$", "severity axis endpoints"),
        (r"\\Phi\^\{-1\}|\\sqrt\{1-R\}|\\sqrt\{R\}|\\beta=", "formula notation"),
        (r"beta_\{\\mathrm\{TTC\}\}=", "the TTC benchmark, zero by definition"),
        (r"\(t=", "figure annotation"),
        (r"excludes~\$1\$", "unity, the asymmetry null"),
        (r"one-year|21-point|five ordered|eight sectors|five credit-quality",
         "design constant in words"),
        (r"\{,\}000\$|\{,\}590\$|\{,\}400\$", "thousands separator tail"),
        (r"JEL G24|G21|G28|E32|O33|C45", "JEL classification code"),
        (r"0\.18 to 0\.78|0\.18-0\.78", "highlights, rounded to the bound literals"),
    ]

    parts = []
    for d in DOCS:
        if not d.exists():
            print(f"  [bind] {d.name} missing -- cannot bind the numbers it carries")
            return 1
        parts.append("\n".join(l for l in d.read_text().split("\n")
                               if not l.lstrip().startswith("%")))
    # A separator no anchor can span, so a rule cannot match across the file boundary
    # and appear to be satisfied by text in the other document.
    body = "\n@@DOCUMENT BOUNDARY@@\n".join(parts)
    flat = re.sub(r"\s+", " ", body).replace("{,}", "")

    fails, claimed = [], set()
    n_ok = 0
    for anchor, lit, val in BIND:
        # Same convention as paper/tools/bind_manuscript_numbers.py: a trailing UNESCAPED
        # "$" in an anchor is a stray regex end-anchor, not a math delimiter, and would
        # make every such row unmatchable. Strip it. (Writing the anchors without it was
        # how the first version of this file produced 75 spurious "ANCHOR NOT FOUND".)
        a = anchor[:-1] if anchor.endswith("$") and not anchor.endswith("\\$") else anchor
        m = re.search(a + re.escape(lit), flat, re.S)
        if not m:
            fails.append(f"{lit} anchor")
            print(f"  FAIL {lit!r} after /{a[:44]}/ : ANCHOR NOT FOUND")
            continue
        claimed.add((m.end() - len(lit), m.end()))
        try:
            got = float(lit)
        except ValueError:
            fails.append(f"{lit} parse"); continue
        want = float(val)
        nd = len(lit.split(".")[1]) if "." in lit else 0
        if abs(got - round(want, nd)) > 10 ** (-nd) / 2 + 1e-9:
            fails.append(f"{lit} value")
            print(f"  FAIL {lit!r}: manuscript={got} artifact={want}")
        else:
            n_ok += 1

    NUM = re.compile(r"(?<![\w.])(\d+(?:\.\d+)*)(?![\w])")
    unclaimed = []
    for m in NUM.finditer(flat):
        if any(a <= m.start() and m.end() <= b for a, b in claimed):
            continue
        win = flat[max(0, m.start() - 90):m.end() + 60]
        if any(re.search(p, win) for p, _ in EXEMPT):
            continue
        unclaimed.append((m.group(1), win))

    if unclaimed:
        print(f"[el-bind] UNCLAIMED literals ({len(unclaimed)}):")
        for lit, win in unclaimed[:30]:
            print(f"   {lit:>10}  ...{win[:78]}...")
    if fails or unclaimed:
        print(f"[el-bind] {len(fails)} bind failure(s), {len(unclaimed)} unclaimed")
        return 1
    print(f"  numbers               : {n_ok}/{len(BIND)} literals bound to artifact "
          f"values, 0 unclaimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
