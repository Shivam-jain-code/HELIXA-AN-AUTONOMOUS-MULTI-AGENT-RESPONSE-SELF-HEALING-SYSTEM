import unittest

from helixa import IncidentResponseSystem, InMemoryRecoveryExecutor


class IncidentResponseSystemTests(unittest.TestCase):
    def test_detects_diagnoses_and_recovers_metric_breaches(self):
        executor = InMemoryRecoveryExecutor()
        system = IncidentResponseSystem(executor=executor)

        report = system.process(
            {"cpu_percent": 90, "memory_percent": 95, "availability_percent": 98}
        )

        self.assertEqual(
            [item["incident"]["metric"] for item in report],
            ["cpu_percent", "memory_percent", "availability_percent"],
        )
        self.assertEqual(
            [item["root_cause"] for item in report],
            ["CPU saturation", "memory pressure", "service availability loss"],
        )
        self.assertTrue(all(item["recovery"]["status"] == "completed" for item in report))
        self.assertEqual(executor.action_counts["scale_service"], 1)
        self.assertEqual(executor.action_counts["restart_service"], 2)

    def test_values_at_threshold_do_not_trigger_incidents(self):
        system = IncidentResponseSystem()

        self.assertEqual(
            system.process(
                {
                    "cpu_percent": 85,
                    "memory_percent": 90,
                    "error_rate": 5,
                    "latency_ms": 1000,
                    "availability_percent": 99,
                }
            ),
            [],
        )

    def test_manual_mode_proposes_recovery_without_execution(self):
        executor = InMemoryRecoveryExecutor()
        system = IncidentResponseSystem(executor=executor, auto_recover=False)

        report = system.process({"cpu_percent": 90})

        self.assertEqual(report[0]["recovery"]["status"], "proposed")
        self.assertEqual(executor.action_counts["scale_service"], 0)

    def test_recovery_failure_is_reported_without_raising(self):
        class FailingExecutor:
            def execute(self, action, incident):
                raise RuntimeError("recovery service unavailable")

        report = IncidentResponseSystem(executor=FailingExecutor()).process(
            {"cpu_percent": 90}
        )

        self.assertEqual(report[0]["recovery"]["status"], "failed")
        self.assertEqual(
            report[0]["recovery"]["details"], "recovery service unavailable"
        )

    def test_empty_threshold_mapping_disables_detection(self):
        system = IncidentResponseSystem(thresholds={})

        self.assertEqual(system.process({"cpu_percent": 100}), [])

    def test_invalid_telemetry_is_rejected(self):
        system = IncidentResponseSystem()

        for metrics in ({}, {"cpu_percent": True}, {"cpu_percent": float("nan")}):
            with self.subTest(metrics=metrics), self.assertRaises(ValueError):
                system.process(metrics)

    def test_executor_rejects_unallowlisted_actions(self):
        executor = InMemoryRecoveryExecutor()

        with self.assertRaises(ValueError):
            executor.execute("run_shell_command", None)


if __name__ == "__main__":
    unittest.main()
