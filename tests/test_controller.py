import random

import pytest
from conftest import feed, make_hand

from mouse_controller import Monitor, MouseController

POINTING = make_hand(("index",))
PINCHED = make_hand(("index", "middle"), "middle")
RIGHT_PINCH = make_hand(("index", "ring"), "ring")
THREE_UP = make_hand(("index", "middle", "ring"))
PINKY_UP = make_hand(("pinky",))
FIST = make_hand(())


def test_quick_pinch_clicks_once(controller, backend, clock):
    feed(controller, POINTING, 5, clock)
    feed(controller, PINCHED, 4, clock)
    feed(controller, POINTING, 3, clock)
    assert backend.actions() == [("click",)]


def test_held_pinch_drags_and_drops(controller, backend, clock):
    feed(controller, POINTING, 5, clock)
    assert feed(controller, PINCHED, 20, clock) == "DRAGGING"
    feed(controller, POINTING, 2, clock)
    assert backend.actions() == [("mouse_down",), ("mouse_up",)]


def test_right_click_fires_once_per_gesture(controller, backend, clock):
    feed(controller, POINTING, 5, clock)
    feed(controller, RIGHT_PINCH, 15, clock)
    assert backend.actions() == [("right_click",)]


def test_scroll_up_and_down(controller, backend, clock):
    feed(controller, THREE_UP, 15, clock)
    feed(controller, PINKY_UP, 15, clock)
    scrolls = [a for a in backend.actions() if a[0] == "scroll"]
    assert scrolls and scrolls[0][1] > 0 and scrolls[-1][1] < 0
    assert ("click",) not in backend.actions()


def test_pinky_scroll_never_clicks(controller, backend, clock):
    for _ in range(5):
        feed(controller, POINTING, 5, clock)
        feed(controller, PINKY_UP, 10, clock)
    assert ("click",) not in backend.actions()


def test_scroll_is_rate_limited(controller, backend, clock):
    feed(controller, THREE_UP, 60, clock)
    scrolls = [a for a in backend.actions() if a[0] == "scroll"]
    seconds = 60 * clock.dt
    assert len(scrolls) <= seconds / controller.engine.settings.scroll_interval + 1


def test_fist_freezes_cursor(controller, backend, clock):
    feed(controller, POINTING, 10, clock)
    feed(controller, FIST, 5, clock)
    before = len(backend.moves())
    feed(controller, make_hand((), ox=900, oy=300), 10, clock)
    assert len(backend.moves()) == before


def test_cursor_steady_when_hand_jitters(controller, backend, clock):
    rng = random.Random(1)
    for _ in range(90):
        hand = [(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)) for x, y in POINTING]
        controller.process(hand, 1280, 720, now=clock())
    xs = [m[1] for m in backend.moves()[-30:]] or [controller.curr_x]
    assert max(xs) - min(xs) <= 6


def test_hand_lost_releases_drag(controller, backend, clock):
    feed(controller, PINCHED, 20, clock)
    controller.process([], 1280, 720, now=clock())
    assert backend.actions()[-1] == ("mouse_up",)
    assert controller.active_gesture == "NO HAND"


def test_cursor_stays_inside_virtual_desktop(backend, clock):
    ctrl = MouseController(backend=backend, monitors=[Monitor(0, 0, 1920, 1080), Monitor(1920, 0, 1280, 1024)])
    feed(ctrl, make_hand(("index",), ox=1270, oy=20), 30, clock)
    feed(ctrl, make_hand(("index",), ox=0, oy=700), 30, clock)
    for _, x, y in backend.moves():
        assert 0 <= x < 3200 and 0 <= y < 1080


def test_backend_failure_is_contained(controller, backend, clock):
    def boom():
        raise OSError("injection blocked")

    backend.click = boom
    feed(controller, POINTING, 5, clock)
    feed(controller, PINCHED, 4, clock)
    assert feed(controller, POINTING, 3, clock) in ("LEFT CLICK", "TRACKING")


def test_requires_at_least_one_monitor(backend):
    with pytest.raises(RuntimeError):
        MouseController(backend=backend, monitors=[])
