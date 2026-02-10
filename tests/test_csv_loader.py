"""Tests for the CSV data loader."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from src.loaders.csv_loader import CSVDataLoader


@pytest.fixture
def loader():
    return CSVDataLoader()


@pytest.fixture
def sample_bar_csv(tmp_path):
    csv_content = (
        "timestamp,open,high,low,close,volume\n"
        "2024-01-02 00:00:00,1.1025,1.1030,1.1020,1.1028,1500\n"
        "2024-01-02 00:01:00,1.1028,1.1032,1.1026,1.1031,1200\n"
    )
    csv_path = tmp_path / "bars.csv"
    csv_path.write_text(csv_content)
    return csv_path


@pytest.fixture
def sample_trade_csv(tmp_path):
    csv_content = (
        "timestamp,price,quantity,trade_id\n"
        "2024-01-02T00:00:00.100,42150.50,0.005,1001\n"
        "2024-01-02T00:00:00.250,42151.00,0.012,1002\n"
    )
    csv_path = tmp_path / "trades.csv"
    csv_path.write_text(csv_content)
    return csv_path


@pytest.fixture
def sample_quote_csv(tmp_path):
    csv_content = (
        "timestamp,bid_price,ask_price,bid_size,ask_size\n"
        "2024-01-02T00:00:00.050,42150.00,42150.50,1.5,2.0\n"
        "2024-01-02T00:00:00.150,42150.25,42150.75,1.2,1.8\n"
    )
    csv_path = tmp_path / "quotes.csv"
    csv_path.write_text(csv_content)
    return csv_path


class TestLoadBars:
    def test_loads_bars_with_correct_shape(self, loader, sample_bar_csv):
        df = loader.load_bars(sample_bar_csv)
        assert len(df) == 2
        assert list(df.columns) == ["open", "high", "low", "close", "volume"]

    def test_index_is_utc_datetime(self, loader, sample_bar_csv):
        df = loader.load_bars(sample_bar_csv)
        assert df.index.name == "timestamp"
        assert isinstance(df.index, pd.DatetimeIndex)

    def test_raises_on_missing_file(self, loader):
        with pytest.raises(FileNotFoundError):
            loader.load_bars("/nonexistent/path.csv")

    def test_raises_on_missing_columns(self, loader, tmp_path):
        csv_path = tmp_path / "bad.csv"
        csv_path.write_text("timestamp,price\n2024-01-01,100\n")
        with pytest.raises(ValueError, match="Missing required columns"):
            loader.load_bars(csv_path)


class TestLoadTradeTicks:
    def test_loads_trades_with_correct_shape(self, loader, sample_trade_csv):
        df = loader.load_trade_ticks(sample_trade_csv)
        assert len(df) == 2
        assert "price" in df.columns
        assert "quantity" in df.columns
        assert "trade_id" in df.columns

    def test_generates_trade_ids_if_missing(self, loader, tmp_path):
        csv_content = (
            "timestamp,price,quantity\n"
            "2024-01-02T00:00:00.100,42150.50,0.005\n"
        )
        csv_path = tmp_path / "trades_no_id.csv"
        csv_path.write_text(csv_content)
        df = loader.load_trade_ticks(csv_path)
        assert "trade_id" in df.columns


class TestLoadQuoteTicks:
    def test_loads_quotes_with_correct_shape(self, loader, sample_quote_csv):
        df = loader.load_quote_ticks(sample_quote_csv)
        assert len(df) == 2
        assert "bid_price" in df.columns
        assert "ask_price" in df.columns

    def test_normalizes_column_names(self, loader, tmp_path):
        csv_content = (
            "timestamp,bid,ask\n"
            "2024-01-02T00:00:00.050,42150.00,42150.50\n"
        )
        csv_path = tmp_path / "quotes_alt.csv"
        csv_path.write_text(csv_content)
        df = loader.load_quote_ticks(csv_path)
        assert "bid_price" in df.columns
        assert "ask_price" in df.columns
