import time

from conftest import make_hand

from mouse_controller import Monitor, MouseController

FRAME_BUDGET_MS = 1.0


class NullBackend:
    def __getattr__(self, name):
        return lambda *args: None


def test_per_frame_processing_fits_budget():
    ctrl = MouseController(backend=NullBackend(), monitors=[Monitor(0, 0, 1920, 1080)])
    hands = [make_hand(("index",), ox=400 + i % 400, oy=300) for i in range(2000)]
    start = time.perf_counter()
    for i, hand in enumerate(hands):
        ctrl.process(hand, 1280, 720, now=i / 60)
    per_frame_ms = (time.perf_counter() - start) * 1000 / len(hands)
    assert per_frame_ms < FRAME_BUDGET_MS, f"{per_frame_ms:.3f} ms per frame"
