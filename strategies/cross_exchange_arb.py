"""Cross-exchange arbitrage — detects price differences between Hyperliquid and external exchanges."""
import logging
from typing import List

from strategies.base import BaseStrategy

logger = logging.getLogger("strategy.cross_exchange_arb")


class CrossExchangeArb(BaseStrategy):
    @property
    def name(self) -> str:
        return "cross_exchange_arb"

    async def signal(self) -> List[dict]:
        signals = []
        min_spread_bps = self.params.get("min_spread_bps", 15)

        for symbol in self.symbols:
            hl_price = self.data.get_price(symbol)
            # External price would come from a separate feed (Binance, etc.)
            # For now, placeholder — requires BINANCE_API_KEY
            ext_price = None

            if hl_price is None or ext_price is None:
                continue

            spread_bps = ((hl_price - ext_price) / ext_price) * 10000

            if abs(spread_bps) >= min_spread_bps:
                side = "sell" if spread_bps > 0 else "buy"
                size_usd = min(self.max_position_usd, abs(spread_bps) * 100)
                size = size_usd / hl_price if hl_price > 0 else 0

                signals.append({
                    "symbol": symbol,
                    "side": side,
                    "size": size,
                    "size_usd": size_usd,
                    "price": hl_price,
                    "order_type": "limit",
                    "reason": f"Cross-exchange spread {spread_bps:.1f}bps on {symbol}",
                })
                logger.info(f"Signal: {side.upper()} {symbol} — spread={spread_bps:.1f}bps")

        return signals
