"""Monitoring, diagnosis, and allow-listed incident recovery agents."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import math
from typing import Mapping, Protocol
from uuid import uuid4


@dataclass(frozen=True)
class Threshold:
    """A metric boundary that indicates an incident."""

    value: float
    direction: str = "above"
    severity: str = "high"

    def __post_init__(self) -> None:
        if self.direction not in {"above", "below"}:
            raise ValueError("direction must be 'above' or 'below'")
        if not math.isfinite(self.value):
            raise ValueError("threshold value must be finite")


DEFAULT_THRESHOLDS = {
    "cpu_percent": Threshold(85),
    "memory_percent": Threshold(90),
    "error_rate": Threshold(5),
    "latency_ms": Threshold(1000, severity="medium"),
    "availability_percent": Threshold(99, direction="below", severity="critical"),
}


@dataclass(frozen=True)
class Incident:
    incident_id: str
    detected_at: str
    metric: str
    value: float
    threshold: float
    severity: str


@dataclass(frozen=True)
class RecoveryResult:
    incident_id: str
    root_cause: str
    action: str
    status: str
    details: str


class RecoveryExecutor(Protocol):
    def execute(self, action: str, incident: Incident) -> str:
        """Execute one supported recovery action and return its outcome."""


class InMemoryRecoveryExecutor:
    """Safe demo executor: records supported actions without changing a host."""

    ALLOWED_ACTIONS = {"restart_service", "scale_service"}

    def __init__(self) -> None:
        self.action_counts = {action: 0 for action in self.ALLOWED_ACTIONS}

    def execute(self, action: str, incident: Incident) -> str:
        if action not in self.ALLOWED_ACTIONS:
            raise ValueError(f"unsupported recovery action: {action}")
        self.action_counts[action] += 1
        return f"simulated {action} for {incident.metric}"


class TelemetryMonitor:
    """Validate incoming numeric telemetry and provide an observation time."""

    def observe(self, metrics: Mapping[str, float]) -> tuple[dict[str, float], str]:
        if not isinstance(metrics, Mapping) or not metrics:
            raise ValueError("metrics must be a non-empty mapping")
        validated: dict[str, float] = {}
        for name, value in metrics.items():
            if not isinstance(name, str) or not name:
                raise ValueError("metric names must be non-empty strings")
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"metric {name!r} must have a numeric value")
            number = float(value)
            if not math.isfinite(number):
                raise ValueError(f"metric {name!r} must be finite")
            validated[name] = number
        return validated, datetime.now(timezone.utc).isoformat()


class DetectionAgent:
    """Detect threshold breaches in supported performance metrics."""

    def __init__(self, thresholds: Mapping[str, Threshold] | None = None) -> None:
        self.thresholds = dict(DEFAULT_THRESHOLDS if thresholds is None else thresholds)

    def detect(self, metrics: Mapping[str, float], detected_at: str) -> list[Incident]:
        incidents = []
        for metric, threshold in self.thresholds.items():
            if metric not in metrics:
                continue
            value = metrics[metric]
            breached = (
                value > threshold.value
                if threshold.direction == "above"
                else value < threshold.value
            )
            if breached:
                incidents.append(
                    Incident(
                        incident_id=str(uuid4()),
                        detected_at=detected_at,
                        metric=metric,
                        value=value,
                        threshold=threshold.value,
                        severity=threshold.severity,
                    )
                )
        return incidents


class RootCauseAgent:
    """Map detected metric symptoms to concise causes and recovery actions."""

    DIAGNOSES = {
        "cpu_percent": ("CPU saturation", "scale_service"),
        "memory_percent": ("memory pressure", "restart_service"),
        "error_rate": ("elevated application errors", "restart_service"),
        "latency_ms": ("service overload", "scale_service"),
        "availability_percent": ("service availability loss", "restart_service"),
    }

    def diagnose(self, incident: Incident) -> tuple[str, str]:
        return self.DIAGNOSES.get(
            incident.metric, ("unclassified performance issue", "restart_service")
        )


class RecoveryAgent:
    """Apply or report the diagnosis action through a recovery executor."""

    def __init__(self, executor: RecoveryExecutor, auto_recover: bool = True) -> None:
        self.executor = executor
        self.auto_recover = auto_recover

    def respond(self, incident: Incident, cause: str, action: str) -> RecoveryResult:
        if not self.auto_recover:
            return RecoveryResult(
                incident.incident_id, cause, action, "proposed", "Recovery not executed"
            )
        try:
            details = self.executor.execute(action, incident)
        except Exception as error:
            return RecoveryResult(
                incident.incident_id, cause, action, "failed", str(error)
            )
        return RecoveryResult(incident.incident_id, cause, action, "completed", details)


class IncidentResponseSystem:
    """Coordinate monitoring, detection, diagnosis, and recovery agents."""

    def __init__(
        self,
        thresholds: Mapping[str, Threshold] | None = None,
        executor: RecoveryExecutor | None = None,
        auto_recover: bool = True,
    ) -> None:
        self.monitor = TelemetryMonitor()
        self.detector = DetectionAgent(thresholds)
        self.root_cause_agent = RootCauseAgent()
        self.recovery_agent = RecoveryAgent(
            executor if executor is not None else InMemoryRecoveryExecutor(),
            auto_recover=auto_recover,
        )

    def process(self, metrics: Mapping[str, float]) -> list[dict[str, object]]:
        observed, timestamp = self.monitor.observe(metrics)
        incidents = self.detector.detect(observed, timestamp)
        reports = []
        for incident in incidents:
            cause, action = self.root_cause_agent.diagnose(incident)
            recovery = self.recovery_agent.respond(incident, cause, action)
            reports.append(
                {
                    "incident": asdict(incident),
                    "root_cause": cause,
                    "recovery": asdict(recovery),
                }
            )
        return reports
