import pytest

import database
from markets.agmarknet import run2


def test_api_key_never_appears_in_errors_or_logs(monkeypatch, caplog):
    secret = "s3cretKEY123"
    url = f"https://api.data.gov.in/resource/x?api-key={secret}&format=json"

    class Boom:
        headers = {}

        def get(self, *a, **k):
            raise run2.requests.exceptions.ConnectionError(f"Max retries exceeded with url: {url}")

        def close(self):
            pass

    monkeypatch.setattr(run2.requests, "Session", Boom)
    monkeypatch.setattr(run2.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError) as err:
        run2._fetch(url)
    assert secret not in str(err.value) and secret not in caplog.text
    assert "api-key=***" in str(err.value)


def test_missing_key_is_a_clear_error(monkeypatch):
    monkeypatch.setattr(run2, "API_KEY", "")
    with pytest.raises(RuntimeError, match="DATA_GOV_IN_API_KEY"):
        run2.agmarknet("11/12/2026")
