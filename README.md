# Hyperliquid Autonomous Trading Bot

Autonomous trading bot for [Hyperliquid](https://hyperliquid.xyz) with multiple strategies, strict risk management, backtesting framework, and real-time monitoring dashboard.

## Features

- **4 Trading Strategies** (independently toggleable):
  - Funding rate arbitrage
  - Cross-exchange arbitrage
  - Order book microstructure alpha
  - Liquidation cascade detection
- **Risk Engine**: Daily loss limits, max drawdown, position size limits, leverage caps
- **Backtesting**: Replay historical data, generate P&L reports (HTML + CSV)
- **Monitoring Dashboard**: Real-time positions, P&L, risk metrics
- **Mock Mode**: Runs without credentials for development/testing

## Quick Start

```bash
# 1. Clone and setup
git clone https://github.com/clawdbotatg/hyperliquid-trading-bot.git
cd hyperliquid-trading-bot
cp .env.example .env
# Edit .env with your credentials

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run with Docker
docker-compose up -d

# 4. Or run directly (mock mode — no credentials needed)
python -m bot

# 5. Dashboard
python -m dashboard.app
# Open http://localhost:8000
```

## Configuration

Edit `config.yaml` to:
- Enable/disable strategies
- Set risk parameters (daily loss limit, max position size, leverage)
- Configure symbols to trade
- Toggle testnet/mainnet

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `HYPERLIQUID_PRIVATE_KEY` | For live trading | Wallet private key |
| `HYPERLIQUID_WALLET_ADDRESS` | For live trading | Wallet address |
| `POSTGRES_PASSWORD` | For data storage | PostgreSQL password |
| `DASHBOARD_API_KEY` | Optional | Dashboard auth key |
| `BINANCE_API_KEY` | For cross-exchange arb | Binance API key |
| `BINANCE_API_SECRET` | For cross-exchange arb | Binance API secret |

## Architecture

```
bot/           — Main bot entry point, config, engine
strategies/    — Trading strategies (modular, pluggable)
risk/          — Risk management engine
execution/     — Order execution via Hyperliquid SDK
data/          — WebSocket data feeds
backtest/      — Backtesting framework
dashboard/     — FastAPI monitoring dashboard
tests/         — Test suite
```

## Testing

```bash
pytest tests/ -v
```

## ⚠️ Disclaimer

This bot is provided as-is. Trading cryptocurrency carries significant risk. Never trade with funds you can't afford to lose. Always test thoroughly in mock/testnet mode before using real funds.

## License

MIT
