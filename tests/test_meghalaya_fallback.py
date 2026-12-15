import os
import sys
from datetime import date

import database
from markets.agmarknet import run2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "maintenance"))
import backfill_history  # noqa: E402


def _row(day):
    return {"State": "Punjab", "Market": "A APMC", "Commodity": "Rice", "Arrival_Date": day, "Modal_Price": 1}


def test_history_keeps_only_rows_of_the_asked_day_and_normalises(monkeypatch):
    today = date.today().strftime("%d/%m/%Y")
    row = {"State": "Meghalaya", "District": "East Khasi Hills", "Market": "Shillong APMC", "Commodity": "Rice",
           "Variety": "Other", "Grade": "FAQ", "Arrival_Date": today,
           "Min_Price": 5600, "Max_Price": 5800, "Modal_Price": 5700}
    urls = []
    monkeypatch.setattr(run2, "API_KEY", "k")
    monkeypatch.setattr(run2, "_fetch_via_curl",
                        lambda url: urls.append(url) or {"records": [row, {**row, "Arrival_Date": "01/01/2020"}]})
    rows = run2.agmarknet_history("Meghalaya", days=2)
    assert rows == [row] and len(urls) == 2
    doc = database.STATE_NORMALISERS["Meghalaya (data.gov.in)"](rows[0], "Meghalaya (data.gov.in)")
    assert (doc["state"], doc["market_name"], doc["modal_price"], doc["source_system"]) == (
        "meghalaya", "shillong apmc", 5700, "agmarknet")


def test_history_pages_until_a_short_page(monkeypatch):
    offsets = []

    def fetch(url):
        offsets.append(int(url.rsplit("offset=", 1)[1]))
        return {"total": 5, "records": [_row("01/12/2026")] * (2 if offsets[-1] < 4 else 1)}

    monkeypatch.setattr(run2, "API_KEY", "k")
    monkeypatch.setattr(run2, "PAGE_SIZE", 2)
    monkeypatch.setattr(run2, "_fetch_via_curl", fetch)
    assert len(run2.agmarknet_history_day("01/12/2026")) == 5 and offsets == [0, 2, 4]


def test_backfill_reports_unless_told_to_write(monkeypatch):
    saved = []
    monkeypatch.setattr(run2, "agmarknet_history_day", lambda day, state=None: [_row(day)])
    monkeypatch.setattr(database, "upload_to_mongo", lambda docs: saved.extend(docs))
    args = ["--from", "01/12/2026", "--to", "03/12/2026"]
    backfill_history.main(args)
    assert saved == []
    backfill_history.main(args + ["--write"])
    assert [d["date"].day for d in saved] == [1, 2, 3]
