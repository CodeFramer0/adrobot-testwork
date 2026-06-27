import pytest

from app.domain.models import LocalOffer, LocalStream
from app.domain.services import EditorService


def _make_stream(offers_data: list[dict]) -> LocalStream:
    stream = LocalStream(id=1, campaign_id=1, stream_id=100, stream_name="Test")
    for i, od in enumerate(offers_data):
        stream.offers.append(
            LocalOffer(
                id=i + 1,
                local_stream_id=1,
                offer_id=od.get("offer_id", 3000 + i),
                offer_name=f"Offer {i}",
                share=od.get("share", 0),
                is_pinned=od.get("is_pinned", False),
                state=od.get("state", "active"),
            )
        )
    return stream


class TestWeightRecalculation:
    def _recalc(self, stream: LocalStream):
        svc = EditorService.__new__(EditorService)
        svc._recalculate_weights(stream)

    def test_equal_split_two(self):
        stream = _make_stream([{}, {}])
        self._recalc(stream)
        shares = [o.share for o in stream.offers]
        assert shares == [50, 50]

    def test_equal_split_three(self):
        stream = _make_stream([{}, {}, {}])
        self._recalc(stream)
        shares = sorted(o.share for o in stream.offers)
        assert sum(shares) == 100
        assert max(shares) - min(shares) <= 1

    def test_equal_split_four(self):
        stream = _make_stream([{}, {}, {}, {}])
        self._recalc(stream)
        shares = [o.share for o in stream.offers]
        assert sum(shares) == 100
        assert all(s == 25 for s in shares)

    def test_one_pinned(self):
        stream = _make_stream([
            {"share": 60, "is_pinned": True},
            {},
            {},
        ])
        self._recalc(stream)
        assert stream.offers[0].share == 60
        remaining = [o.share for o in stream.offers[1:]]
        assert sum(remaining) == 40

    def test_two_pinned(self):
        stream = _make_stream([
            {"share": 30, "is_pinned": True},
            {"share": 40, "is_pinned": True},
            {},
        ])
        self._recalc(stream)
        assert stream.offers[0].share == 30
        assert stream.offers[1].share == 40
        assert stream.offers[2].share == 30

    def test_pinned_exceeds_100(self):
        stream = _make_stream([
            {"share": 80, "is_pinned": True},
            {"share": 50, "is_pinned": True},
            {},
        ])
        self._recalc(stream)
        assert stream.offers[2].share == 0

    def test_removed_gets_zero(self):
        stream = _make_stream([
            {},
            {"state": "removed"},
        ])
        self._recalc(stream)
        assert stream.offers[0].share == 100
        assert stream.offers[1].share == 0

    def test_single_offer(self):
        stream = _make_stream([{}])
        self._recalc(stream)
        assert stream.offers[0].share == 100

    def test_all_removed(self):
        stream = _make_stream([
            {"state": "removed"},
            {"state": "removed"},
        ])
        self._recalc(stream)
        assert all(o.share == 0 for o in stream.offers)

    def test_five_equal(self):
        stream = _make_stream([{}, {}, {}, {}, {}])
        self._recalc(stream)
        shares = [o.share for o in stream.offers]
        assert sum(shares) == 100
        assert all(s == 20 for s in shares)

    def test_leftover_distribution(self):
        stream = _make_stream([{}, {}, {}])
        self._recalc(stream)
        shares = [o.share for o in stream.offers]
        assert sum(shares) == 100
        assert shares[0] == 34
        assert shares[1] == 33
        assert shares[2] == 33

    def test_pinned_plus_removed(self):
        stream = _make_stream([
            {"share": 25, "is_pinned": True},
            {},
            {"state": "removed"},
        ])
        self._recalc(stream)
        assert stream.offers[0].share == 25
        assert stream.offers[1].share == 75
        assert stream.offers[2].share == 0
