import os
import sys
import time

import cv2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hand_tracker import HandTracker, draw_skeleton  # noqa: E402
from main import open_camera  # noqa: E402


def main():
    cap = open_camera()
    tracker = HandTracker()
    prev = time.perf_counter()
    print("Camera check running. Press 'q' in the video window to exit.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Failed to read a frame. Check the camera connection.")
                return 1
            frame = cv2.flip(frame, 1)
            tracker.process_frame(frame)
            draw_skeleton(frame, tracker.get_landmarks(frame))
            now = time.perf_counter()
            fps = int(1 / (now - prev)) if now > prev else 0
            prev = now
            cv2.putText(frame, f"FPS: {fps}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imshow("Camera Check", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                return 0
    finally:
        tracker.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    sys.exit(main())
