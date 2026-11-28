"""Deterministic contextual checks operating only on message-derived features."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ContextualConfig:
    max_implied_speed: float = 55.0
    max_speed_error: float | None = None
    max_acceleration_error: float | None = None
    max_heading_error: float | None = None
    max_displacement_error: float | None = None
    max_window_speed_error: float | None = None
    max_comm_range_m: float | None = None
    flag_ratio: float = 0.8
    reject_non_increasing_dt: bool = True
    config_version: str = "contextual_v2"
    selection_method: str = "default"


def validate_context(features: dict[str, Any], config: ContextualConfig) -> tuple[bool, str]:
    """Return a decision for already-derived features; labels are not accepted."""
    # Communication range (EMC) check applies even without prior sender history
    comm_dist = features.get("comm_distance_m")
    if config.max_comm_range_m is not None and comm_dist is not None and comm_dist > config.max_comm_range_m:
        return False, "COMM_RANGE_EXCEEDED"

    if features.get("insufficient_context", False):
        status = features.get("record_status")
        if config.reject_non_increasing_dt and status in ("suspicious_zero_dt", "suspicious_negative_dt"):
            return False, "NON_INCREASING_TIMESTAMP"
        return True, "INSUFFICIENT_CONTEXT"

    checks = (
        ("implied_speed_mps", config.max_implied_speed, "IMPLAUSIBLE_POSITION_JUMP"),
        ("speed_error_mps", config.max_speed_error, "REPORTED_SPEED_INCONSISTENT"),
        ("acceleration_error_mps2", config.max_acceleration_error, "REPORTED_ACCELERATION_INCONSISTENT"),
        ("heading_error_deg", config.max_heading_error, "HEADING_INCONSISTENT"),
        ("displacement_error_m", config.max_displacement_error, "KINEMATIC_DISPLACEMENT_INCONSISTENT"),
        ("window_speed_error_mps", config.max_window_speed_error, "WINDOW_SPEED_INCONSISTENT"),
    )
    for field, threshold, reason in checks:
        value = features.get(field)
        if threshold is not None and value is not None and value > threshold:
            return False, reason
    return True, "CONTEXT_ACCEPT"
