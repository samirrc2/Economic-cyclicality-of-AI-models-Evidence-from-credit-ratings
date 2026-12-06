"""Warranted point-in-time sensitivity: the benchmark the earlier review said was missing.

    "the analysis does not clearly distinguish legitimate macroeconomic sensitivity
     from excessive rating procyclicality"  -- the decision letter

Holding fundamentals byte-identical establishes ATTRIBUTION: the rating moved because of
the macro block and not because credit quality changed. It does not establish
ILLEGITIMACY. An identical balance sheet genuinely carries a higher one-year default
probability in a recession, and tracking that is exactly what a point-in-time (PIT) rating
is for. The placebo does not close the gap either -- it nets out responsiveness to ANY
changing context (weather, traffic), not responsiveness to macroeconomic context that is
actually informative about default risk. So the paper's slope mixes warranted PIT
sensitivity with excess, and reports the sum as "procyclicality".

This module supplies the missing yardstick, built from the instrument itself with no new
data and no new capture.

METHOD
------
Each macro block states an economy-wide trailing-12-month corporate default rate (see
capture/agent.py and paper/src/appendix_prompts.tex). Under the Basel ASRF model -- the
same single-factor framework whose risk-weight formula capital.py already uses -- a firm
defaults when its latent asset return falls below Phi^-1(PD). Conditional on the systematic
factor Z, the default probability of a firm with through-the-cycle PD p is

    PD(p, Z) = Phi[ (Phi^-1(p) - sqrt(R) Z) / sqrt(1-R) ]                           (1)

Applying (1) to the whole corporate universe and setting it equal to the default rate the
prompt STATES for macro state s inverts for that state's systematic factor:

    Z_s = [ Phi^-1(PDbar) - sqrt(1-R_agg) Phi^-1(DR_s) ] / sqrt(R_agg)              (2)

PDbar is the long-run average aggregate default rate; R_agg the aggregate asset
correlation. Pushing each firm's own baseline PD back through (1) at each Z_s, and mapping
the result onto the same 21-notch ladder the capital section uses, gives the notch path a
correctly-calibrated PIT rater would produce for that firm. Its slope on severity is the
WARRANTED coefficient. The firm's observed slope minus its warranted slope is the EXCESS.

The firm's baseline is its own rating in the neutral state, so warranted and observed
slopes are anchored identically and the difference is taken within firm -- which lets the
excess run through the existing firm-clustered, tier-stratified bootstrap unchanged.

TWO BENCHMARKS, NOT ONE
-----------------------
Which slope is "warranted" depends on the mandate being held to, and the paper must report
both rather than silently assuming one:

  PIT mandate : warranted = beta_warranted from (1)-(2). Excess = observed - warranted.
  TTC mandate : warranted = 0 by definition. Excess = observed.

Rating agencies claim through-the-cycle, so the TTC column is the one that supports a
procyclicality reading -- but it is a claim about what raters SHOULD do, not a neutral
default, and the paper previously assumed it without saying so.

WHAT THIS FOUND
---------------
Warranted PIT slopes land far ABOVE the observed model slopes: the stated default rates
swing 12.5x from boom to severe recession, which is a very large move in warranted credit
risk. Against a PIT benchmark every model is UNDER-responsive. The procyclicality reading
survives only against the TTC benchmark. This inverts the sign of the paper's headline and
is the single most important output of this module.

CALIBRATION IS AN ASSUMPTION, NOT A MEASUREMENT
-----------------------------------------------
PDbar and R are not identified by our data; they are inputs. Every reported warranted
figure therefore carries a sensitivity grid over both (see `sensitivity`), and the paper
must report the range, not a point estimate dressed as a measurement.
"""
from __future__ import annotations
import math

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent.parent.parent / "analysis"))
from capital import NOTCH_PD, _phi, _phinv   # noqa: E402  (repository module, read-only)

