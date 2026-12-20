# Security Policy

## Scope
AI Air Mouse runs fully offline on the local machine. It has no network server, no user accounts and stores no personal data. Camera frames are processed in memory and are never saved or transmitted. The only network request is a one-time HTTPS download of the official MediaPipe model if `hand_landmarker.task` is missing.

## Supported versions
| Version | Supported |
| ------- | --------- |
| 1.1.x   | Yes       |
| < 1.1   | No        |

## Reporting a vulnerability
Please open a private security advisory on GitHub (Security tab > Report a vulnerability) rather than a public issue. You can expect an initial response within 7 days.

## Safeguards
- Bandit static analysis and pip-audit dependency scanning run on every push and weekly.
- Dependabot keeps Python packages and GitHub Actions up to date.
- All configuration values are validated at startup.
- Mouse buttons are always released on hand loss, pause, errors and shutdown.
