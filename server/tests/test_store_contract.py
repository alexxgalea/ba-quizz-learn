"""Contractul depozitului, verificat pe MemoryStore și pe DynamoStore (moto)."""
from concurrent.futures import ThreadPoolExecutor

from conftest import ev


def ids(page):
    return [e["id"] for e in page.events]


def test_same_event_twice_in_one_batch_is_stored_once(store):
    res = store.append([ev(1), ev(1), ev(2)])
    assert res.accepted == ["e1", "e2"]
    assert res.duplicates == ["e1"]
    assert ids(store.read(0, 10)) == ["e1", "e2"]


def test_same_event_in_two_batches_is_stored_once(store):
    store.append([ev(1), ev(2)])
    res = store.append([ev(2), ev(3), ev(1)])
    assert res.accepted == ["e3"]
    assert sorted(res.duplicates) == ["e1", "e2"]
    assert ids(store.read(0, 10)) == ["e1", "e2", "e3"]


def test_first_copy_wins(store):
    store.append([ev(1, answer="first")])
    store.append([ev(1, answer="second")])
    assert store.read(0, 10).events[0]["answer"] == "first"


def test_event_content_roundtrips(store):
    e = {"id": "x", "t": 1.5, "text": "ăâîșț ✓", "nested": {"a": [1, 2.25, None, True]}}
    store.append([e])
    assert store.read(0, 10).events == [e]


def test_order_of_arrival_and_gapless_cursor(store):
    store.append([ev(3), ev(1)])
    store.append([ev(2)])
    page = store.read(0, 10)
    assert ids(page) == ["e3", "e1", "e2"]
    assert page.cursor == 3 and page.more is False


def test_empty_store(store):
    page = store.read(0, 10)
    assert page.events == [] and page.cursor == 0 and page.more is False


def test_pagination_follows_cursor_until_done(store):
    store.append([ev(i) for i in range(1, 8)])
    seen, cursor, pages = [], 0, 0
    while True:
        page = store.read(cursor, 3)
        pages += 1
        seen += ids(page)
        cursor = page.cursor
        if not page.more:
            break
    assert seen == [f"e{i}" for i in range(1, 8)]
    assert pages == 3 and cursor == 7


def test_exact_multiple_is_not_more(store):
    store.append([ev(i) for i in range(1, 7)])
    page = store.read(3, 3)
    assert ids(page) == ["e4", "e5", "e6"] and page.more is False


def test_read_past_the_end_keeps_cursor(store):
    store.append([ev(1)])
    page = store.read(5, 10)
    assert page.events == [] and page.cursor == 5 and page.more is False


def test_new_events_show_up_after_old_cursor(store):
    store.append([ev(1)])
    cursor = store.read(0, 10).cursor
    store.append([ev(2), ev(3)])
    assert ids(store.read(cursor, 10)) == ["e2", "e3"]


def test_large_batch_is_gapless_across_transactions(store):
    # 120 de evenimente: peste limita de 49 pe tranzacție DynamoDB.
    res = store.append([ev(i) for i in range(1, 121)])
    assert len(res.accepted) == 120 and res.cursor == 120
    got = store.read(0, 500)
    assert ids(got) == [f"e{i}" for i in range(1, 121)]
    assert got.cursor == 120


def test_concurrent_submits_of_the_same_events_store_each_once(store):
    batch = [ev(i) for i in range(1, 31)]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: store.append(batch), range(8)))
    assert sum(len(r.accepted) for r in results) == 30
    got = store.read(0, 500)
    assert sorted(ids(got)) == sorted(e["id"] for e in batch)
    assert got.cursor == 30


def test_concurrent_distinct_submits_get_a_gapless_sequence(store):
    batches = [[ev(w * 100 + i) for i in range(5)] for w in range(6)]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(store.append, batches))
    got = store.read(0, 500)
    assert len(got.events) == 30 and got.cursor == 30
    # Fiecare lot rămâne contiguu și în ordinea lui.
    order = ids(got)
    for b in batches:
        pos = [order.index(e["id"]) for e in b]
        assert pos == list(range(pos[0], pos[0] + 5))


