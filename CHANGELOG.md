# Changelog

All notable changes to this project are documented here. The project follows [Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-12-20
### Added
- One Euro filter for cursor smoothing that adapts to hand speed and real frame rate.
- Debounced gesture state machine with palm-relative pinch thresholds and hysteresis.
- Ghost-hand rejection: MediaPipe VIDEO mode, presence confirmation and palm-size checks.
- Startup configuration validation, structured rotating logs and periodic telemetry.
- Rate limiting for clicks, right clicks and scrolling.
- Unit, integration and performance test suite; CI with linting, Bandit and pip-audit.
### Changed
- Cursor follows the knuckles instead of the fingertip so clicks do not shift the pointer.
- Code split into `gestures`, `filters`, `mouse_controller`, `hand_tracker`, `hud` and `logger` modules.
- Requirements trimmed to direct runtime dependencies.
### Fixed
- Cursor moving when no hand was in front of the camera.
- Accidental left click when raising the pinky to scroll down.
- Accidental pinch while scrolling up with three fingers.

## [1.0.0] - 2026-10-30
### Added
- Initial release: webcam hand tracking, multi-display cursor control, drag and drop, right click, scrolling and HUD.
