"""
Analytical predictions for EDGE when its assumptions fail.

These are the large-sample approximations derived for the extension (bars
with many trades; see the README's Extension section and the formulas in
`extension.criteria.PREDICTIONS`). The experiments compare them with the
simulated estimates, the verdicts score that comparison against the
pre-registered tolerance, and the tests and exhibits reuse them, so each
formula is written once, here.

All squared spreads are on EDGE's S^2 scale (squared proportional spread).
`spread` is S, the spread every continuous-trading trade pays (the
simulator's `spread` argument).

Order splitting (alpha = 0, no auctions, no tick)
    E[x1] ~ S^2,  E[x2] ~ (1 - rho_b) S^2,  E[S_hat^2] ~ (1 - w2 rho_b) S^2,
    where rho_b is the sign correlation of the two adjacent trades at a bar
    boundary (the previous close and the next open) and w2 is EDGE's
    weight on x2.

Price impact (rho = 0, no auctions, no tick)
    E[x1] ~ E[x2] ~ (1 - alpha) S^2: both moments shrink by the same
    factor, so rho_hat stays near 0.

Opening auction (no bounce at the open; rho = alpha = 0, no tick)
    E[S_hat^2] ~ S^2 / 2, so S_hat ~ S / sqrt(2). EDGE targets
    (S_o^2 + S_c^2) / 2 and S_o = 0.

Boundary correlation under time-decaying persistence
    With `persistence="time"`, each time slot trading independently with
    probability p, and lag-1 slot correlation rho, the gap Delta between
    the two boundary trades is the sum of a Geometric(p) on {1, 2, ...}
    (after the boundary) and a Geometric(p) on {0, 1, ...} (before it).
    Hence E[Delta] = (2 - p) / p and
        E[rho ** Delta] = p^2 rho / (1 - rho (1 - p))^2.
    Bars are long enough in the experiments that their finite length can be
    ignored. Under `persistence="trade"`, rho_b = rho for any p.
"""

PREDICTION_KEYS = ("order_splitting", "price_impact", "open_auction")


def order_splitting_s2(spread: float, w2: float, rho_b: float) -> float:
    """Predicted EDGE S^2 under order splitting: (1 - w2 * rho_b) * spread^2."""
    return (1.0 - w2 * rho_b) * spread**2


def price_impact_s2(spread: float, alpha: float) -> float:
    """Predicted EDGE S^2 under permanent price impact: (1 - alpha) * spread^2."""
    return (1.0 - alpha) * spread**2


def open_auction_s2(spread: float) -> float:
    """Predicted EDGE S^2 when every open is an auction print: spread^2 / 2."""
    return spread**2 / 2.0


def boundary_gap_mean(prob: float) -> float:
    """
    Expected time slots between the two boundary trades: (2 - p) / p.

    >>> boundary_gap_mean(1.0)
    1.0
    >>> boundary_gap_mean(0.5)
    3.0
    """
    if not 0 < prob <= 1:
        raise ValueError(f"prob must be in (0, 1], got {prob}")
    return (2.0 - prob) / prob


def boundary_rho_time(rho: float, prob: float) -> float:
    """
    Expected boundary correlation E[rho ** Delta] under time persistence.

    Equals rho when every slot trades (prob = 1).

    >>> boundary_rho_time(0.5, 1.0)
    0.5
    >>> round(boundary_rho_time(0.5, 0.5), 6)  # 0.25 * 0.5 / 0.75^2
    0.222222
    """
    if not 0 < prob <= 1:
        raise ValueError(f"prob must be in (0, 1], got {prob}")
    return prob**2 * rho / (1.0 - rho * (1.0 - prob)) ** 2


def applicable_prediction(
    *,
    rho: float,
    alpha: float,
    auction_open: bool,
    auction_close: bool,
    has_tick: bool,
) -> str | None:
    """
    Which prediction applies to a simulation design, or None.

    Follows the `applies_when` text of `extension.criteria.PREDICTIONS`:
    order splitting needs alpha = 0 and no auctions or tick (any rho);
    price impact needs alpha > 0 and rho = 0; the opening-auction
    prediction needs an opening auction only, with rho = alpha = 0. Every
    other design (for example rho and alpha together) has no prediction.

    >>> applicable_prediction(rho=0.5, alpha=0.0, auction_open=False,
    ...                       auction_close=False, has_tick=False)
    'order_splitting'
    >>> applicable_prediction(rho=0.5, alpha=0.5, auction_open=False,
    ...                       auction_close=False, has_tick=False) is None
    True
    """
    if has_tick or auction_close:
        return None
    if auction_open:
        return "open_auction" if rho == 0 and alpha == 0 else None
    if alpha == 0:
        return "order_splitting"
    return "price_impact" if rho == 0 else None


def predicted_s2(
    prediction: str | None, *, spread: float, alpha: float, w2: float, rho_b: float
) -> float:
    """
    Predicted EDGE S^2 for one trial under `prediction` (NaN if None).

    `w2` and `rho_b` are the trial's own EDGE weight and realised boundary
    correlation; only the order-splitting prediction uses them.
    """
    if prediction is None:
        return float("nan")
    if prediction == "order_splitting":
        return order_splitting_s2(spread, w2, rho_b)
    if prediction == "price_impact":
        return price_impact_s2(spread, alpha)
    if prediction == "open_auction":
        return open_auction_s2(spread)
    raise ValueError(
        f"unknown prediction {prediction!r}; expected one of {PREDICTION_KEYS}"
    )
