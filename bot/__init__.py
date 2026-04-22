"""
trading_bot.bot — Binance Futures Testnet trading bot package.
"""

from .client import BinanceFuturesClient, BinanceClientError, NetworkError
from .orders import place_market_order, place_limit_order, place_stop_market_order, OrderResult
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from .logging_config import setup_logger, get_logger

__all__ = [
    "BinanceFuturesClient",
    "BinanceClientError",
    "NetworkError",
    "place_market_order",
    "place_limit_order",
    "place_stop_market_order",
    "OrderResult",
    "validate_symbol",
    "validate_side",
    "validate_order_type",
    "validate_quantity",
    "validate_price",
    "validate_stop_price",
    "setup_logger",
    "get_logger",
]
