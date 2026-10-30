"""
AI Air Mouse Configuration & System Tuning
"""
import cv2

# Camera Settings
CAM_INDEX = 0
CAM_WIDTH = 1280
CAM_HEIGHT = 720
TARGET_FPS = 60

# Active Interaction Box (Margins inside webcam frame)
# Allows reaching screen corners without stretching your hand out of frame
FRAME_MARGIN_X = 140
FRAME_MARGIN_Y = 100

# Apple Trackpad-style Pointer Ballistics & Stabilization
DEAD_ZONE_RADIUS = 2.5      # Micro-jitter suppression when holding hand still
SMOOTHING_BASE = 0.65       # Base exponential smoothing factor
SPEED_ACCEL_FACTOR = 1.8    # Dynamic responsiveness for fast sweeps

# Gesture Sensitivity Thresholds (Normalized Landmark Distances)
PINCH_CLICK_DIST = 0.052    # Index + Middle pinch threshold
RIGHT_CLICK_DIST = 0.052    # Index + Ring pinch threshold
DRAG_HOLD_DELAY = 0.35      # Seconds holding pinch before triggering tab/window drag
SCROLL_SENSITIVITY = 45     # Pixels per scroll increment

# Futuristic HUD Theme (BGR Colors)
COLOR_CYAN = (255, 235, 0)
COLOR_NEON_GREEN = (50, 255, 50)
COLOR_MAGENTA = (255, 0, 230)
COLOR_ORANGE = (0, 140, 255)
COLOR_WHITE = (255, 255, 255)
COLOR_DARK_PANEL = (20, 20, 20)