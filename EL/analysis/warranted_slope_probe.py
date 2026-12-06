"""Feasibility probe: how much SHOULD an identical firm be downgraded across the macro axis?

Written in response to the earlier review, whose central substantive objection was that
"the analysis does not clearly distinguish legitimate macroeconomic sensitivity from
excessive rating procyclicality."

The paper's identification holds firm fundamentals byte-identical and treats any rating
movement as procyclicality "by construction". That establishes ATTRIBUTION -- the movement
is caused by the macro block and not by credit fundamentals -- but not ILLEGITIMACY. An
identical balance sheet genuinely carries a higher one-year default probability in a
recession, which is exactly what a point-in-time (PIT) rating is supposed to track. Without
a benchmark for warranted movement, the measured slope conflates the two.

This probe builds that benchmark out of the instrument itself, with no new data. Each of
the five macro blocks states an economy-wide trailing-12-month corporate default rate
(0.6 / 1.4 / 2.3 / 4.1 / 7.5 per cent; see paper/src/appendix_prompts.tex). Under the Basel
ASRF model -- the same framework the paper already uses for the capital calculation -- a
stated aggregate default rate implies a value of the systematic factor Z:

    DR_s = Phi[ (Phi^-1(PDbar) - sqrt(R) Z_s) / sqrt(1-R) ]

Inverting for Z_s and pushing a single firm's through-the-cycle PD through the same
conditional-PD formula gives the PIT-warranted PD in each state. Mapping that back onto the
paper's stylised 21-notch ladder gives a warranted notch path, and its slope on severity is
the warranted beta -- the yardstick the paper currently lacks.

    .venv/bin/python paper/reviews/warranted_slope_probe.py

WHAT THIS IS NOT
----------------
These numbers are a FEASIBILITY ESTIMATE, not a result, and must not be quoted in the
manuscript. The ladder anchors are the paper's own stylised ones, the long-run average PD
is a free parameter varied below, and there is no bootstrap. A publication-grade version
belongs in analysis/, calibrated against published agency default and transition studies,
and carrying the same firm-clustered intervals as every other estimand. The probe exists to
answer one question before any writing starts: is the warranted slope small enough that the
paper's headline survives?

WHAT IT FOUND
-------------
No. Across every calibration tried, warranted beta runs roughly 0.8 to 2.2 notches per
severity step. Observed model slopes run 0.182 to 0.775. Against a PIT benchmark the models
are UNDER-responsive, not excessively procyclical. The "procyclicality" reading survives
only against a through-the-cycle benchmark, where warranted beta is zero by definition --
which is the right benchmark for a rating agency, but it has to be argued rather than
assumed. See paper/reviews/REVISION_PLAN.md, item R1.
"""
from __future__ import annotations
import numpy as np
from scipy.stats import norm

# Economy-wide default rate stated in each macro block, boom -> severe recession.
STATED_DR = np.array([0.006, 0.014, 0.023, 0.041, 0.075])
SEVERITY = np.array([-2, -1, 0, 1, 2])

# The paper's stylised ladder: notch index (0 = AAA) -> one-year PD.
LADDER = {0: 0.0001, 7: 0.0025, 10: 0.011, 13: 0.05, 16: 0.20}

TIERS = {"AA": 0.0005, "BBB": 0.0025, "BB": 0.011, "B": 0.05}

OBSERVED = (0.182, 0.775)   # Gemini Pro .. GPT-4o-mini, terse framing (claims.json)


def basel_R(pd: float | np.ndarray) -> float | np.ndarray:
    """BCBS CRE31 corporate asset correlation."""
    w = (1 - np.exp(-50 * pd)) / (1 - np.exp(-50.0))
    return 0.12 * w + 0.24 * (1 - w)


def notch_of(pd: np.ndarray) -> np.ndarray:
    idx = np.array(sorted(LADDER))
    return np.interp(np.log(pd), np.log(np.array([LADDER[i] for i in idx])), idx)


def warranted_beta(pd_firm: float, Z: np.ndarray, R_firm: float) -> float:
    pd_state = norm.cdf((norm.ppf(pd_firm) - np.sqrt(R_firm) * Z) / np.sqrt(1 - R_firm))
    return float(np.polyfit(SEVERITY, notch_of(pd_state), 1)[0])


def main() -> int:
    print(__doc__.split("WHAT THIS IS NOT")[0].strip()[:0] or "", end="")
    print("Warranted PIT slope, notches per severity step\n")
    print(f"{'long-run PD':>12} {'R':>7} {'corr. model':>12} | " +
          "  ".join(f"{t:>5}" for t in TIERS))
    lo = hi = None
    for pdbar in (0.010, 0.015, 0.023, 0.040):
        for mode in ("basel", "flat 0.20"):
            R_agg = basel_R(pdbar) if mode == "basel" else 0.20
            Z = (norm.ppf(pdbar) - np.sqrt(1 - R_agg) * norm.ppf(STATED_DR)) / np.sqrt(R_agg)
            betas = [warranted_beta(p, Z, basel_R(p) if mode == "basel" else 0.20)
                     for p in TIERS.values()]
            lo = min(betas) if lo is None else min(lo, *betas)
            hi = max(betas) if hi is None else max(hi, *betas)
            print(f"{pdbar:12.1%} {R_agg:7.3f} {mode:>12} | " +
                  "  ".join(f"{b:5.2f}" for b in betas))

    print(f"\nwarranted beta across all calibrations : {lo:.2f} to {hi:.2f}")
    print(f"observed model beta (terse framing)    : {OBSERVED[0]:.3f} to {OBSERVED[1]:.3f}")
    print(f"stated aggregate default rate swing    : "
          f"{STATED_DR[0]:.1%} -> {STATED_DR[-1]:.1%} = {STATED_DR[-1]/STATED_DR[0]:.1f}x")
    print("\nEvery model sits at or below the bottom of the warranted range. Against a")
    print("point-in-time benchmark the finding is under-reaction, not procyclicality.")
    print("Feasibility estimate only -- do not quote. See REVISION_PLAN.md item R1.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
