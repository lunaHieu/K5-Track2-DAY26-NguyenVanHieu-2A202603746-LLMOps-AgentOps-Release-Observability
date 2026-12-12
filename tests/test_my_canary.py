"""Test tự viết cho Bonus B1: StickyRouter giữ nguyên cohort theo session."""

from lab.canary import StickyRouter


def _find_session_in_range(router: StickyRouter, low: int, high: int, prefix: str = "s") -> str:
    i = 0
    while True:
        sid = f"{prefix}-{i}"
        if low <= router.bucket(sid) < high:
            return sid
        i += 1


def test_sticky_across_percent_increase():
    router = StickyRouter(salt="test-b1")
    sid = _find_session_in_range(router, 5, 25, prefix="sess")

    router.set_percent(5)
    assert router.assign(sid) == "stable"

    # Tăng tỉ lệ canary 5% -> 25%: session đang mở KHÔNG được đổi sang canary
    router.set_percent(25)
    assert router.assign(sid) == "stable"

    # Session mới trong khoảng [5, 25) phải vào canary
    new_sid = _find_session_in_range(router, 5, 25, prefix="new")
    assert router.assign(new_sid) == "canary"


def test_abort_keeps_existing_canary_for_drain_and_routes_new_to_stable():
    router = StickyRouter(salt="test-b1")
    router.set_percent(50)

    s_canary_1 = _find_session_in_range(router, 0, 50, prefix="c1")
    s_canary_2 = _find_session_in_range(router, 0, 50, prefix="c2")
    s_stable = _find_session_in_range(router, 50, 100, prefix="st")

    assert router.assign(s_canary_1) == "canary"
    assert router.assign(s_canary_2) == "canary"
    assert router.assign(s_stable) == "stable"

    to_drain = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert to_drain == sorted([s_canary_1, s_canary_2])

    # Session canary đang mở vẫn giữ canary để drain có kiểm soát
    assert router.assign(s_canary_1) == "canary"
    # Session mới hoàn toàn phải đi stable dù bucket < 50
    s_brand_new = _find_session_in_range(router, 0, 50, prefix="fresh")
    assert router.assign(s_brand_new) == "stable"

    # Đóng session -> giải phóng assignment
    router.end_session(s_canary_1)
    assert router.assign(s_canary_1) == "stable"
