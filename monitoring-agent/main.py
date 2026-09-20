import argparse
import logging
import os
import sys

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import MonitoringAgent


def setup_logging(verbose: bool = False) -> None:
    """Configure structured logging output."""
    log_level = logging.DEBUG if verbose else logging.INFO
    log_format = "%(asctime)s [%(levelname)s] [%(name)s]: %(message)s"
    logging.basicConfig(level=log_level, format=log_format, datefmt="%Y-%m-%d %H:%M:%S")


def main():
    parser = argparse.ArgumentParser(
        description="Consent-based Academic Integrity Windows Monitoring Agent"
    )
    parser.add_argument(
        "-c",
        "--config",
        default=os.path.join(os.path.dirname(__file__), "config", "config.json"),
        help="Path to configuration JSON file (default: config/config.json)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose debug logging",
    )

    args = parser.parse_args()
    setup_logging(verbose=args.verbose)

    logger = logging.getLogger("main")
    logger.info("Initializing Windows Monitoring Agent...")
    logger.info("Using configuration file: %s", args.config)

    agent = MonitoringAgent(config_path=args.config)
    agent.run_forever()


if __name__ == "__main__":
    main()
