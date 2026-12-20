import math

import pytest
from conftest import make_hand

from gestures import (
    IDLE,
    PINCH,
    POINT,
    RIGHT,
    SCROLL_DOWN,
    SCROLL_UP,
    GestureEngine,
    finger_status,
    is_valid_landmarks,
)


@pytest.mark.parametrize(
    "extended, pinch, expected",
    [
        (("index",), None, POINT),
        ((), None, IDLE),
        (("index", "middle"), "middle", PINCH),
        (("index", "ring"), "ring", RIGHT),
        (("index", "middle", "ring"), None, SCROLL_UP),
        (("pinky",), None, SCROLL_DOWN),
    ],
)
def test_classify(extended, pinch, expected):
    hand = make_hand(extended, pinch)
    assert GestureEngine().classify(hand, finger_status(hand)) == expected


def test_finger_status_detects_extended_fingers():
    status = finger_status(make_hand(("index", "pinky")))
    assert status["index"] and status["pinky"]
    assert not status["middle"] and not status["ring"]


def test_curled_fingers_touching_is_not_a_pinch():
    hand = make_hand(("pinky",))
    hand[12] = (hand[8][0] + 2, hand[8][1])
    assert GestureEngine().classify(hand, finger_status(hand)) == SCROLL_DOWN


def test_pinch_hysteresis_keeps_pinch_until_release_threshold():
    engine = GestureEngine()
    hand = make_hand(("index", "middle"), "middle")
    engine.classify(hand, finger_status(hand))
    palm = math.dist(hand[0], hand[9])
    gap = palm * (engine.settings.pinch_engage + engine.settings.pinch_release) / 2
    hand[12] = (hand[8][0] + gap, hand[8][1])
    assert engine.classify(hand, finger_status(hand)) == PINCH


@pytest.mark.parametrize("bad", [None, [], [(0, 0)] * 20, [(0, 0)] * 20 + [(float("nan"), 0)], [(0,)] * 21])
def test_invalid_landmarks_rejected(bad):
    assert not is_valid_landmarks(bad)
    assert not any(finger_status(bad).values())


def test_update_rejects_invalid_landmarks():
    with pytest.raises(ValueError):
        GestureEngine().update([(0, 0)] * 5, 0.0)
