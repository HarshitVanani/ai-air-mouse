CAM_INDEX = 0
CAM_WIDTH = 1280
CAM_HEIGHT = 720
TARGET_FPS = 60
USE_MJPG = True
MAX_READ_FAILURES = 30

DETECTION_CONFIDENCE = 0.75
PRESENCE_CONFIDENCE = 0.75
TRACKING_CONFIDENCE = 0.7
PRESENCE_FRAMES = 4
MIN_PALM_SIZE = 0.06
MAX_PALM_SIZE = 0.60

FRAME_MARGIN_X = 200
FRAME_MARGIN_TOP = 70
FRAME_MARGIN_BOTTOM = 230

FILTER_MIN_CUTOFF = 0.8
FILTER_BETA = 8.0
FILTER_D_CUTOFF = 1.0
DEAD_ZONE_PX = 1.5

PINCH_ENGAGE = 0.22
PINCH_RELEASE = 0.32
GESTURE_CONFIRM_FRAMES = 2
SCROLL_CONFIRM_FRAMES = 5
DRAG_HOLD_DELAY = 0.40
CLICK_COOLDOWN = 0.15
RIGHT_CLICK_COOLDOWN = 0.6
SCROLL_AMOUNT = 120
SCROLL_INTERVAL = 0.12

TELEMETRY_INTERVAL = 5.0

COLOR_CYAN = (255, 235, 0)
COLOR_NEON_GREEN = (50, 255, 50)
COLOR_MAGENTA = (255, 0, 230)
COLOR_ORANGE = (0, 140, 255)
COLOR_WHITE = (255, 255, 255)
COLOR_DARK_PANEL = (20, 20, 20)


def _require(condition, message):
    if not condition:
        raise ValueError(f"Invalid configuration: {message}")


def validate(cfg=None):
    c = cfg if cfg is not None else globals()
    get = c.get if isinstance(c, dict) else lambda k: getattr(c, k)

    _require(isinstance(get("CAM_INDEX"), int) and get("CAM_INDEX") >= 0, "CAM_INDEX must be a non-negative integer")
    _require(get("CAM_WIDTH") > 0 and get("CAM_HEIGHT") > 0, "camera resolution must be positive")
    _require(0 < get("TARGET_FPS") <= 240, "TARGET_FPS must be in (0, 240]")
    _require(get("MAX_READ_FAILURES") >= 1, "MAX_READ_FAILURES must be >= 1")

    for key in ("DETECTION_CONFIDENCE", "PRESENCE_CONFIDENCE", "TRACKING_CONFIDENCE"):
        _require(0.0 < get(key) <= 1.0, f"{key} must be in (0, 1]")
    _require(get("PRESENCE_FRAMES") >= 1, "PRESENCE_FRAMES must be >= 1")
    _require(0.0 < get("MIN_PALM_SIZE") < get("MAX_PALM_SIZE") <= 1.0, "invalid palm size range")

    _require(
        get("FRAME_MARGIN_X") >= 0 and 2 * get("FRAME_MARGIN_X") < get("CAM_WIDTH"),
        "FRAME_MARGIN_X leaves no horizontal interaction area",
    )
    _require(
        get("FRAME_MARGIN_TOP") >= 0
        and get("FRAME_MARGIN_BOTTOM") >= 0
        and get("FRAME_MARGIN_TOP") + get("FRAME_MARGIN_BOTTOM") < get("CAM_HEIGHT"),
        "vertical margins leave no interaction area",
    )

    _require(get("FILTER_MIN_CUTOFF") > 0 and get("FILTER_D_CUTOFF") > 0, "filter cutoffs must be positive")
    _require(get("FILTER_BETA") >= 0, "FILTER_BETA must be >= 0")
    _require(get("DEAD_ZONE_PX") >= 0, "DEAD_ZONE_PX must be >= 0")

    _require(0 < get("PINCH_ENGAGE") < get("PINCH_RELEASE"), "PINCH_ENGAGE must be positive and below PINCH_RELEASE")
    _require(get("GESTURE_CONFIRM_FRAMES") >= 1 and get("SCROLL_CONFIRM_FRAMES") >= 1, "confirm frames must be >= 1")
    for key in ("DRAG_HOLD_DELAY", "CLICK_COOLDOWN", "RIGHT_CLICK_COOLDOWN", "SCROLL_INTERVAL", "TELEMETRY_INTERVAL"):
        _require(get(key) >= 0, f"{key} must be >= 0")
    _require(get("SCROLL_AMOUNT") > 0, "SCROLL_AMOUNT must be positive")
    return True
