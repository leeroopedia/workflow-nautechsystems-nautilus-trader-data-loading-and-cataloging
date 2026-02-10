"""
Instrument factory for creating NautilusTrader instrument definitions.

Provides utilities to create instrument objects from configuration dicts
or from the built-in TestInstrumentProvider for common trading pairs.
"""

import logging
from decimal import Decimal
from typing import Any

import pandas as pd
from nautilus_trader.model.currencies import BTC, ETH, USD, USDT
from nautilus_trader.model.enums import AssetClass
from nautilus_trader.model.identifiers import InstrumentId, Symbol, Venue
from nautilus_trader.model.instruments import CurrencyPair, FuturesContract
from nautilus_trader.model.objects import Currency, Money, Price, Quantity
from nautilus_trader.test_kit.providers import TestInstrumentProvider

logger = logging.getLogger(__name__)

# Map of common currency strings to NautilusTrader Currency objects
CURRENCY_MAP = {
    "USD": USD,
    "USDT": USDT,
    "BTC": BTC,
    "ETH": ETH,
}


class InstrumentFactory:
    """Factory for creating NautilusTrader instrument definitions.

    Supports creation from:
    - Built-in test instrument providers (for common crypto/FX pairs)
    - Configuration dictionaries (for custom instruments)

    Examples
    --------
    >>> factory = InstrumentFactory()
    >>> btcusdt = factory.create_from_provider("btcusdt_binance")
    >>> custom = factory.create_from_config({
    ...     "type": "currency_pair",
    ...     "symbol": "BTCUSDT",
    ...     "venue": "BINANCE",
    ...     "base_currency": "BTC",
    ...     "quote_currency": "USDT",
    ...     "price_precision": 2,
    ...     "size_precision": 6,
    ... })
    """

    # Built-in provider methods mapped by name
    PROVIDER_METHODS = {
        "btcusdt_binance": TestInstrumentProvider.btcusdt_binance,
        "ethusdt_binance": TestInstrumentProvider.ethusdt_binance,
        "adabtc_binance": TestInstrumentProvider.adabtc_binance,
        "audusd_sim": lambda: TestInstrumentProvider.default_fx_ccy("AUD/USD"),
        "eurusd_sim": lambda: TestInstrumentProvider.default_fx_ccy("EUR/USD"),
        "gbpusd_sim": lambda: TestInstrumentProvider.default_fx_ccy("GBP/USD"),
        "usdjpy_sim": lambda: TestInstrumentProvider.default_fx_ccy("USD/JPY"),
    }

    def create_from_provider(self, name: str) -> Any:
        """Create an instrument from the built-in TestInstrumentProvider.

        Args:
            name: Provider method name (e.g. "btcusdt_binance", "audusd_sim").

        Returns:
            A NautilusTrader Instrument instance.

        Raises:
            ValueError: If the provider name is not recognized.
        """
        if name not in self.PROVIDER_METHODS:
            available = ", ".join(sorted(self.PROVIDER_METHODS.keys()))
            raise ValueError(
                f"Unknown provider instrument '{name}'. Available: {available}"
            )
        instrument = self.PROVIDER_METHODS[name]()
        logger.info("Created instrument from provider: %s -> %s", name, instrument.id)
        return instrument

    def create_from_config(self, config: dict[str, Any]) -> Any:
        """Create an instrument from a configuration dictionary.

        Args:
            config: Dictionary with instrument parameters. Required keys depend
                on the instrument type ("currency_pair" or "futures_contract").

        Returns:
            A NautilusTrader Instrument instance.

        Raises:
            ValueError: If the instrument type is not supported.
        """
        inst_type = config.get("type", "currency_pair")

        if inst_type == "currency_pair":
            return self._create_currency_pair(config)
        elif inst_type == "futures_contract":
            return self._create_futures_contract(config)
        else:
            raise ValueError(f"Unsupported instrument type: {inst_type}")

    def _create_currency_pair(self, config: dict[str, Any]) -> CurrencyPair:
        """Create a CurrencyPair instrument from config."""
        symbol = config["symbol"]
        venue = config["venue"]
        price_prec = config.get("price_precision", 2)
        size_prec = config.get("size_precision", 6)

        base_currency = self._resolve_currency(config["base_currency"])
        quote_currency = self._resolve_currency(config["quote_currency"])

        instrument = CurrencyPair(
            instrument_id=InstrumentId(
                symbol=Symbol(symbol),
                venue=Venue(venue),
            ),
            raw_symbol=Symbol(symbol),
            base_currency=base_currency,
            quote_currency=quote_currency,
            price_precision=price_prec,
            size_precision=size_prec,
            price_increment=Price(10 ** (-price_prec), precision=price_prec),
            size_increment=Quantity(10 ** (-size_prec), precision=size_prec),
            lot_size=None,
            max_quantity=Quantity.from_int(9_000_000),
            min_quantity=Quantity(10 ** (-size_prec), precision=size_prec),
            max_notional=None,
            min_notional=None,
            max_price=Price(1_000_000, precision=price_prec),
            min_price=Price(10 ** (-price_prec), precision=price_prec),
            margin_init=Decimal(0),
            margin_maint=Decimal(0),
            maker_fee=Decimal(config.get("maker_fee", "0.001")),
            taker_fee=Decimal(config.get("taker_fee", "0.001")),
            ts_event=0,
            ts_init=0,
        )
        logger.info("Created currency pair: %s", instrument.id)
        return instrument

    def _create_futures_contract(self, config: dict[str, Any]) -> FuturesContract:
        """Create a FuturesContract instrument from config."""
        symbol = config["symbol"]
        venue = config["venue"]
        price_prec = config.get("price_precision", 5)
        size_prec = config.get("size_precision", 0)
        currency = self._resolve_currency(config.get("currency", "USD"))
        expiry_str = config.get("expiry", "2024-03-15")

        instrument = FuturesContract(
            instrument_id=InstrumentId(
                symbol=Symbol(symbol),
                venue=Venue(venue),
            ),
            raw_symbol=Symbol(symbol),
            asset_class=AssetClass.FX,
            currency=currency,
            price_precision=price_prec,
            size_precision=size_prec,
            price_increment=Price(10 ** (-price_prec), precision=price_prec),
            size_increment=Quantity(1, precision=size_prec),
            multiplier=Quantity.from_str("125000"),
            lot_size=Quantity.from_int(1),
            underlying=f"{symbol[:3]}/{symbol[3:6]}" if len(symbol) >= 6 else symbol,
            activation_ns=0,
            expiration_ns=int(pd.Timestamp(expiry_str, tz="UTC").value),
            max_quantity=None,
            min_quantity=Quantity.from_int(1),
            max_price=None,
            min_price=None,
            margin_init=Decimal(config.get("margin_init", "0.05")),
            margin_maint=Decimal(config.get("margin_maint", "0.02")),
            maker_fee=Decimal(config.get("maker_fee", "0.0002")),
            taker_fee=Decimal(config.get("taker_fee", "0.0004")),
            ts_event=0,
            ts_init=0,
        )
        logger.info("Created futures contract: %s", instrument.id)
        return instrument

    def _resolve_currency(self, currency_str: str) -> Currency:
        """Resolve a currency string to a NautilusTrader Currency object."""
        if currency_str in CURRENCY_MAP:
            return CURRENCY_MAP[currency_str]
        return Currency.from_str(currency_str)
