import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "maintenance"))
from lookup_market import get_geo  # noqa: E402

URI = os.getenv("TEST_MONGO_URI")


@pytest.mark.parametrize("result,used", [
    ({"types": ["country"]}, False), ({"types": ["locality"], "partial_match": True}, False),
    ({"types": ["locality"]}, True),
])
def test_vague_locations_are_not_used(monkeypatch, result, used):
    result = {**result, "geometry": {"location": {"lat": 1, "lng": 2}}, "address_components": []}

    class Reply:
        def raise_for_status(self): pass
        def json(self): return {"status": "OK", "results": [result]}

    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "x")
    monkeypatch.setattr(get_geo.requests, "get", lambda *a, **k: Reply())
    assert bool(get_geo.get_mandi_geo_doc("a", "goa")) is used


@pytest.mark.skipif(not URI, reason="TEST_MONGO_URI not set")
def test_check_db_matches_aliases_and_survives_without_a_key(monkeypatch):
    import check_db

    client = MongoClient(URI)
    name = "test_checkdb"
    client.drop_database(name)
    db = client[name]
    db.available_mandi.insert_one({"state": "goa", "name": "Mapusa APMC", "aliases": ["Mhapsa"]})
    db.markets.insert_many([{"state": "goa", "market_name": n, "market_id": None}
                            for n in ("mapusa", "mhapsa mandi", "unknown place")])
    for var, value in (("MONGO_URI", URI), ("DB_NAME", name), ("MASTER_COLLECTION", "markets"),
                       ("PRICE_COLLECTION", "prices"), ("ALL_MANDI_COLLECTION", "available_mandi")):
        monkeypatch.setattr(check_db, var, value)
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    check_db.main()
    assert db.markets.count_documents({"market_id": None}) == 1 and db.available_mandi.count_documents({}) == 1
    client.drop_database(name)
