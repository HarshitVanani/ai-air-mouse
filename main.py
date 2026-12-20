import logging
import os
import sys
import time

import cv2

import config
import hud
from hand_tracker import HandTracker, draw_skeleton
from logger import setup_logging
from mouse_controller import MouseController

log = logging.getLogger("air_mouse")

CONTROLS = """
AI AIR MOUSE - CONTROLS
  Index finger up                      -> move cursor
  Fist                                 -> freeze cursor
  Index + Middle tips touch, release   -> left click
  Index + Middle tips touch, hold      -> drag and drop
  Index + Ring tips touch              -> right click
  Index + Middle + Ring up             -> scroll up
  Only Pinky up                        -> scroll down
  M                                    -> pause / resume
  Q                                    -> quit
"""


def open_camera(cfg=config):
    cap = cv2.VideoCapture(cfg.CAM_INDEX, cv2.CAP_DSHOW) if os.name == "nt" else None
    if cap is None or not cap.isOpened():
        if cap is not None:
            cap.release()
        cap = cv2.VideoCapture(cfg.CAM_INDEX)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {cfg.CAM_INDEX}")

    if cfg.USE_MJPG:
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.CAM_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, cfg.TARGET_FPS)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    log.info(
        "Camera %d opened at %dx%d",
        cfg.CAM_INDEX,
        int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
    )
    return cap


class Telemetry:
    def __init__(self, interval):
        self.interval = interval
        self.fps = 0.0
        self._prev = time.perf_counter()
        self._window_start = self._prev
        self._frames = 0
        self._latency_total = 0.0

    def tick(self, latency_s):
        now = time.perf_counter()
        dt = now - self._prev
        self._prev = now
        if dt > 0:
            self.fps = 1.0 / dt if self.fps == 0 else self.fps * 0.9 + (1.0 / dt) * 0.1
        self._frames += 1
        self._latency_total += latency_s

    def maybe_report(self, controller):
        now = time.perf_counter()
        if now - self._window_start < self.interval or self._frames == 0:
            return
        log.info(
            "telemetry fps=%.1f avg_latency_ms=%.1f actions=%s",
            self.fps,
            1000 * self._latency_total / self._frames,
            controller.action_counts,
        )
        self._window_start, self._frames, self._latency_total = now, 0, 0.0


def run():
    config.validate()
    cap = open_camera()
    tracker = None
    controller = None
    try:
        tracker = HandTracker()
        controller = MouseController()
        telemetry = Telemetry(config.TELEMETRY_INTERVAL)
        mouse_enabled = True
        read_failures = 0
        print(CONTROLS)

        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                read_failures += 1
                if read_failures >= config.MAX_READ_FAILURES:
                    raise RuntimeError("Camera stopped delivering frames")
                continue
            read_failures = 0
            started = time.perf_counter()

            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            tracker.process_frame(frame)
            landmarks = tracker.get_landmarks(frame)

            if landmarks:
                draw_skeleton(frame, landmarks)
                if mouse_enabled:
                    label = controller.process(landmarks, w, h)
                else:
                    label = "PAUSED (PRESS 'M')"
                anchor = controller.anchor_px or landmarks[9]
                hud.draw_reticle(frame, anchor, hud.gesture_color(label))
            else:
                controller.on_hand_lost()
                label = "NO HAND"

            box_color = config.COLOR_CYAN if mouse_enabled else (100, 100, 100)
            hud.draw_corner_box(
                frame,
                (config.FRAME_MARGIN_X, config.FRAME_MARGIN_TOP),
                (w - config.FRAME_MARGIN_X, h - config.FRAME_MARGIN_BOTTOM),
                box_color,
            )

            telemetry.tick(time.perf_counter() - started)
            telemetry.maybe_report(controller)
            hud.draw_overlay(frame, int(telemetry.fps), label, controller, mouse_enabled)
            cv2.imshow("AI Air Mouse", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("m"):
                mouse_enabled = not mouse_enabled
                controller.on_hand_lost()
                log.info("Mouse control %s", "enabled" if mouse_enabled else "paused")
    finally:
        if controller is not None:
            controller.shutdown()
        if tracker is not None:
            tracker.close()
        cap.release()
        cv2.destroyAllWindows()
        log.info("AI Air Mouse shut down cleanly")


def main():
    setup_logging()
    try:
        run()
    except KeyboardInterrupt:
        log.info("Interrupted by user")
    except (RuntimeError, ValueError) as exc:
        log.error("%s", exc)
        return 1
    except Exception:
        log.exception("Unexpected error")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
