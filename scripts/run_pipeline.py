#!/usr/bin/env python3
"""
Run the data loading and cataloging pipeline.

Usage:
    python scripts/run_pipeline.py
    python scripts/run_pipeline.py --config config/pipeline_config.yaml
    python scripts/run_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline import DataPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the NautilusTrader data loading and cataloging pipeline.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default config
  python scripts/run_pipeline.py

  # Run with custom config
  python scripts/run_pipeline.py --config my_config.yaml

  # Run with verbose logging
  python scripts/run_pipeline.py --log-level DEBUG
        """,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/pipeline_config.yaml",
        help="Path to the pipeline YAML config file (default: config/pipeline_config.yaml)",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )
    args = parser.parse_args()

    # Update log level
    logging.getLogger().setLevel(getattr(logging, args.log_level))

    logger.info("Starting data loading and cataloging pipeline")
    logger.info("Config: %s", args.config)

    pipeline = DataPipeline(args.config)
    pipeline.run()

    summary = pipeline.get_summary()
    logger.info("Pipeline completed. Catalog contains %d instrument(s).", summary["instrument_count"])


if __name__ == "__main__":
    main()
