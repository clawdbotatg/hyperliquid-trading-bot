"""Risk management engine."""
import logging
import time
from dataclasses import dataclass, field
from typing import Dict

logger = logging.getLogger("bot.risk")


@dataclass
class Position:
    symbol: str
    size_usd: float
    entry_price: float
    side: str  # "long" or "short"
    strategy: str
    opened_at: float = field(default_factory=time.time)


class RiskManager:
    def __init__(self, config: dict):
        self.daily_loss_limit = config.get("daily_loss_limit_usd", 1000)
        self.max_position_size = config.get("max_position_size_usd", 5000)
        self.max_leverage = config.get("max_leverage", 5)
        self.max_drawdown_pct = config.get("max_drawdown_pct", 10)
        self.max_open_positions = config.get("max_open_positions", 10)

        self.positions: Dict[str, Position] = {}
        self.daily_pnl: float = 0.0
        self.peak_equity: float = 0.0
        self.current_equity: float = 0.0
        self._halted = False
        self._day_start = time.time()

    def check(self, signal: dict) -> bool:
        """Check if a signal passes risk checks. Returns True if allowed."""
        if self._halted:
            logger.warning("Trading HALTED — daily loss limit breached")
            return False

        # Reset daily P&L at midnight
        if time.time() - self._day_start > 86400:
            self.daily_pnl = 0.0
            self._day_start = time.time()
            self._halted = False

        size_usd = signal.get("size_usd", 0)

        # Position size check
        if size_usd > self.max_position_size:
            logger.info(f"Rejected: size {size_usd} > max {self.max_position_size}")
            return False

        # Max open positions
        if len(self.positions) >= self.max_open_positions:
            logger.info("Rejected: max open positions reached")
            return False

        # Daily loss check
        if self.daily_pnl <= -self.daily_loss_limit:
            self._halted = True
            logger.warning(f"HALTING: daily loss {self.daily_pnl} exceeds limit {self.daily_loss_limit}")
            return False

        # Drawdown check
        if self.peak_equity > 0:
            drawdown_pct = ((self.peak_equity - self.current_equity) / self.peak_equity) * 100
            if drawdown_pct >= self.max_drawdown_pct:
                self._halted = True
                logger.warning(f"HALTING: drawdown {drawdown_pct:.1f}% exceeds max {self.max_drawdown_pct}%")
                return False

        return True

    def record_fill(self, fill: dict):
        """Record a fill and update P&L."""
        pnl = fill.get("pnl", 0)
        self.daily_pnl += pnl
        self.current_equity += pnl
        if self.current_equity > self.peak_equity:
            self.peak_equity = self.current_equity

        symbol = fill.get("symbol", "")
        if fill.get("action") == "close" and symbol in self.positions:
            del self.positions[symbol]
        elif fill.get("action") == "open":
            self.positions[symbol] = Position(
                symbol=symbol,
                size_usd=fill.get("size_usd", 0),
                entry_price=fill.get("price", 0),
                side=fill.get("side", "long"),
                strategy=fill.get("strategy", ""),
            )

    @property
    def status(self) -> dict:
        return {
            "halted": self._halted,
            "daily_pnl": self.daily_pnl,
            "positions": len(self.positions),
            "peak_equity": self.peak_equity,
            "current_equity": self.current_equity,
        }
