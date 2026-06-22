from chaosforge.experiment.parser import ExperimentParser
from chaosforge.models import FaultType, ProbeType


class TestExperimentParser:
    def test_parse_minimal(self):
        data = {
            "name": "minimal-test",
            "target": {"namespace": "default", "resource_name": "pod-1"},
            "faults": [{"type": "pod-kill"}],
        }
        parser = ExperimentParser()
        exp = parser.parse_dict(data)
        assert exp.name == "minimal-test"
        assert len(exp.faults) == 1
        assert exp.faults[0].type == FaultType.pod_kill
        assert exp.target.resource_name == "pod-1"

    def test_parse_full(self):
        data = {
            "name": "full-test",
            "description": "Full experiment test",
            "duration": 120,
            "rollback_on_failure": False,
            "blast_radius": "multi-pod",
            "target": {
                "namespace": "chaos",
                "label_selector": "app=my-service",
                "container_name": "app",
            },
            "faults": [
                {"type": "network-latency", "config": {"latency_ms": 2000}, "duration": 60},
                {"type": "cpu-stress", "config": {"cpu_cores": 2}},
            ],
            "probes": [
                {"type": "http", "name": "health", "config": {"url": "http://svc:8080/health"}},
                {"type": "k8s", "name": "pods", "config": {"label_selector": "app=my-service"}},
            ],
        }
        parser = ExperimentParser()
        exp = parser.parse_dict(data)
        assert exp.duration == 120
        assert exp.rollback_on_failure is False
        assert len(exp.faults) == 2
        assert exp.faults[0].type == FaultType.network_latency
        assert exp.faults[0].config["latency_ms"] == 2000
        assert len(exp.probes) == 2
        assert exp.target.namespace == "chaos"

    def test_parse_with_label_selector(self):
        data = {
            "name": "label-test",
            "target": {"namespace": "default", "label_selector": "tier=frontend"},
            "faults": [{"type": "pod-kill"}],
        }
        parser = ExperimentParser()
        exp = parser.parse_dict(data)
        assert exp.target.label_selector == "tier=frontend"
        assert exp.target.resource_name is None

    def test_generate_template(self):
        parser = ExperimentParser()
        template = parser.generate_template()
        assert "name:" in template
        assert "faults:" in template
        assert "probes:" in template

    def test_parse_file_not_found(self):
        parser = ExperimentParser()
        import pytest
        with pytest.raises(FileNotFoundError):
            parser.parse_file("/nonexistent/experiment.yaml")
