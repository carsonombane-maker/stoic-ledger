import os

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me-not-for-production-use")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./stoic_ledger.db")
FREE_TIER_TRADE_LIMIT = int(os.getenv("FREE_TIER_TRADE_LIMIT", "50"))
TOKEN_TTL_HOURS = 24
