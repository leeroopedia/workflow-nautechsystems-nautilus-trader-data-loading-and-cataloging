"""
Data transformer that wraps NautilusTrader data wranglers.

Converts pandas DataFrames into typed NautilusTrader data objects
(Bar, TradeTick, QuoteTick) using the appropriate wrangler for each data type.
"""

import logging
from typing import Any

import pandas as pd
from nautilus_trader.model.data import Bar, BarType, QuoteTick, TradeTick
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.persistence.wranglers import (
    BarDataWrangler,
    QuoteTickDataWrangler,
    TradeTickDataWrangler,
)

logger = logging.getLogger(__name__)


class DataTransformer:
    """Transform raw DataFrames into NautilusTrader data objects.

    Wraps NautilusTrader's wrangler classes to provide a unified interface
    for data transformation with logging and validation.

    Examples
    --------
    >>> transformer = DataTransformer()
    >>> bars = transformer.transform_bars(df, bar_type, instrument)
    >>> trades = transformer.transform_trade_ticks(df, instrument)
    >>> quotes = transformer.transform_quote_ticks(df, instrument)
    """

    def transform_bars(
        self,
        data: pd.DataFrame,
        bar_type: BarType,
        instrument: Instrument,
        default_volume: float = 1_000_000.0,
        ts_init_delta: int = 0,
    ) -> list[Bar]:
        """Transform a DataFrame into a list of NautilusTrader Bar objects.

        Args:
            data: DataFrame with columns [open, high, low, close, volume]
                and a DatetimeIndex named "timestamp".
            bar_type: The BarType specification (e.g. "BTCUSDT.BINANCE-1-MINUTE-LAST-EXTERNAL").
            instrument: The instrument definition for price/size precision.
            default_volume: Default volume when the volume column is missing.
            ts_init_delta: Nanosecond offset for ts_init to simulate latency.

        Returns:
            List of Bar objects sorted by timestamp.
        """
        self._validate_dataframe(data, "bar")

        logger.info(
            "Transforming %d rows into bars (type=%s, instrument=%s)",
            len(data),
            bar_type,
            instrument.id,
        )

        wrangler = BarDataWrangler(bar_type=bar_type, instrument=instrument)
        bars = wrangler.process(
            data=data,
            default_volume=default_volume,
            ts_init_delta=ts_init_delta,
        )

        logger.info("Transformed %d bars", len(bars))
        return bars

    def transform_trade_ticks(
        self,
        data: pd.DataFrame,
        instrument: Instrument,
        ts_init_delta: int = 0,
    ) -> list[TradeTick]:
        """Transform a DataFrame into a list of NautilusTrader TradeTick objects.

        Args:
            data: DataFrame with columns [price, quantity, trade_id]
                and a DatetimeIndex named "timestamp". Optional "side" column.
            instrument: The instrument definition for price/size precision.
            ts_init_delta: Nanosecond offset for ts_init to simulate latency.

        Returns:
            List of TradeTick objects sorted by timestamp.
        """
        self._validate_dataframe(data, "trade_tick")

        logger.info(
            "Transforming %d rows into trade ticks (instrument=%s)",
            len(data),
            instrument.id,
        )

        wrangler = TradeTickDataWrangler(instrument=instrument)
        ticks = wrangler.process(data=data, ts_init_delta=ts_init_delta)

        logger.info("Transformed %d trade ticks", len(ticks))
        return ticks

    def transform_quote_ticks(
        self,
        data: pd.DataFrame,
        instrument: Instrument,
        default_volume: float = 1_000_000.0,
        ts_init_delta: int = 0,
    ) -> list[QuoteTick]:
        """Transform a DataFrame into a list of NautilusTrader QuoteTick objects.

        Args:
            data: DataFrame with columns [bid_price, ask_price] and
                a DatetimeIndex named "timestamp". Optional bid_size, ask_size.
            instrument: The instrument definition for price/size precision.
            default_volume: Default size when bid_size/ask_size are missing.
            ts_init_delta: Nanosecond offset for ts_init to simulate latency.

        Returns:
            List of QuoteTick objects sorted by timestamp.
        """
        self._validate_dataframe(data, "quote_tick")

        logger.info(
            "Transforming %d rows into quote ticks (instrument=%s)",
            len(data),
            instrument.id,
        )

        wrangler = QuoteTickDataWrangler(instrument=instrument)
        ticks = wrangler.process(
            data=data,
            default_volume=default_volume,
            ts_init_delta=ts_init_delta,
        )

        logger.info("Transformed %d quote ticks", len(ticks))
        return ticks

    def _validate_dataframe(self, data: pd.DataFrame, data_type: str) -> None:
        """Validate that the DataFrame is suitable for wrangling."""
        if data.empty:
            raise ValueError(f"Cannot transform empty DataFrame for {data_type} data")

        if data.index.name != "timestamp":
            raise ValueError(
                f"DataFrame index must be named 'timestamp', got '{data.index.name}'. "
                "Use df.index.name = 'timestamp' or set_index('timestamp')."
            )

        if not isinstance(data.index, pd.DatetimeIndex):
            raise ValueError(
                f"DataFrame index must be a DatetimeIndex, got {type(data.index).__name__}"
            )
