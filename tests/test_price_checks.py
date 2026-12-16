import pytest

from review_log import price_problems


@pytest.mark.parametrize("lo,hi,modal,bad", [
    (3450, None, 40, True), (None, 100, 150, True), (100, 200, 150, False),
    (None, None, 150, False), (100, None, 150, False),
])
def test_modal_checked_against_whichever_bound_exists(lo, hi, modal, bad):
    assert bool(price_problems({"min_price": lo, "max_price": hi, "modal_price": modal})) is bad
