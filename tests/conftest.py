import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mouse_controller import Monitor, MouseController  # noqa: E402

UP = {"index", "middle", "ring", "pinky"}


def make_hand(extended=("index",), pinch=None, ox=640, oy=380):
    p = [(ox, oy)] * 21
    p[0] = (ox, oy + 150)
    p[3], p[4] = (ox - 60, oy + 60), (ox - 50, oy + 70)
    p[5], p[9], p[13], p[17] = (ox - 30, oy), (ox, oy), (ox + 30, oy), (ox + 55, oy + 10)
    fingers = {"index": (5, 6, 8, -30), "middle": (9, 10, 12, 0), "ring": (13, 14, 16, 30), "pinky": (17, 18, 20, 55)}
    for name, (_mcp, pip, tip, dx) in fingers.items():
        p[pip] = (ox + dx, oy - 40)
        p[tip] = (ox + dx, oy - 95) if name in extended else (ox + dx, oy + 70)
    if pinch == "middle":
        p[12] = (p[8][0] + 4, p[8][1] + 2)
    elif pinch == "ring":
        p[16] = (p[8][0] + 4, p[8][1] + 2)
    return [(float(x), float(y)) for x, y in p]


class FakeBackend:
    def __init__(self):
        self.calls = []

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def click(self):
        self.calls.append(("click",))

    def right_click(self):
        self.calls.append(("right_click",))

    def mouse_down(self):
        self.calls.append(("mouse_down",))

    def mouse_up(self):
        self.calls.append(("mouse_up",))

    def scroll(self, amount):
        self.calls.append(("scroll", amount))

    def actions(self):
        return [c for c in self.calls if c[0] != "move"]

    def moves(self):
        return [c for c in self.calls if c[0] == "move"]


@pytest.fixture
def backend():
    return FakeBackend()


@pytest.fixture
def controller(backend):
    return MouseController(backend=backend, monitors=[Monitor(0, 0, 1920, 1080)])


class Clock:
    def __init__(self, fps=30):
        self.t = 0.0
        self.dt = 1.0 / fps

    def __call__(self):
        self.t += self.dt
        return self.t


@pytest.fixture
def clock():
    return Clock()


def feed(controller, hand, frames, clock):
    label = None
    for _ in range(frames):
        label = controller.process(hand, 1280, 720, now=clock())
    return label
