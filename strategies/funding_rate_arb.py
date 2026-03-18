"""Funding rate arbitrage strategy.

Goes long when funding rate is very negative (shorts paying longs)
and short when funding rate is very positive (longs paying shorts).
"""
import logging
from typing import List

from strategies.base import BaseStrategy

logger = logging.getLogger("strategy.funding_rate_arb")


class FundingRateArb(BaseStrategy):
    @property
    def name(self) -> str:
        return "funding_rate_arb"

    async def signal(self) -> List[dict]:
        signals = []
        threshold = self.params.get("min_rate_threshold", 0.0001)

        for symbol in self.symbols:
            rate = self.data.get_funding_rate(symbol)
            price = self.data.get_price(symbol)

            if rate is None or price is None:
                continue

            if rate < -threshold:
                # Negative funding → shorts pay longs → go long
                size_usd = min(self.max_position_usd, abs(rate) * 1_000_000)
                size = size_usd / price if price > 0 else 0
                signals.append({
                    "symbol": symbol,
                    "side": "buy",
                    "size": size,
                    "size_usd": size_usd,
                    "price": price,
                    "order_type": "limit",
                    "reason": f"Negative funding {rate:.6f} on {symbol}",
                })
                logger.info(f"Signal: LONG {symbol} — funding={rate:.6f}")

            elif rate > threshold:
                # Positive funding → longs pay shorts → go short
                size_usd = min(self.max_position_usd, abs(rate) * 1_000_000)
                size = size_usd / price if price > 0 else 0
                signals.append({
                    "symbol": symbol,
                    "side": "sell",
                    "size": size,
                    "size_usd": size_usd,
                    "price": price,
                    "order_type": "limit",
                    "reason": f"Positive funding {rate:.6f} on {symbol}",
                })
                logger.info(f"Signal: SHORT {symbol} — funding={rate:.6f}")

        return signals
