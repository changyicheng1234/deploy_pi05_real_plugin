# pi05_real embodiment

This profile describes the pi0.5 real-robot plugin. Extend with your robot-specific actions and constraints.

## Actions

- `preflight` — environment and connectivity checks before motion.
- `execute` — run a task instruction (extend `runtime/pi05_bridge.py`).

## Notes

Set `PI05_ROBOT_HOST` / `PI05_ROBOT_PORT` when your hardware bridge is ready.
