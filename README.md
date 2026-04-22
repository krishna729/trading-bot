# Binance Futures Testnet — Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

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

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / register with your GitHub account
3. Navigate to **API Key** section → generate a key pair
4. Copy the **API Key** and **Secret Key** (secret shown only once)

### 2. Install Dependencies

```bash
# Python 3.8+ required
pip install -r requirements.txt
```

Only one dependency: `requests`.

### 3. Set Environment Variables (recommended)

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

Or use a `.env` file with your preferred env loader. Alternatively, pass them as CLI flags (see examples below).

---

## How to Run

### General Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [options]
```

### Examples

#### Market BUY
```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

#### Limit SELL
```bash
python cli.py \
  --symbol ETHUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.05 \
  --price 3200
```

#### Stop-Market SELL (bonus order type)
```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 80000
```

#### Passing credentials inline (less secure)
```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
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

────────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID      : 4098273610
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Original Qty  : 0.001
  Executed Qty  : 0.001
  Avg Price     : 84321.50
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

Sample log files from real testnet runs are included in `logs/`.

---

## Assumptions

- **Testnet only**: The base URL is hardcoded to `https://testnet.binancefuture.com`. For mainnet use, change `BASE_URL` in `bot/client.py`.
- **USDT-M Futures**: All orders target the USDT-margined perpetual futures market.
- **No position management**: The bot places orders only; it does not track open positions or balances.
- **Quantity precision**: You are responsible for supplying quantities that conform to the symbol's step-size filter. The API returns `-1111` if precision is violated.
- **Time-in-force**: Defaults to `GTC` for LIMIT orders. Override with `--time-in-force IOC|FOK`.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Prints clear message, exits with code 1 |
| Invalid symbol/side/type/qty/price | Validation error printed before any API call |
| Binance API error (e.g. -1111) | Error code + message printed, logged |
| Network timeout / connection refused | NetworkError printed, logged |
| Unexpected exception | Full traceback logged to file; clean message to console |

---

## Requirements

```
requests>=2.31.0
```

Python standard library only otherwise — no heavy dependencies.
