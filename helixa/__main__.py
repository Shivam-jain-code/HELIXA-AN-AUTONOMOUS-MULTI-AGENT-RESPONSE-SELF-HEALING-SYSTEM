"""Run a small end-to-end incident response demonstration."""

import json

from .system import IncidentResponseSystem


def main() -> None:
    system = IncidentResponseSystem()
    report = system.process(
        {
            "cpu_percent": 94,
            "memory_percent": 72,
            "error_rate": 1.2,
            "latency_ms": 1350,
            "availability_percent": 99.8,
        }
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
