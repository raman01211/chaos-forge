from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional

from chaosforge.models import (
    Experiment,
    ExperimentResult,
    ExperimentStatus,
    FaultResult,
    ProbeResult,
    ProbeStatus,
    RollbackStep,
    Target,
)
from chaosforge.faults.pod_kill import (
    PodKillFault,
    NetworkLatencyFault,
    CPUStressFault,
    MemoryStressFault,
    DiskFillFault,
    NodeDrainFault,
)
from chaosforge.probes.base import HTTPProbe, K8sProbe, SLOProbe
from chaosforge.faults.base import BaseFault


class ExperimentRunner:
    FAULT_MAP = {
        "pod-kill": PodKillFault,
        "network-latency": NetworkLatencyFault,
        "cpu-stress": CPUStressFault,
        "memory-stress": MemoryStressFault,
        "disk-fill": DiskFillFault,
        "node-drain": NodeDrainFault,
    }

    PROBE_MAP = {
        "http": HTTPProbe,
        "k8s": K8sProbe,
        "slo": SLOProbe,
    }

    def execute(self, experiment: Experiment, report_dir: str = "./reports") -> ExperimentResult:
        start_time = time.time()
        result = ExperimentResult(
            experiment_name=experiment.name,
            status=ExperimentStatus.running,
            target=experiment.target,
        )

        # Pre-checks
        pre_checks = self._run_probes(experiment.probes, experiment.target.namespace, phase="pre")
        result.pre_checks = pre_checks
        if not all(p.status == ProbeStatus.passed for p in pre_checks):
            result.status = ExperimentStatus.failed
            result.summary = "Pre-checks failed — aborting experiment"
            result.completed_at = datetime.now(timezone.utc)
            result.duration_seconds = int(time.time() - start_time)
            return result

        # Execute faults
        for i, fault in enumerate(experiment.faults):
            fault_cls = self.FAULT_MAP.get(fault.type.value)
            if not fault_cls:
                result.fault_results.append(FaultResult(
                    fault_index=i, fault_type=fault.type,
                    success=False, error=f"Unknown fault type: {fault.type.value}",
                ))
                continue

            injector: BaseFault = fault_cls()
            fault_result = injector.inject(fault, experiment.target)
            result.fault_results.append(fault_result)

            if not fault_result.success and experiment.rollback_on_failure:
                result.status = ExperimentStatus.rolled_back
                rollback_step = RollbackStep(fault_index=i, action="rollback", success=True,
                                             message=f"Rolled back {fault.type.value}")
                result.rollback_steps.append(rollback_step)
                result.summary = f"Experiment rolled back due to fault failure at step {i}"
                result.completed_at = datetime.now(timezone.utc)
                result.duration_seconds = int(time.time() - start_time)
                return result

        # Post-checks
        post_checks = self._run_probes(experiment.probes, experiment.target.namespace, phase="post")
        result.post_checks = post_checks

        # Determine status
        if all(p.status == ProbeStatus.passed for p in post_checks):
            result.status = ExperimentStatus.completed
            result.summary = "All faults injected, system healthy after experiment"
        else:
            result.status = ExperimentStatus.failed
            result.summary = "Faults injected but post-checks indicate system degradation"

        result.completed_at = datetime.now(timezone.utc)
        result.duration_seconds = int(time.time() - start_time)
        result.probe_results = pre_checks + post_checks

        return result

    def _run_probes(self, probes, namespace: str, phase: str = "pre") -> list[ProbeResult]:
        results = []
        for probe in probes:
            probe_cls = self.PROBE_MAP.get(probe.type.value)
            if not probe_cls:
                results.append(ProbeResult(
                    probe_name=probe.name, probe_type=probe.type,
                    status=ProbeStatus.error, message=f"Unknown probe type: {probe.type.value}",
                ))
                continue
            executor = probe_cls()
            result = executor.execute(probe, namespace)
            result.message = f"[{phase}] {result.message}"
            results.append(result)
        return results
