"""
Fill missed days from data.gov.in's variety-wise dataset (Agmarknet, with history).

    python maintenance/backfill_history.py --from 04/11/2026 --to 10/12/2026            # report only
    python maintenance/backfill_history.py --from 04/11/2026 --to 10/12/2026 --write    # save

Uses the usual MONGO_URI, MANDI_DB_NAME, V2_COLLECTION_PREFIX and DATA_GOV_IN_API_KEY.
The dataset runs a few days behind, so very recent days come back empty.
Only Agmarknet markets are covered, not the state websites' own data.
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def days_between(first: str, last: str) -> list[str]:
    start, end = (datetime.strptime(d, "%d/%m/%Y") for d in (first, last))
    return [(start + timedelta(n)).strftime("%d/%m/%Y") for n in range((end - start).days + 1)]


def main(argv=None) -> None:
    from database import normalise_all, upload_to_mongo
    from markets.agmarknet import run2

    parser = argparse.ArgumentParser(description="Backfill missed days")
    parser.add_argument("--from", dest="first", required=True, help="DD/MM/YYYY")
    parser.add_argument("--to", dest="last", required=True, help="DD/MM/YYYY")
    parser.add_argument("--state", help="only this state")
    parser.add_argument("--write", action="store_true", help="save to the database (default: report only)")
    args = parser.parse_args(argv)

    total = 0
    for day in days_between(args.first, args.last):
        rows = run2.agmarknet_history_day(day, args.state)
        total += len(rows)
        print(f"{day}: {len(rows)} records", flush=True)
        # one day at a time, so a long run that stops keeps what it saved
        if args.write and rows:
            upload_to_mongo(normalise_all({"agmarknet": {"success": True, "data": rows}}))
    print(f"{total} records" + (" saved" if args.write else " found. Nothing written: add --write to save"))


if __name__ == "__main__":
    main()
