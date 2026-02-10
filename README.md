# NautilusTrader Data Loading and Cataloging

> Ingest external market data, transform it into NautilusTrader data objects, and persist it in a Parquet-based catalog for reproducible backtesting.

## Overview

### What is this?

A data pipeline that takes raw market data files (CSV, exchange exports) and converts them into a structured, queryable catalog that NautilusTrader can use for backtesting. It handles the entire flow from reading source files through data transformation to persistent storage.

### Why use this?

Before you can run any backtest with NautilusTrader, you need your market data in the right format. Raw exchange data comes in many different CSV layouts and formats. This workflow standardizes that process: define your instruments, point it at your data files, and get a ready-to-use ParquetDataCatalog. Without it, you'd manually wrangle DataFrames, handle timestamp normalization, manage instrument definitions, and figure out the catalog's storage format yourself.

### When to use this?

Use this when you need to prepare historical market data for NautilusTrader backtesting. This applies when:

- Importing data from exchanges or data providers (Databento, Tardis, custom CSV)
- Converting proprietary data formats into NautilusTrader's Parquet catalog
- Building a reusable data store across multiple strategy backtests
- Setting up reproducible research pipelines

**Example use cases:**

- Load 1-minute OHLCV bars from a CSV export and catalog them for a futures backtest
- Ingest trade tick data from Binance and store it for crypto strategy development
- Build a multi-instrument catalog spanning several months of quote tick data
- Migrate data from another backtesting system into NautilusTrader format

---

## Quick Start

### Prerequisites

- Python 3.10+
- NautilusTrader >= 1.200.0

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-nautechsystems-nautilus-trader-data-loading-and-cataloging.git
cd workflow-nautechsystems-nautilus-trader-data-loading-and-cataloging
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the full pipeline with default config
python scripts/run_pipeline.py

# Run with a custom config
python scripts/run_pipeline.py --config config/pipeline_config.yaml

# Load a single CSV directly into a catalog
python scripts/load_csv_to_catalog.py \
    --csv-path examples/data/sample_bars.csv \
    --data-type bars \
    --instrument btcusdt_binance \
    --catalog-path ./data_catalog

# Query an existing catalog
python scripts/query_catalog.py --catalog-path ./data_catalog --instruments
```

---

## Project Structure

```
workflow-nautechsystems-nautilus-trader-data-loading-and-cataloging/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── pipeline_config.yaml        # Pipeline configuration (instruments, sources, catalog)
├── src/
│   ├── __init__.py
│   ├── pipeline.py                  # Main pipeline orchestrator
│   ├── instruments/
│   │   ├── __init__.py
│   │   └── factory.py              # Instrument definition factory
│   ├── loaders/
│   │   ├── __init__.py
│   │   └── csv_loader.py           # CSV file reader with format normalization
│   ├── wranglers/
│   │   ├── __init__.py
│   │   └── transformer.py          # Wraps NautilusTrader data wranglers
│   ├── catalog/
│   │   ├── __init__.py
│   │   └── manager.py              # ParquetDataCatalog read/write operations
│   └── utils/
│       ├── __init__.py
│       └── config_loader.py        # YAML config reader
├── scripts/
│   ├── run_pipeline.py             # Full pipeline entry point
│   ├── load_csv_to_catalog.py      # Single-file loader
│   └── query_catalog.py            # Catalog inspector
├── examples/
│   └── data/
│       ├── sample_bars.csv         # Sample OHLCV bar data
│       ├── sample_trades.csv       # Sample trade tick data
│       └── sample_quotes.csv       # Sample quote tick data
└── tests/
    ├── __init__.py
    └── test_csv_loader.py          # CSV loader unit tests
