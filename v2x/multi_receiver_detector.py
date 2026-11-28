"""Cross-receiver consistency checks for claimed sender positions."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class MultiReceiverConfig:
    """Configuration for receiver-group range consistency.

    The receiver coordinates and ``receiver_pos_noise_*`` fields are simulator
    observations.  The uncertainty assumption is therefore explicit and must
    be frozen after Validation selection before Test evaluation.
    """

    max_comm_range_m: float = 330.0
    uncertainty_multiplier: float = 1.0
    default_uncertainty_m: float = 0.0
    min_receivers: int = 2
    min_violation_count: int = 1
    min_violation_ratio: float = 0.5
    coordinate_uncertainty_assumption: str = "provided_receiver_pos_noise_euclidean"


@dataclass(frozen=True)
class MultiReceiverDecision:
    """One decision shared by all observations of a transmission group."""

    detected: bool
    reason: str
    receiver_count: int
    violation_count: int
    violation_ratio: float
    max_excess_m: float


def _uncertainty(record: dict[str, Any], config: MultiReceiverConfig) -> float:
    noise_x = record.get("receiver_pos_noise_x")
    noise_y = record.get("receiver_pos_noise_y")
    if isinstance(noise_x, (int, float)) and isinstance(noise_y, (int, float)):
        return math.hypot(noise_x, noise_y)
    return config.default_uncertainty_m


def evaluate_group(
    records: Iterable[dict[str, Any]],
    config: MultiReceiverConfig,
) -> MultiReceiverDecision:
    """Evaluate one transmission as a cross-receiver group.

    A group is suspicious only when enough distinct receiver observations exist
    and at least the configured fraction are beyond the communication range
    after the explicit receiver-position uncertainty margin.  No labels or
    attack metadata are accepted by this function.
    """
    observations = list(records)
    valid: list[tuple[float, float]] = []
    for record in observations:
        x = record.get("x")
        y = record.get("y")
        receiver_x = record.get("receiver_x")
        receiver_y = record.get("receiver_y")
        if all(isinstance(value, (int, float)) for value in (x, y, receiver_x, receiver_y)):
            distance = math.hypot(x - receiver_x, y - receiver_y)
            excess = distance - (
                config.max_comm_range_m
                + config.uncertainty_multiplier * _uncertainty(record, config)
            )
            valid.append((excess, distance))

    receiver_count = len(valid)
    if receiver_count < config.min_receivers:
        return MultiReceiverDecision(
            False, "INSUFFICIENT_RECEIVERS", receiver_count, 0, 0.0, 0.0
        )

    violations = [excess for excess, _ in valid if excess > 0.0]
    violation_count = len(violations)
    violation_ratio = violation_count / receiver_count
    max_excess = max((excess for excess, _ in valid), default=0.0)
    detected = (
        violation_count >= config.min_violation_count
        and violation_ratio >= config.min_violation_ratio
    )
    return MultiReceiverDecision(
        detected,
        "MULTI_RECEIVER_RANGE_INCONSISTENT" if detected else "MULTI_RECEIVER_ACCEPT",
        receiver_count,
        violation_count,
        violation_ratio,
        max_excess,
    )


def evaluate_records(
    records: Iterable[dict[str, Any]],
    config: MultiReceiverConfig | None = None,
) -> list[MultiReceiverDecision]:
    """Return group decisions aligned with the input record order."""
    cfg = config or MultiReceiverConfig()
    materialized = list(records)
    grouped = evaluate_grouped_records(materialized, cfg)
    return [
        grouped[(record.get("scenario"), record.get("sender_id"), record.get("message_id"))]
        for record in materialized
    ]


def evaluate_grouped_records(
    records: Iterable[dict[str, Any]],
    config: MultiReceiverConfig | None = None,
) -> dict[tuple[Any, Any, Any], MultiReceiverDecision]:
    """Return one decision per transmission without duplicating decisions per reception."""
    cfg = config or MultiReceiverConfig()
    groups: dict[tuple[Any, Any, Any], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[(record.get("scenario"), record.get("sender_id"), record.get("message_id"))].append(record)
    return {key: evaluate_group(group, cfg) for key, group in groups.items()}
