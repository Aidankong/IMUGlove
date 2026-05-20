#!/usr/bin/env python3
"""Open a MuJoCo hand model and drive one finger from LuxGlove UDP frames."""

from __future__ import annotations

import argparse
import json
import math
import socket
import sys
import time
from pathlib import Path
from typing import Iterable


INDEX_FINGER_ACTUATORS = {
    "mcp": "1",
    "pip": "0",
    "dip": "2",
    "tip": "3",
}


def load_mujoco_modules():
    try:
        import mujoco
        import mujoco.viewer
    except ImportError as exc:
        raise SystemExit(
            "mujoco is required for the 3D viewer. Install it with: "
            "python3 -m pip install mujoco"
        ) from exc
    return mujoco


def actuator_id(mujoco, model, name: str, fallback: int) -> int:
    idx = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
    if idx >= 0:
        return idx
    if fallback < model.nu:
        print(f"# actuator {name!r} not found; fallback ctrl index {fallback}")
        return fallback
    raise SystemExit(f"actuator {name!r} not found and fallback {fallback} is invalid")


def clamp_ctrl(model, actuator: int, value: float) -> float:
    try:
        limited = bool(model.actuator_ctrllimited[actuator])
        if limited:
            low, high = model.actuator_ctrlrange[actuator]
            return max(float(low), min(float(high), value))
    except Exception:
        pass
    return value


def parse_packet(packet: bytes) -> dict[str, float] | None:
    try:
        payload = json.loads(packet.decode("utf-8"))
    except json.JSONDecodeError:
        return None
    if payload.get("type") != "finger":
        return None
    return {
        "mcp": float(payload.get("mcp_deg", 0.0)),
        "pip": float(payload.get("pip_deg", 0.0)),
        "dip": float(payload.get("dip_deg", 0.0)),
    }


def drain_udp(sock: socket.socket) -> dict[str, float] | None:
    latest = None
    while True:
        try:
            packet, _addr = sock.recvfrom(2048)
        except BlockingIOError:
            return latest
        parsed = parse_packet(packet)
        if parsed is not None:
            latest = parsed


def set_finger_ctrls(
    model,
    data,
    ctrl_ids: dict[str, int],
    angles_deg: dict[str, float],
    sign: float,
    tip_ratio: float,
) -> None:
    mcp = math.radians(angles_deg["mcp"] * sign)
    pip = math.radians(angles_deg["pip"] * sign)
    dip = math.radians(angles_deg["dip"] * sign)
    tip = dip * tip_ratio

    values = {
        "mcp": mcp,
        "pip": pip,
        "dip": dip,
        "tip": tip,
    }
    for key, value in values.items():
        actuator = ctrl_ids[key]
        data.ctrl[actuator] = clamp_ctrl(model, actuator, value)


def positive_float(value: str) -> float:
    parsed = float(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be non-negative")
    return parsed


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path, help="MuJoCo XML path")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=5010, type=int)
    parser.add_argument(
        "--sign",
        default=1.0,
        type=float,
        help="Joint angle sign multiplier; use -1 if the hand bends backward.",
    )
    parser.add_argument(
        "--tip-ratio",
        default=0.8,
        type=positive_float,
        help="Fingertip actuator follows DIP by this ratio.",
    )
    args = parser.parse_args(argv)

    model_path = args.model.expanduser()
    if not model_path.exists():
        raise SystemExit(f"MuJoCo model does not exist: {model_path}")

    mujoco = load_mujoco_modules()
    model = mujoco.MjModel.from_xml_path(str(model_path))
    data = mujoco.MjData(model)
    ctrl_ids = {
        "mcp": actuator_id(mujoco, model, INDEX_FINGER_ACTUATORS["mcp"], 0),
        "pip": actuator_id(mujoco, model, INDEX_FINGER_ACTUATORS["pip"], 1),
        "dip": actuator_id(mujoco, model, INDEX_FINGER_ACTUATORS["dip"], 2),
        "tip": actuator_id(mujoco, model, INDEX_FINGER_ACTUATORS["tip"], 3),
    }

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.host, args.port))
    sock.setblocking(False)
    print(f"# MuJoCo model loaded: {model_path}")
    print(f"# Listening for LuxGlove finger UDP on {args.host}:{args.port}")
    print(f"# actuator ctrl ids: {ctrl_ids}")

    angles = {"mcp": 0.0, "pip": 0.0, "dip": 0.0}
    last_print = 0.0
    try:
        with mujoco.viewer.launch_passive(model, data) as viewer:
            while viewer.is_running():
                latest = drain_udp(sock)
                if latest is not None:
                    angles = latest
                set_finger_ctrls(model, data, ctrl_ids, angles, args.sign, args.tip_ratio)
                mujoco.mj_step(model, data)
                viewer.sync()
                now = time.monotonic()
                if now - last_print > 2.0:
                    last_print = now
                    print(
                        "# finger deg "
                        f"mcp={angles['mcp']:+.2f} "
                        f"pip={angles['pip']:+.2f} "
                        f"dip={angles['dip']:+.2f}",
                        flush=True,
                    )
                time.sleep(0.002)
    finally:
        sock.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
