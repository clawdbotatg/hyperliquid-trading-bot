"""Tests for risk manager."""
import pytest
from bot.risk_manager import RiskManager


def test_basic_check_passes():
    rm = RiskManager({"daily_loss_limit_usd": 1000, "max_position_size_usd": 5000, "max_open_positions": 10})
    assert rm.check({"size_usd": 1000}) is True


def test_oversized_position_rejected():
    rm = RiskManager({"max_position_size_usd": 500})
    assert rm.check({"size_usd": 1000}) is False


def test_daily_loss_halts():
    rm = RiskManager({"daily_loss_limit_usd": 100, "max_position_size_usd": 10000, "max_open_positions": 100})
    rm.daily_pnl = -150
    assert rm.check({"size_usd": 100}) is False
    assert rm._halted is True


def test_max_positions():
    rm = RiskManager({"max_open_positions": 2, "max_position_size_usd": 10000})
    rm.positions = {"BTC": None, "ETH": None}
    assert rm.check({"size_usd": 100}) is False


def test_record_fill():
    rm = RiskManager({})
    rm.record_fill({"symbol": "BTC", "side": "long", "size_usd": 1000, "price": 50000, "pnl": 50, "action": "open", "strategy": "test"})
    assert rm.daily_pnl == 50
    assert "BTC" in rm.positions