```

**Why this structure?** The pipeline follows an ETL pattern with clear separation of concerns. Each stage of the data flow (extract via `loaders/`, transform via `wranglers/`, load via `catalog/`) lives in its own module. The `instruments/` module handles the prerequisite instrument definitions. `scripts/` provides multiple entry points for different use cases (full pipeline, single file, query-only).

---

## Configuration

The pipeline is configured via a YAML file. See `config/pipeline_config.yaml` for the full template.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `catalog.path` | Directory path for the Parquet catalog | `./data_catalog` |
| `catalog.fs_protocol` | Filesystem protocol (`file`, `s3`, `gcs`) | `file` |
| `catalog.max_rows_per_group` | Max rows per Parquet row group | `5000` |
| `instruments[].type` | Instrument type: `currency_pair` or `futures_contract` | - |
| `instruments[].symbol` | Trading symbol (e.g. `BTCUSDT`) | - |
| `instruments[].venue` | Venue identifier (e.g. `BINANCE`) | - |
| `instruments[].price_precision` | Decimal places for prices | - |
| `instruments[].size_precision` | Decimal places for quantities | - |
| `data_sources[].data_type` | Data type: `bars`, `trade_ticks`, or `quote_ticks` | - |
| `data_sources[].bar_spec` | Bar specification (e.g. `1-MINUTE-LAST`) | `1-MINUTE-LAST` |
| `wrangler.ts_init_delta` | Nanosecond latency offset for ts_init | `0` |
| `wrangler.default_volume` | Default volume when column is missing | `1000000.0` |

---

## Detailed Usage

### Step-by-Step Guide

The pipeline follows six sequential steps matching the NautilusTrader data cataloging workflow:

**Step 1: Define Instrument Specifications**

Instruments specify the contract details (symbol, venue, tick size, precision) required for correct data interpretation. Define them in the config YAML or use the built-in providers:

```python
from src.instruments.factory import InstrumentFactory

factory = InstrumentFactory()

# From built-in provider
btcusdt = factory.create_from_provider("btcusdt_binance")

# From config dict
custom = factory.create_from_config({
    "type": "currency_pair",
    "symbol": "BTCUSDT",
    "venue": "BINANCE",
    "base_currency": "BTC",
    "quote_currency": "USDT",
    "price_precision": 2,
    "size_precision": 6,
})
```

**Step 2: Load Raw Data**

Read CSV files into DataFrames with proper timestamp handling:

```python
from src.loaders.csv_loader import CSVDataLoader

loader = CSVDataLoader()
df = loader.load_bars("data/ohlcv.csv", timestamp_column="date")
```

**Step 3: Transform with Wranglers**

Convert DataFrames into typed NautilusTrader data objects:

```python
from nautilus_trader.model.data import BarType
from src.wranglers.transformer import DataTransformer

transformer = DataTransformer()
bar_type = BarType.from_str("BTCUSDT.BINANCE-1-MINUTE-LAST-EXTERNAL")
bars = transformer.transform_bars(df, bar_type, instrument)
```

**Step 4-5: Initialize Catalog and Write Data**

```python
from src.catalog.manager import CatalogManager

manager = CatalogManager("./data_catalog")
manager.write_instruments([instrument])
manager.write_bars(bars)
```

**Step 6: Query and Validate**

```python
instruments = manager.query_instruments()
bars = manager.query_bars(
    bar_types=["BTCUSDT.BINANCE-1-MINUTE-LAST-EXTERNAL"],
    start="2024-01-01",
    end="2024-01-31",
)
print(f"Loaded {len(bars)} bars for {len(instruments)} instruments")
```

### Advanced Options

**Custom CSV column mapping:**

```yaml
data_sources:
  - name: "my_data"
    file_path: "data/custom_format.csv"
    data_type: "bars"
    instrument: "BTCUSDT"
    csv_options:
      separator: ";"
      timestamp_column: "date_utc"
      timestamp_format: "%d/%m/%Y %H:%M"
      column_mapping:
        o: "open"
        h: "high"
        l: "low"
        c: "close"
        vol: "volume"
```

**Cloud storage (S3):**

```yaml
catalog:
  path: "s3://my-bucket/nautilus-catalog"
  fs_protocol: "s3"
```

**Verbose logging:**

```bash
python scripts/run_pipeline.py --log-level DEBUG
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

The project follows standard Python conventions with type hints on all function signatures and docstrings on all public APIs.

---

## References

- [NautilusTrader Documentation](https://nautilustrader.io/docs)
- [NautilusTrader GitHub Repository](https://github.com/nautechsystems/nautilus_trader)
- [ParquetDataCatalog API Reference](https://nautilustrader.io/docs/api_reference/persistence)
- [Data Wranglers Guide](https://nautilustrader.io/docs/concepts/data)

---

## License

This project is provided as a workflow reference implementation. See the [NautilusTrader license](https://github.com/nautechsystems/nautilus_trader/blob/develop/LICENSE) for the underlying library terms.
