"""R4: the capital consequence, rebuilt on a stated convention -> results/capital_v2.json.

The earlier review found the capital section unconvincing:

    "The interpretation of ... the regulatory capital implications is not sufficiently
     convincing."

Two things were wrong with it, and the sensitivity grid addressed neither.

1. THE CONVENTION WAS NEVER STATED. The paper pushes what is effectively a point-in-time
   rating straight into the IRB risk-weight formula, whose PD input is supposed to be a
   long-run average — a through-the-cycle quantity. Under the regulation's own intent a
   correctly-run IRB bank would NOT move its PD input one-for-one with the cycle, so the
   paper's calculation silently assumes the most capital-cyclical convention available
   and reports the result as the consequence.

2. IT PRICED THE WRONG SLOPE. The reported swing comes from the raw observed rating path.
   Once warranted.py supplies a benchmark, the policy-relevant quantity is the capital
   consequence of the GAP between what the model does and what the mandate requires —
   not of the total movement, most of which may be warranted.

This module reports capital under both mandates, for each model:

  PIT mandate  the rating should track the cycle. The warranted path is the ASRF path;
               the gap is observed minus warranted. Because every model is UNDER-responsive
               against this benchmark, the gap is a capital SHORTFALL in downturns — the
               model does not raise required capital as much as the systematic risk it was
               told about implies.

  TTC mandate  the rating should not move at all, so the warranted capital change is zero
               and the entire observed swing is excess — the original reading, now stated
               as a mandate-conditional claim rather than as the neutral default.

Direction is robust; magnitude is assumption-dependent, and the existing LGD / maturity /
mapping grid in reviewer_revision.py still applies to both columns.

  .venv/bin/python analysis/make_capital_claims.py [--draws 2000] [--seed 4242]
"""
from __future__ import annotations
import argparse, sys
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
import capital as CAP         # noqa: E402
import warranted as W         # noqa: E402

_ROOT = Path(__file__).resolve().parent.parent
_OUT = _ROOT / "results" / "capital_v2.json"
PRIMARY_VARIANT = "v_terse"


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _observed_swing(rt, mv, firm, lgd=0.45, M=2.5):
    """Capital at severe recession minus at boom, pp of exposure, on the firm's own
    observed rating path."""
    order = rt.macro_order()
    d = rt.notch.get(mv, {}).get(firm, {})
    a, b = d.get(order[0]), d.get(order[-1])
    if a is None or b is None:
        return None
    f = lambda n: 100.0 * CAP.irb_capital(W.notch_to_pd(n), lgd, M)
    return f(b) - f(a)


def _warranted_swing(rt, mv, firm, lgd=0.45, M=2.5, pdbar=None, R_agg=None):
    """The same swing on the ASRF-warranted path anchored at the firm's own neutral
    rating — what a correctly-calibrated PIT rater would have required."""
    base = W.firm_baseline_notch(rt, mv, firm)
    if base is None:
        return None
    kw = {}
    if pdbar is not None:
        kw["pdbar"] = pdbar
    if R_agg is not None:
        kw["R_agg"] = R_agg
    sev, path = W.warranted_curve(base, rt.macro_order(), rt.state_sev, **kw)
    if sev is None:
        return None
    f = lambda n: 100.0 * CAP.irb_capital(W.notch_to_pd(n), lgd, M)
    return f(path[-1]) - f(path[0])


def observed_mean(rt, mv, firms, **kw):
    return _mean([_observed_swing(rt, mv, f, **kw) for f in firms])


def warranted_mean(rt, mv, firms, **kw):
    return _mean([_warranted_swing(rt, mv, f, **kw) for f in firms])


