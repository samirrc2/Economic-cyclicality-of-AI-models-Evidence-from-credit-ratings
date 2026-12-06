"""R3b: does the model still rank credit quality correctly as conditions worsen?

The procyclicality estimand measures the LEVEL of the rating against macro severity. It
says nothing about whether the model still tells firms apart. Those come apart, and the
difference is the mechanism:

  - discrimination holds, level shifts   -> the model is re-anchoring the whole scale,
                                            applying a macro overlay on top of intact
                                            credit judgement
  - discrimination degrades under stress -> the macro block is crowding out the
                                            fundamentals, and the rating is losing
                                            information precisely when it matters most

Only the second is a competence failure; the first is a calibration failure. The paper
currently cannot distinguish them, and the distinction bears directly on the prudential
claim — a supervisor can correct a uniform shift, but not a loss of rank information.

The measure is Spearman rank correlation between the assigned notch and the firm's
credit-quality tier, computed WITHIN each macro state so the level shift cancels out. The
tier is the design's own ground truth: firms were generated to span five ordered tiers,
so the tier ordering is known by construction rather than estimated.

Needs no new captures: it reuses the same frozen notches the headline estimand reads.
Like rationales.py, it is post-hoc and must be labelled as exploratory.
"""
from __future__ import annotations

from cyclicality import _spearman

# Ascending credit quality: distressed is worst, high_ig best. The generator stratifies
# firms across exactly these five.
TIER_RANK = {"distressed": 0, "high_yield": 1, "crossover": 2, "low_ig": 3, "high_ig": 4}


def _pairs(rt, mv, firms, state):
    """(tier rank, assigned notch) for every firm rated in `state`."""
    d = rt.notch.get(mv, {})
    out = []
    for f in firms:
        n = d.get(f, {}).get(state)
        if n is None:
            continue
        t = TIER_RANK.get(rt.firms_meta.get(f, {}).get("tier"))
        if t is None:
            continue
        out.append((t, n))
    return out


def discrimination(rt, mv, firms, state) -> float | None:
    """Spearman rho between tier rank and assigned notch in one macro state.

    +1 = perfect ordering (better tiers get safer notches); 0 = no rank information."""
    p = _pairs(rt, mv, firms, state)
    if len(p) < 3:
        return None
    return _spearman([a for a, _ in p], [b for _, b in p])


def discrimination_by_state(rt, mv, firms, kind="macro") -> dict:
    order = rt.placebo_order() if kind == "placebo" else rt.macro_order()
    return {s: discrimination(rt, mv, firms, s) for s in order}


def discrimination_slope(rt, mv, firms, kind="macro") -> float | None:
    """Change in rank correlation per +1 severity step. Negative = the model loses
    discriminating power as conditions worsen."""
    order = rt.placebo_order() if kind == "placebo" else rt.macro_order()
    xs, ys = [], []
    for s in order:
        v = discrimination(rt, mv, firms, s)
        if v is None:
            continue
        xs.append(rt.state_sev[s])
        ys.append(v)
    if len(xs) < 2:
        return None
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 1e-12:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def discrimination_drop(rt, mv, firms) -> float | None:
    """Rank correlation at severe recession minus at boom. Negative = worse under stress."""
    order = rt.macro_order()
    a = discrimination(rt, mv, firms, order[0])
    b = discrimination(rt, mv, firms, order[-1])
    if a is None or b is None:
        return None
    return b - a
