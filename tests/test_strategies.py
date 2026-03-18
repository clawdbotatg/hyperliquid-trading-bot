"""Tests for trading strategies."""
import pytest
import asyncio
from backtest.engine import MockDataFeed
from bot.risk_manager import RiskManager
from strategies.funding_rate_arb import FundingRateArb


@pytest.fixture
def feed():
    return MockDataFeed()


@pytest.fixture
def risk():
    return RiskManager({"daily_loss_limit_usd": 1000, "max_position_size_usd": 5000})


def test_funding_rate_long_signal(feed, risk):
    feed.set_tick("BTC", 50000, -0.001)
    strat = FundingRateArb({"min_rate_threshold": 0.0001, "max_position_usd": 3000, "symbols": ["BTC"]}, feed, risk)
    signals = asyncio.get_event_loop().run_until_complete(strat.signal())
    assert len(signals) == 1
    assert signals[0]["side"] == "buy"


def test_funding_rate_short_signal(feed, risk):
    feed.set_tick("BTC", 50000, 0.001)
    strat = FundingRateArb({"min_rate_threshold": 0.0001, "max_position_usd": 3000, "symbols": ["BTC"]}, feed, risk)
    signals = asyncio.get_event_loop().run_until_complete(strat.signal())
    assert len(signals) == 1
    assert signals[0]["side"] == "sell"


def test_funding_rate_no_signal_below_threshold(feed, risk):
    feed.set_tick("BTC", 50000, 0.00005)
    strat = FundingRateArb({"min_rate_threshold": 0.0001, "max_position_usd": 3000, "symbols": ["BTC"]}, feed, risk)
    signals = asyncio.get_event_loop().run_until_complete(strat.signal())
    assert len(signals) == 0