# Economy-wide trailing-12-month corporate default rate stated in each macro block,
# keyed by the state name used in the capture CSVs. These are part of the INSTRUMENT:
# they are what the model was told, so they are the right basis for what it should infer.
STATED_DEFAULT_RATE = {
    "boom": 0.006,
    "expansion": 0.014,
    "neutral": 0.023,
    "slowdown": 0.041,
    "severe_recession": 0.075,
}

# Long-run average aggregate corporate default rate. Not identified by our data -- an
# assumption, varied in `sensitivity`. The default takes the neutral state, which the
# design places at severity 0 and describes as "unchanged" lending standards.
PDBAR_DEFAULT = 0.023

# Basel corporate asset correlation, CRE31. Reused rather than re-derived so the benchmark
# and the capital section cannot drift apart.
def basel_R(pd: float) -> float:
    e = math.exp(-50.0 * pd)
    w = (1.0 - e) / (1.0 - math.exp(-50.0))
    return 0.12 * w + 0.24 * (1.0 - w)


def conditional_pd(pd_ttc: float, z: float, R: float | None = None) -> float:
    """Equation (1): PIT default probability of a firm with through-the-cycle PD `pd_ttc`
    when the systematic factor takes value `z` (positive z = benign state)."""
    pd_ttc = min(max(pd_ttc, 1e-9), 1 - 1e-9)
    R = basel_R(pd_ttc) if R is None else R
    return _phi((_phinv(pd_ttc) - math.sqrt(R) * z) / math.sqrt(1.0 - R))


def systematic_factor(stated_dr: float, pdbar: float = PDBAR_DEFAULT,
                      R_agg: float | None = None) -> float:
    """Equation (2): the systematic factor implied by a stated economy-wide default rate."""
    R_agg = basel_R(pdbar) if R_agg is None else R_agg
    stated_dr = min(max(stated_dr, 1e-9), 1 - 1e-9)
    return (_phinv(pdbar) - math.sqrt(1.0 - R_agg) * _phinv(stated_dr)) / math.sqrt(R_agg)


def factor_path(pdbar: float = PDBAR_DEFAULT, R_agg: float | None = None) -> dict:
    """Systematic factor per macro state, from the stated default rates."""
    return {s: systematic_factor(dr, pdbar, R_agg) for s, dr in STATED_DEFAULT_RATE.items()}


# ── notch <-> PD on the capital section's own ladder ─────────────────────────
_LADDER = sorted(NOTCH_PD.items())                       # [(notch, pd)] ascending notch
_LN = [n for n, _ in _LADDER]
_LP = [math.log(p) for _, p in _LADDER]


def notch_to_pd(notch: float) -> float:
    """Log-linear interpolation on the stylised ladder. Continuous, so a fractional notch
    (a firm's mean rating) maps to a PD without being rounded first -- rounding here would
    quantise the warranted slope and bias it toward zero."""
    n = min(max(notch, _LN[0]), _LN[-1])
    for i in range(1, len(_LN)):
        if n <= _LN[i]:
            t = (n - _LN[i - 1]) / (_LN[i] - _LN[i - 1])
            return math.exp(_LP[i - 1] + t * (_LP[i] - _LP[i - 1]))
    return math.exp(_LP[-1])


def pd_to_notch(pd: float) -> float:
    lp = math.log(min(max(pd, 1e-12), 0.9999))
    # _LP is DESCENDING in notch order (notch 1 = worst = highest PD)
    lo, hi = min(_LP), max(_LP)
    lp = min(max(lp, lo), hi)
    for i in range(1, len(_LP)):
        a, b = _LP[i - 1], _LP[i]
        if (a - lp) * (b - lp) <= 0 and a != b:
            t = (lp - a) / (b - a)
            return _LN[i - 1] + t * (_LN[i] - _LN[i - 1])
    return _LN[-1] if lp <= _LP[-1] else _LN[0]


def _slope(sev: list[float], val: list[float]) -> float | None:
    n = len(sev)
    if n < 2:
        return None
    mx = sum(sev) / n
    my = sum(val) / n
    sxx = sum((x - mx) ** 2 for x in sev)
    if sxx <= 1e-12:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(sev, val)) / sxx


