"""Trading engine — orchestrates strategies, risk, and execution."""
import asyncio
import logging
from typing import Dict, List

from bot.data_feed import DataFeed
from bot.risk_manager import RiskManager
from bot.executor import OrderExecutor
from strategies.base import BaseStrategy
from strategies.funding_rate_arb import FundingRateArb
from strategies.cross_exchange_arb import CrossExchangeArb
from strategies.microstructure_alpha import MicrostructureAlpha
from strategies.liquidation_cascade import LiquidationCascade

logger = logging.getLogger("bot.engine")

STRATEGY_MAP = {
    "funding_rate_arb": FundingRateArb,
    "cross_exchange_arb": CrossExchangeArb,
    "microstructure_alpha": MicrostructureAlpha,
    "liquidation_cascade": LiquidationCascade,
}


class TradingEngine:
    def __init__(self, config: dict, mock_mode: bool = False):
        self.config = config
        self.mock_mode = mock_mode
        self.risk = RiskManager(config.get("risk", {}))
        self.executor = OrderExecutor(config, mock_mode=mock_mode)
        self.data_feed = DataFeed(config)
        self.strategies: List[BaseStrategy] = []

        # Initialize enabled strategies
        for name, params in config.get("strategies", {}).items():
            if params.get("enabled") and name in STRATEGY_MAP:
                strat = STRATEGY_MAP[name](params, self.data_feed, self.risk)
                self.strategies.append(strat)
                logger.info(f"Strategy enabled: {name}")

        if not self.strategies:
            logger.warning("No strategies enabled!")

    async def run(self):
        logger.info(f"Starting trading engine (mock={self.mock_mode}, strategies={len(self.strategies)})")

        # Start data feed
        feed_task = asyncio.create_task(self.data_feed.start())

        # Wait for initial data
        await asyncio.sleep(2)

        # Main loop
        try:
            while True:
                for strategy in self.strategies:
                    try:
                        signals = await strategy.signal()
                        for signal in signals:
                            if self.risk.check(signal):
                                order = strategy.to_order(signal)
                                result = await self.executor.submit(order)
                                if result:
                                    self.risk.record_fill(result)
                                    logger.info(f"Order filled: {result}")
                            else:
                                logger.info(f"Risk rejected signal: {signal}")
                    except Exception as e:
                        logger.error(f"Strategy {strategy.name} error: {e}")

                await asyncio.sleep(1)  # Main loop tick
        finally:
            feed_task.cancel()