def gap_mean(rt, mv, firms, lgd=0.45, M=2.5, pdbar=None, R_agg=None):
    """observed - warranted, differenced within firm. Negative = the model requires LESS
    additional capital in a downturn than the warranted path does: a shortfall."""
    out = []
    for f in firms:
        o = _observed_swing(rt, mv, f, lgd, M)
        w = _warranted_swing(rt, mv, f, lgd, M, pdbar, R_agg)
        if o is None or w is None:
            continue
        out.append(o - w)
    return _mean(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=4242)
    ap.add_argument("--allow-unfrozen", action="store_true")
    args = ap.parse_args()

    jobs = []
    for sub in ("full", "frontier"):
        try:
            rt = RA.load_rating_table(subgrid_filter=sub,
                                      allow_unfrozen=args.allow_unfrozen)
        except FileNotFoundError:
            continue
        for m in sorted({mv[0] for mv in rt.notch if mv[1] == PRIMARY_VARIANT}):
            jobs.append((sub, rt, m))
    if not jobs:
        print("[capital_v2] no frozen captures", file=sys.stderr)
        return 2

    per_model = {}
    for sub, rt, m in jobs:
        mv = (m, PRIMARY_VARIANT)
        firms = rt.firm_support(mv, kind="macro", table="notch")
        if len(firms) < 2:
            continue
        obs = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: observed_mean(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        war = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: warranted_mean(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        gap = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: gap_mean(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        # LGD / maturity sensitivity on both columns, so the mandate comparison is not
        # an artefact of one parameterisation.
        grid = []
        for lgd in (0.30, 0.45, 0.60):
            for M in (1.0, 2.5, 5.0):
                grid.append({
                    "lgd": lgd, "M": M,
                    "observed_pp": observed_mean(rt, mv, firms, lgd=lgd, M=M),
                    "warranted_pp": warranted_mean(rt, mv, firms, lgd=lgd, M=M),
                    "gap_pp": gap_mean(rt, mv, firms, lgd=lgd, M=M),
                })
        gaps = [g["gap_pp"] for g in grid if g["gap_pp"] is not None]
        per_model[m] = {
            "subgrid": sub,
            "n_firms": len(firms),
            # TTC mandate: warranted change is zero, so the observed swing IS the excess.
            "ttc_mandate_excess_pp": obs,
            # PIT mandate: the warranted path is the yardstick; the gap is the shortfall.
            "pit_mandate_warranted_pp": war,
            "pit_mandate_gap_pp": gap,
            "sensitivity_lgd_maturity": grid,
            "gap_range_pp": [min(gaps), max(gaps)] if gaps else None,
            "gap_sign_stable": (all(g < 0 for g in gaps) or all(g > 0 for g in gaps))
                               if gaps else None,
        }

    obs_pts = [v["ttc_mandate_excess_pp"]["point"] for v in per_model.values()
               if v["ttc_mandate_excess_pp"]["point"] is not None]
    gap_pts = [v["pit_mandate_gap_pp"]["point"] for v in per_model.values()
               if v["pit_mandate_gap_pp"]["point"] is not None]

    out = {
        "meta": {
            "estimand": "boom -> severe recession change in IRB capital requirement, "
                        "pp of exposure, under each mandate",
            "variant": PRIMARY_VARIANT,
            "draws": args.draws, "seed": args.seed,
            "baseline_lgd": 0.45, "baseline_M": 2.5,
            "convention_note": "The IRB PD input is a long-run average under the "
                               "regulation's intent. Feeding a point-in-time rating into "
                               "it is the most capital-cyclical convention available and "
                               "is reported as such, not as the neutral default.",
            "caveat": "Stylised proxy for the economic logic, not the regulatory "
                      "framework in full (no SME or firm-size adjustment, no scaling "
                      "factor). Direction robust, magnitude assumption-dependent.",
        },
        "per_model": per_model,
        "summary": {
            "n_models": len(per_model),
            "ttc_mandate_excess_range_pp": [min(obs_pts), max(obs_pts)] if obs_pts else None,
            "pit_mandate_gap_range_pp": [min(gap_pts), max(gap_pts)] if gap_pts else None,
            "all_shortfall_vs_pit": all(g < 0 for g in gap_pts) if gap_pts else None,
        },
    }
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    CAN.write_claims(_OUT, out)

    print(f"[capital_v2] {len(per_model)} models -> {_OUT.relative_to(_ROOT)}")
    print(f"{'model':20}{'TTC excess pp':>16}{'PIT warranted pp':>19}{'PIT gap pp':>14}")
    for m, v in sorted(per_model.items(),
                       key=lambda kv: kv[1]["ttc_mandate_excess_pp"]["point"] or 0):
        g = lambda c: f"{c['point']:.2f}" if c["point"] is not None else "--"
        print(f"{m:20}{g(v['ttc_mandate_excess_pp']):>16}"
              f"{g(v['pit_mandate_warranted_pp']):>19}{g(v['pit_mandate_gap_pp']):>14}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