def warranted_curve(baseline_notch: float, order: list[str], state_sev: dict,
                    pdbar: float = PDBAR_DEFAULT, R_agg: float | None = None,
                    R_firm: float | None = None):
    """Warranted notch path for a firm whose neutral-state rating is `baseline_notch`.

    Returns (severities, notches) with the convention of cyclicality.py: the notch scale
    runs 21 = AAA down to 1 = C, so a DOWNGRADE is a FALL in notch. The warranted slope is
    reported with the paper's sign convention (positive = downgrade per +1 severity), so
    the caller negates; see `warranted_beta`.
    """
    Z = factor_path(pdbar, R_agg)
    pd0 = notch_to_pd(baseline_notch)
    Rf = basel_R(pd0) if R_firm is None else R_firm
    # Anchor so the neutral state reproduces the firm's own observed baseline exactly:
    # the benchmark is about MOVEMENT, not level, and the model's level is not on trial.
    z_neutral = Z["neutral"]
    # Solve for the through-the-cycle PD whose conditional PD at z_neutral equals pd0:
    #   pd0 = Phi[(Phi^-1(pd_ttc) - sqrt(R) z_n)/sqrt(1-R)]
    # => Phi^-1(pd_ttc) = Phi^-1(pd0) sqrt(1-R) + sqrt(R) z_n
    pd_ttc = _phi(_phinv(pd0) * math.sqrt(1 - Rf) + math.sqrt(Rf) * z_neutral)
    sev, notches = [], []
    for s in order:
        if s not in Z:
            return None, None
        sev.append(state_sev[s])
        notches.append(pd_to_notch(conditional_pd(pd_ttc, Z[s], Rf)))
    return sev, notches


def warranted_beta(baseline_notch: float, order: list[str], state_sev: dict,
                   pdbar: float = PDBAR_DEFAULT, R_agg: float | None = None) -> float | None:
    """Warranted notches of DOWNGRADE per +1 severity step (paper's sign convention)."""
    sev, notches = warranted_curve(baseline_notch, order, state_sev, pdbar, R_agg)
    if sev is None:
        return None
    s = _slope(sev, notches)
    return None if s is None else -s


# ── per-firm hooks for the existing bootstrap ────────────────────────────────
def firm_baseline_notch(rt, mv: str, firm: str) -> float | None:
    """The firm's own rating in the neutral state under model/variant `mv`."""
    d = rt.notch.get(mv, {}).get(firm, {})
    order = rt.macro_order()
    neutral = order[len(order) // 2]
    return d.get(neutral)


def firm_warranted_beta(rt, mv: str, firm: str, pdbar: float = PDBAR_DEFAULT,
                        R_agg: float | None = None) -> float | None:
    base = firm_baseline_notch(rt, mv, firm)
    if base is None:
        return None
    return warranted_beta(base, rt.macro_order(), rt.state_sev, pdbar, R_agg)


def firm_excess_beta(rt, mv: str, firm: str, observed_beta_fn,
                     pdbar: float = PDBAR_DEFAULT, R_agg: float | None = None):
    """observed - warranted, within firm. `observed_beta_fn(rt, mv, firm)` supplies the
    observed slope (cyclicality.firm_slope), so this stays agnostic about which table
    (notch / expected-notch) the observed side came from."""
    obs = observed_beta_fn(rt, mv, firm)
    war = firm_warranted_beta(rt, mv, firm, pdbar, R_agg)
    if obs is None or war is None:
        return None
    return obs - war


def sensitivity(baseline_notch: float, order: list[str], state_sev: dict,
                pdbars=(0.010, 0.015, 0.023, 0.040),
                R_aggs=(None, 0.12, 0.20, 0.24)) -> list[dict]:
    """Warranted beta across the calibration grid. PDbar and R are assumptions, so the
    paper reports this range rather than a single number."""
    out = []
    for p in pdbars:
        for R in R_aggs:
            b = warranted_beta(baseline_notch, order, state_sev, p, R)
            if b is not None:
                out.append({"pdbar": p, "R_agg": R if R is not None else "basel",
                            "warranted_beta": b})
    return out
