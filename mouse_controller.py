import logging
import math
import os
import time
from dataclasses import dataclass

import config
from filters import OneEuroFilter
from gestures import GestureEngine, GestureSettings, is_valid_landmarks

log = logging.getLogger(__name__)
IS_WINDOWS = os.name == "nt"


@dataclass(frozen=True)
class Monitor:
    x: int
    y: int
    width: int
    height: int


class OSMouseBackend:
    def __init__(self):
        import pyautogui

        pyautogui.PAUSE = 0
        pyautogui.FAILSAFE = False
        self._pg = pyautogui
        self._user32 = None
        if IS_WINDOWS:
            import ctypes

            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except (AttributeError, OSError):
                try:
                    ctypes.windll.user32.SetProcessDPIAware()
                except (AttributeError, OSError):
                    log.warning("Could not enable DPI awareness; cursor may be offset on scaled displays")
            self._user32 = ctypes.windll.user32

    def move(self, x, y):
        if self._user32 is not None:
            self._user32.SetCursorPos(x, y)
        else:
            self._pg.moveTo(x, y)

    def click(self):
        self._pg.click()

    def right_click(self):
        self._pg.rightClick()

    def mouse_down(self):
        self._pg.mouseDown()

    def mouse_up(self):
        self._pg.mouseUp()

    def scroll(self, amount):
        self._pg.scroll(amount)


def detect_monitors():
    import screeninfo

    return [Monitor(m.x, m.y, m.width, m.height) for m in screeninfo.get_monitors()]


class MouseController:
    def __init__(self, backend=None, monitors=None, settings=None, cfg=config):
        self.cfg = cfg
        self.backend = backend if backend is not None else OSMouseBackend()
        self.monitors = list(monitors) if monitors is not None else detect_monitors()
        if not self.monitors:
            raise RuntimeError("No displays detected")

        self.min_x = min(m.x for m in self.monitors)
        self.min_y = min(m.y for m in self.monitors)
        self.max_x = max(m.x + m.width for m in self.monitors)
        self.max_y = max(m.y + m.height for m in self.monitors)
        self.total_width = self.max_x - self.min_x
        self.total_height = self.max_y - self.min_y
        log.info("Virtual desktop %dx%d across %d display(s)", self.total_width, self.total_height, len(self.monitors))

        self.curr_x = self.min_x + self.total_width / 2
        self.curr_y = self.min_y + self.total_height / 2
        self.anchor_px = None
        self.active_gesture = "NO HAND"
        self._last_sent = None
        self.action_counts = {}

        self.engine = GestureEngine(settings or GestureSettings.from_config(cfg))
        self.fx = OneEuroFilter(cfg.FILTER_MIN_CUTOFF, cfg.FILTER_BETA, cfg.FILTER_D_CUTOFF)
        self.fy = OneEuroFilter(cfg.FILTER_MIN_CUTOFF, cfg.FILTER_BETA, cfg.FILTER_D_CUTOFF)

    def normalize(self, raw_x, raw_y, frame_w, frame_h):
        x1, x2 = self.cfg.FRAME_MARGIN_X, frame_w - self.cfg.FRAME_MARGIN_X
        y1, y2 = self.cfg.FRAME_MARGIN_TOP, frame_h - self.cfg.FRAME_MARGIN_BOTTOM
        if x2 <= x1 or y2 <= y1:
            raise ValueError("Frame is too small for the configured interaction margins")
        nx = min(max((raw_x - x1) / (x2 - x1), 0.0), 1.0)
        ny = min(max((raw_y - y1) / (y2 - y1), 0.0), 1.0)
        return nx, ny

    def to_desktop(self, nx, ny):
        return self.min_x + nx * (self.total_width - 1), self.min_y + ny * (self.total_height - 1)

    def _move(self, x, y):
        cx = int(round(min(max(x, self.min_x), self.max_x - 1)))
        cy = int(round(min(max(y, self.min_y), self.max_y - 1)))
        if self._last_sent == (cx, cy):
            return
        self._last_sent = (cx, cy)
        self.backend.move(cx, cy)

    def _execute(self, actions):
        for action in actions:
            name, args = action[0], action[1:]
            try:
                getattr(self.backend, name)(*args)
            except Exception:
                log.exception("Mouse action %s failed", name)
                continue
            self.action_counts[name] = self.action_counts.get(name, 0) + 1
            log.info("action=%s args=%s cursor=(%d,%d)", name, args, self.curr_x, self.curr_y)

    def process(self, landmarks_px, frame_w, frame_h, now=None):
        now = time.monotonic() if now is None else now
        if not is_valid_landmarks(landmarks_px):
            self.on_hand_lost()
            return self.active_gesture

        result = self.engine.update(landmarks_px, now)
        self.anchor_px = (int(result.anchor[0]), int(result.anchor[1]))
        self._execute(result.actions)

        nx, ny = self.normalize(*result.anchor, frame_w, frame_h)
        sx, sy = self.fx(nx, now), self.fy(ny, now)
        if result.move_cursor:
            tx, ty = self.to_desktop(sx, sy)
            if math.hypot(tx - self.curr_x, ty - self.curr_y) >= self.cfg.DEAD_ZONE_PX:
                self.curr_x, self.curr_y = tx, ty
                self._move(tx, ty)

        self.active_gesture = result.label
        return self.active_gesture

    def on_hand_lost(self):
        self._execute(self.engine.release())
        self.fx.reset()
        self.fy.reset()
        self.anchor_px = None
        self.active_gesture = "NO HAND"

    def shutdown(self):
        self.on_hand_lost()
