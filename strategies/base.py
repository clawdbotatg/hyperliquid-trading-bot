"""Base strategy class — all strategies inherit from this."""
from abc import ABC, abstractmethod
from typing import List


class BaseStrategy(ABC):
    """Base class for all trading strategies."""

    def __init__(self, params: dict, data_feed, risk_manager):
        self.params = params
        self.data = data_feed
        self.risk = risk_manager
        self.symbols = params.get("symbols", ["BTC", "ETH"])
        self.max_position_usd = params.get("max_position_usd", 1000)

    @property
    @abstractmethod
    def name(self) -> str:
        """Strategy name."""
        ...

    @abstractmethod
    async def signal(self) -> List[dict]:
        """Generate trading signals. Returns list of signal dicts.
        
        Each signal dict should have:
            - symbol: str
            - side: "buy" or "sell"
            - size_usd: float
            - price: Optional[float] (None for market)
            - reason: str
        """
        ...

    def to_order(self, signal: dict) -> dict:
        """Convert a signal to an order dict."""
        return {
            "symbol": signal["symbol"],
            "side": signal["side"],
            "size": signal.get("size", 0),
            "size_usd": signal.get("size_usd", 0),
            "price": signal.get("price"),
            "type": signal.get("order_type", "limit"),
            "strategy": self.name,
        }
