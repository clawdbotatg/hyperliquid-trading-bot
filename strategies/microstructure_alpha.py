"""Microstructure alpha — order book imbalance signals."""
import logging
from typing import List

from strategies.base import BaseStrategy

logger = logging.getLogger("strategy.microstructure_alpha")


class MicrostructureAlpha(BaseStrategy):
    @property
    def name(self) -> str:
        return "microstructure_alpha"

    async def signal(self) -> List[dict]:
        signals = []
        threshold = self.params.get("imbalance_threshold", 0.7)

        for symbol in self.symbols:
            ob = self.data.orderbooks.get(symbol)
            price = self.data.get_price(symbol)

            if ob is None or price is None:
                continue

            bids = ob.get("bids", [])
            asks = ob.get("asks", [])

            if not bids or not asks:
                continue

            bid_vol = sum(float(b[1]) for b in bids[:5])
            ask_vol = sum(float(a[1]) for a in asks[:5])
            total = bid_vol + ask_vol

            if total == 0:
                continue

            imbalance = bid_vol / total  # >0.5 = bid heavy

            if imbalance > threshold:
                size_usd = min(self.max_position_usd, (imbalance - 0.5) * 2000)
                size = size_usd / price if price > 0 else 0
                signals.append({
                    "symbol": symbol,
                    "side": "buy",
                    "size": size,
                    "size_usd": size_usd,
                    "price": price,
                    "order_type": "limit",
                    "reason": f"Bid imbalance {imbalance:.2f} on {symbol}",
                })

            elif imbalance < (1 - threshold):
                size_usd = min(self.max_position_usd, (0.5 - imbalance) * 2000)
                size = size_usd / price if price > 0 else 0
                signals.append({
                    "symbol": symbol,
                    "side": "sell",
                    "size": size,
                    "size_usd": size_usd,
                    "price": price,
                    "order_type": "limit",
                    "reason": f"Ask imbalance {imbalance:.2f} on {symbol}",
                })

        return signals
