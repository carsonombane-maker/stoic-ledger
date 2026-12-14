"""Pure analytics functions. No database or web code here, so they are easy to test.

Everything is expressed in R-multiples (pnl / risk) where possible, which makes
results comparable across account sizes, pairs and position sizes.
"""
import random
from collections import defaultdict
from typing import Iterable


def r_multiple(pnl: float, risk: float) -> float:
    return pnl / risk if risk else 0.0


def equity_curve(pnls: list[float], start: float = 0.0) -> list[float]:
    curve, total = [], start
    for p in pnls:
        total += p
        curve.append(round(total, 2))
    return curve


def max_drawdown(curve: list[float]) -> float:
    """Largest peak-to-trough fall, in account currency."""
    peak, worst = float("-inf"), 0.0
    for v in curve:
        peak = max(peak, v)
        worst = max(worst, peak - v)
    return round(worst, 2)


def longest_streak(flags: list[bool], target: bool) -> int:
    best = run = 0
    for f in flags:
        run = run + 1 if f == target else 0
        best = max(best, run)
    return best


def summarize(rs: list[float]) -> dict:
    """Core edge statistics from a list of R-multiples."""
    n = len(rs)
    if n == 0:
        return {"count": 0, "win_rate": 0, "avg_win_r": 0, "avg_loss_r": 0,
                "expectancy_r": 0, "profit_factor": 0}
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r <= 0]
    gross_win, gross_loss = sum(wins), -sum(losses)
    return {
        "count": n,
        "win_rate": round(len(wins) / n, 4),
        "avg_win_r": round(gross_win / len(wins), 3) if wins else 0,
        "avg_loss_r": round(-gross_loss / len(losses), 3) if losses else 0,
        "expectancy_r": round(sum(rs) / n, 3),
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss else None,
    }


def plan_adherence(trades: Iterable[dict]) -> dict:
    """The core Stoic question: what does breaking your own rules cost you?"""
    followed = [t["r"] for t in trades if t["followed_plan"]]
    broke = [t["r"] for t in trades if not t["followed_plan"]]
    f, b = summarize(followed), summarize(broke)
    cost = round(f["expectancy_r"] - b["expectancy_r"], 3) if f["count"] and b["count"] else None
    return {"followed": f, "broken": b, "cost_per_trade_r": cost}


def by_emotion(trades: Iterable[dict]) -> list[dict]:
    groups = defaultdict(list)
    for t in trades:
        groups[t["emotion"]].append(t["r"])
    rows = [{"emotion": e, **summarize(rs)} for e, rs in groups.items()]
    return sorted(rows, key=lambda row: row["expectancy_r"])


def drawdown_breach_probability(
    rs: list[float],
    risk_pct: float = 1.0,
    dd_limit_pct: float = 10.0,
    horizon: int = 100,
    paths: int = 2000,
    seed: int | None = None,
) -> float | None:
    """Monte Carlo (bootstrap): chance of hitting the drawdown limit within `horizon` trades.

    Resamples your own historical R-multiples with replacement. Needs >= 20 trades
    to say anything meaningful; returns None otherwise.
    """
    if len(rs) < 20:
        return None
    rng = random.Random(seed)
    breaches = 0
    for _ in range(paths):
        equity, peak = 1.0, 1.0
        for _ in range(horizon):
            equity *= 1 + (risk_pct / 100) * rng.choice(rs)
            peak = max(peak, equity)
            if (peak - equity) / peak * 100 >= dd_limit_pct:
                breaches += 1
                break
    return round(breaches / paths, 4)


def build_report(trades: list[dict], risk_pct: float, dd_limit_pct: float, seed: int | None = None) -> dict:
    """`trades` are dicts: pnl, risk, followed_plan, emotion (oldest first)."""
    for t in trades:
        t["r"] = r_multiple(t["pnl"], t["risk"])
    pnls = [t["pnl"] for t in trades]
    rs = [t["r"] for t in trades]
    curve = equity_curve(pnls)
    return {
        "overall": summarize(rs),
        "equity_curve": curve,
        "total_pnl": round(sum(pnls), 2),
        "max_drawdown": max_drawdown(curve),
        "longest_win_streak": longest_streak([r > 0 for r in rs], True),
        "longest_loss_streak": longest_streak([r > 0 for r in rs], False),
        "plan_adherence": plan_adherence(trades),
        "by_emotion": by_emotion(trades),
        "drawdown_breach_probability": drawdown_breach_probability(
            rs, risk_pct, dd_limit_pct, seed=seed),
    }
