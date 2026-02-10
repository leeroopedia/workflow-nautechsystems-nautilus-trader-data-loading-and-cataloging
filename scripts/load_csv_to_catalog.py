#!/usr/bin/env python3
"""
Load a single CSV file into a ParquetDataCatalog.

A standalone script for quick one-off data ingestion without needing
a full pipeline configuration.

Usage:
    python scripts/load_csv_to_catalog.py \\
        --csv-path data/bars.csv \\
        --data-type bars \\
        --instrument btcusdt_binance \\
        --catalog-path ./data_catalog

    python scripts/load_csv_to_catalog.py \\
        --csv-path data/trades.csv \\
        --data-type trade_ticks \\
        --instrument ethusdt_binance \\
        --catalog-path ./data_catalog

    python scripts/load_csv_to_catalog.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nautilus_trader.model.data import BarType

from src.catalog.manager import CatalogManager
from src.instruments.factory import InstrumentFactory
from src.loaders.csv_loader import CSVDataLoader
from src.wranglers.transformer import DataTransformer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load a CSV file into a NautilusTrader ParquetDataCatalog.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--csv-path",
        type=str,
        required=True,
        help="Path to the source CSV file",
    )
    parser.add_argument(
        "--data-type",
        type=str,
        required=True,
        choices=["bars", "trade_ticks", "quote_ticks"],
        help="Type of market data in the CSV",
    )
    parser.add_argument(
        "--instrument",
        type=str,
        required=True,
        help="Instrument name from built-in provider (e.g. btcusdt_binance)",
    )
    parser.add_argument(
        "--catalog-path",
        type=str,
        default="./data_catalog",
        help="Path to the ParquetDataCatalog directory (default: ./data_catalog)",
    )
    parser.add_argument(
        "--bar-spec",
        type=str,
        default="1-MINUTE-LAST",
        help="Bar specification string (default: 1-MINUTE-LAST). Used only for bars.",
    )
    parser.add_argument(
        "--separator",
        type=str,
        default=",",
        help="CSV column separator (default: ',')",
    )
    parser.add_argument(
        "--timestamp-column",
        type=str,
        default="timestamp",
        help="Name of the timestamp column (default: timestamp)",
    )
    parser.add_argument(
        "--timestamp-format",
        type=str,
        default=None,
        help="Timestamp format string (default: auto-detect)",
    )
    args = parser.parse_args()

    # Create components
    factory = InstrumentFactory()
    loader = CSVDataLoader()
    transformer = DataTransformer()

    # Step 1: Resolve instrument
    instrument = factory.create_from_provider(args.instrument)

    # Step 4: Initialize catalog
    manager = CatalogManager(path=args.catalog_path)

    # Step 5a: Write instrument
    manager.write_instruments([instrument])

    # Steps 2-3-5b: Load, transform, write
    if args.data_type == "bars":
        df = loader.load_bars(
            args.csv_path,
            separator=args.separator,
            timestamp_column=args.timestamp_column,
            timestamp_format=args.timestamp_format,
        )
        bar_type_str = f"{instrument.id}-{args.bar_spec}-EXTERNAL"
        bar_type = BarType.from_str(bar_type_str)
        bars = transformer.transform_bars(df, bar_type, instrument)
        manager.write_bars(bars)
        logger.info("Wrote %d bars to catalog", len(bars))

    elif args.data_type == "trade_ticks":
        df = loader.load_trade_ticks(
            args.csv_path,
            separator=args.separator,
            timestamp_column=args.timestamp_column,
            timestamp_format=args.timestamp_format,
        )
        ticks = transformer.transform_trade_ticks(df, instrument)
        manager.write_trade_ticks(ticks)
        logger.info("Wrote %d trade ticks to catalog", len(ticks))

    elif args.data_type == "quote_ticks":
        df = loader.load_quote_ticks(
            args.csv_path,
            separator=args.separator,
            timestamp_column=args.timestamp_column,
            timestamp_format=args.timestamp_format,
        )
        ticks = transformer.transform_quote_ticks(df, instrument)
        manager.write_quote_ticks(ticks)
        logger.info("Wrote %d quote ticks to catalog", len(ticks))

    # Step 6: Summary
    summary = manager.summary()
    logger.info("Catalog now contains %d instrument(s)", summary["instrument_count"])


if __name__ == "__main__":
    main()
