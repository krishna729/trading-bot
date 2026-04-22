#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
    python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.01 --price 3000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000

Environment variables (preferred over CLI flags for secrets):
    BINANCE_API_KEY
    BINANCE_API_SECRET
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from decimal import Decimal

from bot import (
    BinanceFuturesClient,
    BinanceClientError,
    NetworkError,
    place_market_order,
    place_limit_order,
    place_stop_market_order,
    OrderResult,
    setup_logger,
    get_logger,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

# Initialise logging before anything else.
setup_logger()
_log = get_logger("cli")

# ---------------------------------------------------------------------------
# ANSI colour helpers (degrade gracefully on non-TTY terminals)
# ---------------------------------------------------------------------------

_USE_COLOUR = sys.stdout.isatty()

def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _USE_COLOUR else text

GREEN  = lambda t: _c("92", t)
RED    = lambda t: _c("91", t)
YELLOW = lambda t: _c("93", t)
CYAN   = lambda t: _c("96", t)
BOLD   = lambda t: _c("1",  t)
DIM    = lambda t: _c("2",  t)


# ---------------------------------------------------------------------------
# Pretty-print helpers
# ---------------------------------------------------------------------------

def _divider(char: str = "─", width: int = 60) -> str:
    return DIM(char * width)


def _print_request_summary(args: argparse.Namespace) -> None:
    print()
    print(_divider())
    print(BOLD("  ORDER REQUEST SUMMARY"))
    print(_divider())
    print(f"  Symbol     : {CYAN(args.symbol)}")
    print(f"  Side       : {GREEN(args.side) if args.side == 'BUY' else RED(args.side)}")
    print(f"  Type       : {YELLOW(args.type)}")
    print(f"  Quantity   : {args.quantity}")
    if args.type == "LIMIT":
        print(f"  Price      : {args.price}")
    if args.type == "STOP_MARKET":
        print(f"  Stop Price : {args.stop_price}")
    print(_divider())
    print()


def _print_order_result(result: OrderResult) -> None:
    print(_divider())
    print(BOLD("  ORDER RESPONSE"))
    print(_divider())
    print(f"  Order ID      : {BOLD(str(result.order_id))}")
    print(f"  Symbol        : {result.symbol}")
    print(f"  Side          : {GREEN(result.side) if result.side == 'BUY' else RED(result.side)}")
    print(f"  Type          : {result.order_type}")
    print(f"  Status        : {YELLOW(result.status)}")
    print(f"  Original Qty  : {result.orig_qty}")
    print(f"  Executed Qty  : {result.executed_qty}")
    print(f"  Avg Price     : {result.avg_price}")
    if result.price and result.price != "0":
        print(f"  Limit Price   : {result.price}")
    if result.time_in_force:
        print(f"  Time in Force : {result.time_in_force}")
    print(_divider())
    print()
    print(GREEN("  ✓ Order placed successfully!"))
    print()


def _print_error(label: str, message: str) -> None:
    print()
    print(_divider())
    print(RED(f"  ✗ {label}"))
    print(_divider())
    print(f"  {message}")
    print(_divider())
    print()


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Binance Futures Testnet — Trading Bot CLI
            ─────────────────────────────────────────
            Places MARKET, LIMIT, and STOP_MARKET orders on the USDT-M testnet.

            API credentials can be supplied via environment variables (recommended):
              BINANCE_API_KEY
              BINANCE_API_SECRET

            Or via --api-key / --api-secret flags (less secure).
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              # Market BUY
              python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

              # Limit SELL
              python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

              # Stop-Market SELL (bonus)
              python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000
            """
        ),
    )

    # --- Credentials ---
    creds = parser.add_argument_group("API Credentials")
    creds.add_argument("--api-key",    default=os.getenv("BINANCE_API_KEY"),    metavar="KEY",
                       help="Binance Futures Testnet API key (or set BINANCE_API_KEY env var).")
    creds.add_argument("--api-secret", default=os.getenv("BINANCE_API_SECRET"), metavar="SECRET",
                       help="Binance Futures Testnet API secret (or set BINANCE_API_SECRET env var).")

    # --- Order parameters ---
    order = parser.add_argument_group("Order Parameters")
    order.add_argument("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT.")
    order.add_argument("--side",       required=True,  help="BUY or SELL.")
    order.add_argument("--type",       required=True,  dest="type",
                       help="Order type: MARKET | LIMIT | STOP_MARKET.")
    order.add_argument("--quantity",   required=True,  help="Order size in base asset units.")
    order.add_argument("--price",      default=None,   help="Limit price (required for LIMIT orders).")
    order.add_argument("--stop-price", default=None,   dest="stop_price",
                       help="Stop price (required for STOP_MARKET orders).")
    order.add_argument("--time-in-force", default="GTC", dest="time_in_force",
                       help="Time-in-force for LIMIT orders: GTC (default) | IOC | FOK.")

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    _log.debug("Raw CLI args: %s", vars(args))

    # --- Validate credentials ---
    if not args.api_key or not args.api_secret:
        _print_error(
            "Missing API credentials",
            "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables,\n"
            "  or pass --api-key and --api-secret flags.",
        )
        _log.error("API credentials not provided.")
        sys.exit(1)

    # --- Validate order parameters ---
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.type)
        quantity   = validate_quantity(args.quantity)
        price      = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        _print_error("Validation Error", str(exc))
        _log.error("Input validation failed: %s", exc)
        sys.exit(1)

    # Mutate args for pretty-printing with normalised values.
    args.symbol     = symbol
    args.side       = side
    args.type       = order_type
    args.quantity   = quantity
    args.price      = price
    args.stop_price = stop_price

    _print_request_summary(args)
    _log.info(
        "Validated order — symbol=%s side=%s type=%s qty=%s",
        symbol, side, order_type, quantity,
    )

    # --- Initialise client ---
    try:
        client = BinanceFuturesClient(api_key=args.api_key, api_secret=args.api_secret)
    except ValueError as exc:
        _print_error("Client Initialisation Error", str(exc))
        sys.exit(1)

    # --- Place order ---
    try:
        if order_type == "MARKET":
            result = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            result = place_limit_order(
                client, symbol, side, quantity,
                price=price,  # type: ignore[arg-type]
                time_in_force=args.time_in_force.upper(),
            )
        elif order_type == "STOP_MARKET":
            result = place_stop_market_order(
                client, symbol, side, quantity,
                stop_price=stop_price,  # type: ignore[arg-type]
            )
        else:
            _print_error("Unsupported Order Type", f"'{order_type}' is not handled.")
            sys.exit(1)

    except BinanceClientError as exc:
        _print_error(
            f"Binance API Error (code {exc.code})",
            exc.message,
        )
        _log.error("Binance API error placing order: code=%s msg=%s", exc.code, exc.message)
        sys.exit(1)

    except NetworkError as exc:
        _print_error("Network Error", str(exc))
        _log.error("Network error placing order: %s", exc)
        sys.exit(1)

    except Exception as exc:  # noqa: BLE001
        _print_error("Unexpected Error", str(exc))
        _log.exception("Unexpected error placing order: %s", exc)
        sys.exit(1)

    _print_order_result(result)
    _log.info("CLI session completed successfully — orderId=%s", result.order_id)


if __name__ == "__main__":
    main()
