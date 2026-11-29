"""Validate API run artifacts and import their scores into the shared report."""

import argparse
import json
from pathlib import Path

from pdf_heading_benchmark.api_evidence import import_run, publish_evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(publish_evidence(import_run(args.run, args.data)), indent=2))


if __name__ == "__main__":
    main()
