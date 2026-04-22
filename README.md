# Binance Futures Demo — Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance USDT-M Futures Demo (Paper Trading)**.

---

## Features

| Capability | Detail |
|---|---|
| Order Types | `MARKET`, `LIMIT`, `STOP_MARKET` (bonus) |
| Sides | `BUY` and `SELL` |
| Interface | Argparse CLI with coloured terminal output |
| Logging | Structured dual-handler (file + console) |
| Validation | All inputs validated before hitting the API |
| Error handling | API errors, network failures, invalid input |
| Structure | Separate client / orders / validators / CLI layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Low-level signed REST client
│   ├── orders.py            # Order placement logic + OrderResult dataclass
│   ├── validators.py        # Input validation (raises ValueError on failure)
│   └── logging_config.py   # Dual file+console logger setup
├── cli.py                   # CLI entry point (argparse)
├── logs/
│   └── trading_bot_YYYYMMDD.log   # Auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Get Demo API Credentials

1. Visit [https://demo.binance.com](https://demo.binance.com)
2. Log in / register with your Google or GitHub account
3. Navigate to **Account → API Management** → click **Create API**
4. Give it a label (e.g. `trading_bot`) → click **Next**
5. Copy the **API Key** and **Secret Key** (secret shown only once)

### 2. Install Dependencies

```bash
# Python 3.8+ required
pip install -r requirements.txt
```

Only one dependency: `requests`.

### 3. Set Environment Variables

**Windows (CMD):**
```cmd
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_api_secret_here
```

**Linux / Mac:**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

> ⚠️ On Windows, do NOT use quotes in the `set` command — they become part of the value.

---

## How to Run

### General Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [options]
```

### Examples

#### Market BUY
```cmd
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Limit BUY
```cmd
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 70000
```

#### Limit SELL
```cmd
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3200
```

#### Stop-Market SELL (bonus order type)
```cmd
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000
```

#### Passing credentials inline (less secure)
```cmd
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### All CLI Options

| Flag | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair, e.g. `BTCUSDT` |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✅ | Order size in base asset units |
| `--price` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Trigger price |
| `--time-in-force` | Optional | `GTC` (default), `IOC`, `FOK` — LIMIT only |
| `--api-key` | If env not set | API key |
| `--api-secret` | If env not set | API secret |

---

## Sample Output

```
────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────────────

INFO  | Validated order — symbol=BTCUSDT side=BUY type=MARKET qty=0.001
INFO  | BinanceFuturesClient initialised — base URL: https://demo-fapi.binance.com
INFO  | Building MARKET order — BUY BTCUSDT qty=0.001
INFO  | Placing order — symbol: BTCUSDT | side: BUY | type: MARKET | qty: 0.001
INFO  | Request to /fapi/v1/order succeeded (HTTP 200)
INFO  | MARKET order placed: orderId=13057946461 | status=NEW | execQty=0.0000 | avgPrice=0.00

────────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID      : 13057946461
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : NEW
  Original Qty  : 0.001
  Executed Qty  : 0.000
  Avg Price     : 0.00
────────────────────────────────────────────────────────────

  ✓ Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **File handler**: DEBUG level — captures raw request params, full API responses, and all errors.
- **Console handler**: INFO level — shows only human-relevant messages.

Log format:
```
2025-04-21 09:12:04 | INFO     | trading_bot.client | Request to /fapi/v1/order succeeded (HTTP 200)
```

Sample log files from real demo runs are included in `logs/`.

---

## Assumptions

- **Demo trading only**: The base URL is set to `https://demo-fapi.binance.com` (Binance Futures Demo / Paper Trading). For testnet, change `BASE_URL` in `bot/client.py` to `https://testnet.binancefuture.com`.
- **USDT-M Futures**: All orders target the USDT-margined perpetual futures market.
- **No position management**: The bot places orders only; it does not track open positions or balances.
- **Quantity precision**: You are responsible for supplying quantities that conform to the symbol's step-size filter. The API returns `-1111` if precision is violated.
- **Time-in-force**: Defaults to `GTC` for LIMIT orders. Override with `--time-in-force IOC|FOK`.
- **Server time sync**: Client fetches server time on each signed request to avoid timestamp drift (`-1021` error).

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Prints clear message, exits with code 1 |
| Invalid symbol/side/type/qty/price | Validation error printed before any API call |
| Binance API error (e.g. -1111) | Error code + message printed, logged |
| Network timeout / connection refused | NetworkError printed, logged |
| Timestamp drift (-1021) | Fixed via server time sync in `_timestamp()` |
| Unexpected exception | Full traceback logged to file; clean message to console |

---

## Requirements

```
requests>=2.31.0
```

Python standard library only otherwise — no heavy dependencies.
