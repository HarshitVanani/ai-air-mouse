import cv2

import config


def draw_corner_box(img, pt1, pt2, color, thickness=2, length=30):
    x1, y1 = pt1
    x2, y2 = pt2
    for (cx, cy), (dx, dy) in (((x1, y1), (1, 1)), ((x2, y1), (-1, 1)), ((x1, y2), (1, -1)), ((x2, y2), (-1, -1))):
        cv2.line(img, (cx, cy), (cx + dx * length, cy), color, thickness, cv2.LINE_AA)
        cv2.line(img, (cx, cy), (cx, cy + dy * length), color, thickness, cv2.LINE_AA)
    cv2.rectangle(img, pt1, pt2, (50, 50, 50), 1)


def draw_reticle(img, center, color, radius=18):
    cx, cy = center
    cv2.circle(img, (cx, cy), radius, color, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), 3, config.COLOR_WHITE, -1, cv2.LINE_AA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        p1 = (cx + dx * (radius - 5), cy + dy * (radius - 5))
        p2 = (cx + dx * (radius + 5), cy + dy * (radius + 5))
        cv2.line(img, p1, p2, color, 2, cv2.LINE_AA)


def gesture_color(label):
    if "DRAG" in label:
        return config.COLOR_ORANGE
    if "RIGHT" in label or "SCROLL" in label:
        return config.COLOR_MAGENTA
    return config.COLOR_CYAN


def draw_overlay(frame, fps, label, controller, mouse_enabled):
    h, w = frame.shape[:2]
    color = gesture_color(label)

    cv2.rectangle(frame, (0, 0), (w, 55), (15, 15, 15), -1)
    cv2.line(frame, (0, 55), (w, 55), config.COLOR_CYAN, 1)
    cv2.putText(
        frame, f"FPS: {fps:02d}", (20, 36), cv2.FONT_HERSHEY_DUPLEX, 0.7, config.COLOR_NEON_GREEN, 2, cv2.LINE_AA
    )
    cv2.putText(
        frame,
        f"DISPLAYS: {len(controller.monitors)} ({controller.total_width}x{controller.total_height})",
        (150, 36),
        cv2.FONT_HERSHEY_DUPLEX,
        0.6,
        config.COLOR_WHITE,
        1,
        cv2.LINE_AA,
    )

    cv2.rectangle(frame, (w - 280, 10), (w - 15, 45), (35, 35, 35), -1)
    cv2.rectangle(frame, (w - 280, 10), (w - 15, 45), color, 2)
    cv2.putText(frame, label, (w - 265, 34), cv2.FONT_HERSHEY_DUPLEX, 0.6, color, 2, cv2.LINE_AA)

    cv2.rectangle(frame, (0, h - 35), (w, h), (15, 15, 15), -1)
    cv2.line(frame, (0, h - 35), (w, h - 35), (60, 60, 60), 1)
    status = (
        f"CURSOR: ({int(controller.curr_x)}, {int(controller.curr_y)})  |  "
        f"MODE: {'ACTIVE' if mouse_enabled else 'MUTED [M]'}"
    )
    cv2.putText(frame, status, (20, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1, cv2.LINE_AA)
    cv2.putText(
        frame,
        "[M] Toggle Mouse  [Q] Exit",
        (w - 270, h - 12),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        config.COLOR_CYAN,
        1,
        cv2.LINE_AA,
    )
