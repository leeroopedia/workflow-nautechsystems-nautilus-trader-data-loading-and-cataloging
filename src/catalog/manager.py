"""
Catalog manager for ParquetDataCatalog operations.

Provides a high-level interface for initializing, writing to, and querying
a NautilusTrader ParquetDataCatalog.
"""

import logging
from pathlib import Path
from typing import Any

from nautilus_trader.model.data import Bar, BarType, QuoteTick, TradeTick
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.persistence.catalog.parquet import ParquetDataCatalog

logger = logging.getLogger(__name__)


class CatalogManager:
    """Manage a ParquetDataCatalog for reading and writing NautilusTrader data.

    Wraps ParquetDataCatalog with logging, validation, and convenience methods
    for common catalog operations.

    Examples
    --------
    >>> manager = CatalogManager("./data_catalog")
    >>> manager.write_instruments([instrument])
    >>> manager.write_bars(bars)
    >>> instruments = manager.query_instruments()
    >>> bars = manager.query_bars(bar_types=["BTCUSDT.BINANCE-1-MINUTE-LAST-EXTERNAL"])
    """

    def __init__(
        self,
        path: str | Path,
        fs_protocol: str = "file",
        fs_storage_options: dict[str, Any] | None = None,
        max_rows_per_group: int = 5_000,
    ) -> None:
        """Initialize the catalog manager.

        Args:
            path: Root path for the Parquet data catalog.
            fs_protocol: Filesystem protocol ("file", "s3", "gcs").
            fs_storage_options: Storage options for the filesystem.
            max_rows_per_group: Maximum rows per Parquet row group.
        """
        self.path = str(Path(path).resolve())
        self.fs_protocol = fs_protocol

        logger.info("Initializing ParquetDataCatalog at: %s", self.path)
        self.catalog = ParquetDataCatalog(
            path=self.path,
            fs_protocol=fs_protocol,
            fs_storage_options=fs_storage_options,
            max_rows_per_group=max_rows_per_group,
        )
        logger.info("Catalog initialized successfully")

    def write_instruments(self, instruments: list[Instrument]) -> None:
        """Write instrument definitions to the catalog.

        Instruments should be written before their associated data so that
        the catalog can correctly resolve instrument references.

        Args:
            instruments: List of NautilusTrader Instrument objects.
        """
        if not instruments:
            logger.warning("No instruments to write")
            return

        logger.info("Writing %d instrument(s) to catalog", len(instruments))
        self.catalog.write_data(instruments)
        for inst in instruments:
            logger.debug("  Wrote instrument: %s", inst.id)

    def write_bars(self, bars: list[Bar]) -> None:
        """Write bar data to the catalog.

        Args:
            bars: List of NautilusTrader Bar objects.
        """
        if not bars:
            logger.warning("No bars to write")
            return

        logger.info("Writing %d bar(s) to catalog", len(bars))
        self.catalog.write_data(bars)
        logger.info("Bars written successfully")

    def write_trade_ticks(self, ticks: list[TradeTick]) -> None:
        """Write trade tick data to the catalog.

        Args:
            ticks: List of NautilusTrader TradeTick objects.
        """
        if not ticks:
            logger.warning("No trade ticks to write")
            return

        logger.info("Writing %d trade tick(s) to catalog", len(ticks))
        self.catalog.write_data(ticks)
        logger.info("Trade ticks written successfully")

    def write_quote_ticks(self, ticks: list[QuoteTick]) -> None:
        """Write quote tick data to the catalog.

        Args:
            ticks: List of NautilusTrader QuoteTick objects.
        """
        if not ticks:
            logger.warning("No quote ticks to write")
            return

        logger.info("Writing %d quote tick(s) to catalog", len(ticks))
        self.catalog.write_data(ticks)
        logger.info("Quote ticks written successfully")

    def query_instruments(
        self,
        instrument_type: type | None = None,
        instrument_ids: list[str] | None = None,
    ) -> list[Instrument]:
        """Query instruments stored in the catalog.

        Args:
            instrument_type: Optional instrument type filter.
            instrument_ids: Optional list of instrument ID strings to filter by.

        Returns:
            List of matching Instrument objects.
        """
        logger.info("Querying instruments (type=%s, ids=%s)", instrument_type, instrument_ids)
        instruments = self.catalog.instruments(
            instrument_type=instrument_type,
            instrument_ids=instrument_ids,
        )
        logger.info("Found %d instrument(s)", len(instruments))
        return instruments

    def query_bars(
        self,
        bar_types: list[str] | None = None,
        instrument_ids: list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> list[Bar]:
        """Query bar data from the catalog.

        Args:
            bar_types: Optional list of bar type strings to filter by.
            instrument_ids: Optional list of instrument ID strings.
            start: Start datetime string for time-range filtering.
            end: End datetime string for time-range filtering.

        Returns:
            List of matching Bar objects sorted by timestamp.
        """
        logger.info(
            "Querying bars (bar_types=%s, instruments=%s, start=%s, end=%s)",
            bar_types, instrument_ids, start, end,
        )
        bars = self.catalog.bars(
            bar_types=bar_types,
            instrument_ids=instrument_ids,
            start=start,
            end=end,
        )
        logger.info("Found %d bar(s)", len(bars))
        return bars

    def query_trade_ticks(
        self,
        instrument_ids: list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> list[TradeTick]:
        """Query trade tick data from the catalog.

        Args:
            instrument_ids: Optional list of instrument ID strings.
            start: Start datetime string for time-range filtering.
            end: End datetime string for time-range filtering.

        Returns:
            List of matching TradeTick objects sorted by timestamp.
        """
        logger.info(
            "Querying trade ticks (instruments=%s, start=%s, end=%s)",
            instrument_ids, start, end,
        )
        ticks = self.catalog.trade_ticks(
            instrument_ids=instrument_ids,
            start=start,
            end=end,
        )
        logger.info("Found %d trade tick(s)", len(ticks))
        return ticks

    def query_quote_ticks(
        self,
        instrument_ids: list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> list[QuoteTick]:
        """Query quote tick data from the catalog.

        Args:
            instrument_ids: Optional list of instrument ID strings.
            start: Start datetime string for time-range filtering.
            end: End datetime string for time-range filtering.

        Returns:
            List of matching QuoteTick objects sorted by timestamp.
        """
        logger.info(
            "Querying quote ticks (instruments=%s, start=%s, end=%s)",
            instrument_ids, start, end,
        )
        ticks = self.catalog.quote_ticks(
            instrument_ids=instrument_ids,
            start=start,
            end=end,
        )
        logger.info("Found %d quote tick(s)", len(ticks))
        return ticks

    def list_data_types(self) -> list[str]:
        """List all data types stored in the catalog.

        Returns:
            List of data type name strings.
        """
        data_types = self.catalog.list_data_types()
        logger.info("Catalog contains data types: %s", data_types)
        return data_types

    def summary(self) -> dict[str, Any]:
        """Generate a summary of the catalog contents.

        Returns:
            Dictionary with counts of instruments, bars, trade ticks,
            and quote ticks in the catalog.
        """
        instruments = self.query_instruments()
        data_types = self.list_data_types()

        summary = {
            "catalog_path": self.path,
            "fs_protocol": self.fs_protocol,
            "instrument_count": len(instruments),
            "instrument_ids": [str(i.id) for i in instruments],
            "data_types": data_types,
        }

        logger.info("Catalog summary: %s", summary)
        return summary
