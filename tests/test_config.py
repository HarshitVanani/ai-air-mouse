import pytest

import config


def current():
    return {k: v for k, v in vars(config).items() if k.isupper()}


def test_default_config_is_valid():
    assert config.validate()


@pytest.mark.parametrize(
    "key, value",
    [
        ("CAM_INDEX", -1),
        ("TARGET_FPS", 0),
        ("DETECTION_CONFIDENCE", 1.5),
        ("PINCH_ENGAGE", 0.5),
        ("FRAME_MARGIN_X", 700),
        ("FRAME_MARGIN_TOP", 600),
        ("MIN_PALM_SIZE", 0.9),
        ("SCROLL_AMOUNT", 0),
        ("FILTER_MIN_CUTOFF", 0),
    ],
)
def test_invalid_values_rejected(key, value):
    cfg = current()
    cfg[key] = value
    with pytest.raises(ValueError):
        config.validate(cfg)
