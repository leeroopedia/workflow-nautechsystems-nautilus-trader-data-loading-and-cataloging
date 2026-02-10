"""
Main pipeline orchestrator for the data loading and cataloging workflow.

Coordinates the full ETL flow:
1. Define instruments
2. Load raw data from CSV
3. Transform with wranglers
4. Initialize catalog
5. Write data
6. Query and validate
"""

import logging
from pathlib import Path
from typing import Any

from nautilus_trader.model.data import BarType

from src.catalog.manager import CatalogManager
from src.instruments.factory import InstrumentFactory
from src.loaders.csv_loader import CSVDataLoader
from src.utils.config_loader import load_config
from src.wranglers.transformer import DataTransformer

logger = logging.getLogger(__name__)


class DataPipeline:
    """Orchestrate the full data loading and cataloging pipeline.

    Coordinates instrument definition, data loading, transformation,
    catalog persistence, and validation across all configured data sources.

    Examples
    --------
    >>> pipeline = DataPipeline("config/pipeline_config.yaml")
    >>> pipeline.run()
    >>> summary = pipeline.get_summary()
    """

    def __init__(self, config_path: str | Path) -> None:
        """Initialize the pipeline from a YAML config file.

        Args:
            config_path: Path to the pipeline configuration YAML.
        """
        self.config = load_config(config_path)
        self.instrument_factory = InstrumentFactory()
        self.loader = CSVDataLoader()
        self.transformer = DataTransformer()
        self.catalog_manager: CatalogManager | None = None

        # Resolved instruments keyed by their config name
        self._instruments: dict[str, Any] = {}

    def run(self) -> None:
        """Execute the full pipeline: instruments -> load -> transform -> catalog.

        This runs all six workflow steps sequentially:
        1. Define instrument specifications
        2. Load raw data from external sources
        3. Transform data using wranglers
        4. Initialize the ParquetDataCatalog
        5. Write data to the catalog
        6. Query and validate catalog data
        """
        logger.info("=" * 60)
        logger.info("Starting Data Loading and Cataloging Pipeline")
        logger.info("=" * 60)

        # Step 1: Define instruments
        self._step_define_instruments()

        # Step 4: Initialize catalog (before writing)
        self._step_init_catalog()

        # Step 5a: Write instruments to catalog
        assert self.catalog_manager is not None
        instruments_list = list(self._instruments.values())
        self.catalog_manager.write_instruments(instruments_list)

        # Steps 2, 3, 5b: For each data source: load, transform, write
        data_sources = self.config.get("data_sources", [])
        for source_config in data_sources:
            self._process_data_source(source_config)

        # Step 6: Validate
        self._step_validate()

        logger.info("=" * 60)
        logger.info("Pipeline completed successfully")
        logger.info("=" * 60)

    def _step_define_instruments(self) -> None:
        """Step 1: Create instrument definitions from config."""
        logger.info("-" * 40)
        logger.info("Step 1: Define Instrument Specifications")
        logger.info("-" * 40)

        instruments_config = self.config.get("instruments", [])
        for inst_conf in instruments_config:
            name = inst_conf["name"]
            instrument = self.instrument_factory.create_from_config(inst_conf)
            self._instruments[name] = instrument
            logger.info("  Defined instrument: %s -> %s", name, instrument.id)

        logger.info("Total instruments defined: %d", len(self._instruments))

    def _step_init_catalog(self) -> None:
        """Step 4: Initialize the ParquetDataCatalog."""
        logger.info("-" * 40)
        logger.info("Step 4: Initialize ParquetDataCatalog")
        logger.info("-" * 40)

        catalog_config = self.config.get("catalog", {})
        self.catalog_manager = CatalogManager(
            path=catalog_config.get("path", "./data_catalog"),
            fs_protocol=catalog_config.get("fs_protocol", "file"),
            max_rows_per_group=catalog_config.get("max_rows_per_group", 5_000),
        )

    def _process_data_source(self, source_config: dict[str, Any]) -> None:
        """Process a single data source: load, transform, and write."""
        name = source_config["name"]
        data_type = source_config["data_type"]
        instrument_name = source_config["instrument"]
        file_path = source_config["file_path"]

        logger.info("-" * 40)
        logger.info("Processing data source: %s", name)
        logger.info("-" * 40)

        # Resolve instrument
        if instrument_name not in self._instruments:
            raise ValueError(
                f"Instrument '{instrument_name}' referenced by data source "
                f"'{name}' not found. Available: {list(self._instruments.keys())}"
            )
        instrument = self._instruments[instrument_name]

        # Get CSV options
        csv_opts = source_config.get("csv_options", {})
        separator = csv_opts.get("separator", ",")
        ts_col = csv_opts.get("timestamp_column", "timestamp")
        ts_fmt = csv_opts.get("timestamp_format")
        col_mapping = csv_opts.get("column_mapping")

        # Get wrangler options
        wrangler_config = self.config.get("wrangler", {})
        ts_init_delta = wrangler_config.get("ts_init_delta", 0)
        default_volume = wrangler_config.get("default_volume", 1_000_000.0)

        assert self.catalog_manager is not None

        # Step 2: Load raw data
        logger.info("Step 2: Loading raw data from %s", file_path)
        if data_type == "bars":
            df = self.loader.load_bars(
                file_path, separator=separator,
                timestamp_column=ts_col, timestamp_format=ts_fmt,
                column_mapping=col_mapping,
            )
            # Step 3: Transform
            bar_spec = source_config.get("bar_spec", "1-MINUTE-LAST")
            bar_type_str = f"{instrument.id}-{bar_spec}-EXTERNAL"
            bar_type = BarType.from_str(bar_type_str)
            logger.info("Step 3: Transforming with BarDataWrangler (type=%s)", bar_type)
            bars = self.transformer.transform_bars(
                df, bar_type, instrument,
                default_volume=default_volume, ts_init_delta=ts_init_delta,
            )
            # Step 5: Write
            logger.info("Step 5: Writing %d bars to catalog", len(bars))
            self.catalog_manager.write_bars(bars)

        elif data_type == "trade_ticks":
            df = self.loader.load_trade_ticks(
                file_path, separator=separator,
                timestamp_column=ts_col, timestamp_format=ts_fmt,
                column_mapping=col_mapping,
            )
            logger.info("Step 3: Transforming with TradeTickDataWrangler")
            ticks = self.transformer.transform_trade_ticks(
                df, instrument, ts_init_delta=ts_init_delta,
            )
            logger.info("Step 5: Writing %d trade ticks to catalog", len(ticks))
            self.catalog_manager.write_trade_ticks(ticks)

        elif data_type == "quote_ticks":
            df = self.loader.load_quote_ticks(
                file_path, separator=separator,
                timestamp_column=ts_col, timestamp_format=ts_fmt,
                column_mapping=col_mapping,
            )
            logger.info("Step 3: Transforming with QuoteTickDataWrangler")
            ticks = self.transformer.transform_quote_ticks(
                df, instrument,
                default_volume=default_volume, ts_init_delta=ts_init_delta,
            )
            logger.info("Step 5: Writing %d quote ticks to catalog", len(ticks))
            self.catalog_manager.write_quote_ticks(ticks)
        else:
            raise ValueError(f"Unsupported data type: {data_type}")

    def _step_validate(self) -> None:
        """Step 6: Query and validate catalog data."""
        logger.info("-" * 40)
        logger.info("Step 6: Query and Validate Catalog Data")
        logger.info("-" * 40)

        assert self.catalog_manager is not None
        summary = self.catalog_manager.summary()

        logger.info("Validation Results:")
        logger.info("  Catalog path: %s", summary["catalog_path"])
        logger.info("  Instruments: %d", summary["instrument_count"])
        for inst_id in summary["instrument_ids"]:
            logger.info("    - %s", inst_id)
        logger.info("  Data types: %s", summary["data_types"])

    def get_summary(self) -> dict[str, Any]:
        """Return a summary of the catalog contents after pipeline execution.

        Returns:
            Dictionary with catalog metadata and content counts.
        """
        if self.catalog_manager is None:
            raise RuntimeError("Pipeline has not been run yet. Call run() first.")
        return self.catalog_manager.summary()
