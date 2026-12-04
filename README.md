# HELIXA — Autonomous Incident Response

HELIXA is a small, extensible multi-agent incident-response system. It validates
performance telemetry, detects threshold breaches, diagnoses likely root causes,
and applies a corresponding recovery action. The included executor is a safe
in-memory demonstration; it records simulated restarts and scaling actions and
does not make changes to the host running it.

## Run

Requires Python 3.10 or later; there are no third-party dependencies.

```sh
python -m helixa
python -m unittest discover -s tests
```

The demo prints JSON reports for detected incidents. Applications can pass
their own metric snapshots to `IncidentResponseSystem.process`:

```python
from helixa import IncidentResponseSystem

system = IncidentResponseSystem()
reports = system.process(
    {"cpu_percent": 94, "memory_percent": 72, "latency_ms": 1200}
)
```

Default detection limits are CPU above 85%, memory above 90%, error rate above
5, latency above 1000 ms, and availability below 99%. Configure these by passing
a mapping of metric names to `Threshold` objects. `auto_recover=False` reports
proposed actions without executing them. To integrate real infrastructure,
provide a `RecoveryExecutor` implementation that explicitly allow-lists and
validates its actions; do not execute arbitrary commands derived from telemetry.
