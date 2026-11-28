"""Semantic Security Gateway with explicit ACCEPT/FLAG/REJECT/INSUFFICIENT_CONTEXT decisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from v2x.contextual_detector import ContextualConfig, validate_context


@dataclass(frozen=True)
class GatewayDecision:
    decision: str  # ACCEPT, FLAG, REJECT, INSUFFICIENT_CONTEXT
    reason: str
    findings: tuple[str, ...] = ()

    @property
    def detected(self) -> bool:
        return self.decision in ("FLAG", "REJECT")


class SemanticSecurityGateway:
    """Stateful/feature-based trajectory gate; ground truth cannot be passed to its API."""

    def __init__(self, config: ContextualConfig | None = None):
        self.config = config or ContextualConfig()

    def evaluate(self, features: dict[str, Any]) -> GatewayDecision:
        comm_dist = features.get("comm_distance_m")
        if (
            self.config.max_comm_range_m is not None
            and comm_dist is not None
            and comm_dist > self.config.max_comm_range_m
        ):
            return GatewayDecision("REJECT", "COMM_RANGE_EXCEEDED", ("COMM_RANGE_EXCEEDED",))

        if features.get("insufficient_context", False):
            status = features.get("record_status")
            if self.config.reject_non_increasing_dt and status in ("suspicious_zero_dt", "suspicious_negative_dt"):
                return GatewayDecision("REJECT", "NON_INCREASING_TIMESTAMP", ("NON_INCREASING_TIMESTAMP",))
            return GatewayDecision("INSUFFICIENT_CONTEXT", "INSUFFICIENT_CONTEXT", ())

        accepted, reason = validate_context(features, self.config)
        if not accepted:
            return GatewayDecision("REJECT", reason, (reason,))

        findings: list[str] = []
        checks = (
            ("implied_speed_mps", self.config.max_implied_speed, "IMPLAUSIBLE_POSITION_JUMP_WARNING"),
            ("speed_error_mps", self.config.max_speed_error, "REPORTED_SPEED_WARNING"),
            ("acceleration_error_mps2", self.config.max_acceleration_error, "REPORTED_ACCELERATION_WARNING"),
            ("heading_error_deg", self.config.max_heading_error, "HEADING_WARNING"),
            ("displacement_error_m", self.config.max_displacement_error, "DISPLACEMENT_WARNING"),
            ("window_speed_error_mps", self.config.max_window_speed_error, "WINDOW_SPEED_WARNING"),
        )
        for field, threshold, warn_reason in checks:
            val = features.get(field)
            if threshold is not None and val is not None and val > threshold * self.config.flag_ratio:
                findings.append(warn_reason)

        if findings:
            return GatewayDecision("FLAG", findings[0], tuple(findings))
        return GatewayDecision("ACCEPT", "CONTEXT_ACCEPT", ())

    def evaluate_combined(
        self,
        baseline_ok: bool,
        baseline_reason: str,
        features: dict[str, Any],
    ) -> GatewayDecision:
        """Combined Baseline + Semantic Security Gateway decision."""
        if not baseline_ok:
            return GatewayDecision("REJECT", baseline_reason, (baseline_reason,))
        return self.evaluate(features)
