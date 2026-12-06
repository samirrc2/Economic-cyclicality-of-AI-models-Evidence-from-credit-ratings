"""Re-derive every cell of EL's tables from the frozen artifacts.

EL generates its own tables (EL/analysis/make_el_tables.py) because the EL manuscript
reports the warranted benchmark in its headline table and because the repository's the earlier submission
submission must not be disturbed to serve a different venue. That independence costs
something: EL's tables are no longer covered by paper/tools/verify_tables.py, which reads
paper/src/tables.

This restores the guarantee on EL's side, and restores it the same way the repository
does -- not by trusting the generator, but by parsing the emitted .tex and recomputing
each cell from the artifacts independently. A generator can read the wrong key, or print
at a precision that loses the value it claims to report; only an independent recompute
catches that.

  .venv/bin/python EL/tools/check_tables.py

Exit 0 = every cell matches; 1 = a mismatch; 2 = artifacts absent (not a pass).
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
ROOT = EL.parent
TBL = EL / "src" / "tables"

DISP = {"gemini_pro": "Gemini Pro", "openai_astra": "GPT-6 Astra",
        "gemini_flash": "Gemini Flash", "gemini_flash_lite": "Gemini Flash-Lite",
        "openai_4o": "GPT-4o", "openai_41_mini": "GPT-4.1-mini",
        "openai_4o_mini": "GPT-4o-mini"}
OFAT_ORDER = ["openai_4o_mini", "openai_4o", "gemini_flash", "openai_astra"]
FACTORS = ["gdp", "unemp", "spread", "deflt", "standards"]

state = {"ok": 0, "fails": []}


def chk(what, got, want, nd):
    if want is None:
        ok = got is None
    elif got is None:
        ok = False
    else:
        ok = abs(got - round(want, nd)) < 10 ** (-nd) / 2 + 1e-12
    if ok:
        state["ok"] += 1
    else:
        state["fails"].append(what)
        print(f"  FAIL {what}: table={got} artifact={want}")


def num(s):
    s = re.sub(r"\$|\^\{\\dagger\}|\\dagger|\{|\}", "", s).strip()
    s = s.replace(r"\textemdash", "").strip()
    return None if s in ("", "--") else float(s)


def rowmap(text, labels):
    out = {}
    for line in text.split("\n"):
        for lb in labels:
            if line.startswith(lb + " &"):
                out[lb] = [c.strip() for c in line.rstrip().rstrip("\\\\").split("&")]
    return out


def jload(rel, base=ROOT):
    p = base / rel
    return json.loads(p.read_text()) if p.exists() else None


def main() -> int:
    cpath = ROOT / "claims_revision.json"
    if not cpath.exists():
        cpath = ROOT / "claims.json"
    C = json.loads(cpath.read_text()) if cpath.exists() else None
    REV = jload("results/reviewer_revision.json")
    RL = jload("results/real_arm.json")
    OF = jload("results/ofat.json")
    EP = jload("results/epochs.json") or jload("results/seeds_epochs.json") or {}
    WAR = jload("results/warranted.json", EL)
    if any(x is None for x in (C, REV, RL, WAR)):
        print("[el-tables] artifacts not present in this copy -> not checkable here")
        return 2
    pm = C["per_model_variant"]
    pooled = C.get("per_variant_pooled", {})
    war = WAR["per_model"]

    # ── Table 1 ──────────────────────────────────────────────────────────────
    r1 = rowmap((TBL / "table1_per_model.tex").read_text(), list(DISP.values()))
    for m, d in DISP.items():
        c = r1.get(d)
        if not c:
            state["fails"].append(f"T1 row {d} missing"); print(f"  FAIL T1 row {d}"); continue
        t = pm[f"{m}|v_terse"]; tt = pm.get(f"{m}|v_ttc", {}); w = war[m]
        chk(f"T1 {d} beta", num(c[1].split(" [")[0]), t["cyclicality_notch_per_step"], 3)
        lo, hi = [num(x) for x in c[1].split("[")[1].rstrip("]").split(",")]
        chk(f"T1 {d} CI lo", lo, t["cyclicality_ci95"][0], 2)
        chk(f"T1 {d} CI hi", hi, t["cyclicality_ci95"][1], 2)
        chk(f"T1 {d} warranted", num(c[2]), w["warranted_beta_pit"]["point"], 3)
        chk(f"T1 {d} excess", num(c[3].split(" [")[0]), w["excess_beta_pit"]["point"], 3)
        elo, ehi = [num(x) for x in c[3].split("[")[1].rstrip("]").split(",")]
        chk(f"T1 {d} excess CI lo", elo, w["excess_beta_pit"]["ci_low"], 2)
        chk(f"T1 {d} excess CI hi", ehi, w["excess_beta_pit"]["ci_high"], 2)
        chk(f"T1 {d} resid", num(c[4].split(" [")[0]),
            tt.get("cyclicality_notch_per_step"), 3)
        chk(f"T1 {d} PD-ret", num(c[5]), tt.get("pd_retention_vs_terse"), 2)

    # ── Table 2 ──────────────────────────────────────────────────────────────
    LBL = {"Point-in-time": "v_pit", "Terse": "v_terse",
           "``Be stable''": "v_stable", "Through-the-cycle": "v_ttc"}
    t2 = (TBL / "table2_instruction_gradient.tex").read_text()
    r2 = rowmap(t2, list(LBL))
    for lb, key in LBL.items():
        c = r2.get(lb)
        p = pooled.get(key)
        if not c or not p:
            continue
        chk(f"T2 {key} beta", num(c[1]), p["pooled_cyclicality_notch_per_step"], 3)
        lo, hi = [num(x) for x in c[2].split("[")[1].rstrip("]").split(",")]
        chk(f"T2 {key} CI lo", lo, p["pooled_cyclicality_ci95"][0], 2)
        chk(f"T2 {key} CI hi", hi, p["pooled_cyclicality_ci95"][1], 2)

    # ── Table A.2: alternative estimators ───────────────────────────────────
    r3 = rowmap((TBL / "table3_robustness.tex").read_text(), list(DISP.values()))
    for m, d in DISP.items():
        c = r3.get(d)
        if not c:
            state["fails"].append(f"TA2 row {d} missing"); continue
        t = pm[f"{m}|v_terse"]; tt = pm.get(f"{m}|v_ttc", {})
        chk(f"TA2 {d} beta", num(c[1]), t["cyclicality_notch_per_step"], 3)
        chk(f"TA2 {d} net", num(c[2]), t.get("net_cyclicality_notch_per_step"), 3)
        chk(f"TA2 {d} expn terse", num(c[3]), t.get("expected_notch_cyclicality_per_step"), 3)
        chk(f"TA2 {d} expn ttc", num(c[4]), tt.get("expected_notch_cyclicality_per_step"), 3)
        chk(f"TA2 {d} probit", num(c[5]),
            (t.get("ordered_probit") or {}).get("notch_per_step"), 3)

    # ── Table A.3: macro factors ────────────────────────────────────────────
    f4 = TBL / "table4_macro_factors.tex"
    if f4.exists() and OF:
        r4 = rowmap(f4.read_text(), list(DISP.values()))
        for m in OFAT_ORDER:
            c = r4.get(DISP[m])
            o = OF["models"].get(m)
            if not c or not o:
                continue
            for i, f in enumerate(FACTORS, start=1):
                chk(f"TA3 {DISP[m]} {f}", num(c[i]), o["factors"][f]["slope"], 3)
            chk(f"TA3 {DISP[m]} sum/beta", num(c[6]),
                o["additivity_ratio_sum_over_joint"], 2)

    # ── Table A.4: secondary ────────────────────────────────────────────────
    r5 = rowmap((TBL / "table5_secondary.tex").read_text(), list(DISP.values()))
    hs = REV["half_slopes"]; repl = RL.get("replication", {}); epm = (EP.get("models") or {})
    for m, d in DISP.items():
        c = r5.get(d)
        if not c:
            state["fails"].append(f"TA4 row {d} missing"); continue
        t = pm[f"{m}|v_terse"]
        chk(f"TA4 {d} swing", num(c[1]), t["endpoint_swing_notches"], 2)
        chk(f"TA4 {d} D:U", num(c[2]), hs[m]["ratio_down_over_up"]["point"], 1)
        chk(f"TA4 {d} noise", num(c[3]), t.get("noise_floor_notch_sd"), 3)
        rb = repl.get(m)
        chk(f"TA4 {d} beta real", num(c[4]), rb["real_beta"] if rb else None, 3)
        em = epm.get(m)
        drift = (em["beta_september"] - em["beta_july"]) if em and "beta_july" in em else None
        chk(f"TA4 {d} drift", num(c[5]), drift, 3)

    # No blank cells anywhere: a gap must be an explicit em-dash.
    blanks = 0
    for f in sorted(TBL.glob("table*.tex")):
        for line in f.read_text().split("\n"):
            if "&" not in line or line.lstrip().startswith(("\\toprule", "\\midrule")):
                continue
            if any(cell.strip() == "" for cell in line.rstrip().rstrip("\\\\").split("&")):
                print(f"  FAIL blank cell in {f.name}: {line.strip()[:70]}")
                blanks += 1
    if blanks:
        state["fails"].append(f"{blanks} blank cell(s)")

    n = state["ok"]
    if state["fails"]:
        print(f"\n[el-tables] {len(state['fails'])} FAILURE(S); {n} cells matched")
        return 1
    print(f"  table cells           : {n} re-derived from the artifacts and matched, "
          f"0 blank cells")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
