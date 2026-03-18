"""Liquidation cascade detection — detect large liquidation events and trade the momentum."""
import logging
import time
from typing import List

from strategies.base import BaseStrategy

logger = logging.getLogger("strategy.liquidation_cascade")


class LiquidationCascade(BaseStrategy):
    @property
    def name(self) -> str:
        return "liquidation_cascade"

    async def signal(self) -> List[dict]:
        signals = []
        threshold_usd = self.params.get("cascade_threshold_usd", 1_000_000)

        # Analyze recent liquidations from data feed
        recent_liqs = [
            liq for liq in self.data.liquidations
            if time.time() - liq.get("timestamp", 0) < 60  # last 60s
        ]

        if not recent_liqs:
            return signals

        for symbol in self.symbols:
            symbol_liqs = [l for l in recent_liqs if l.get("symbol") == symbol]
            total_liq_usd = sum(l.get("size_usd", 0) for l in symbol_liqs)

            if total_liq_usd < threshold_usd:
                continue

            # Determine cascade direction — liquidations push price further
            long_liqs = sum(l.get("size_usd", 0) for l in symbol_liqs if l.get("side") == "long")
            short_liqs = sum(l.get("size_usd", 0) for l in symbol_liqs if l.get("side") == "short")

            price = self.data.get_price(symbol)
            if price is None:
                continue

            if long_liqs > short_liqs:
                # Longs getting liquidated → price dropping → short
                side = "sell"
            else:
                # Shorts getting liquidated → price rising → long
                side = "buy"

            size_usd = min(self.max_position_usd, total_liq_usd * 0.001)
            size = size_usd / price if price > 0 else 0

            signals.append({
                "symbol": symbol,
                "side": side,
                "size": size,
                "size_usd": size_usd,
                "price": None,  # market order for speed
                "order_type": "market",
                "reason": f"Liquidation cascade ${total_liq_usd:,.0f} on {symbol}",
            })
            logger.info(f"Signal: {side.upper()} {symbol} — cascade ${total_liq_usd:,.0f}")

        return signals
