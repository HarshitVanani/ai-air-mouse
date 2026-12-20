<div align="center">

# AI Air Mouse

**Control your computer with bare-hand gestures through an ordinary webcam.**

Real-time hand tracking · Adaptive cursor smoothing · Multi-monitor support · Fully offline

[![CI](https://github.com/HarshitVanani/ai-air-mouse/actions/workflows/ci.yml/badge.svg)](https://github.com/HarshitVanani/ai-air-mouse/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand%20Landmarker-0097A7?logo=google&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5.x-5C3EE8?logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Overview

AI Air Mouse turns a standard webcam into a touch-free pointing device. A MediaPipe hand-landmark model tracks 21 points on the hand at up to 60 FPS. A debounced gesture engine converts poses into cursor movement, left and right clicks, drag and drop, and scrolling across every connected display.

The project focuses on making gesture input **feel precise**, which is the hard part of vision-based interfaces. Raw landmarks jitter, fingers move when you click, and detectors produce false positives. Each of these is handled explicitly:

| Problem | Solution |
| :-- | :-- |
| Landmark jitter makes the cursor shake | **One Euro filter**: heavy smoothing at rest, near-zero lag during fast sweeps, adapts to the real frame rate |
| Pinching to click drags the pointer off target | Cursor anchored to the **knuckles**, which stay still during a pinch; pointer frozen while clicking or scrolling |
| Clicks flicker at the threshold | **Hysteresis**: separate engage and release distances, plus multi-frame pose confirmation |
| Thresholds break when the hand is near or far | All pinch distances are **normalised by palm size** |
| Curled fingers or a fist look like a pinch | A pinch only counts when the pinching fingers are **extended** |
| Background objects detected as a hand | MediaPipe **VIDEO tracking mode**, presence confirmation over several frames, and palm-size sanity checks |

## Gesture Controls

| Hand pose | Action |
| :-- | :-- |
| ☝️ Index finger up | Move cursor |
| ✊ Fist | Freeze cursor (clutch, to reposition your hand) |
| 🤏 Index + Middle fingertips touch, then release | Left click |
| 🤏 Index + Middle fingertips touch and hold (0.4 s) | Drag and drop |
| Index + Ring fingertips touch | Right click |
| 🖐️ Index + Middle + Ring up, Pinky down | Scroll up |
| 🤙 Only Pinky up | Scroll down |
| `M` key | Pause / resume mouse control |
| `Q` key | Quit |

## Architecture

```mermaid
flowchart LR
    A[Webcam<br/>OpenCV, MJPG 60 FPS] --> B[HandTracker<br/>MediaPipe VIDEO mode]
    B -->|21 landmarks<br/>after presence + size checks| C[GestureEngine<br/>classify → debounce → state machine]
    C -->|pose, anchor, actions| D[MouseController]
    D --> E[One Euro filter<br/>x and y]
    E --> F[Virtual desktop mapping<br/>all monitors]
    F --> G[OS backend<br/>Win32 SetCursorPos / PyAutoGUI]
    D --> H[HUD overlay + logs + telemetry]
```

| Module | Responsibility |
| :-- | :-- |
| `main.py` | Camera loop, error handling, telemetry, keyboard shortcuts |
| `hand_tracker.py` | MediaPipe model loading, landmark extraction, ghost-hand rejection |
| `gestures.py` | Pure, side-effect-free pose classification and gesture state machine |
| `filters.py` | One Euro filter implementation |
| `mouse_controller.py` | Multi-monitor mapping, smoothing, rate-limited OS input injection |
| `hud.py` | On-screen overlay |
| `logger.py` | Console and rotating file logging |
| `config.py` | All tunable parameters, validated at startup |

The gesture logic is fully decoupled from the camera and the operating system. The OS backend is injectable, so the whole input pipeline is tested with synthetic hands and runs in CI without a webcam or display.

## How It Works

**1. Cursor smoothing: One Euro filter** (Casiez et al., CHI 2012)

The cutoff frequency rises with the hand's speed, so the filter is steady when the hand is still and responsive when it moves:

$$f_c = f_{c,\min} + \beta \cdot |\hat{\dot{x}}|, \qquad \alpha = \frac{1}{1 + \dfrac{1}{2\pi f_c \, \Delta t}}, \qquad \hat{x}_t = \hat{x}_{t-1} + \alpha\,(x_t - \hat{x}_{t-1})$$

Because $\Delta t$ is measured per frame, behaviour stays consistent at 20, 30 or 60 FPS.

**2. Scale-invariant pinch detection**

$$d = \frac{\lVert p_{\text{index tip}} - p_{\text{middle tip}} \rVert}{\lVert p_{\text{wrist}} - p_{\text{middle knuckle}} \rVert}$$

A pinch starts when $d < 0.22$ and ends only when $d > 0.32$. The gap between the two thresholds removes chattering.

**3. Gesture state machine**

A raw pose must persist for 2 frames (5 for scrolling) before it becomes stable. A quick pinch emits a click on release. A pinch held for 0.4 s emits `mouse_down`, and releasing it emits `mouse_up`. Losing the hand, pausing or exiting always releases any held button.

**4. Multi-display mapping**

A margin box inside the camera frame maps linearly onto the bounding box of all monitors, so every screen edge is reachable without stretching your hand out of view.

## Getting Started

### Requirements
- Windows 10/11 (primary target), macOS or Linux
- Python 3.10 or newer
- Any USB or built-in webcam

### Installation

```powershell
git clone https://github.com/HarshitVanani/ai-air-mouse.git
cd ai-air-mouse
python -m venv venv
.\venv\Scripts\Activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Run

```powershell
python main.py
```

The MediaPipe model (`hand_landmarker.task`, about 8 MB) downloads automatically over HTTPS on first launch. To test the camera and tracking without controlling the mouse:

```powershell
python tools/camera_check.py
```

## Configuration

All parameters live in [`config.py`](config.py) and are validated at startup. Invalid values stop the app with a clear error message.

| Setting | Default | Effect |
| :-- | :-- | :-- |
| `FILTER_MIN_CUTOFF` | `0.8` | Lower = steadier cursor when still |
| `FILTER_BETA` | `8.0` | Higher = less lag on fast movements |
| `PINCH_ENGAGE` / `PINCH_RELEASE` | `0.22` / `0.32` | Click sensitivity (palm-relative) |
| `DRAG_HOLD_DELAY` | `0.40` s | Pinch hold time before dragging |
| `SCROLL_AMOUNT` / `SCROLL_INTERVAL` | `120` / `0.12` s | Scroll speed |
| `FRAME_MARGIN_*` | `200` / `70` / `230` px | Size of the interaction box |
| `PRESENCE_FRAMES` | `4` | Frames a hand must persist before it takes control |
| `CAM_INDEX` | `0` | Webcam to use |

Set `AIR_MOUSE_LOG_LEVEL=DEBUG` for verbose logs.

## Engineering Practices

The production-readiness criteria below were evaluated for this project. Some do not apply because this is a single-user, offline desktop application with no server, accounts or database. Those are marked N/A with the reason.

| # | Practice | Status | Implementation |
| :-: | :-- | :-: | :-- |
| 1 | Authentication | N/A | Local desktop app with no accounts or remote access. It runs with the logged-in user's own OS permissions. |
| 2 | Authorization | N/A | No multi-user resources. OS input injection is limited to the current user session. |
| 3 | Input validation | ✅ | `config.validate()` checks every parameter at startup. Landmarks are checked for count and finite values. Detections with an implausible hand size are rejected. |
| 4 | Database transactions | N/A | No database. State is held in memory per session. |
| 5 | Rate limiting | ✅ | Cooldowns on left click (0.15 s) and right click (0.6 s), and a fixed scroll interval, protect the OS from input floods. Covered by tests. |
| 6 | Error handling | ✅ | Camera open and read failures with retry limits, model download errors, contained backend failures, and `try/finally` shutdown that always releases mouse buttons and the camera. |
| 7 | Automated testing | ✅ | 48 pytest tests covering the filter, classification, state machine, controller, config and logging. |
| 8 | Secret management | N/A | No credentials, API keys or tokens are used. Bandit scans for hard-coded secrets in CI. |
| 9 | Dependency scanning | ✅ | `pip-audit` on every push and weekly, plus Dependabot for pip and GitHub Actions. |
| 10 | Database migrations | N/A | No database or persistent schema. |
| 11 | Deployment pipeline | ✅ | GitHub Actions: lint → tests (Windows + Linux, Python 3.10 and 3.12) → security scan → automatic GitHub Release on `v*` tags. |
| 12 | Application monitoring | ✅ | Live HUD (FPS, gesture state, cursor position) and periodic telemetry logs with FPS, per-frame latency and action counts. |
| 13 | Request logging | ✅ | Every injected OS action (click, drag, scroll) is logged with its cursor position to a rotating log file (`logs/air_mouse.log`). |
| 14 | Performance testing | ✅ | `test_performance.py` requires per-frame gesture and filter processing to stay under a 1 ms budget. |
| 15 | Accessibility | ✅ | Touch-free input for users who cannot use a physical mouse. Fist clutch for rest, keyboard pause, adjustable sensitivity, high-contrast HUD. |
| 16 | Mobile responsiveness | N/A | Desktop application with no web or mobile UI. The HUD adapts to the camera resolution. |
| 17 | Backup and recovery | ✅ | Stateless by design. Configuration is version-controlled, and the model re-downloads automatically if missing or corrupt. |
| 18 | Rollback strategy | ✅ | Semantic versioning, tagged releases and `CHANGELOG.md`. Roll back with `git checkout v1.0.0` or the previous GitHub Release. |
| 19 | Code review | ✅ | Pull request template with a review checklist, issue templates, and CI gates that must pass before merging. |
| 20 | Security testing | ✅ | Bandit static analysis in CI. HTTPS-only model download with atomic writes. No network listeners. See [SECURITY.md](SECURITY.md). |

### Run the checks locally

```powershell
pip install -r requirements-dev.txt
pytest --cov                                   # tests + coverage
ruff check . ; ruff format --check .           # lint + formatting
bandit -c pyproject.toml -r .                  # security analysis
pip-audit -r requirements.txt --no-deps --disable-pip   # dependency CVEs
```

## Project Structure

```
ai-air-mouse/
├── main.py               # Application entry point
├── hand_tracker.py       # MediaPipe hand tracking
├── gestures.py           # Gesture classification and state machine
├── filters.py            # One Euro filter
├── mouse_controller.py   # Cursor mapping and OS input
├── hud.py                # On-screen overlay
├── logger.py             # Logging setup
├── config.py             # Settings and validation
├── tools/
│   └── camera_check.py   # Camera and tracking diagnostic
├── tests/                # pytest suite
├── .github/              # CI, Dependabot, PR and issue templates
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── CHANGELOG.md
├── SECURITY.md
└── LICENSE
```

## Troubleshooting

| Symptom | Fix |
| :-- | :-- |
| `Could not open camera index 0` | Close other apps using the webcam, or set `CAM_INDEX = 1` |
| Cursor shaky when still | Lower `FILTER_MIN_CUTOFF` (for example `0.5`) and use even, front-facing lighting |
| Cursor lags on fast moves | Raise `FILTER_BETA` (for example `12`) |
| Clicks hard to trigger | Raise `PINCH_ENGAGE` (for example `0.26`) |
| Can't reach a screen edge | Increase the `FRAME_MARGIN_*` values |
| PowerShell blocks `Activate` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

## Roadmap

- Per-user calibration wizard for pinch thresholds and interaction box
- Two-hand gestures (zoom, window snapping)
- Packaged Windows executable with a system-tray toggle

## Author

**Harshit Chetanbhai Vanani**
B.Tech in Computer Engineering (2024–2028), **Indus University**, Ahmedabad, Gujarat, India

GitHub: [@HarshitVanani](https://github.com/HarshitVanani)

## License

Released under the [MIT License](LICENSE). © 2026 Harshit Chetanbhai Vanani.

## Acknowledgements

- [MediaPipe Hand Landmarker](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) by Google
- G. Casiez, N. Roussel and D. Vogel, *"1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems"*, CHI 2012
