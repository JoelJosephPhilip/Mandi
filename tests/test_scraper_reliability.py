import sys

import pytest

import main
from markets.agmarknet import run2


def _fake_api(monkeypatch, rows, pages):
    monkeypatch.setattr(run2, "API_KEY", "k")
    monkeypatch.setattr(run2, "PAGE_SIZE", 2)

    def fetch(url):
        q = dict(p.split("=", 1) for p in url.split("?")[1].split("&"))
        if q["limit"] != "1":
            pages.append(int(q["offset"]))
        start = int(q["offset"])
        return {"total": len(rows), "records": rows[start:start + int(q["limit"])]}

    monkeypatch.setattr(run2, "_fetch_via_curl", fetch)


def test_agmarknet_downloads_in_pages(monkeypatch):
    rows, pages = [{"arrival_date": "12/12/2026", "n": i} for i in range(5)], []
    _fake_api(monkeypatch, rows, pages)
    assert run2.agmarknet() == rows and pages == [0, 2, 4]


def test_agmarknet_refuses_another_days_rows(monkeypatch):
    _fake_api(monkeypatch, [{"arrival_date": "12/12/2026"}], [])
    with pytest.raises(RuntimeError, match="no data for 01/11/2026"):
        run2.agmarknet("01/11/2026")
    assert run2.agmarknet("12/12/2026")


def test_source_with_no_records_is_a_failure():
    merged = main.step4_merge({"success": True, "data": [{"a": 1}]},
                              {"Nagaland": {"success": True, "data": []}})
    assert merged["agmarknet"]["success"] and not merged["Nagaland"]["success"]


def test_job_exits_nonzero_when_a_source_fails(monkeypatch):
    async def pipeline(**k):
        return ["Meghalaya"]

    monkeypatch.setattr(main, "run_pipeline", pipeline)
    monkeypatch.setattr(sys, "argv", ["main.py"])
    with pytest.raises(SystemExit) as done:
        main.main()
    assert done.value.code == 2


@pytest.mark.parametrize("failed,code", [(["Meghalaya"], None), (["Meghalaya", "Punjab"], 2), (["Punjab"], 2)])
def test_optional_sources_do_not_fail_the_job(monkeypatch, failed, code):
    async def pipeline(**k):
        return failed

    monkeypatch.setattr(main, "run_pipeline", pipeline)
    monkeypatch.setattr(sys, "argv", ["main.py"])
    monkeypatch.setenv("OPTIONAL_SOURCES", "meghalaya")
    if code is None:
        main.main()
    else:
        with pytest.raises(SystemExit) as done:
            main.main()
        assert done.value.code == code
