"""
Delete price rows older than N days (keeps listings, crops, mandis and review data).

    python maintenance/prune_prices.py --days 15            # report only
    python maintenance/prune_prices.py --days 15 --write    # delete

Uses the usual MONGO_URI, MANDI_DB_NAME and V2_COLLECTION_PREFIX.
Take a backup first (mongodump of the price collection): deleted rows cannot be recovered.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main(argv=None) -> None:
    from database import prune_old_prices

    parser = argparse.ArgumentParser(description="Delete old price rows")
    parser.add_argument("--days", type=int, required=True, help="keep this many days")
    parser.add_argument("--write", action="store_true", help="really delete (default: report only)")
    args = parser.parse_args(argv)
    r = prune_old_prices(args.days, dry_run=not args.write)
    verb = "deleted" if args.write else "would delete"
    print(f"Keeping dates from {r['cutoff']}: {verb} {r['deleted'] if args.write else r['older']:,} of {r['total']:,} rows")


if __name__ == "__main__":
    main()
