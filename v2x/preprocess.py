"""Streaming trajectory preprocessing and feature extraction for V2X records."""

from __future__ import annotations

import json
import math
from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from v2x.streaming import iter_chronologically_partitioned


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _distance(previous: tuple[float, float], current: tuple[float, float], coordinate_system: str) -> float:
    if coordinate_system in ("cartesian", "cartesian_utm_meters"):
        return math.hypot(current[0] - previous[0], current[1] - previous[1])
    # Equirectangular approximation is appropriate only for local geographic windows.
    radius = 6_371_000.0
    lat1, lon1 = map(math.radians, previous)
    lat2, lon2 = map(math.radians, current)
    x = (lon2 - lon1) * math.cos((lat1 + lat2) / 2)
    y = lat2 - lat1
    return radius * math.hypot(x, y)


def compass_heading_deg(dx: float, dy: float) -> float:
    """Compute SUMO/navigation compass heading in [0, 360): 0=North (+y), 90=East (+x)."""
    return math.degrees(math.atan2(dx, dy)) % 360.0


def angular_diff_deg(a: float, b: float) -> float:
    """Shortest angular difference in degrees in [0, 180]."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


@dataclass
class PreprocessingReport:
    total_records: int = 0
    ordinary_records: int = 0
    invalid_records: int = 0
    suspicious_zero_dt: int = 0
    suspicious_negative_dt: int = 0
    large_time_gaps: int = 0
    insufficient_context: int = 0
    pseudonym_changes: int = 0
    receiver_changes: int = 0
    duplicate_transmissions: int = 0
    missing_values: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "total_records": self.total_records,
            "ordinary_records": self.ordinary_records,
            "invalid_records": self.invalid_records,
            "suspicious_zero_dt": self.suspicious_zero_dt,
            "suspicious_negative_dt": self.suspicious_negative_dt,
            "large_time_gaps": self.large_time_gaps,
            "insufficient_context": self.insufficient_context,
            "pseudonym_changes": self.pseudonym_changes,
            "receiver_changes": self.receiver_changes,
            "duplicate_transmissions": self.duplicate_transmissions,
            "missing_values": dict(self.missing_values),
        }


def enrich_trajectory(
    records: Iterable[dict[str, Any]],
    *,
    coordinate_system: str = "cartesian",
    identity_fields: tuple[str, ...] = ("sender_id", "pseudonym"),
    max_gap_s: float = 5.0,
    min_heading_disp_m: float = 0.5,
    report: PreprocessingReport | None = None,
) -> Iterator[dict[str, Any]]:
    """Process chronologically grouped records with bounded per-identity state.

    History resets whenever any identity boundary (receiver, sender, pseudonym) changes.
    Suspicious records (zero/negative dt, large gaps) are retained with explicit status.
    """
    previous: dict[tuple[Any, ...], dict[str, Any]] = {}
    windows: dict[tuple[Any, ...], deque[dict[str, Any]]] = {}
    seen_tx: set[tuple[Any, Any]] = set()
    last_alias_by_sender: dict[Any, Any] = {}
    last_receiver: Any = None

    for record in records:
        if report is not None:
            report.total_records += 1

        current = dict(record)
        key = tuple(record.get(field) for field in identity_fields)

        if report is not None:
            rcv = record.get("receiver_id")
            if last_receiver is not None and rcv != last_receiver:
                report.receiver_changes += 1
            last_receiver = rcv

            sid = record.get("sender_id")
            alias = record.get("pseudonym")
            if sid is not None and alias is not None:
                if sid in last_alias_by_sender and last_alias_by_sender[sid] != alias:
                    report.pseudonym_changes += 1
                last_alias_by_sender[sid] = alias

            mid = record.get("message_id")
            if sid is not None and mid is not None:
                tx = (sid, mid)
                if tx in seen_tx:
                    report.duplicate_transmissions += 1
                else:
                    seen_tx.add(tx)

            for f in ("timestamp", "x", "y", "speed", "acceleration", "heading"):
                if not _finite(record.get(f)):
                    report.missing_values[f] = report.missing_values.get(f, 0) + 1

        timestamp = record.get("timestamp")
        rcv_time = record.get("receiver_time")
        position = (record.get("x"), record.get("y"))
        old = previous.get(key)

        msg_delay = (rcv_time - timestamp) if (_finite(rcv_time) and _finite(timestamp)) else None
        coords_valid = _finite(timestamp) and _finite(position[0]) and _finite(position[1])
        rx_pos = (record.get("receiver_x"), record.get("receiver_y"))
        comm_dist = (
            _distance(rx_pos, position, coordinate_system)
            if coords_valid and _finite(rx_pos[0]) and _finite(rx_pos[1])
            else None
        )

        features: dict[str, Any] = {
            "insufficient_context": True,
            "record_status": "ordinary",
            "trajectory_continuity": "insufficient_context",
            "message_delay_s": msg_delay,
            "comm_distance_m": comm_dist,
        }

        if not coords_valid:
            features["record_status"] = "invalid_missing_coordinates"
            features["trajectory_continuity"] = "invalid"
            if report is not None:
                report.invalid_records += 1
                report.insufficient_context += 1
        elif old is not None:
            dt = timestamp - old["timestamp"]
            if dt == 0:
                features["record_status"] = "suspicious_zero_dt"
                features["trajectory_continuity"] = "zero_dt"
                features["delta_t_s"] = 0.0
                if report is not None:
                    report.suspicious_zero_dt += 1
                    report.insufficient_context += 1
            elif dt < 0:
                features["record_status"] = "suspicious_negative_dt"
                features["trajectory_continuity"] = "negative_dt"
                features["delta_t_s"] = dt
                if report is not None:
                    report.suspicious_negative_dt += 1
                    report.insufficient_context += 1
            elif dt > max_gap_s:
                features["record_status"] = "ordinary_large_gap"
                features["trajectory_continuity"] = "large_gap"
                features["delta_t_s"] = dt
                if report is not None:
                    report.large_time_gaps += 1
                    report.insufficient_context += 1
            else:
                dx = position[0] - old["x"]
                dy = position[1] - old["y"]
                distance = _distance((old["x"], old["y"]), position, coordinate_system)
                derived_speed = distance / dt
                features.update({
                    "insufficient_context": False,
                    "trajectory_continuity": "continuous",
                    "delta_t_s": dt,
                    "displacement_m": distance,
                    "derived_speed_mps": derived_speed,
                    "implied_speed_mps": derived_speed,
                })
                if _finite(record.get("speed")):
                    features["speed_error_mps"] = abs(record["speed"] - derived_speed)
                else:
                    features["record_status"] = "partial_missing_speed"

                if _finite(old.get("speed")) and _finite(record.get("speed")):
                    derived_accel = (record["speed"] - old["speed"]) / dt
                    features["derived_acceleration_mps2"] = derived_accel
                    if _finite(record.get("acceleration")):
                        features["acceleration_error_mps2"] = abs(record["acceleration"] - derived_accel)

                if _finite(old.get("speed")) and _finite(old.get("acceleration")):
                    pred_disp = max(0.0, old["speed"] * dt + 0.5 * old["acceleration"] * dt * dt)
                    features["displacement_error_m"] = abs(distance - pred_disp)

                win = windows.get(key)
                if win and len(win) >= 2 and _finite(record.get("speed")):
                    oldest = win[0]
                    dt_w = timestamp - oldest["timestamp"]
                    if 0 < dt_w <= max_gap_s * 2.0:
                        d_w = _distance((oldest["x"], oldest["y"]), position, coordinate_system)
                        mean_spd = (sum(item["speed"] for item in win) + record["speed"]) / (len(win) + 1)
                        features["window_speed_error_mps"] = abs(mean_spd - (d_w / dt_w))

                if _finite(record.get("heading")) and distance >= min_heading_disp_m:
                    derived_hed = compass_heading_deg(dx, dy)
                    features["derived_heading_deg"] = derived_hed
                    features["heading_error_deg"] = angular_diff_deg(record["heading"], derived_hed)
                else:
                    features["heading_error_deg"] = None

                if report is not None:
                    report.ordinary_records += 1
        else:
            if report is not None:
                report.ordinary_records += 1
                report.insufficient_context += 1

        current["features"] = features
        yield current

        if coords_valid:
            # Update state only if monotonic or first observation
            if old is None or timestamp > old["timestamp"]:
                state = {
                    "timestamp": timestamp,
                    "x": position[0],
                    "y": position[1],
                    "speed": record.get("speed"),
                    "acceleration": record.get("acceleration"),
                }
                previous[key] = state
                if _finite(record.get("speed")):
                    if key not in windows:
                        windows[key] = deque(maxlen=4)
                    windows[key].append(state)


def sort_for_trajectory(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort records chronologically within (split, scenario, receiver_id, sender_id, pseudonym)."""
    return sorted(
        records,
        key=lambda r: (
            str(r.get("split", "")),
            str(r.get("scenario", "")),
            str(r.get("receiver_id", "")),
            str(r.get("sender_id", "")),
            str(r.get("pseudonym", "")),
            float(r.get("timestamp") if r.get("timestamp") is not None else 0.0),
            str(r.get("message_id", "")),
        ),
    )


def iter_sorted_for_trajectory(
    records: Iterable[dict[str, Any]], *, identity_fields: tuple[str, ...], work_dir: Path | None = None,
) -> Iterator[dict[str, Any]]:
    """Disk-backed counterpart to :func:`sort_for_trajectory` for full datasets."""
    yield from iter_chronologically_partitioned(records, identity_fields=identity_fields, work_dir=work_dir)


def write_processed_jsonl(records: Iterable[dict[str, Any]], out_path: Path) -> int:
    """Write preprocessed records to JSONL and return count."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out_path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
            count += 1
    return count
