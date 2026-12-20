import random
import statistics

import pytest

from filters import OneEuroFilter


def test_first_sample_passes_through():
    f = OneEuroFilter(1.0, 0.0)
    assert f(0.5, 0.0) == 0.5


def test_converges_to_constant_signal():
    f = OneEuroFilter(1.0, 0.0)
    f(0.0, 0.0)
    value = 0.0
    for i in range(1, 300):
        value = f(1.0, i / 60)
    assert value == pytest.approx(1.0, abs=1e-3)


def test_reduces_jitter():
    rng = random.Random(7)
    f = OneEuroFilter(0.8, 8.0)
    raw, out = [], []
    for i in range(300):
        x = 0.5 + rng.uniform(-0.005, 0.005)
        raw.append(x)
        out.append(f(x, i / 30))
    assert statistics.pstdev(out[60:]) < statistics.pstdev(raw[60:]) * 0.6


def test_fast_motion_has_low_lag():
    slow = OneEuroFilter(0.8, 0.0)
    adaptive = OneEuroFilter(0.8, 8.0)
    for i in range(30):
        x, t = i / 30, i / 30
        a, b = slow(x, t), adaptive(x, t)
    assert abs(x - b) < abs(x - a)


def test_reset_forgets_state():
    f = OneEuroFilter(1.0, 0.0)
    f(0.0, 0.0)
    f(0.0, 0.1)
    f.reset()
    assert f(0.9, 0.2) == 0.9


@pytest.mark.parametrize("args", [(0, 1.0), (1.0, -1.0), (1.0, 1.0, 0)])
def test_rejects_invalid_parameters(args):
    with pytest.raises(ValueError):
        OneEuroFilter(*args)
