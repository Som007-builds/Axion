"""Search a local PDF without providers, credentials or a graph connection."""

import argparse
import json
from pathlib import Path

from ingestion.evidence_discovery import discover_pdf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--query", default="", help="Rank passages matching these terms")
    parser.add_argument("--benchmark", help="Optional table column name")
    parser.add_argument("--limit", type=int, default=5, help="Maximum ranked passages")
    args = parser.parse_args()
    result = discover_pdf(args.pdf, query=args.query, benchmark=args.benchmark, limit=args.limit)
    print(json.dumps(result, indent=2))
