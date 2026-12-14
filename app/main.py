from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .analytics import build_report
from .auth import create_token, current_user, hash_password, verify_password
from .config import FREE_TIER_TRADE_LIMIT
from .db import Trade, User, get_db, init_db
from .maxims import REVENGE_WARNING, random_maxim
from .schemas import Credentials, TradeIn, TradeOut

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Stoic Ledger", version="0.1.0", lifespan=lifespan)
STATIC = Path(__file__).parent / "static"


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201)
def register(body: Credentials, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return {"token": create_token(user.id), "plan": user.plan}


@app.post("/api/auth/login")
def login(body: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": create_token(user.id), "plan": user.plan}


@app.get("/api/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    used = db.scalar(select(func.count()).select_from(Trade).where(Trade.user_id == user.id))
    limit = None if user.plan == "pro" else FREE_TIER_TRADE_LIMIT
    return {"email": user.email, "plan": user.plan, "trades_used": used, "trade_limit": limit}


@app.get("/api/trades", response_model=list[TradeOut])
def list_trades(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Trade).where(Trade.user_id == user.id).order_by(Trade.closed_at.desc(), Trade.id.desc())
    return db.scalars(q).all()


@app.post("/api/trades", response_model=TradeOut, status_code=201)
def add_trade(body: TradeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.plan != "pro":
        used = db.scalar(select(func.count()).select_from(Trade).where(Trade.user_id == user.id))
        if used >= FREE_TIER_TRADE_LIMIT:
            raise HTTPException(402, f"Free plan is limited to {FREE_TIER_TRADE_LIMIT} trades. Upgrade to Pro.")
    trade = Trade(user_id=user.id, **body.model_dump())
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade


@app.delete("/api/trades/{trade_id}", status_code=204)
def delete_trade(trade_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trade = db.get(Trade, trade_id)
    if not trade or trade.user_id != user.id:  # tenant isolation: never reveal other users' ids
        raise HTTPException(404, "Trade not found")
    db.delete(trade)
    db.commit()


@app.get("/api/analytics")
def analytics(
    risk_pct: float = Query(1.0, gt=0, le=10),
    dd_limit_pct: float = Query(10.0, gt=0, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Trade).where(Trade.user_id == user.id).order_by(Trade.closed_at, Trade.id)
    ).all()
    trades = [{"pnl": t.pnl, "risk": t.risk, "followed_plan": t.followed_plan, "emotion": t.emotion}
              for t in rows]
    report = build_report(trades, risk_pct, dd_limit_pct)
    report["last_emotion_warning"] = (
        REVENGE_WARNING if rows and rows[-1].emotion in ("revenge", "fomo") else None
    )
    return report


@app.get("/api/maxim")
def maxim():
    return random_maxim()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
