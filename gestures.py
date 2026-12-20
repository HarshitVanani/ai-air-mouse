import math
from dataclasses import dataclass, field

POINT = "POINT"
PINCH = "PINCH"
RIGHT = "RIGHT"
SCROLL_UP = "SCROLL_UP"
SCROLL_DOWN = "SCROLL_DOWN"
IDLE = "IDLE"

LANDMARK_COUNT = 21
FINGER_JOINTS = {"index": (8, 6), "middle": (12, 10), "ring": (16, 14), "pinky": (20, 18)}


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_valid_landmarks(landmarks):
    if landmarks is None or len(landmarks) != LANDMARK_COUNT:
        return False
    for point in landmarks:
        if len(point) < 2:
            return False
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in point[:2]):
            return False
    return True


def palm_size(landmarks):
    return max(distance(landmarks[0], landmarks[9]), 1.0)


def cursor_anchor(landmarks):
    return ((landmarks[5][0] + landmarks[9][0]) / 2.0, (landmarks[5][1] + landmarks[9][1]) / 2.0)


def finger_status(landmarks):
    if not is_valid_landmarks(landmarks):
        return {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}
    wrist = landmarks[0]
    status = {
        name: distance(wrist, landmarks[tip]) > distance(wrist, landmarks[pip]) * 1.08
        for name, (tip, pip) in FINGER_JOINTS.items()
    }
    status["thumb"] = distance(landmarks[4], landmarks[17]) > distance(landmarks[3], landmarks[17]) * 1.05
    return status


@dataclass(frozen=True)
class GestureSettings:
    pinch_engage: float = 0.22
    pinch_release: float = 0.32
    confirm_frames: int = 2
    scroll_confirm_frames: int = 5
    drag_hold_delay: float = 0.40
    click_cooldown: float = 0.15
    right_click_cooldown: float = 0.6
    scroll_amount: int = 120
    scroll_interval: float = 0.12

    @classmethod
    def from_config(cls, cfg):
        return cls(
            pinch_engage=cfg.PINCH_ENGAGE,
            pinch_release=cfg.PINCH_RELEASE,
            confirm_frames=cfg.GESTURE_CONFIRM_FRAMES,
            scroll_confirm_frames=cfg.SCROLL_CONFIRM_FRAMES,
            drag_hold_delay=cfg.DRAG_HOLD_DELAY,
            click_cooldown=cfg.CLICK_COOLDOWN,
            right_click_cooldown=cfg.RIGHT_CLICK_COOLDOWN,
            scroll_amount=cfg.SCROLL_AMOUNT,
            scroll_interval=cfg.SCROLL_INTERVAL,
        )


@dataclass
class GestureResult:
    pose: str
    label: str
    anchor: tuple
    move_cursor: bool
    actions: list = field(default_factory=list)


class GestureEngine:
    def __init__(self, settings=None):
        self.settings = settings or GestureSettings()
        self.last_click_time = -math.inf
        self.last_right_click_time = -math.inf
        self.last_scroll_time = -math.inf
        self.reset()

    def reset(self):
        self.pinch_on = False
        self.right_on = False
        self.candidate_pose = IDLE
        self.candidate_count = 0
        self.stable_pose = IDLE
        self.pinch_start_time = None
        self.is_dragging = False
        self.label = "NO HAND"

    def classify(self, landmarks, fingers):
        s = self.settings
        palm = palm_size(landmarks)
        d_index_middle = distance(landmarks[8], landmarks[12]) / palm
        d_index_ring = distance(landmarks[8], landmarks[16]) / palm

        can_pinch = fingers["index"] and fingers["middle"] and not fingers["ring"]
        can_right = fingers["index"] and fingers["ring"] and not fingers["pinky"]
        self.pinch_on = can_pinch and d_index_middle < (s.pinch_release if self.pinch_on else s.pinch_engage)
        self.right_on = can_right and d_index_ring < (s.pinch_release if self.right_on else s.pinch_engage)

        if self.pinch_on and self.right_on:
            if d_index_middle <= d_index_ring:
                self.right_on = False
            else:
                self.pinch_on = False

        # Index + Middle fingertips touching, Ring folded -> left click / hold to drag
        if self.pinch_on:
            return PINCH
        # Index + Ring fingertips touching (both straight) -> right click
        if self.right_on:
            return RIGHT

        index, middle, ring, pinky = fingers["index"], fingers["middle"], fingers["ring"], fingers["pinky"]
        # Index + Middle + Ring up, Pinky down -> scroll up
        if index and middle and ring and not pinky:
            return SCROLL_UP
        # Only Pinky up -> scroll down
        if pinky and not index and not middle and not ring:
            return SCROLL_DOWN
        # Index finger up -> move cursor
        if index:
            return POINT
        # Fist -> freeze cursor
        return IDLE

    def _stabilize(self, raw_pose):
        if raw_pose == self.candidate_pose:
            self.candidate_count += 1
        else:
            self.candidate_pose = raw_pose
            self.candidate_count = 1

        if self.stable_pose == PINCH and raw_pose != PINCH:
            needed = 1
        elif raw_pose in (SCROLL_UP, SCROLL_DOWN):
            needed = self.settings.scroll_confirm_frames
        else:
            needed = self.settings.confirm_frames
        return self.candidate_pose if self.candidate_count >= needed else self.stable_pose

    def update(self, landmarks, now):
        if not is_valid_landmarks(landmarks):
            raise ValueError("expected 21 finite (x, y) landmarks")

        s = self.settings
        actions = []
        previous = self.stable_pose
        pose = self._stabilize(self.classify(landmarks, finger_status(landmarks)))
        self.stable_pose = pose

        if previous == PINCH and pose != PINCH:
            if self.is_dragging:
                actions.append(("mouse_up",))
                self.is_dragging = False
                self.label = "DROPPED"
            elif pose in (POINT, IDLE) and now - self.last_click_time >= s.click_cooldown:
                actions.append(("click",))
                self.last_click_time = now
                self.label = "LEFT CLICK"
            self.pinch_start_time = None

        move_cursor = pose == POINT or (pose == PINCH and self.is_dragging)

        if pose == PINCH:
            if previous != PINCH:
                self.pinch_start_time = now
            if not self.is_dragging and now - self.pinch_start_time >= s.drag_hold_delay:
                actions.append(("mouse_down",))
                self.is_dragging = True
            self.label = "DRAGGING" if self.is_dragging else "PINCHING"
        elif pose == RIGHT:
            if previous != RIGHT and now - self.last_right_click_time >= s.right_click_cooldown:
                actions.append(("right_click",))
                self.last_right_click_time = now
            self.label = "RIGHT CLICK"
        elif pose in (SCROLL_UP, SCROLL_DOWN):
            if now - self.last_scroll_time >= s.scroll_interval:
                actions.append(("scroll", s.scroll_amount if pose == SCROLL_UP else -s.scroll_amount))
                self.last_scroll_time = now
            self.label = "SCROLL UP" if pose == SCROLL_UP else "SCROLL DOWN"
        elif pose == POINT:
            if previous == POINT or self.label not in ("LEFT CLICK", "DROPPED"):
                self.label = "TRACKING"
        else:
            self.label = "CLUTCH (FIST)"

        return GestureResult(pose, self.label, cursor_anchor(landmarks), move_cursor, actions)

    def release(self):
        actions = [("mouse_up",)] if self.is_dragging else []
        self.reset()
        return actions
