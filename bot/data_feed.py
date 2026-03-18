"""WebSocket data feed from Hyperliquid."""
import asyncio
import json
import logging
import time
from typing import Dict, Optional, Callable

logger = logging.getLogger("bot.data_feed")


class DataFeed:
    """Real-time market data from Hyperliquid websocket API."""

    WS_URL = "wss://api.hyperliquid.xyz/ws"
    TESTNET_WS_URL = "wss://api.hyperliquid-testnet.xyz/ws"

    def __init__(self, config: dict):
        self.config = config
        self.testnet = config.get("hyperliquid", {}).get("testnet", True)
        self.prices: Dict[str, float] = {}
        self.orderbooks: Dict[str, dict] = {}
        self.funding_rates: Dict[str, float] = {}
        self.liquidations: list = []
        self._running = False
        self._callbacks: list = []

    @property
    def ws_url(self):
        return self.TESTNET_WS_URL if self.testnet else self.WS_URL

    async def start(self):
        """Start websocket connection and data ingestion."""
        self._running = True
        logger.info(f"Data feed starting (testnet={self.testnet})")

        while self._running:
            try:
                import websockets
                async with websockets.connect(self.ws_url) as ws:
                    # Subscribe to all trades
                    await ws.send(json.dumps({
                        "method": "subscribe",
                        "subscription": {"type": "allMids"}
                    }))

                    async for msg in ws:
                        data = json.loads(msg)
                        self._process_message(data)

            except Exception as e:
                if self._running:
                    logger.warning(f"WS disconnected: {e}, reconnecting in 5s...")
                    await asyncio.sleep(5)

    def _process_message(self, data: dict):
        """Process incoming websocket message."""
        channel = data.get("channel")
        if channel == "allMids":
            mids = data.get("data", {}).get("mids", {})
            for symbol, price in mids.items():
                self.prices[symbol] = float(price)

    def get_price(self, symbol: str) -> Optional[float]:
        return self.prices.get(symbol)

    def get_funding_rate(self, symbol: str) -> Optional[float]:
        return self.funding_rates.get(symbol)

    def stop(self):
        self._running = False
