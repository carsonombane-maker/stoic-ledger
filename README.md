# Stoic Ledger

A multi-user trading journal (SaaS starter) that answers one question: **what does breaking your own rules cost you?**

Most journals record trades. Stoic Ledger links each trade to *whether you followed your plan* and *what you felt*, then quantifies the gap in R-multiples.

## Features

- **Plan-adherence cost**: expectancy per trade when you followed the plan vs when you did not.
- **Emotion breakdown**: win rate and expectancy for calm, fear, greed, revenge and FOMO trades.
- **Drawdown risk simulation**: Monte Carlo bootstrap of your own R-multiples gives the probability of hitting a drawdown limit within the next 100 trades.
- **Edge statistics**: win rate, expectancy, profit factor, streaks, max drawdown, equity curve.
- **Multi-tenant SaaS basics**: JWT auth, per-user data isolation, free tier (50 trades) vs Pro plan gate.
- **Stoic nudge**: after a revenge or FOMO trade, the dashboard tells you to step away.

## Stack

FastAPI, SQLAlchemy 2, SQLite (swap via `DATABASE_URL` for Postgres), PyJWT, vanilla JS frontend with a hand-drawn SVG chart (no build step). Tests with pytest, CI with GitHub Actions, Docker included.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # set a real SECRET_KEY
uvicorn app.main:app --reload
```

Open http://localhost:8000. API docs at http://localhost:8000/docs.

```bash
pytest -q          # tests
docker build -t stoic-ledger . && docker run -p 8000:8000 -e SECRET_KEY=change-me stoic-ledger
```

## How the numbers work

- **R-multiple** = profit or loss divided by the amount risked. +2R means you made twice what you risked.
- **Expectancy** = average R per trade. Positive over a large sample means an edge.
- **Breach probability** resamples your history with replacement across 2,000 simulated futures. It assumes the future resembles the past and needs at least 20 trades. It is a planning tool, not a forecast.

## Project layout

```
app/
  analytics.py   pure functions: stats, plan cost, Monte Carlo (fully unit-tested)
  main.py        FastAPI routes, tenant isolation, free-tier limit
  auth.py        PBKDF2 password hashing, JWT
  db.py          SQLAlchemy models
  static/        frontend
tests/           analytics and API tests
```

## Roadmap

- [ ] M-Pesa (Safaricom Daraja STK Push) for Pro plan billing in KES
- [ ] CSV import from MetaTrader 5 and cTrader history
- [ ] Alembic migrations and Postgres deployment guide
- [ ] Refresh tokens and rate limiting on auth routes
- [ ] Weekly review email: your three costliest rule breaks

## Disclaimer

Educational software. Not financial advice. Trading leveraged products carries significant risk of loss.

## License

MIT
