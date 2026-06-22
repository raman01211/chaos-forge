from chaosforge.models import (
    Experiment, Target, Fault, FaultType, FaultResult, Probe, ProbeType,
    ProbeResult, ProbeStatus, ExperimentResult, ExperimentStatus, RollbackStep,
    Schedule,
)


def test_experiment_defaults():
    t = Target(namespace="default", resource_name="my-pod")
    f = Fault(type=FaultType.pod_kill)
    exp = Experiment(name="test-exp", target=t, faults=[f])
    assert exp.duration == 60
    assert exp.rollback_on_failure is True
    assert exp.blast_radius == "single-pod"


def test_experiment_with_probes():
    t = Target(namespace="prod", label_selector="app=api")
    f = Fault(type=FaultType.network_latency, config={"latency_ms": 500})
    p = Probe(type=ProbeType.http, name="health", config={"url": "http://svc:8080/health"})
    exp = Experiment(name="latency-test", target=t, faults=[f], probes=[p], duration=120)
    assert len(exp.probes) == 1
    assert exp.duration == 120


def test_fault_result_defaults():
    r = FaultResult(fault_index=0, fault_type=FaultType.pod_kill, command="kubectl delete pod")
    assert r.success is False
    assert r.started_at is not None


def test_probe_result_status():
    r = ProbeResult(
        probe_name="health", probe_type=ProbeType.http,
        status=ProbeStatus.passed, latency_ms=42.5, message="OK",
    )
    assert r.status == ProbeStatus.passed
    assert r.latency_ms == 42.5


def test_experiment_result():
    r = ExperimentResult(experiment_name="test", status=ExperimentStatus.completed,
                         target=Target(namespace="default"))
    assert r.duration_seconds == 0
    assert len(r.fault_results) == 0


def test_rollback_step():
    r = RollbackStep(fault_index=1, action="rollback", success=True, message="Done")
    assert r.fault_index == 1
    assert r.success is True


def test_schedule():
    s = Schedule(experiment_name="weekly-chaos", cron_expression="0 2 * * 0")
    assert s.enabled is True
    assert s.last_run is None


def test_fault_type_enum():
    assert FaultType.pod_kill.value == "pod-kill"
    assert FaultType.cpu_stress.value == "cpu-stress"
    assert FaultType.node_drain.value == "node-drain"
    assert len(FaultType) == 6


def test_probe_type_enum():
    assert ProbeType.http.value == "http"
    assert ProbeType.k8s.value == "k8s"
    assert ProbeType.slo.value == "slo"
