from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional


@dataclass
class Event:
    ts: datetime
    kol_id: str
    symbol: str
    signed_score: float


@dataclass
class Decision:
    symbol: str
    action: str
    final_score: float
    kol_count: int
    stop_loss_pct: float
    take_profit_pct: float
    paper: bool
    reason: str


class Strategy:
    def __init__(self, kol_weights: Dict[str, float], paper_trading: bool = True):
        self.kol_weights = {str(k): float(w) for k, w in kol_weights.items()}
        self.paper_trading = bool(paper_trading)
        self.events: Dict[str, List[Event]] = defaultdict(list)
        self.last_trade_time: Dict[str, datetime] = {}
        self.buy_threshold = 0.7
        self.sell_threshold = -0.7
        self.window = timedelta(hours=1)
        self.cooldown = timedelta(minutes=30)
        self.stop_loss_pct = 0.05
        self.take_profit_pct = 0.15

    def register_event(self, kol_id: str, symbol: str, sentiment: str, score: float, ts: Optional[datetime] = None):
        ts = ts or datetime.utcnow()
        sentiment = str(sentiment).lower()
        signed = 0.0
        if sentiment == "bullish":
            signed = float(score)
        elif sentiment == "bearish":
            signed = -float(score)
        weight = float(self.kol_weights.get(str(kol_id), 1.0))
        self.events[str(symbol).upper()].append(Event(ts=ts, kol_id=str(kol_id), symbol=str(symbol).upper(), signed_score=signed * weight))
        self._gc(symbol)

    def _gc(self, symbol: str):
        cutoff = datetime.utcnow() - self.window
        arr = self.events[str(symbol).upper()]
        self.events[str(symbol).upper()] = [e for e in arr if e.ts >= cutoff]

    def compute_final_score(self, symbol: str) -> Tuple[float, int]:
        cutoff = datetime.utcnow() - self.window
        events = [e for e in self.events[str(symbol).upper()] if e.ts >= cutoff]
        final_score = sum(e.signed_score for e in events)
        distinct_kols = len({e.kol_id for e in events})
        return final_score, distinct_kols

    def can_trade(self, symbol: str) -> bool:
        now = datetime.utcnow()
        last = self.last_trade_time.get(str(symbol).upper())
        if last and now - last < self.cooldown:
            return False
        final_score, kol_count = self.compute_final_score(symbol)
        if final_score > self.buy_threshold and kol_count >= 3:
            return True
        if final_score < self.sell_threshold and kol_count >= 3:
            return True
        return False

    def decide(self, symbol: str) -> Optional[Decision]:
        final_score, kol_count = self.compute_final_score(symbol)
        action = None
        if final_score > self.buy_threshold and kol_count >= 3:
            action = "BUY"
        elif final_score < self.sell_threshold and kol_count >= 3:
            action = "SELL"
        if not action:
            return None
        self.last_trade_time[str(symbol).upper()] = datetime.utcnow()
        return Decision(
            symbol=str(symbol).upper(),
            action=action,
            final_score=final_score,
            kol_count=kol_count,
            stop_loss_pct=self.stop_loss_pct,
            take_profit_pct=self.take_profit_pct,
            paper=self.paper_trading,
            reason="threshold",
        )
