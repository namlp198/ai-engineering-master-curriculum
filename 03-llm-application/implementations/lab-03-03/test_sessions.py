import pytest
from sessions import Owner, SessionNotFound, SessionStore

ALICE, BOB = Owner("t1", "alice"), Owner("t1", "bob")
OTHER_TENANT = Owner("t2", "alice")


@pytest.mark.parametrize("intruder", [BOB, OTHER_TENANT])
def test_other_owner_cannot_read_or_write(intruder):
    store = SessionStore()
    sid = store.create(ALICE)
    store.add_turn(ALICE, sid, "bí mật", "ok")
    with pytest.raises(SessionNotFound):
        store.window(intruder, sid, 100)
    with pytest.raises(SessionNotFound):
        store.add_turn(intruder, sid, "chèn", "vào")
    assert len(store.get(ALICE, sid).turns) == 1


def test_window_keeps_whole_recent_turns():
    store = SessionStore()
    sid = store.create(ALICE)
    for i in range(5):
        store.add_turn(ALICE, sid, f"q{i}" * 5, f"a{i}" * 5)
    window = store.window(ALICE, sid, 45)
    assert [m["role"] for m in window] == ["user", "assistant"] * 2
    assert window[0]["content"].startswith("q3")
    assert store.window(ALICE, sid, 1) == []


def test_ttl_and_purge():
    now = [0.0]
    store = SessionStore(ttl_s=10, clock=lambda: now[0])
    a, b = store.create(ALICE), store.create(BOB)
    now[0] = 9
    store.add_turn(BOB, b, "q", "a")
    now[0] = 11
    with pytest.raises(SessionNotFound):
        store.get(ALICE, a)
    assert store.purge() == 0
    now[0] = 30
    assert store.purge() == 1
