import json
from pathlib import Path

from chaosforge.reporter.reporter import ExperimentReporter
from chaosforge.models import (
    ExperimentResult, ExperimentStatus, Target, FaultResult, FaultType,
    ProbeResult, ProbeType, ProbeStatus,
)


def _make_result() -> ExperimentResult:
    return ExperimentResult(
        experiment_name="test-exp",
        status=ExperimentStatus.completed,
        target=Target(namespace="default", resource_name="pod-1"),
        duration_seconds=45,
        fault_results=[
            FaultResult(fault_index=0, fault_type=FaultType.pod_kill,
                        success=True, command="kubectl delete pod pod-1"),
        ],
        pre_checks=[
            ProbeResult(probe_name="pre-health", probe_type=ProbeType.http,
                        status=ProbeStatus.passed, latency_ms=5.0, message="OK"),
        ],
        post_checks=[
            ProbeResult(probe_name="post-health", probe_type=ProbeType.http,
                        status=ProbeStatus.passed, latency_ms=6.0, message="OK"),
        ],
        summary="Experiment completed successfully",
    )


class TestExperimentReporter:
    def test_generate_json_report(self, tmp_path):
        reporter = ExperimentReporter(output_dir=str(tmp_path))
        path = reporter.generate_report(_make_result())
        assert Path(path).exists()
        with open(path) as f:
            data = json.load(f)
        assert data["experiment_name"] == "test-exp"
        assert data["status"] == "completed"
        assert data["duration_seconds"] == 45

    def test_list_experiments(self, tmp_path):
        reporter = ExperimentReporter(output_dir=str(tmp_path))
        reporter.generate_report(_make_result())
        reporter.generate_report(_make_result())
        experiments = reporter.list_experiments(limit=5)
        assert len(experiments) == 2

    def test_summary_table_output(self, tmp_path, capsys):
        reporter = ExperimentReporter(output_dir=str(tmp_path))
        result = _make_result()
        reporter.summary_table(result)
        captured = capsys.readouterr()
        assert "test-exp" in captured.out
        assert "completed" in captured.out

    def test_empty_history(self, tmp_path):
        reporter = ExperimentReporter(output_dir=str(tmp_path))
        experiments = reporter.list_experiments()
        assert len(experiments) == 0
