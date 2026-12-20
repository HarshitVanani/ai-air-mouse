import logging
import os
import time
import urllib.request

import cv2

import config
from gestures import distance

log = logging.getLogger(__name__)

HAND_CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (0, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (0, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (5, 9),
    (9, 13),
    (13, 17),
]
FINGERTIPS = (4, 8, 12, 16, 20)

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)


def ensure_model(path=MODEL_PATH, url=MODEL_URL):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    if not url.startswith("https://"):
        raise ValueError("Model URL must use HTTPS")
    log.info("Downloading MediaPipe hand model to %s", path)
    tmp_path = path + ".part"
    try:
        urllib.request.urlretrieve(url, tmp_path)  # nosec B310
        os.replace(tmp_path, path)
    except OSError as exc:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise RuntimeError(f"Could not download the hand model: {exc}") from exc
    return path


class HandTracker:
    def __init__(self, cfg=config):
        import mediapipe as mp

        self.cfg = cfg
        self.mp = mp
        self.results = None
        self._last_ts_ms = -1
        self._seen_frames = 0
        self.legacy_mode = hasattr(mp, "solutions") and hasattr(mp.solutions, "hands")

        if self.legacy_mode:
            self.detector = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                model_complexity=1,
                min_detection_confidence=cfg.DETECTION_CONFIDENCE,
                min_tracking_confidence=cfg.TRACKING_CONFIDENCE,
            )
        else:
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision

            options = vision.HandLandmarkerOptions(
                base_options=python.BaseOptions(model_asset_path=ensure_model()),
                num_hands=1,
                min_hand_detection_confidence=cfg.DETECTION_CONFIDENCE,
                min_hand_presence_confidence=cfg.PRESENCE_CONFIDENCE,
                min_tracking_confidence=cfg.TRACKING_CONFIDENCE,
                running_mode=vision.RunningMode.VIDEO,
            )
            self.detector = vision.HandLandmarker.create_from_options(options)

    def process_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        if self.legacy_mode:
            rgb.flags.writeable = False
            self.results = self.detector.process(rgb)
        else:
            ts_ms = max(int(time.monotonic() * 1000), self._last_ts_ms + 1)
            self._last_ts_ms = ts_ms
            image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
            self.results = self.detector.detect_for_video(image, ts_ms)
        return self.results

    def _raw_landmarks(self):
        if self.results is None:
            return None
        if self.legacy_mode:
            hands = self.results.multi_hand_landmarks
            return hands[0].landmark if hands else None
        hands = self.results.hand_landmarks
        return hands[0] if hands else None

    def get_landmarks(self, frame):
        h, w = frame.shape[:2]
        raw = self._raw_landmarks()
        if raw is None or len(raw) < 21:
            self._seen_frames = 0
            return []

        landmarks = [(int(lm.x * w), int(lm.y * h)) for lm in raw]
        palm = distance(landmarks[0], landmarks[9]) / h
        if not self.cfg.MIN_PALM_SIZE <= palm <= self.cfg.MAX_PALM_SIZE:
            self._seen_frames = 0
            return []

        self._seen_frames += 1
        return landmarks if self._seen_frames >= self.cfg.PRESENCE_FRAMES else []

    def close(self):
        close = getattr(self.detector, "close", None)
        if callable(close):
            close()


def draw_skeleton(frame, landmarks):
    if len(landmarks) < 21:
        return
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, landmarks[a], landmarks[b], config.COLOR_CYAN, 2, cv2.LINE_AA)
    for idx, point in enumerate(landmarks):
        radius = 6 if idx in FINGERTIPS else 3
        color = config.COLOR_MAGENTA if idx == 8 else config.COLOR_NEON_GREEN
        cv2.circle(frame, point, radius, color, -1, cv2.LINE_AA)
        cv2.circle(frame, point, radius + 2, config.COLOR_WHITE, 1, cv2.LINE_AA)
