"""
AI Air Mouse - Futuristic Multi-Display Control System
"""
import time
import cv2
import numpy as np
import config
from hand_tracker import HandTracker
from mouse_controller import MouseController

def draw_sci_fi_corner_box(img, pt1, pt2, color, thickness=2, length=30):
    """Draws sleek sci-fi corner brackets for the interaction boundary."""
    x1, y1 = pt1
    x2, y2 = pt2

    # Top-Left
    cv2.line(img, (x1, y1), (x1 + length, y1), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1, y1), (x1, y1 + length), color, thickness, cv2.LINE_AA)
    # Top-Right
    cv2.line(img, (x2, y1), (x2 - length, y1), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x2, y1), (x2, y1 + length), color, thickness, cv2.LINE_AA)
    # Bottom-Left
    cv2.line(img, (x1, y2), (x1 + length, y2), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1, y2), (x1, y2 - length), color, thickness, cv2.LINE_AA)
    # Bottom-Right
    cv2.line(img, (x2, y2), (x2 - length, y2), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x2, y2), (x2, y2 - length), color, thickness, cv2.LINE_AA)

    # Soft boundary frame
    cv2.rectangle(img, (x1, y1), (x2, y2), (50, 50, 50), 1)

def draw_reticle(img, center, color, radius=18):
    """Draws a glowing tactical crosshair over the controlling finger."""
    cx, cy = center
    cv2.circle(img, (cx, cy), radius, color, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), 3, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.line(img, (cx - radius - 5, cy), (cx - radius + 5, cy), color, 2, cv2.LINE_AA)
    cv2.line(img, (cx + radius - 5, cy), (cx + radius + 5, cy), color, 2, cv2.LINE_AA)
    cv2.line(img, (cx, cy - radius - 5), (cx, cy - radius + 5), color, 2, cv2.LINE_AA)
    cv2.line(img, (cx, cy + radius - 5), (cx, cy + radius + 5), color, 2, cv2.LINE_AA)

def main():
    cap = cv2.VideoCapture(config.CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, config.TARGET_FPS)

    tracker = HandTracker()
    controller = MouseController()

    prev_time = time.time()
    mouse_enabled = True

    print("\n" + "=" * 50)
    print("🚀 AI AIR MOUSE ONLINE")
    print("   - Index finger: Move cursor")
    print("   - Hold Pinch (Index + Middle): Drag & Drop Tab/Window")
    print("   - Index + Ring Pinch: Right Click")
    print("   - Three fingers upright: Scroll UP")
    print("   - Pinky upright: Scroll DOWN")
    print("   - Press 'm' to pause/resume mouse control")
    print("   - Press 'q' to quit")
    print("=" * 50 + "\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error reading camera frame.")
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        # Active boundary box coordinates
        box_pt1 = (config.FRAME_MARGIN_X, config.FRAME_MARGIN_Y)
        box_pt2 = (w - config.FRAME_MARGIN_X, h - config.FRAME_MARGIN_Y)

        # Hand Tracking
        tracker.process_frame(frame)
        lms_px, lms_norm = tracker.get_landmarks(frame)
        finger_status = tracker.get_finger_status(lms_px)

        gesture_label = "STANDBY"

        if len(lms_px) >= 21:
            # Draw futuristic skeleton
            tracker.draw_futuristic_skeleton(frame, lms_px)

            # Process mouse actions
            if mouse_enabled:
                gesture_label = controller.process_gestures(
                    lms_px, lms_norm, finger_status, w, h
                )
            else:
                gesture_label = "PAUSED (PRESS 'M')"

            # Reticle color dynamics
            idx_tip = lms_px[8]
            reticle_color = config.COLOR_ORANGE if "DRAGGING" in gesture_label else (
                config.COLOR_MAGENTA if "RIGHT" in gesture_label else config.COLOR_CYAN
            )
            draw_reticle(frame, idx_tip, reticle_color)
        else:
            controller._release_drag_if_active()
            gesture_label = "NO HAND"

        # Render sci-fi interaction frame
        frame_color = config.COLOR_CYAN if mouse_enabled else (100, 100, 100)
        draw_sci_fi_corner_box(frame, box_pt1, box_pt2, frame_color)

        # FPS calculation
        curr_time = time.time()
        fps = int(1.0 / (curr_time - prev_time)) if (curr_time - prev_time) > 0 else 60
        prev_time = curr_time

        # --- FUTURISTIC HUD OVERLAY ---
        # Top Telemetry Header Panel
        cv2.rectangle(frame, (0, 0), (w, 55), (15, 15, 15), -1)
        cv2.line(frame, (0, 55), (w, 55), config.COLOR_CYAN, 1)

        # FPS & Display Info
        cv2.putText(frame, f"FPS: {fps:02d}", (20, 36), cv2.FONT_HERSHEY_DUPLEX, 0.7, config.COLOR_NEON_GREEN, 2, cv2.LINE_AA)
        cv2.putText(frame, f"DISPLAYS: {len(controller.monitors)} ({controller.total_width}x{controller.total_height})", 
                    (150, 36), cv2.FONT_HERSHEY_DUPLEX, 0.6, config.COLOR_WHITE, 1, cv2.LINE_AA)

        # Gesture Badge Styling
        badge_color = config.COLOR_CYAN
        if "DRAGGING" in gesture_label:
            badge_color = config.COLOR_ORANGE
        elif "RIGHT" in gesture_label or "SCROLL" in gesture_label:
            badge_color = config.COLOR_MAGENTA

        cv2.rectangle(frame, (w - 280, 10), (w - 15, 45), (35, 35, 35), -1)
        cv2.rectangle(frame, (w - 280, 10), (w - 15, 45), badge_color, 2)
        cv2.putText(frame, gesture_label, (w - 265, 34), cv2.FONT_HERSHEY_DUPLEX, 0.6, badge_color, 2, cv2.LINE_AA)

        # Bottom Telemetry Bar
        cv2.rectangle(frame, (0, h - 35), (w, h), (15, 15, 15), -1)
        cv2.line(frame, (0, h - 35), (w, h - 35), (60, 60, 60), 1)
        status_text = f"CURSOR: ({int(controller.curr_x)}, {int(controller.curr_y)})  |  MODE: {'ACTIVE' if mouse_enabled else 'MUTED [M]'}"
        cv2.putText(frame, status_text, (20, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, "[M] Toggle Mouse  [Q] Exit", (w - 270, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, config.COLOR_CYAN, 1, cv2.LINE_AA)

        cv2.imshow("AI Air Mouse - Futuristic HUD", frame)

        # Keyboard Shortcuts
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('m'):
            mouse_enabled = not mouse_enabled
            if not mouse_enabled:
                controller._release_drag_if_active()

    # Safe Shutdown
    controller._release_drag_if_active()
    cap.release()
    cv2.destroyAllWindows()
    print("AI Air Mouse safely shut down.")

if __name__ == "__main__":
    main()