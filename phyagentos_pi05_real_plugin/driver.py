"""Real-robot pi0.5 driver: delegates to runtime/pi05_bridge.py (aligned with ReKep plugin pattern)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from hal.base_driver import BaseDriver

_PACKAGE_ROOT = Path(__file__).resolve().parent
_PROFILES_DIR = _PACKAGE_ROOT / "profiles"
_REPO_ROOT = _PACKAGE_ROOT.parent
_DEFAULT_TOOL_ROOT = _REPO_ROOT / "runtime"
_DEFAULT_STATE_DIR = Path(os.environ.get("TMPDIR", "/tmp")) / "pi05_real_state"

_ACTION_ALIASES: dict[str, str] = {
    "preflight": "preflight",
    "execute": "execute",
    "real_preflight": "preflight",
    "real_execute": "execute",
}

_STRING_ARGS: dict[str, str] = {
    "instruction": "--instruction",
    "robot_family": "--robot_family",
    "robot_host": "--robot_host",
    "robot_port": "--robot_port",
}

_BOOL_FLAGS: dict[str, str] = {
    "pretty": "--pretty",
}


class Pi05RealDriver(BaseDriver):
    """HAL driver that delegates real-world manipulation to the pi05 bridge."""

    def __init__(self, gui: bool = False, **kwargs: Any) -> None:
        self._gui = gui
        self._objects: dict[str, dict] = {}
        self._last_runtime: dict[str, Any] = {}
        self._tool_root = self._resolve_tool_root(kwargs.get("pi05_root"))
        self._bridge_script = self._tool_root / "pi05_bridge.py"
        self._python_bin = str(kwargs.get("pi05_python") or os.environ.get("PI05_PYTHON") or sys.executable)

        state_dir = kwargs.get("state_dir") or os.environ.get("PI05_REAL_STATE_DIR")
        self._state_dir = Path(state_dir).expanduser().resolve() if state_dir else _DEFAULT_STATE_DIR
        self._state_dir.mkdir(parents=True, exist_ok=True)

    def get_profile_path(self) -> Path:
        return _PROFILES_DIR / "pi05_real.md"

    def load_scene(self, scene: dict[str, dict]) -> None:
        self._objects = dict(scene)

    def execute_action(self, action_type: str, params: dict) -> str:
        action = str(action_type or "").strip().lower()
        params = params if isinstance(params, dict) else {}

        bridge_action = _ACTION_ALIASES.get(action)
        bridge_params = dict(params)
        if bridge_action is None:
            return f"Unknown action: {action_type}"

        payload, error = self._invoke_bridge(bridge_action, bridge_params)
        self._last_runtime = {
            "action_type": action_type,
            "bridge_action": bridge_action,
            "ok": bool(payload.get("ok")) if isinstance(payload, dict) else False,
            "error": error or "",
            "payload": payload if isinstance(payload, dict) else {},
        }

        if error:
            return f"pi05 {bridge_action} failed: {error}"
        if not isinstance(payload, dict):
            return f"pi05 {bridge_action} failed: invalid bridge response"
        if not bool(payload.get("ok")):
            reason = self._extract_error(payload)
            return f"pi05 {bridge_action} failed: {reason}"
        return self._format_success(bridge_action, payload)

    def get_scene(self) -> dict[str, dict]:
        scene = dict(self._objects)
        if self._last_runtime:
            scene["_pi05_runtime"] = {
                "action_type": self._last_runtime.get("action_type", ""),
                "bridge_action": self._last_runtime.get("bridge_action", ""),
                "ok": bool(self._last_runtime.get("ok", False)),
                "error": self._last_runtime.get("error", ""),
            }
        return scene

    def _invoke_bridge(self, action: str, params: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        if not self._bridge_script.exists():
            return None, f"bridge script not found: {self._bridge_script}"

        argv: list[str] = [
            self._python_bin,
            "-u",
            str(self._bridge_script),
            action,
            "--state_dir",
            str(self._state_dir),
        ]
        self._append_bridge_args(argv, params)
        timeout_s = self._resolve_timeout_s(action, params)

        try:
            proc = subprocess.run(
                argv,
                cwd=str(self._tool_root),
                capture_output=True,
                text=True,
                check=False,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return None, f"timeout after {timeout_s}s"
        except Exception as exc:
            return None, str(exc)

        payload = self._parse_payload(proc.stdout)
        if payload is None:
            detail = (proc.stderr or proc.stdout or f"exit code {proc.returncode}").strip()
            return None, detail

        if proc.returncode != 0 and not bool(payload.get("ok")):
            return payload, self._extract_error(payload)

        return payload, None

    @staticmethod
    def _resolve_tool_root(explicit_root: Any) -> Path:
        raw = explicit_root or os.environ.get("PI05_TOOL_ROOT")
        root = Path(raw).expanduser().resolve() if raw else _DEFAULT_TOOL_ROOT
        return root

    @staticmethod
    def _append_bridge_args(argv: list[str], params: dict[str, Any]) -> None:
        for key, flag in _STRING_ARGS.items():
            value = params.get(key)
            if isinstance(value, str):
                cleaned = value.strip()
                if cleaned:
                    argv.extend([flag, cleaned])

        for key, flag in _BOOL_FLAGS.items():
            if bool(params.get(key, False)):
                argv.append(flag)

    @staticmethod
    def _parse_payload(stdout_text: str) -> dict[str, Any] | None:
        text = (stdout_text or "").strip()
        if not text:
            return None
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            pass

        match = re.search(r"({[\s\S]*})\s*$", text)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(1))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    @staticmethod
    def _extract_error(payload: dict[str, Any]) -> str:
        error = payload.get("error")
        if isinstance(error, str) and error.strip():
            return error.strip()
        preflight = payload.get("preflight")
        if isinstance(preflight, dict):
            blockers = preflight.get("blockers")
            if isinstance(blockers, list) and blockers:
                return ", ".join(str(item) for item in blockers[:5])
        return "unknown error"

    @staticmethod
    def _format_success(action: str, payload: dict[str, Any]) -> str:
        if action == "preflight":
            preflight = payload.get("preflight", {})
            status = preflight.get("status", "unknown")
            blockers = preflight.get("blockers", [])
            if isinstance(blockers, list) and blockers:
                return f"pi05 preflight status: {status} ({', '.join(str(x) for x in blockers[:5])})"
            return f"pi05 preflight status: {status}"
        return f"pi05 {action} succeeded."

    @staticmethod
    def _resolve_timeout_s(action: str, params: dict[str, Any]) -> int:
        raw = params.get("timeout_s")
        if isinstance(raw, (int, float)) and raw > 0:
            return max(5, int(raw))
        if action == "preflight":
            return 30
        if action == "execute":
            return 1800
        return 120
