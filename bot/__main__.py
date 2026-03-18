"""Main entry point for the Hyperliquid Trading Bot."""
import asyncio
import logging
import os
import sys

from dotenv import load_dotenv

from bot.config import load_config
from bot.engine import TradingEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bot")


def main():
    load_dotenv()

    # Validate required env vars
    wallet = os.getenv("HYPERLIQUID_WALLET_ADDRESS")
    pk = os.getenv("HYPERLIQUID_PRIVATE_KEY")

    if not wallet or not pk:
        logger.warning(
            "HYPERLIQUID_WALLET_ADDRESS and/or HYPERLIQUID_PRIVATE_KEY not set. "
            "Running in MOCK MODE — no real orders will be placed."
        )
        mock_mode = True
    else:
        mock_mode = False
        logger.info(f"Wallet: {wallet[:6]}...{wallet[-4:]}")

    config = load_config()
    engine = TradingEngine(config, mock_mode=mock_mode)

    try:
        asyncio.run(engine.run())
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")


if __name__ == "__main__":
    main()
