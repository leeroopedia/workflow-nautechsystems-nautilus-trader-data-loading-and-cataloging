#!/usr/bin/env python3
"""
Query and inspect a ParquetDataCatalog.

Usage:
    python scripts/query_catalog.py --catalog-path ./data_catalog
    python scripts/query_catalog.py --catalog-path ./data_catalog --instruments
    python scripts/query_catalog.py --catalog-path ./data_catalog --bars --bar-type "BTCUSDT.BINANCE-1-MINUTE-LAST-EXTERNAL"
    python scripts/query_catalog.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.catalog.manager import CatalogManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query and inspect a NautilusTrader ParquetDataCatalog.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--catalog-path",
        type=str,
        required=True,
        help="Path to the ParquetDataCatalog directory",
    )
    parser.add_argument(
        "--instruments",
        action="store_true",
        help="List all instruments in the catalog",
    )
    parser.add_argument(
        "--bars",
        action="store_true",
        help="Query bar data from the catalog",
    )
    parser.add_argument(
        "--trade-ticks",
        action="store_true",
        help="Query trade tick data from the catalog",
    )
    parser.add_argument(
        "--quote-ticks",
        action="store_true",
        help="Query quote tick data from the catalog",
    )
    parser.add_argument(
        "--bar-type",
        type=str,
        default=None,
        help="Filter bars by bar type string",
    )
    parser.add_argument(
        "--instrument-id",
        type=str,
        default=None,
        help="Filter by instrument ID string",
    )
    parser.add_argument(
        "--start",
        type=str,
        default=None,
        help="Start datetime filter (ISO 8601 format)",
    )
    parser.add_argument(
        "--end",
        type=str,
        default=None,
        help="End datetime filter (ISO 8601 format)",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        default=True,
        help="Show catalog summary (default if no other query specified)",
    )
    args = parser.parse_args()

    manager = CatalogManager(path=args.catalog_path)

    # Build instrument filter
    inst_ids = [args.instrument_id] if args.instrument_id else None

    if args.instruments:
        instruments = manager.query_instruments(instrument_ids=inst_ids)
        print(f"\nInstruments ({len(instruments)}):")
        for inst in instruments:
            print(f"  {inst.id} (type={type(inst).__name__})")

    if args.bars:
        bar_types = [args.bar_type] if args.bar_type else None
        bars = manager.query_bars(
            bar_types=bar_types,
            instrument_ids=inst_ids,
            start=args.start,
            end=args.end,
        )
        print(f"\nBars ({len(bars)}):")
        if bars:
            print(f"  First: {bars[0]}")
            print(f"  Last:  {bars[-1]}")

    if args.trade_ticks:
        ticks = manager.query_trade_ticks(
            instrument_ids=inst_ids,
            start=args.start,
            end=args.end,
        )
        print(f"\nTrade Ticks ({len(ticks)}):")
        if ticks:
            print(f"  First: {ticks[0]}")
            print(f"  Last:  {ticks[-1]}")

    if args.quote_ticks:
        ticks = manager.query_quote_ticks(
            instrument_ids=inst_ids,
            start=args.start,
            end=args.end,
        )
        print(f"\nQuote Ticks ({len(ticks)}):")
        if ticks:
            print(f"  First: {ticks[0]}")
            print(f"  Last:  {ticks[-1]}")

    if args.summary:
        summary = manager.summary()
        print(f"\nCatalog Summary:")
        print(f"  Path: {summary['catalog_path']}")
        print(f"  Protocol: {summary['fs_protocol']}")
        print(f"  Instruments: {summary['instrument_count']}")
        for inst_id in summary["instrument_ids"]:
            print(f"    - {inst_id}")
        print(f"  Data types: {summary['data_types']}")


if __name__ == "__main__":
    main()
