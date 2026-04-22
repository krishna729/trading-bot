"""
Order placement logic — sits between the CLI layer and the raw API client.

Each public function:
1. Builds the correct parameter dict for the order type.
2. Calls the client.
3. Returns a normalised OrderResult dataclass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient
from .logging_config import get_logger

_log = get_logger("orders")


@dataclass
class OrderResult:
    """Normalised order result surfaced to the CLI layer."""

    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str
    time_in_force: str
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_response(cls, resp: Dict[str, Any]) -> "OrderResult":
        return cls(
            order_id=resp.get("orderId", 0),
            symbol=resp.get("symbol", ""),
            side=resp.get("side", ""),
            order_type=resp.get("type", ""),
            status=resp.get("status", ""),
            orig_qty=resp.get("origQty", "0"),
            executed_qty=resp.get("executedQty", "0"),
            avg_price=resp.get("avgPrice", "0"),
            price=resp.get("price", "0"),
            time_in_force=resp.get("timeInForce", ""),
            raw=resp,
        )

    def summary(self) -> str:
        """Human-readable one-liner for logging."""
        return (
            f"orderId={self.order_id} | status={self.status} | "
            f"execQty={self.executed_qty} | avgPrice={self.avg_price}"
        )


# ---------------------------------------------------------------------------
# Order placement functions
# ---------------------------------------------------------------------------


def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> OrderResult:
    """
    Place a MARKET order on Binance Futures.

    Parameters
    ----------
    client:   Authenticated BinanceFuturesClient instance.
    symbol:   Trading pair, e.g. 'BTCUSDT'.
    side:     'BUY' or 'SELL'.
    quantity: Order size in base asset units.
    """
    _log.info(
        "Building MARKET order — %s %s qty=%s", side, symbol, quantity
    )
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": str(quantity),
    }
    resp = client.place_order(**params)
    result = OrderResult.from_response(resp)
    _log.info("MARKET order placed: %s", result.summary())
    return result


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> OrderResult:
    """
    Place a LIMIT order on Binance Futures.

    Parameters
    ----------
    client:        Authenticated BinanceFuturesClient instance.
    symbol:        Trading pair, e.g. 'BTCUSDT'.
    side:          'BUY' or 'SELL'.
    quantity:      Order size in base asset units.
    price:         Limit price.
    time_in_force: 'GTC' (default), 'IOC', or 'FOK'.
    """
    _log.info(
        "Building LIMIT order — %s %s qty=%s @ %s", side, symbol, quantity, price
    )
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": str(quantity),
        "price": str(price),
        "timeInForce": time_in_force,
    }
    resp = client.place_order(**params)
    result = OrderResult.from_response(resp)
    _log.info("LIMIT order placed: %s", result.summary())
    return result


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> OrderResult:
    """
    Place a STOP_MARKET order on Binance Futures (bonus order type).

    The order triggers a market execution once the stop price is touched.

    Parameters
    ----------
    client:     Authenticated BinanceFuturesClient instance.
    symbol:     Trading pair, e.g. 'BTCUSDT'.
    side:       'BUY' or 'SELL'.
    quantity:   Order size in base asset units.
    stop_price: Price that triggers the market order.
    """
    _log.info(
        "Building STOP_MARKET order — %s %s qty=%s stopPrice=%s",
        side, symbol, quantity, stop_price,
    )
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "quantity": str(quantity),
        "stopPrice": str(stop_price),
    }
    resp = client.place_order(**params)
    result = OrderResult.from_response(resp)
    _log.info("STOP_MARKET order placed: %s", result.summary())
    return result
