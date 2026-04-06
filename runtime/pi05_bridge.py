#!/usr/bin/env python3
"""pi0.5 real bridge: JSON on stdout; aligned with ReKep plugin contract (ok + preflight)."""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
from pathlib import Path
from typing import Any

DEFAULT_STATE_ENV = "PI05_REAL_STATE_DIR"
DEFAULT_ROBOT_FAMILY_ENV = "PI05_ROBOT_FAMILY"
DEFAULT_ROBOT_HOST_ENV = "PI05_ROBOT_HOST"
DEFAULT_ROBOT_PORT_ENV = "PI05_ROBOT_PORT"
DEFAULT_FRANKA_PORT = 30200


def _emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def _run_preflight(args: argparse.Namespace) -> dict[str, Any]:
    """Run checks before motion. Extend with camera, SDK, and arm-specific checks."""
    blockers: list[str] = []
    notes: list[str] = []

    robot_family = (
        str(args.robot_family or os.environ.get(DEFAULT_ROBOT_FAMILY_ENV) or "franka")
        .strip()
        .lower()
    )
    host = (args.robot_host or os.environ.get(DEFAULT_ROBOT_HOST_ENV) or "").strip()
    port_raw = args.robot_port or os.environ.get(DEFAULT_ROBOT_PORT_ENV) or ""
    if not port_raw and robot_family == "franka":
        port_raw = str(DEFAULT_FRANKA_PORT)
    if not host:
        notes.append(
            f"No robot host set; set --robot_host or {DEFAULT_ROBOT_HOST_ENV} when hardware is available."
        )
    else:
        notes.append(f"robot_host={host}")
    if port_raw:
        notes.append(f"robot_port={port_raw}")
    notes.append(f"robot_family={robot_family}")

    if host and port_raw:
        try:
            port = int(str(port_raw).strip())
            with socket.create_connection((host, port), timeout=2.0):
                notes.append(f"tcp_connect_ok={host}:{port}")
        except Exception as exc:
            blockers.append(f"cannot connect robot endpoint {host}:{port_raw}: {exc}")

    state_dir = Path(args.state_dir).expanduser().resolve()
    if not state_dir.exists():
        try:
            state_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            blockers.append(f"cannot create state_dir: {exc}")

    notes.append(f"python={sys.version.split()[0]}")
    notes.append("pi05_bridge skeleton: add your pi0.5 / arm SDK checks here.")

    status = "ready" if not blockers else "blocked"
    ok = status == "ready"
    return {
        "ok": ok,
        "action": "preflight",
        "preflight": {
            "status": status,
            "blockers": blockers,
            "notes": notes,
        },
    }


def _run_execute(args: argparse.Namespace) -> dict[str, Any]:
    instruction = (args.instruction or "").strip()
    if not instruction:
        return {
            "ok": False,
            "action": "execute",
            "error": "missing instruction",
        }
    return {
        "ok": True,
        "action": "execute",
        "result": {
            "message": "stub: implement pi0.5 execute pipeline",
            "instruction": instruction,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="pi0.5 real bridge for PhyAgentOS")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("preflight", help="Pre-run checks (camera/robot/config)")
    p_pre.add_argument("--state_dir", required=True)
    p_pre.add_argument("--robot_family", default="franka", help="Robot family, default franka")
    p_pre.add_argument("--robot_host", default="", help="Optional robot controller host")
    p_pre.add_argument("--robot_port", default="", help="Optional robot port")
    p_pre.add_argument("--pretty", action="store_true", help="Reserved for future use")

    p_ex = sub.add_parser("execute", help="Execute task instruction (extend as needed)")
    p_ex.add_argument("--state_dir", required=True)
    p_ex.add_argument("--instruction", default="", help="Task instruction text")
    p_ex.add_argument("--robot_family", default="franka")
    p_ex.add_argument("--robot_host", default="")
    p_ex.add_argument("--robot_port", default="")

    args = parser.parse_args()

    if args.cmd == "preflight":
        payload = _run_preflight(args)
        _emit(payload)
        sys.exit(0 if payload.get("ok") else 1)

    if args.cmd == "execute":
        payload = _run_execute(args)
        _emit(payload)
        sys.exit(0 if payload.get("ok") else 1)

    _emit({"ok": False, "error": f"unknown command: {args.cmd}"})
    sys.exit(1)


if __name__ == "__main__":
    main()
