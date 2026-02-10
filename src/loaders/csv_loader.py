"""
CSV data loader for reading raw market data files.

Reads CSV files containing bar, trade tick, or quote tick data and returns
pandas DataFrames formatted for NautilusTrader data wranglers.
"""

import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


class CSVDataLoader:
    """Load and prepare CSV market data for NautilusTrader wranglers.

    Handles common CSV formats from exchanges and data providers,
    normalizing column names and timestamps into the format expected
    by NautilusTrader data wranglers.

    Examples
    --------
    >>> loader = CSVDataLoader()
    >>> df = loader.load_bars("data/ohlcv.csv", timestamp_column="date")
    >>> df = loader.load_trade_ticks("data/trades.csv")
    >>> df = loader.load_quote_ticks("data/quotes.csv")
    """

    def load_bars(
        self,
        file_path: str | Path,
        separator: str = ",",
        timestamp_column: str = "timestamp",
        timestamp_format: str | None = None,
        column_mapping: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """Load OHLCV bar data from a CSV file.

        Args:
            file_path: Path to the CSV file.
            separator: Column delimiter.
            timestamp_column: Name of the timestamp column in the source.
            timestamp_format: strftime format string for parsing timestamps.
                If None, pandas infers the format automatically.
            column_mapping: Optional dict mapping source column names to
                the required names: open, high, low, close, volume.

        Returns:
            DataFrame with columns [open, high, low, close, volume] and
            a DatetimeIndex named "timestamp" in UTC.
        """
        file_path = Path(file_path)
        self._validate_file(file_path)

        logger.info("Loading bar data from %s", file_path)
        df = pd.read_csv(file_path, sep=separator, header=0, index_col=False)
        logger.debug("Raw shape: %s, columns: %s", df.shape, list(df.columns))

        if column_mapping:
            df = df.rename(columns=column_mapping)

        # Parse and set timestamp index
        df = self._set_timestamp_index(df, timestamp_column, timestamp_format)

        # Ensure required bar columns exist
        required = ["open", "high", "low", "close"]
        self._validate_columns(df, required, "bar")

        # Add default volume if missing
        if "volume" not in df.columns:
            logger.warning("No 'volume' column found; defaulting to 0")
            df["volume"] = 0.0

        # Select and order columns
        df = df[["open", "high", "low", "close", "volume"]]
        logger.info("Loaded %d bars from %s", len(df), file_path.name)
        return df

    def load_trade_ticks(
        self,
        file_path: str | Path,
        separator: str = ",",
        timestamp_column: str = "timestamp",
        timestamp_format: str | None = None,
        column_mapping: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """Load trade tick data from a CSV file.

        Args:
            file_path: Path to the CSV file.
            separator: Column delimiter.
            timestamp_column: Name of the timestamp column in the source.
            timestamp_format: strftime format for parsing timestamps.
            column_mapping: Optional dict mapping source column names to
                required names: price, quantity, trade_id.

        Returns:
            DataFrame with columns [price, quantity, trade_id] and
            a DatetimeIndex named "timestamp" in UTC. An optional "side"
            column is included if present.
        """
        file_path = Path(file_path)
        self._validate_file(file_path)

        logger.info("Loading trade tick data from %s", file_path)
        df = pd.read_csv(file_path, sep=separator, header=0, index_col=False)

        if column_mapping:
            df = df.rename(columns=column_mapping)

        df = self._set_timestamp_index(df, timestamp_column, timestamp_format)

        required = ["price", "quantity"]
        self._validate_columns(df, required, "trade tick")

        # Generate trade IDs if not present
        if "trade_id" not in df.columns:
            logger.info("Generating sequential trade IDs")
            df["trade_id"] = [str(i) for i in range(len(df))]

        # Select columns
        cols = ["price", "quantity", "trade_id"]
        if "side" in df.columns:
            cols.append("side")
        df = df[cols]

        logger.info("Loaded %d trade ticks from %s", len(df), file_path.name)
        return df

    def load_quote_ticks(
        self,
        file_path: str | Path,
        separator: str = ",",
        timestamp_column: str = "timestamp",
        timestamp_format: str | None = None,
        column_mapping: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """Load quote tick data from a CSV file.

        Args:
            file_path: Path to the CSV file.
            separator: Column delimiter.
            timestamp_column: Name of the timestamp column in the source.
            timestamp_format: strftime format for parsing timestamps.
            column_mapping: Optional dict mapping source column names to
                required names: bid_price, ask_price.

        Returns:
            DataFrame with columns [bid_price, ask_price] (and optionally
            bid_size, ask_size) with a DatetimeIndex named "timestamp" in UTC.
        """
        file_path = Path(file_path)
        self._validate_file(file_path)

        logger.info("Loading quote tick data from %s", file_path)
        df = pd.read_csv(file_path, sep=separator, header=0, index_col=False)

        if column_mapping:
            df = df.rename(columns=column_mapping)

        # Normalize common alternative column names
        renames = {
            "bid": "bid_price",
            "ask": "ask_price",
            "bid_vol": "bid_size",
            "ask_vol": "ask_size",
        }
        df = df.rename(columns={k: v for k, v in renames.items() if k in df.columns})

        df = self._set_timestamp_index(df, timestamp_column, timestamp_format)

        required = ["bid_price", "ask_price"]
        self._validate_columns(df, required, "quote tick")

        cols = ["bid_price", "ask_price"]
        if "bid_size" in df.columns:
            cols.append("bid_size")
        if "ask_size" in df.columns:
            cols.append("ask_size")
        df = df[cols]

        logger.info("Loaded %d quote ticks from %s", len(df), file_path.name)
        return df

    def _set_timestamp_index(
        self,
        df: pd.DataFrame,
        timestamp_column: str,
        timestamp_format: str | None,
    ) -> pd.DataFrame:
        """Parse the timestamp column and set it as the UTC DatetimeIndex."""
        if timestamp_column not in df.columns:
            raise ValueError(
                f"Timestamp column '{timestamp_column}' not found in CSV. "
                f"Available columns: {list(df.columns)}"
            )

        if timestamp_format:
            df[timestamp_column] = pd.to_datetime(
                df[timestamp_column], format=timestamp_format
            )
        else:
            df[timestamp_column] = pd.to_datetime(df[timestamp_column])

        df = df.rename(columns={timestamp_column: "timestamp"})
        df = df.set_index("timestamp")

        # Ensure UTC timezone
        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC")
        else:
            df.index = df.index.tz_convert("UTC")

        return df

    def _validate_file(self, file_path: Path) -> None:
        """Validate that the file exists and is readable."""
        if not file_path.exists():
            raise FileNotFoundError(f"Data file not found: {file_path}")
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {file_path}")

    def _validate_columns(
        self, df: pd.DataFrame, required: list[str], data_type: str
    ) -> None:
        """Validate that required columns are present."""
        missing = [col for col in required if col not in df.columns]
        if missing:
            raise ValueError(
                f"Missing required columns for {data_type} data: {missing}. "
                f"Available columns: {list(df.columns)}"
            )