# ---- starea livrării zilnice (grile-zilnice, tichetul 07) ----------------------------------------------------


def test_delivery_state_starts_on_with_no_batch(store):
    assert store.delivery_get() == {"on": True, "last_batch": None}


def test_delivery_update_merges_and_returns_the_new_state(store):
    assert store.delivery_update({"on": False}) == {"on": False, "last_batch": None}
    assert store.delivery_update({"last_batch": "2026-12-14"}) == {"on": False, "last_batch": "2026-12-14"}
    assert store.delivery_get() == {"on": False, "last_batch": "2026-12-14"}
    assert store.delivery_update({"last_batch": None}) == {"on": False, "last_batch": None}
    assert store.delivery_update({"on": True})["on"] is True


def test_delivery_update_refuses_what_it_does_not_know(store):
    import pytest

    for bad in ({"on": "yes"}, {"on": 1}, {"last_batch": "mâine"}, {"last_batch": 5}, {"other": 1}):
        with pytest.raises(ValueError):
            store.delivery_update(bad)
    assert store.delivery_get() == {"on": True, "last_batch": None}


def test_delivery_state_survives_a_purge_of_the_journal(store):
    store.append([ev(1)])
    store.delivery_update({"on": False, "last_batch": "2026-12-14"})
    store.purge()
    assert store.delivery_get() == {"on": False, "last_batch": "2026-12-14"}
    store.append([ev(2)])
    assert [e["id"] for e in store.read(0, 10).events] == ["e2"]  # starea nu intră în cursor


def test_delivery_state_is_per_partition(store):
    other = store.for_pk("u#ioana")
    store.delivery_update({"on": False})
    assert other.delivery_get()["on"] is True


# ---- documentele livrării: lotul în așteptare și lista „de refăcut” (tichetul 08) -----------------------------


def test_delivery_docs_start_empty_at_version_zero(store):
    assert store.doc_get("batch") == (0, None)
    assert store.doc_get("redo") == (0, None)


def test_doc_cas_writes_only_when_the_version_is_still_current(store):
    assert store.doc_cas("batch", 0, {"pr": 7, "items": [{"id": "oop-31", "n": "ț"}]}) is True
    assert store.doc_get("batch") == (1, {"pr": 7, "items": [{"id": "oop-31", "n": "ț"}]})
    assert store.doc_cas("batch", 0, {"pr": 8}) is False  # versiune veche: nimic nu se schimbă
    assert store.doc_get("batch")[1]["pr"] == 7
    assert store.doc_cas("batch", 1, {"pr": 9}) is True
    assert store.doc_get("batch") == (2, {"pr": 9})
    assert store.doc_cas("batch", 5, {"pr": 1}) is False
    assert store.doc_get("redo") == (0, None)  # documentele sunt separate


def test_doc_cas_with_none_empties_the_document_but_keeps_counting_versions(store):
    store.doc_cas("redo", 0, [{"id": "a"}])
    assert store.doc_cas("redo", 1, None) is True
    assert store.doc_get("redo") == (2, None)
    assert store.doc_cas("redo", 0, [{"id": "b"}]) is False
    assert store.doc_cas("redo", 2, [{"id": "b"}]) is True
    assert store.doc_get("redo") == (3, [{"id": "b"}])


def test_doc_names_are_a_closed_list(store):
    import pytest

    for bad in ("DLB", "other", ""):
        with pytest.raises(ValueError):
            store.doc_get(bad)
        with pytest.raises(ValueError):
            store.doc_cas(bad, 0, {})


def test_delivery_docs_survive_a_purge_and_are_per_partition(store):
    store.doc_cas("batch", 0, {"pr": 7})
    store.append([ev(1)])
    store.purge()
    assert store.doc_get("batch") == (1, {"pr": 7})
    assert store.for_pk("u#ioana").doc_get("batch") == (0, None)
    assert [e["id"] for e in store.read(0, 10).events] == []  # nu intră în jurnal
