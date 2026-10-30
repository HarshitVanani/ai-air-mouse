import cv2
import time
from hand_tracker import HandTracker
import config

cap = cv2.VideoCapture(config.CAM_INDEX)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
cap.set(cv2.CAP_PROP_FPS, config.TARGET_FPS)

tracker = HandTracker()
prev_time = time.time()

print("Webcam test started. Press 'q' on the video window to exit.")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Failed to grab camera frame. Check camera connection.")
        break

    # Flip horizontally for natural mirror feel
    frame = cv2.flip(frame, 1)

    tracker.process_frame(frame)
    lms_px, _ = tracker.get_landmarks(frame)
    tracker.draw_futuristic_skeleton(frame, lms_px)

    # Calculate FPS
    curr_time = time.time()
    fps = int(1 / (curr_time - prev_time)) if (curr_time - prev_time) > 0 else 60
    prev_time = curr_time

    cv2.putText(frame, f"FPS: {fps}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("Hand Tracking Test", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()