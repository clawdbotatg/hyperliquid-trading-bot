"""Order execution — submits orders to Hyperliquid via SDK."""
import logging
import os
import time
from typing import Optional

logger = logging.getLogger("bot.executor")


class OrderExecutor:
    def __init__(self, config: dict, mock_mode: bool = False):
        self.config = config
        self.mock_mode = mock_mode
        self._client = None

        if not mock_mode:
            self._init_client()

    def _init_client(self):
        """Initialize Hyperliquid SDK client."""
        try:
            from hyperliquid.utils import constants
            from hyperliquid.exchange import Exchange
            from hyperliquid.info import Info

            wallet = os.getenv("HYPERLIQUID_WALLET_ADDRESS")
            pk = os.getenv("HYPERLIQUID_PRIVATE_KEY")
            testnet = self.config.get("hyperliquid", {}).get("testnet", True)

            base_url = constants.TESTNET_API_URL if testnet else constants.MAINNET_API_URL
            self.info = Info(base_url, skip_ws=True)
            self.exchange = Exchange(wallet, pk, base_url)
            self._client = True
            logger.info(f"Hyperliquid client initialized (testnet={testnet})")
        except Exception as e:
            logger.error(f"Failed to init Hyperliquid client: {e}")
            self.mock_mode = True

    async def submit(self, order: dict) -> Optional[dict]:
        """Submit an order. Returns fill info or None."""
        symbol = order.get("symbol", "")
        side = order.get("side", "buy")
        size = order.get("size", 0)
        price = order.get("price")
        order_type = order.get("type", "limit")

        if self.mock_mode:
            logger.info(f"[MOCK] Order: {side} {size} {symbol} @ {price or 'market'}")
            return {
                "symbol": symbol,
                "side": "long" if side == "buy" else "short",
                "size_usd": order.get("size_usd", 0),
                "price": price or 0,
                "pnl": 0,
                "action": "open",
                "strategy": order.get("strategy", ""),
                "mock": True,
                "timestamp": time.time(),
            }

        try:
            is_buy = side == "buy"
            if order_type == "market":
                result = self.exchange.market_open(symbol, is_buy, size)
            else:
                result = self.exchange.order(symbol, is_buy, size, price, {"limit": {"tif": "Gtc"}})

            logger.info(f"Order result: {result}")

            if result.get("status") == "ok":
                return {
                    "symbol": symbol,
                    "side": "long" if is_buy else "short",
                    "size_usd": order.get("size_usd", 0),
                    "price": price or 0,
                    "pnl": 0,
                    "action": "open",
                    "strategy": order.get("strategy", ""),
                    "response": result,
                    "timestamp": time.time(),
                }
            return None

        except Exception as e:
            logger.error(f"Order submission failed: {e}")
            return None
