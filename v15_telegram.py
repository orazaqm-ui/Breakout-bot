import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
def _keep_alive():
    class H(BaseHTTPRequestHandler):
        def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
        def log_message(self, *a): pass
    try: HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), H).serve_forever()
    except: pass
threading.Thread(target=_keep_alive, daemon=True).start()# V15 FINAL - RENDER VERSION (24/7)
import urllib.request
import json
import time
import os
from datetime import datetime, timedelta

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

WATCH_LIST = [
    "BTC", "ETH", "SOL",
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "GBPJPY",
    "US30", "NAS100", "SPX500",
    "GOLD", "NVDA", "TSLA", "AAPL",
]

MARKETS = {
    "BTC": {"type": "crypto", "symbol": "BTCUSDT"},
    "ETH": {"type": "crypto", "symbol": "ETHUSDT"},
    "SOL": {"type": "crypto", "symbol": "SOLUSDT"},
    "EURUSD": {"type": "yahoo", "symbol": "EURUSD=X"},
    "GBPUSD": {"type": "yahoo", "symbol": "GBPUSD=X"},
    "USDJPY": {"type": "yahoo", "symbol": "USDJPY=X"},
    "AUDUSD": {"type": "yahoo", "symbol": "AUDUSD=X"},
    "GBPJPY": {"type": "yahoo", "symbol": "GBPJPY=X"},
    "US30": {"type": "yahoo", "symbol": "^DJI"},
    "NAS100": {"type": "yahoo", "symbol": "^IXIC"},
    "SPX500": {"type": "yahoo", "symbol": "^GSPC"},
    "GOLD": {"type": "yahoo", "symbol": "GC=F"},
    "NVDA": {"type": "yahoo", "symbol": "NVDA"},
    "TSLA": {"type": "yahoo", "symbol": "TSLA"},
    "AAPL": {"type": "yahoo", "symbol": "AAPL"},
}

alerted = set()

def fetch_json(url, timeout=15):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except:
        return None

def get_daily_candles_binance(symbol, limit=70):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1d&limit={limit}"
    data = fetch_json(url)
    if not data:
        return []
    candles = []
    for k in data:
        dt = datetime.fromtimestamp(k[0]/1000)
        candles.append({"date": dt, "open": float(k[1]), "high": float(k[2]), "low": float(k[3]), "close": float(k[4])})
    return candles

def get_daily_candles_yahoo(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=3mo"
    data = fetch_json(url)
    try:
        result = data['chart']['result'][0]
        timestamps = result['timestamp']
        quote = result['indicators']['quote'][0]
        candles = []
        for i in range(len(timestamps)):
            if quote['close'][i] is None:
                continue
            dt = datetime.fromtimestamp(timestamps[i])
            candles.append({"date": dt, "open": float(quote['open'][i]), "high": float(quote['high'][i]), "low": float(quote['low'][i]), "close": float(quote['close'][i])})
        return candles
    except:
        return []

def get_last_candle_of_month(candles):
    if len(candles) < 5:
        return None
    now = datetime.now()
    if now.month == 1:
        last_month, last_year = 12, now.year - 1
    else:
        last_month, last_year = now.month - 1, now.year
    month_candles = [c for c in candles if c['date'].month == last_month and c['date'].year == last_year]
    if not month_candles:
        return None
    return month_candles[-1]

def send_telegram(msg):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram NOT set in Render")
        return False
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = json.dumps({"chat_id": TELEGRAM_CHAT_ID, "text": msg}).encode()
        req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=10) as r:
            result = json.loads(r.read().decode())
            return result.get("ok", False)
    except Exception as e:
        print(f"Telegram failed: {e}")
        return False

print("=== V15 RENDER 24/7 ===")

if TELEGRAM_BOT_TOKEN:
    if send_telegram("✅ V15 Breakout Hunter CONNECTED ON RENDER 24/7!\nBot don start for cloud. E dey watch Last Candle of Month High/Low."):
        print("✅ Telegram TEST SENT!")
    else:
        print("❌ Telegram FAILED - Check Render Env Variables")

scan = 0
while True:
    scan += 1
    print(f"\n===== SCAN {scan} | {datetime.now()} =====")
    for name in WATCH_LIST:
        info = MARKETS.get(name)
        if info['type'] == "crypto":
            candles = get_daily_candles_binance(info['symbol'])
        else:
            candles = get_daily_candles_yahoo(info['symbol'])
        if len(candles) < 10:
            continue
        level_candle = get_last_candle_of_month(candles)
        if not level_candle:
            continue
        month_high = level_candle['high']
        month_low = level_candle['low']
        level_date = level_candle['date'].strftime('%Y-%m-%d')
        after_candles = [c for c in candles if c['date'] > level_candle['date']]
        if not after_candles:
            continue
        current = after_candles[-1]
        current_close = current['close']
        current_date = current['date'].strftime('%Y-%m-%d')
        print(f"[{name}] LEVEL {level_date} HIGH {month_high:,.2f} LOW {month_low:,.2f} | CLOSE {current_close:,.2f}")
        alert_key = None
        alert_msg = None
        if current_close > month_high:
            alert_key = f"{name}_LONG_{current_date}"
            alert_msg = f"🚨 MONTHLY BREAKOUT: {name} LONG!\n\nLast Candle: {level_date}\nLevel High: {month_high:,.4f}\nBreak Candle: {current_date}\nClose: {current_close:,.4f}\n\n✅ CLOSED ABOVE HIGH - Real Breakout"
        elif current_close < month_low:
            alert_key = f"{name}_SHORT_{current_date}"
            alert_msg = f"🚨 MONTHLY BREAKDOWN: {name} SHORT!\n\nLast Candle: {level_date}\nLevel Low: {month_low:,.4f}\nBreak Candle: {current_date}\nClose: {current_close:,.4f}\n\n✅ CLOSED BELOW LOW - Real Breakdown"
        if alert_msg and alert_key not in alerted:
            print(alert_msg)
            send_telegram(alert_msg)
            alerted.add(alert_key)
        time.sleep(1)
    print("Next scan in 60 sec...")
    time.sleep(60)
