"""
Multi-Display Mouse Controller with Apple Trackpad-style Ballistics & Gesture Engine
"""
import math
import time
import os
import numpy as np
import pyautogui
import screeninfo
import config

# Disable PyAutoGUI artificial delays for 60 FPS responsiveness
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False

# High-performance Windows cursor positioning (0ms overhead)
IS_WINDOWS = os.name == 'nt'
if IS_WINDOWS:
    import ctypes

class MouseController:
    def __init__(self):
        # Multi-monitor desktop calculation
        self.monitors = screeninfo.get_monitors()
        self.min_x = min(m.x for m in self.monitors)
        self.min_y = min(m.y for m in self.monitors)
        self.max_x = max(m.x + m.width for m in self.monitors)
        self.max_y = max(m.y + m.height for m in self.monitors)
        self.total_width = self.max_x - self.min_x
        self.total_height = self.max_y - self.min_y

        print(f"[Multi-Screen] Total virtual canvas: {self.total_width}x{self.total_height} across {len(self.monitors)} display(s).")

        # Cursor smoothing state
        self.curr_x = self.min_x + self.total_width // 2
        self.curr_y = self.min_y + self.total_height // 2
        self.target_x = self.curr_x
        self.target_y = self.curr_y

        # Gesture & Click states
        self.pinch_start_time = None
        self.is_dragging = False
        self.last_click_time = 0
        self.last_right_click_time = 0
        self.last_scroll_time = 0
        self.active_gesture = "IDLE"

    def move_cursor_direct(self, x, y):
        """Moves cursor with zero overhead on Windows, falls back to PyAutoGUI."""
        clamped_x = int(np.clip(x, self.min_x, self.max_x - 1))
        clamped_y = int(np.clip(y, self.min_y, self.max_y - 1))
        if IS_WINDOWS:
            ctypes.windll.user32.SetCursorPos(clamped_x, clamped_y)
        else:
            pyautogui.moveTo(clamped_x, clamped_y)

    def update_cursor(self, raw_x, raw_y, frame_w, frame_h):
        """
        Maps webcam interaction box to multi-display virtual desktop
        with Apple trackpad-style dynamic ballistics and anti-jitter dead-zone.
        """
        # Active interaction box mapping (prevents arm strain)
        box_x1 = config.FRAME_MARGIN_X
        box_x2 = frame_w - config.FRAME_MARGIN_X
        box_y1 = config.FRAME_MARGIN_Y
        box_y2 = frame_h - config.FRAME_MARGIN_Y

        # Normalized coordinates [0.0, 1.0]
        norm_x = np.interp(raw_x, [box_x1, box_x2], [0, 1])
        norm_y = np.interp(raw_y, [box_y1, box_y2], [0, 1])

        # Map to multi-display canvas
        self.target_x = self.min_x + norm_x * self.total_width
        self.target_y = self.min_y + norm_y * self.total_height

        # Calculate movement distance
        dx = self.target_x - self.curr_x
        dy = self.target_y - self.curr_y
        dist = math.hypot(dx, dy)

        # 1. Anti-shake dead-zone: ignore micro-tremors when resting hand
        if dist < config.DEAD_ZONE_RADIUS:
            return int(self.curr_x), int(self.curr_y)

        # 2. Dynamic smoothing (Apple trackpad ballistics)
        # Slow movements get high stabilization; rapid sweeps react immediately
        speed_ratio = min(dist / 120.0, 1.0)
        alpha = config.SMOOTHING_BASE * (0.35 + 0.65 * speed_ratio)

        self.curr_x += dx * alpha
        self.curr_y += dy * alpha

        self.move_cursor_direct(self.curr_x, self.curr_y)
        return int(self.curr_x), int(self.curr_y)

    def process_gestures(self, landmarks_px, landmarks_norm, finger_status, frame_w, frame_h):
        """
        Evaluates hand landmarks and triggers gestures:
        - Index pointing: Move cursor
        - Quick pinch (Index + Middle): Left Click
        - Hold pinch (Index + Middle): Drag & Drop tabs/windows across screens
        - Index + Ring pinch: Right Click
        - Three fingers upright: Scroll UP
        - Pinky upright: Scroll DOWN
        """
        now = time.time()
        if len(landmarks_norm) < 21:
            self._release_drag_if_active()
            self.active_gesture = "NO HAND"
            return self.active_gesture

        # Key finger tips in normalized coordinates
        idx_tip = np.array([landmarks_norm[8][0], landmarks_norm[8][1]])
        mid_tip = np.array([landmarks_norm[12][0], landmarks_norm[12][1]])
        ring_tip = np.array([landmarks_norm[16][0], landmarks_norm[16][1]])

        dist_index_middle = np.linalg.norm(idx_tip - mid_tip)
        dist_index_ring = np.linalg.norm(idx_tip - ring_tip)

        # Update cursor position using index fingertip
        idx_px = landmarks_px[8]
        self.update_cursor(idx_px[0], idx_px[1], frame_w, frame_h)

        # 1. GESTURE: Three fingers upright -> SCROLL UP
        if finger_status['index'] and finger_status['middle'] and finger_status['ring'] and not finger_status['pinky']:
            if now - self.last_scroll_time > 0.05:
                pyautogui.scroll(100)
                self.last_scroll_time = now
            self.active_gesture = "SCROLL UP"
            self._release_drag_if_active()
            return self.active_gesture

        # 2. GESTURE: Pinky extended -> SCROLL DOWN
        if finger_status['pinky'] and not finger_status['middle'] and not finger_status['ring']:
            if now - self.last_scroll_time > 0.05:
                pyautogui.scroll(-100)
                self.last_scroll_time = now
            self.active_gesture = "SCROLL DOWN"
            self._release_drag_if_active()
            return self.active_gesture

        # 3. GESTURE: Index + Ring Pinch -> RIGHT CLICK
        if dist_index_ring < config.RIGHT_CLICK_DIST:
            if now - self.last_right_click_time > 0.45:
                pyautogui.rightClick()
                self.last_right_click_time = now
            self.active_gesture = "RIGHT CLICK"
            self._release_drag_if_active()
            return self.active_gesture

        # 4. GESTURE: Index + Middle Pinch -> LEFT CLICK or DRAG & DROP
        if dist_index_middle < config.PINCH_CLICK_DIST:
            if self.pinch_start_time is None:
                self.pinch_start_time = now

            pinch_duration = now - self.pinch_start_time

            # If held longer than threshold, engage window/tab drag
            if pinch_duration >= config.DRAG_HOLD_DELAY:
                if not self.is_dragging:
                    pyautogui.mouseDown()
                    self.is_dragging = True
                self.active_gesture = "DRAGGING TAB"
            else:
                self.active_gesture = "PINCHING"
            return self.active_gesture

        else:
            # Fingers released: check if it was a quick pinch (Click)
            if self.pinch_start_time is not None:
                pinch_duration = now - self.pinch_start_time
                if pinch_duration < config.DRAG_HOLD_DELAY:
                    pyautogui.click()
                    self.active_gesture = "LEFT CLICK"
                self.pinch_start_time = None

            self._release_drag_if_active()

        # 5. Default: Tracking cursor
        if finger_status['index']:
            self.active_gesture = "TRACKING"
        else:
            self.active_gesture = "STANDBY"

        return self.active_gesture

    def _release_drag_if_active(self):
        if self.is_dragging:
            pyautogui.mouseUp()
            self.is_dragging = False