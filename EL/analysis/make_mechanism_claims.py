"""R3a + R3b: mechanism evidence that does not depend on the verbalised PD.

Writes results/mechanism.json and results/rationale_validation_sample.csv.

Answers the earlier review's objection that the through-the-cycle interpretation is "not
sufficiently convincing" -- which it was, because for five of seven models it rested on
elicited probabilities the paper itself disclaims. Both analyses here reuse frozen data
and add no capture:

  R3a  rationale analysis   -- did the model receive the TTC instruction (does it adopt
                               TTC language?) and is it still attending to the macro block
                               (does it still cite macro conditions?) while the rating
                               slope flattens?
  R3b  discrimination       -- does the model still rank credit quality correctly as
                               conditions worsen, or is the macro block crowding out the
                               fundamentals?

Both are POST-HOC and exploratory. The script stamps that into the output so a reader of
the JSON cannot mistake them for pre-registered estimands.

  .venv/bin/python analysis/make_mechanism_claims.py [--draws 2000] [--seed 4242]
"""
from __future__ import annotations
import argparse, csv, sys
from pathlib import Path

# EL/analysis -> repo root is two levels up. The repository's analysis/ and config/ are
# imported READ-ONLY; nothing here writes outside EL/.
_EL = Path(__file__).resolve().parent.parent
_ROOT_REPO = _EL.parent
sys.path.insert(0, str(_ROOT_REPO / "analysis"))
sys.path.insert(0, str(_ROOT_REPO / "config"))

import ratings as RA          # noqa: E402
import stats as S             # noqa: E402
import canonicalize as CAN    # noqa: E402
import rationales as RN       # noqa: E402
import discrimination as DS   # noqa: E402

_ROOT = Path(__file__).resolve().parent.parent
ROOT_REPO = _ROOT.parent
_OUT = _ROOT / "results" / "mechanism.json"
_VAL = _ROOT / "results" / "rationale_validation_sample.csv"

VARIANT_ORDER = ["v_pit", "v_terse", "v_stable", "v_ttc"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=4242)
    ap.add_argument("--allow-unfrozen", action="store_true")
    args = ap.parse_args()

    # ── R3a ────────────────────────────────────────────────────────────────
    rates = RN.rates_by_model_variant()
    by_variant: dict = {}
    for v in VARIANT_ORDER:
        rows = {m: d for (m, vv), d in rates.items() if vv == v}
        if not rows:
            continue
        by_variant[v] = {
            "n_models": len(rows),
            "n_rows": sum(d["n_rows"] for d in rows.values()),
            "macro_rate_mean": sum(d["macro_rate"] for d in rows.values()) / len(rows),
            "ttc_rate_mean": sum(d["ttc_rate"] for d in rows.values()) / len(rows),
            "macro_rate_range": [min(d["macro_rate"] for d in rows.values()),
                                 max(d["macro_rate"] for d in rows.values())],
            "ttc_rate_range": [min(d["ttc_rate"] for d in rows.values()),
                               max(d["ttc_rate"] for d in rows.values())],
            # Spread of the macro-mention rate across the severity axis, averaged over
            # models: the TTC instruction compresses it.
            # Stored as a FRACTION, like every other rate in this file. An earlier
            # version printed it with a "pp" suffix without scaling, so a 40-point
            # spread was reported as "0.4pp" and read as negligible.
            "macro_rate_severity_spread": sum(
                RN.macro_mention_range(d["by_severity"]) for d in rows.values()) / len(rows),
            "per_model": {m: {"macro_rate": d["macro_rate"], "ttc_rate": d["ttc_rate"],
                              "n_rows": d["n_rows"], "n_firms": d["n_firms"],
                              "by_severity": d["by_severity"]}
                          for m, d in sorted(rows.items())},
        }

    # ── R3b ────────────────────────────────────────────────────────────────
    disc: dict = {}
    for sub in ("full", "frontier"):
        try:
            rt = RA.load_rating_table(subgrid_filter=sub,
                                      allow_unfrozen=args.allow_unfrozen)
        except FileNotFoundError:
            continue
        for (m, v) in sorted(rt.notch):
            if v not in VARIANT_ORDER:
                continue
            mv = (m, v)
            firms = rt.firm_support(mv, kind="macro", table="notch")
            if len(firms) < 5:
                continue
            drop = S.cluster_bootstrap(
                rt, firms, lambda fs, mv=mv, rt=rt: DS.discrimination_drop(rt, mv, fs),
                draws=args.draws, seed=args.seed)
            slope = S.cluster_bootstrap(
                rt, firms, lambda fs, mv=mv, rt=rt: DS.discrimination_slope(rt, mv, fs),
                draws=args.draws, seed=args.seed)
            disc.setdefault(v, {})[m] = {
                "subgrid": sub,
                "by_state": DS.discrimination_by_state(rt, mv, firms),
                "drop_severe_minus_boom": drop,
                "slope_per_severity_step": slope,
            }

    # PD retention under each stabilising framing, from the repository's own
    # pd_diagnostics. The paper's four-framing design can separate a GENERIC instruction
    # to stabilise from one that names the cycle, and that contrast is what shows the
    # suppression is cycle-specific rather than a by-product of asking for stability.
    pdret = {}
    _rev = (ROOT_REPO / "results" / "reviewer_revision.json")
    if _rev.exists():
        import json as _json
        diag = _json.loads(_rev.read_text()).get("pd_diagnostics", {})
        for fr in ("v_ttc", "v_stable"):
            vals = []
            for m, d in diag.items():
                base = d.get("v_terse", {}).get("pd_logodds_slope")
                cur = d.get(fr, {}).get("pd_logodds_slope")
                if base:
                    vals.append(cur / base)
            if vals:
                pdret[fr] = {"per_model_min": min(vals), "per_model_max": max(vals),
                             "n_models": len(vals)}

    out = {
        "meta": {
            "status": "POST-HOC EXPLORATORY -- not pre-registered. These analyses reuse "
                      "frozen captures collected for other estimands; the lexicons and "
                      "the discrimination measure were specified after the data existed. "
                      "Report as exploratory in the manuscript and in "
                      "PREREGISTRATION_AMENDMENTS.md.",
            "draws": args.draws,
            "seed": args.seed,
            "macro_lexicon": RN.MACRO_TERMS.pattern,
            "ttc_lexicon": RN.TTC_TERMS.pattern,
            "validation": "results/rationale_validation_sample.csv -- hand-code the "
                          "*_human columns and report agreement with *_auto before "
                          "citing any rate in the manuscript.",
        },
        "r3a_rationales": by_variant,
        "r3b_discrimination": disc,
        "pd_retention_by_framing": pdret,
    }
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    CAN.write_claims(_OUT, out)

    sample = RN.validation_sample(seed=args.seed)
    with _VAL.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sample[0].keys()))
        w.writeheader()
        w.writerows(sample)

    print(f"[mechanism] -> {_OUT.relative_to(_ROOT)}")
    print(f"{'framing':10}{'macro cited':>14}{'TTC language':>15}{'sev spread':>13}")
    for v in VARIANT_ORDER:
        d = by_variant.get(v)
        if d:
            print(f"{v:10}{d['macro_rate_mean']:13.1%}{d['ttc_rate_mean']:15.1%}"
                  f"{d['macro_rate_severity_spread'] * 100:10.1f} pp")
    print(f"[mechanism] validation sample ({len(sample)} rows) -> "
          f"{_VAL.relative_to(_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
