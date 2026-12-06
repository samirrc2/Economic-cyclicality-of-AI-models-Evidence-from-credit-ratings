"""R1: observed vs warranted vs excess procyclicality -> results/warranted.json.

Answers the earlier review's central substantive objection, that the paper "does not
clearly distinguish legitimate macroeconomic sensitivity from excessive rating
procyclicality". warranted.py supplies the benchmark; this applies it per model and
attaches the same firm-clustered, tier-stratified bootstrap every other estimand uses.

For each model, under the terse framing, it reports:

  observed   beta  -- notches of downgrade per +1 severity step (the paper's estimand)
  warranted  beta  -- what a correctly-calibrated point-in-time rater would produce for
                      the SAME firms, from the default rates the prompt itself states
  excess     beta  -- observed - warranted, differenced WITHIN firm so the bootstrap
                      carries through unchanged

and the same under the through-the-cycle mandate, where warranted is 0 by definition and
excess is therefore just the observed slope.

  .venv/bin/python analysis/make_warranted_claims.py [--draws 2000] [--seed 4242]

Exit 0 on success. Writes results/warranted.json through canonicalize so the output is
byte-stable across platforms, like every other artifact.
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

import ratings as RA        # noqa: E402
import cyclicality as CY    # noqa: E402
import stats as S           # noqa: E402
import canonicalize as CAN  # noqa: E402
import warranted as W       # noqa: E402

_ROOT = Path(__file__).resolve().parent.parent
_OUT = _ROOT / "results" / "warranted.json"

PRIMARY_VARIANT = "v_terse"


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def observed_beta(rt, mv, firms):
    return CY.cyclicality_notch(rt, mv, firms, kind="macro", table="notch")


def warranted_mean(rt, mv, firms, pdbar=None, R_agg=None):
    kw = {} if pdbar is None else {"pdbar": pdbar}
    if R_agg is not None:
        kw["R_agg"] = R_agg
    return _mean([W.firm_warranted_beta(rt, mv, f, **kw) for f in firms])


def excess_mean(rt, mv, firms, pdbar=None, R_agg=None):
    """observed - warranted, differenced within firm then averaged. Differencing inside
    the firm (rather than subtracting two model-level means) is what lets the clustered
    bootstrap price the covariance between the two slopes correctly."""
    kw = {} if pdbar is None else {"pdbar": pdbar}
    if R_agg is not None:
        kw["R_agg"] = R_agg
    out = []
    for f in firms:
        obs = CY._firm_slope(rt, mv, f, "macro", "notch")
        war = W.firm_warranted_beta(rt, mv, f, **kw)
        if obs is None or war is None:
            continue
        # _firm_slope returns the RAW slope of notch on severity; the paper's beta is its
        # negation (downgrade positive). Negate before differencing, not after.
        out.append((-obs) - war)
    return _mean(out) if out else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=4242)
    ap.add_argument("--allow-unfrozen", action="store_true")
    args = ap.parse_args()

    # The five original models live in the `full` subgrid and the two frontier arms in
    # `frontier`, exactly as make_revision_claims.py merges them for the revised tables.
    # Loading per-subgrid also keeps the analysis wall intact: the one unfrozen capture
    # (runs_real_openai_astra_v_ttc.csv, which feeds no reported result) sits in `real`
    # and is never read here.
    # The five original models live in the `full` subgrid and the two frontier arms in
    # `frontier`, exactly as make_revision_claims.py merges them for the revised tables.
    # Loading per-subgrid also keeps the analysis wall intact: the one unfrozen capture
    # (runs_real_openai_astra_v_ttc.csv, which feeds no reported result) sits in `real`
    # and is never read here.
    jobs = []
    for sub in ("full", "frontier"):
        try:
            rt = RA.load_rating_table(subgrid_filter=sub,
                                      allow_unfrozen=args.allow_unfrozen)
        except FileNotFoundError:
            print(f"[warranted] subgrid {sub} absent, skipping", file=sys.stderr)
            continue
        for m in sorted({mv[0] for mv in rt.notch if mv[1] == PRIMARY_VARIANT}):
            jobs.append((sub, rt, m))
    if not jobs:
        print("[warranted] no frozen captures found", file=sys.stderr)
        return 2
    CY.clear_cache()

    per_model = {}
    for sub, rt, m in jobs:
        mv = (m, PRIMARY_VARIANT)
        firms = rt.firm_support(mv, kind="macro", table="notch")
        if len(firms) < 2:
            continue
        obs = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: observed_beta(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        war = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: warranted_mean(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        exc = S.cluster_bootstrap(rt, firms, lambda fs, mv=mv, rt=rt: excess_mean(rt, mv, fs),
                                  draws=args.draws, seed=args.seed)
        # Sensitivity of the WARRANTED side to the two calibration assumptions. The
        # observed side does not move, so the excess range is read straight off this.
        grid = []
        for pdbar in (0.010, 0.015, 0.023, 0.040):
            for R_agg in (None, 0.12, 0.20, 0.24):
                w = warranted_mean(rt, mv, firms, pdbar=pdbar, R_agg=R_agg)
                e = excess_mean(rt, mv, firms, pdbar=pdbar, R_agg=R_agg)
                if w is None:
                    continue
                grid.append({"pdbar": pdbar, "R_agg": "basel" if R_agg is None else R_agg,
                             "warranted": w, "excess": e})
        wl = [g["warranted"] for g in grid]
        el = [g["excess"] for g in grid if g["excess"] is not None]
        per_model[m] = {
            "subgrid": sub,
            "n_firms": len(firms),
            "observed_beta": obs,
            "warranted_beta_pit": war,
            "excess_beta_pit": exc,
            # Under a through-the-cycle mandate the warranted slope is zero by
            # definition, so the excess IS the observed slope. Reported explicitly so
            # the paper states the mandate instead of assuming it.
            "warranted_beta_ttc": 0.0,
            "excess_beta_ttc": obs,
            "sensitivity": grid,
            "warranted_range": [min(wl), max(wl)] if wl else None,
            "excess_range": [min(el), max(el)] if el else None,
            "under_responsive_vs_pit": (exc["point"] is not None and exc["point"] < 0),
            # Observed sensitivity as a PERCENTAGE of the point-in-time benchmark. The
            # manuscript quotes this range, and quoting it as a fraction in prose ("a
            # fifth to a third") was wrong -- the true span is 10.9% to 41.1%.
            "observed_over_pit_pct": (
                100.0 * obs["point"] / war["point"]
                if obs["point"] is not None and war["point"] else None),
        }

    obs_pts = [v["observed_beta"]["point"] for v in per_model.values()
               if v["observed_beta"]["point"] is not None]
    war_all = [b for v in per_model.values() for b in (v["warranted_range"] or [])]
    n_under = sum(1 for v in per_model.values() if v["under_responsive_vs_pit"])

    out = {
        "meta": {
            "estimand": "observed vs warranted vs excess procyclicality, terse framing",
            "variant": PRIMARY_VARIANT,
            "draws": args.draws,
            "seed": args.seed,
            "benchmark": "Basel ASRF single-factor, calibrated to the economy-wide "
                         "default rate stated in each macro block",
            "stated_default_rates": W.STATED_DEFAULT_RATE,
            "pdbar_default": W.PDBAR_DEFAULT,
            "systematic_factor_path": W.factor_path(),
            "caveat": "PDbar and the asset correlation are assumptions, not measurements; "
                      "the sensitivity grid is the reportable object, not a point estimate.",
        },
        "per_model": per_model,
        "summary": {
            "n_models": len(per_model),
            "observed_beta_range": [min(obs_pts), max(obs_pts)] if obs_pts else None,
            "warranted_beta_range": [min(war_all), max(war_all)] if war_all else None,
            "n_models_under_responsive_vs_pit": n_under,
            "observed_over_pit_pct_range": (
                [min(v["observed_over_pit_pct"] for v in per_model.values()),
                 max(v["observed_over_pit_pct"] for v in per_model.values())]
                if per_model and all(v["observed_over_pit_pct"] is not None
                                     for v in per_model.values()) else None),
            "all_under_responsive_vs_pit": n_under == len(per_model) and len(per_model) > 0,
        },
    }

    _OUT.parent.mkdir(parents=True, exist_ok=True)
    CAN.write_claims(_OUT, out)
    print(f"[warranted] {len(per_model)} models -> {_OUT.relative_to(_ROOT)}")
    s = out["summary"]
    print(f"  observed beta range  : {s['observed_beta_range'][0]:.3f} .. "
          f"{s['observed_beta_range'][1]:.3f}")
    print(f"  warranted beta range : {s['warranted_beta_range'][0]:.3f} .. "
          f"{s['warranted_beta_range'][1]:.3f}")
    print(f"  under-responsive vs PIT: {n_under}/{len(per_model)} models")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
