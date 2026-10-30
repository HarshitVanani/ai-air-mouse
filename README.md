# 🖱️ AI Air Mouse — Real-Time Vision Gestural Interface

[[https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.14-blue?logo=python]](https://python.org)
[[https://img.shields.io/badge/OpenCV-5.0+-green?logo=opencv]](https://opencv.org)
[[https://img.shields.io/badge/MediaPipe-Tasks%20Vision-orange?logo=google]](https://developers.google.com/mediapipe)
[[https://img.shields.io/badge/Multi--Display-Extended%20Screens-purple]](https://github.com)

A high-frequency AI-powered Air Mouse interface that transforms bare-hand gestures captured via a standard webcam into multi-display desktop navigation with Apple trackpad-like ballistics, dead-zone anti-shake stabilization, and drag-and-drop window management.

---

## 🌟 Key Features

- **Multi-Display Virtual Bounding:** Dynamically polls `screeninfo` to stitch connected displays (e.g., Laptop + External Monitors + Extended screens) into a unified coordinate plane for seamless cross-screen traversal.
- **Apple Trackpad-Style Ballistics:** Implements non-linear velocity-proportional smoothing ($\alpha$-dynamic filtering) enabling both rapid sweeps across large multi-monitor spans and pixel-accurate micro-targeting.
- **Dead-Zone Anti-Shake:** Employs Euclidean dead-band filtering ($\Delta d < 2.5\text{px}$) to eliminate natural resting tremor and breathing jitter.
- **Direct Native OS Injections:** Leverages native Win32 API calls (`SetCursorPos`) for zero-overhead cursor positioning at 60 FPS.
- **Full Gesture Suite:** Supports pointing, tab drag-and-drop, context click, and bi-directional scrolling via 21-landmark tracking.
- **Futuristic HUD:** Live cyberpunk telemetry overlay with real-time FPS, interaction bounds, targeting reticle, and state badges.

---

## 🖐️ Gesture Mappings

| Gesture | Hand Pose | Action |
| :--- | :--- | :--- |
| **Move Cursor** | Index finger pointing | Smooth cursor traversal across all displays |
| **Drag & Drop** | Hold pinch: Index + Middle ($> 0.35\text{s}$) | Grab window/tab, drag across screens, release to drop |
| **Right Click** | Pinch: Index + Ring tips | Context Menu / Right Click |
| **Scroll Up** | Index, Middle, Ring upright | Continuous upward scroll |
| **Scroll Down** | Pinky finger upright | Continuous downward scroll |
| **Pause/Resume** | Keyboard `[M]` | Toggle mouse control on/off |
| **Exit** | Keyboard `[Q]` | Safe shutdown and resource release |

---

## 📐 Mathematical Foundations

### 1. Velocity-Proportional Dynamic Smoothing
Rather than static Exponential Moving Average (EMA), the smoothing factor $\alpha(t)$ scales dynamically with displacement velocity:

$$\Delta d = \sqrt{(x_{\text{target}} - x_{\text{prev}})^2 + (y_{\text{target}} - y_{\text{prev}})^2}$$

$$\alpha(t) = \alpha_{\text{base}} \cdot \left(0.35 + 0.65 \cdot \min\left(\frac{\Delta d}{120}, 1.0\right)\right)$$

$$x_t = x_{t-1} + \alpha(t) \cdot (x_{\text{target}} - x_{t-1})$$

### 2. Multi-Display Coordinate Projection
The system calculates the aggregate multi-screen bounding box:

$$\mathcal{C}_{\text{virtual}} = \left[\min_{m} X_m, \ \max_{m} (X_m + W_m)\right] \times \left[\min_{m} Y_m, \ \max_{m} (Y_m + H_m)\right]$$

Normalized camera coordinates $(u, v) \in [0, 1]$ inside the interactive bounding frame map linearly to the virtual multi-display workspace without aspect distortion.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.9+ (Tested through Python 3.14)
- A standard USB or built-in webcam

### Installation
```bash
# 1. Clone repository
git clone [https://github.com/](https://github.com/)<YOUR_USERNAME>/ai-air-mouse.git
cd ai-air-mouse

# 2. Create and activate virtual environment
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate
# On macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch Air Mouse
python main.py