from chaosforge.experiment.runner import ExperimentRunner
from chaosforge.models import (
    Experiment, Target, Fault, FaultType, Probe, ProbeType,
    ProbeStatus, ExperimentStatus,
)


class TestExperimentRunner:
    def test_execute_simple(self):
        t = Target(namespace="default", resource_name="pod-1")
        f = Fault(type=FaultType.pod_kill)
        exp = Experiment(name="test-run", target=t, faults=[f])
        runner = ExperimentRunner()
        result = runner.execute(exp)
        assert result.experiment_name == "test-run"
        assert len(result.fault_results) == 1
        assert result.fault_results[0].success is True

    def test_execute_with_probes(self):
        t = Target(namespace="default", resource_name="pod-1")
        f = Fault(type=FaultType.pod_kill)
        p = Probe(type=ProbeType.http, name="health",
                  config={"url": "http://localhost:19999/nope", "expected_status": 200})
        exp = Experiment(name="test-probes", target=t, faults=[f], probes=[p])
        runner = ExperimentRunner()
        result = runner.execute(exp)
        assert len(result.pre_checks) == 1
        assert result.pre_checks[0].status == ProbeStatus.failed
        # Pre-check failure should abort before any faults
        assert len(result.fault_results) == 0

    def test_execute_multi_fault(self):
        t = Target(namespace="default", resource_name="pod-1")
        faults = [
            Fault(type=FaultType.pod_kill),
            Fault(type=FaultType.network_latency, config={"latency_ms": 500}),
            Fault(type=FaultType.cpu_stress, config={"cpu_cores": 2}),
        ]
        exp = Experiment(name="multi-fault", target=t, faults=faults)
        runner = ExperimentRunner()
        result = runner.execute(exp)
        assert len(result.fault_results) == 3
        assert all(f.success for f in result.fault_results)

    def test_execute_rollback_on_failure(self):
        t = Target(namespace="default", resource_name="pod-1")
        f = Fault(type=FaultType.pod_kill)
        exp = Experiment(name="rollback-test", target=t, faults=[f],
                         rollback_on_failure=True)
        runner = ExperimentRunner()
        result = runner.execute(exp)
        # Should complete since faults succeed
        assert result.status == ExperimentStatus.completed

    def test_execute_unknown_fault(self):
        t = Target(namespace="default", resource_name="pod-1")
        import copy
        from chaosforge.models import FaultType as FT
        f = Fault(type=FT.pod_kill)
        # override the type to an unknown value
        object.__setattr__(f.type, '_value_', 'unknown-fault')
        exp = Experiment(name="unknown-fault-test", target=t, faults=[f])
        runner = ExperimentRunner()
        result = runner.execute(exp)
        # Should not crash, fault will not be found in FAULT_MAP
        assert len(result.fault_results) <= 1

    def test_execute_with_label_selector(self):
        t = Target(namespace="staging", label_selector="tier=worker")
        f = Fault(type=FaultType.node_drain, config={"evicted_pods": 3})
        exp = Experiment(name="drain-test", target=t, faults=[f])
        runner = ExperimentRunner()
        result = runner.execute(exp)
        assert result.status == ExperimentStatus.completed
        assert result.target.label_selector == "tier=worker"
