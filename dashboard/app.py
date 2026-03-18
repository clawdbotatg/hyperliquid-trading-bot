"""Monitoring dashboard — FastAPI backend with HTML frontend."""
import os
import time

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Hyperliquid Trading Bot Dashboard")

API_KEY = os.getenv("DASHBOARD_API_KEY", "")

# In-memory state (in production, read from Redis/Postgres)
state = {
    "positions": [],
    "daily_pnl": 0.0,
    "all_time_pnl": 0.0,
    "strategies": {},
    "risk": {"halted": False},
    "started_at": time.time(),
}


def verify_api_key(request: Request):
    if not API_KEY:
        return  # No auth configured
    key = request.headers.get("X-API-Key", "")
    if key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/", response_class=HTMLResponse)
async def index():
    return DASHBOARD_HTML


@app.get("/api/status", dependencies=[Depends(verify_api_key)])
async def get_status():
    return {
        "uptime_seconds": int(time.time() - state["started_at"]),
        "positions": state["positions"],
        "daily_pnl": state["daily_pnl"],
        "all_time_pnl": state["all_time_pnl"],
        "strategies": state["strategies"],
        "risk": state["risk"],
    }


@app.post("/api/update", dependencies=[Depends(verify_api_key)])
async def update_state(data: dict):
    state.update(data)
    return {"ok": True}


DASHBOARD_HTML = """<!DOCTYPE html>
<html><head>
<title>Hyperliquid Trading Bot</title>
<meta charset="utf-8">
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'SF Mono', monospace; background: #0d1117; color: #c9d1d9; padding: 24px; }
h1 { color: #58a6ff; margin-bottom: 24px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
.card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; }
.card .label { font-size: 12px; color: #8b949e; text-transform: uppercase; }
.card .value { font-size: 28px; font-weight: bold; margin-top: 4px; }
.green { color: #3fb950; }
.red { color: #f85149; }
.yellow { color: #d29922; }
table { width: 100%; border-collapse: collapse; margin-top: 16px; }
th, td { border: 1px solid #30363d; padding: 10px; text-align: left; }
th { background: #161b22; color: #8b949e; }
#status { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #3fb950; margin-right: 8px; }
.halted #status { background: #f85149; }
</style>
</head>
<body>
<h1><span id="status"></span> Hyperliquid Trading Bot</h1>
<div class="grid">
  <div class="card"><div class="label">Daily P&L</div><div class="value" id="daily-pnl">$0.00</div></div>
  <div class="card"><div class="label">All-Time P&L</div><div class="value" id="all-time-pnl">$0.00</div></div>
  <div class="card"><div class="label">Open Positions</div><div class="value" id="positions">0</div></div>
  <div class="card"><div class="label">Uptime</div><div class="value" id="uptime">0s</div></div>
</div>
<h2>Positions</h2>
<table>
  <thead><tr><th>Symbol</th><th>Side</th><th>Size</th><th>Entry</th><th>P&L</th></tr></thead>
  <tbody id="positions-table"></tbody>
</table>
<script>
async function refresh() {
  try {
    const r = await fetch('/api/status');
    const d = await r.json();
    document.getElementById('daily-pnl').textContent = '$' + d.daily_pnl.toFixed(2);
    document.getElementById('daily-pnl').className = 'value ' + (d.daily_pnl >= 0 ? 'green' : 'red');
    document.getElementById('all-time-pnl').textContent = '$' + d.all_time_pnl.toFixed(2);
    document.getElementById('all-time-pnl').className = 'value ' + (d.all_time_pnl >= 0 ? 'green' : 'red');
    document.getElementById('positions').textContent = d.positions.length;
    const h = Math.floor(d.uptime_seconds / 3600);
    const m = Math.floor((d.uptime_seconds % 3600) / 60);
    document.getElementById('uptime').textContent = h + 'h ' + m + 'm';
    if (d.risk.halted) document.body.classList.add('halted');
    else document.body.classList.remove('halted');
    const tbody = document.getElementById('positions-table');
    tbody.innerHTML = d.positions.map(p =>
      '<tr><td>' + p.symbol + '</td><td>' + p.side + '</td><td>$' + p.size_usd.toFixed(2) +
      '</td><td>$' + p.entry_price.toFixed(2) + '</td><td>$' + (p.pnl || 0).toFixed(2) + '</td></tr>'
    ).join('');
  } catch(e) { console.error(e); }
}
refresh();
setInterval(refresh, 5000);
</script>
</body></html>"""


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    port = int(os.getenv("DASHBOARD_PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
