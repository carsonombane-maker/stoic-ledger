from app.analytics import (build_report, drawdown_breach_probability,
                           equity_curve, longest_streak, max_drawdown, summarize)


def test_equity_and_drawdown():
    curve = equity_curve([100, -50, -80, 200])
    assert curve == [100, 50, -30, 170]
    assert max_drawdown(curve) == 130


def test_summarize_expectancy():
    s = summarize([2, -1, -1, 2])
    assert s["win_rate"] == 0.5
    assert s["expectancy_r"] == 0.5
    assert s["profit_factor"] == 2.0


def test_streaks():
    flags = [True, True, False, True, True, True, False]
    assert longest_streak(flags, True) == 3
    assert longest_streak(flags, False) == 1


def test_breach_needs_enough_data():
    assert drawdown_breach_probability([1, -1] * 5) is None


def test_breach_is_reproducible_and_ordered():
    rs = [2, -1, -1, 2, -1, 1, -1, 2, -1, -1] * 3
    a = drawdown_breach_probability(rs, risk_pct=1, seed=7)
    b = drawdown_breach_probability(rs, risk_pct=1, seed=7)
    bigger_risk = drawdown_breach_probability(rs, risk_pct=3, seed=7)
    assert a == b
    assert bigger_risk >= a


def test_plan_adherence_cost():
    trades = (
        [{"pnl": 100, "risk": 50, "followed_plan": True, "emotion": "calm"}] * 3
        + [{"pnl": -100, "risk": 50, "followed_plan": False, "emotion": "revenge"}] * 2
    )
    report = build_report(trades, 1, 10, seed=1)
    assert report["plan_adherence"]["cost_per_trade_r"] == 4.0
    assert report["by_emotion"][0]["emotion"] == "revenge"
