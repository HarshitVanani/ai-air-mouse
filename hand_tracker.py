"""
High-Performance Hand Tracking Module
Compatible with modern MediaPipe Tasks Vision API & Legacy Solutions
"""
import os
import urllib.request
import cv2
import numpy as np
import mediapipe as mp
import config

# Hand skeleton connections for visualization
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),        # Index
    (0, 9), (9, 10), (10, 11), (11, 12),   # Middle
    (0, 13), (13, 14), (14, 15), (15, 16), # Ring
    (0, 17), (17, 18), (18, 19), (19, 20), # Pinky
    (5, 9), (9, 13), (13, 17)              # Palm baseline
]

MODEL_PATH = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

class HandTracker:
    def __init__(self, max_hands=1, detection_con=0.7, track_con=0.7):
        self.max_hands = max_hands
        self.results = None
        self.legacy_mode = hasattr(mp, "solutions") and hasattr(mp.solutions, "hands")

        if self.legacy_mode:
            # Fallback for older mediapipe
            self.mp_hands = mp.solutions.hands
            self.detector = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=max_hands,
                min_detection_confidence=detection_con,
                min_tracking_confidence=track_con
            )
        else:
            # Modern MediaPipe Tasks API
            self._ensure_model_exists()
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision

            base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                num_hands=max_hands,
                min_hand_detection_confidence=detection_con,
                min_tracking_confidence=track_con,
                running_mode=vision.RunningMode.IMAGE
            )
            self.detector = vision.HandLandmarker.create_from_options(options)

    def _ensure_model_exists(self):
        """Downloads the official Google hand_landmarker model if missing."""
        if not os.path.exists(MODEL_PATH):
            print(f"Downloading official MediaPipe model to {MODEL_PATH} (~9MB)...")
            try:
                urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
                print("Model downloaded successfully!")
            except Exception as e:
                raise RuntimeError(f"Failed to auto-download hand landmarker model: {e}")

    def process_frame(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        if self.legacy_mode:
            rgb_frame.flags.writeable = False
            self.results = self.detector.process(rgb_frame)
        else:
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            self.results = self.detector.detect(mp_image)

        return self.results

    def get_landmarks(self, frame):
        h, w, _ = frame.shape
        landmarks_px = []
        landmarks_norm = []

        if self.legacy_mode:
            if self.results and self.results.multi_hand_landmarks:
                for lm in self.results.multi_hand_landmarks[0].landmark:
                    landmarks_px.append((int(lm.x * w), int(lm.y * h)))
                    landmarks_norm.append((lm.x, lm.y, lm.z))
        else:
            if self.results and self.results.hand_landmarks:
                for lm in self.results.hand_landmarks[0]:
                    landmarks_px.append((int(lm.x * w), int(lm.y * h)))
                    landmarks_norm.append((lm.x, lm.y, lm.z))

        return landmarks_px, landmarks_norm

    def get_finger_status(self, landmarks_px):
        """
        Determines which fingers are upright / extended.
        Returns: {'thumb': bool, 'index': bool, 'middle': bool, 'ring': bool, 'pinky': bool}
        """
        if len(landmarks_px) < 21:
            return {'thumb': False, 'index': False, 'middle': False, 'ring': False, 'pinky': False}

        tip_ids = [4, 8, 12, 16, 20]
        status = {}
        names = ['thumb', 'index', 'middle', 'ring', 'pinky']

        # Index, Middle, Ring, Pinky: tip Y < PIP Y (higher up on screen)
        for i in range(1, 5):
            status[names[i]] = landmarks_px[tip_ids[i]][1] < landmarks_px[tip_ids[i] - 2][1]

        # Thumb: horizontal displacement relative to MCP joint
        status['thumb'] = abs(landmarks_px[4][0] - landmarks_px[2][0]) > 25

        return status

    def draw_futuristic_skeleton(self, frame, landmarks_px):
        if len(landmarks_px) < 21:
            return

        # Draw glowing neon connection lines
        for p1, p2 in HAND_CONNECTIONS:
            cv2.line(frame, landmarks_px[p1], landmarks_px[p2], config.COLOR_CYAN, 2, cv2.LINE_AA)

        # Draw futuristic joints & fingertip targeting rings
        for idx, pt in enumerate(landmarks_px):
            is_tip = idx in [4, 8, 12, 16, 20]
            radius = 6 if is_tip else 3
            color = config.COLOR_MAGENTA if idx == 8 else config.COLOR_NEON_GREEN
            cv2.circle(frame, pt, radius, color, -1, cv2.LINE_AA)
            cv2.circle(frame, pt, radius + 2, config.COLOR_WHITE, 1, cv2.LINE_AA)