"""Baseline validation and deterministic contextual validation."""

import math


def is_number(value):
    """Accept finite numeric values, but not booleans."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def validate_baseline(message, receiver_time):
    """Validate message fields, ranges, freshness and simulated auth.

    Returns (accepted, reason_code).
    """
    required = (
        "message_id",
        "vehicle_id",
        "timestamp",
        "x",
        "y",
        "speed",
        "heading",
        "auth_ok",
    )

    for field in required:
        if field not in message:
            return False, "MISSING_FIELD"

    for field in ("message_id", "vehicle_id"):
        if not isinstance(message[field], str) or not message[field]:
            return False, "INVALID_IDENTIFIER"

    for field in ("timestamp", "x", "y", "speed", "heading"):
        if not is_number(message[field]):
            return False, "INVALID_NUMERIC_FIELD"

    if not isinstance(message["auth_ok"], bool):
        return False, "INVALID_AUTH_STATUS"

    if message["auth_ok"] is not True:
        return False, "SIMULATED_AUTH_FAILURE"

    if message["timestamp"] < 0 or receiver_time < 0:
        return False, "INVALID_TIME"

    age = receiver_time - message["timestamp"]
    if age < 0 or age > 2.0:
        return False, "STALE_OR_FUTURE_MESSAGE"

    if not (-10000 <= message["x"] <= 10000):
        return False, "POSITION_OUT_OF_RANGE"

    if not (-10000 <= message["y"] <= 10000):
        return False, "POSITION_OUT_OF_RANGE"

    if not (0 <= message["speed"] <= 70):
        return False, "SPEED_OUT_OF_RANGE"

    if not (0 <= message["heading"] < 360):
        return False, "HEADING_OUT_OF_RANGE"

    return True, "BASELINE_ACCEPT"


class SemanticGateway:
    """Check trajectory consistency against the last accepted message."""

    def __init__(self, max_implied_speed=55.0):
        self.max_implied_speed = max_implied_speed
        self.previous = {}

    def validate(self, message):
        """Return (accepted, reason_code)."""
        vehicle_id = message["vehicle_id"]
        previous = self.previous.get(vehicle_id)

        if previous is None:
            self.previous[vehicle_id] = message.copy()
            return True, "FIRST_MESSAGE"

        elapsed = message["timestamp"] - previous["timestamp"]

        if elapsed <= 0:
            return False, "NON_INCREASING_TIMESTAMP"

        dx = message["x"] - previous["x"]
        dy = message["y"] - previous["y"]
        distance = math.hypot(dx, dy)
        implied_speed = distance / elapsed

        # Experimental threshold, not a safety standard.
        # The speed tolerance permits some difference between
        # reported speed and position-derived speed.
        limit = max(
            self.max_implied_speed,
            message["speed"] + 20.0,
        )

        if implied_speed > limit:
            return False, "IMPLAUSIBLE_POSITION_JUMP"

        # Update history only when the message passes this gateway.
        self.previous[vehicle_id] = message.copy()
        return True, "CONTEXT_ACCEPT"


# --- VeReMi NextGen configurable stateless baseline plausibility ---

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BaselineConfig:
    """Stateless per-message plausibility bounds for VeReMi NextGen."""
    config_version: str = "veremi_baseline_v1"
    min_x: float = 200_000.0
    max_x: float = 230_000.0
    min_y: float = 440_000.0
    max_y: float = 465_000.0
    min_speed_mps: float = 0.0
    max_speed_mps: float = 70.0
    min_accel_mps2: float = -10.0
    max_accel_mps2: float = 10.0
    min_heading_deg: float = 0.0
    max_heading_deg: float = 360.0
    max_delay_s: float = 2.0


def validate_baseline_record(
    record: dict[str, Any],
    config: BaselineConfig | None = None,
) -> tuple[bool, str]:
    """Stateless plausibility check for normalized VeReMi NextGen records."""
    cfg = config or BaselineConfig()
    for field in ("message_id", "sender_id", "pseudonym", "timestamp", "receiver_time", "x", "y", "speed", "acceleration", "heading"):
        if field not in record or record[field] is None:
            return False, "MISSING_FIELD"

    for field in ("message_id", "sender_id", "pseudonym"):
        if not isinstance(record[field], str) or not record[field]:
            return False, "INVALID_IDENTIFIER"

    for field in ("timestamp", "receiver_time", "x", "y", "speed", "acceleration", "heading"):
        if not is_number(record[field]):
            return False, "INVALID_NUMERIC_FIELD"

    if record["timestamp"] < 0 or record["receiver_time"] < 0:
        return False, "INVALID_TIME"

    delay = record["receiver_time"] - record["timestamp"]
    if delay < 0 or delay > cfg.max_delay_s:
        return False, "STALE_OR_FUTURE_MESSAGE"

    if not (cfg.min_x <= record["x"] <= cfg.max_x) or not (cfg.min_y <= record["y"] <= cfg.max_y):
        return False, "POSITION_OUT_OF_RANGE"

    if not (cfg.min_speed_mps <= record["speed"] <= cfg.max_speed_mps):
        return False, "SPEED_OUT_OF_RANGE"

    if not (cfg.min_accel_mps2 <= record["acceleration"] <= cfg.max_accel_mps2):
        return False, "ACCELERATION_OUT_OF_RANGE"

    if not (cfg.min_heading_deg <= record["heading"] < cfg.max_heading_deg):
        return False, "HEADING_OUT_OF_RANGE"

    return True, "BASELINE_ACCEPT"
