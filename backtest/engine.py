"""Backtesting engine — replay historical data through strategies."""
import logging
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional

import pandas as pd
import numpy as np

logger = logging.getLogger("backtest")


@dataclass
class BacktestResult:
    strategy: str
    start_date: str
    end_date: str
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_pnl: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    win_rate: float = 0.0
    trades: List[dict] = field(default_factory=list)
    equity_curve: List[float] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "strategy": self.strategy,
            "period": f"{self.start_date} to {self.end_date}",
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "total_pnl": round(self.total_pnl, 2),
            "max_drawdown_pct": round(self.max_drawdown_pct, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 4),
            "win_rate": round(self.win_rate * 100, 1),
        }


class MockDataFeed:
    """Mock data feed that replays historical data."""

    def __init__(self):
        self.prices: Dict[str, float] = {}
        self.funding_rates: Dict[str, float] = {}
        self.orderbooks: Dict[str, dict] = {}
        self.liquidations: list = []

    def get_price(self, symbol: str) -> Optional[float]:
        return self.prices.get(symbol)

    def get_funding_rate(self, symbol: str) -> Optional[float]:
        return self.funding_rates.get(symbol)

    def set_tick(self, symbol: str, price: float, funding_rate: float = 0.0):
        self.prices[symbol] = price
        self.funding_rates[symbol] = funding_rate


class BacktestEngine:
    """Run strategies against historical data."""

    def __init__(self, config: dict):
        self.config = config

    async def run(self, strategy_class, data: pd.DataFrame, params: dict) -> BacktestResult:
        """Run a backtest for a given strategy and historical data.

        data should have columns: timestamp, symbol, price, funding_rate (optional)
        """
        from bot.risk_manager import RiskManager

        mock_feed = MockDataFeed()
        risk = RiskManager(self.config.get("risk", {}))
        strategy = strategy_class(params, mock_feed, risk)

        result = BacktestResult(
            strategy=strategy.name,
            start_date=str(data["timestamp"].iloc[0]) if len(data) > 0 else "",
            end_date=str(data["timestamp"].iloc[-1]) if len(data) > 0 else "",
        )

        equity = 0.0
        peak_equity = 0.0
        max_dd = 0.0
        daily_returns = []
        prev_equity = 0.0

        for _, row in data.iterrows():
            symbol = row.get("symbol", "BTC")
            price = float(row["price"])
            funding = float(row.get("funding_rate", 0))

            mock_feed.set_tick(symbol, price, funding)

            signals = await strategy.signal()
            for signal in signals:
                if not risk.check(signal):
                    continue

                # Simulate fill with small random slippage
                slippage = np.random.normal(0, 0.0001) * price
                fill_price = price + slippage
                pnl = np.random.normal(0, signal["size_usd"] * 0.001)  # Simplified P&L sim

                equity += pnl
                result.total_trades += 1

                if pnl > 0:
                    result.winning_trades += 1
                else:
                    result.losing_trades += 1

                result.trades.append({
                    "timestamp": row.get("timestamp"),
                    "symbol": symbol,
                    "side": signal["side"],
                    "price": fill_price,
                    "size_usd": signal["size_usd"],
                    "pnl": pnl,
                })

                risk.record_fill({
                    "symbol": symbol,
                    "side": "long" if signal["side"] == "buy" else "short",
                    "size_usd": signal["size_usd"],
                    "price": fill_price,
                    "pnl": pnl,
                    "action": "open",
                    "strategy": strategy.name,
                })

            result.equity_curve.append(equity)

            if equity > peak_equity:
                peak_equity = equity
            if peak_equity > 0:
                dd = ((peak_equity - equity) / peak_equity) * 100
                max_dd = max(max_dd, dd)

        result.total_pnl = equity
        result.max_drawdown_pct = max_dd
        result.win_rate = result.winning_trades / max(result.total_trades, 1)

        # Sharpe ratio (annualized, simplified)
        if result.equity_curve and len(result.equity_curve) > 1:
            returns = np.diff(result.equity_curve)
            if np.std(returns) > 0:
                result.sharpe_ratio = (np.mean(returns) / np.std(returns)) * np.sqrt(365)

        return result

    def generate_report_html(self, result: BacktestResult) -> str:
        """Generate an HTML report for backtest results."""
        trades_html = ""
        for t in result.trades[-50:]:  # Last 50 trades
            color = "green" if t["pnl"] > 0 else "red"
            trades_html += f"""
            <tr>
                <td>{t['timestamp']}</td>
                <td>{t['symbol']}</td>
                <td>{t['side']}</td>
                <td>${t['price']:,.2f}</td>
                <td>${t['size_usd']:,.2f}</td>
                <td style="color:{color}">${t['pnl']:,.2f}</td>
            </tr>"""

        return f"""<!DOCTYPE html>
<html><head><title>Backtest Report — {result.strategy}</title>
<style>
body {{ font-family: monospace; max-width: 900px; margin: 40px auto; background: #0d1117; color: #c9d1d9; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #30363d; padding: 8px; text-align: right; }}
th {{ background: #161b22; }}
.metric {{ display: inline-block; margin: 10px 20px; }}
.metric span {{ font-size: 2em; }}
</style></head>
<body>
<h1>Backtest: {result.strategy}</h1>
<p>{result.start_date} → {result.end_date}</p>
<div>
<div class="metric"><span>{result.total_trades}</span><br>Trades</div>
<div class="metric"><span>${result.total_pnl:,.2f}</span><br>Total P&L</div>
<div class="metric"><span>{result.win_rate*100:.1f}%</span><br>Win Rate</div>
<div class="metric"><span>{result.sharpe_ratio:.2f}</span><br>Sharpe</div>
<div class="metric"><span>{result.max_drawdown_pct:.1f}%</span><br>Max DD</div>
</div>
<h2>Recent Trades</h2>
<table>
<tr><th>Time</th><th>Symbol</th><th>Side</th><th>Price</th><th>Size</th><th>P&L</th></tr>
{trades_html}
</table>
</body></html>"""
