from __future__ import annotations

from typing import Optional

from chaosforge.faults.base import BaseFault
from chaosforge.models import Fault, FaultResult, FaultType, Target


class PodKillFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.pod_kill,
            command=cmd,
            success=True,
            output=f"Pod kill simulated: {target.namespace}/{target.resource_name or target.label_selector}",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        grace_period = fault.config.get("grace_period", 0)
        if target.resource_name:
            cmd = f"kubectl delete pod {target.resource_name} -n {target.namespace}"
            if grace_period:
                cmd += f" --grace-period={grace_period}"
            return cmd
        elif target.label_selector:
            return f"kubectl delete pod -l {target.label_selector} -n {target.namespace}"
        return "kubectl delete pod -l app=target -n {target.namespace}"


class NetworkLatencyFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.network_latency,
            command=cmd,
            success=True,
            output=f"Network latency injected: +{fault.config.get('latency_ms', 1000)}ms on {target.namespace}/{target.resource_name or target.label_selector}",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        latency_ms = fault.config.get("latency_ms", 1000)
        container = target.container_name or "app"
        if target.resource_name:
            return f"kubectl exec {target.resource_name} -n {target.namespace} -c {container} -- tc qdisc add dev eth0 root netem delay {latency_ms}ms"
        return f"# Network latency requires pod selection: tc qdisc add dev eth0 root netem delay {latency_ms}ms"


class CPUStressFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.cpu_stress,
            command=cmd,
            success=True,
            output=f"CPU stress applied: {fault.config.get('cpu_cores', 1)} cores on {target.namespace}/{target.resource_name or target.label_selector}",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        cores = fault.config.get("cpu_cores", 1)
        duration = fault.config.get("duration", 60)
        container = target.container_name or "app"
        if target.resource_name:
            return f"kubectl exec {target.resource_name} -n {target.namespace} -c {container} -- stress-ng --cpu {cores} --timeout {duration}s"
        return f"# CPU stress command: stress-ng --cpu {cores} --timeout {duration}s"


class MemoryStressFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.memory_stress,
            command=cmd,
            success=True,
            output=f"Memory stress applied: {fault.config.get('memory_mb', 256)}MB on {target.namespace}/{target.resource_name or target.label_selector}",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        memory_mb = fault.config.get("memory_mb", 256)
        duration = fault.config.get("duration", 60)
        container = target.container_name or "app"
        if target.resource_name:
            return f"kubectl exec {target.resource_name} -n {target.namespace} -c {container} -- stress-ng --vm 1 --vm-bytes {memory_mb}M --timeout {duration}s"
        return f"# Memory stress command: stress-ng --vm 1 --vm-bytes {memory_mb}M --timeout {duration}s"


class DiskFillFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.disk_fill,
            command=cmd,
            success=True,
            output=f"Disk fill initiated: {fault.config.get('size_mb', 100)}MB on node",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        size_mb = fault.config.get("size_mb", 100)
        return (
            f"# Disk fill (node-level fault requiring daemonset):\n"
            f"kubectl exec -n {target.namespace} $(kubectl get pod -l app=disk-fill-agent -n {target.namespace} -o name | head -1) -- "
            f"dd if=/dev/zero of=/tmp/chaos-fill bs=1M count={size_mb}"
        )


class NodeDrainFault(BaseFault):
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        # Simulate drain returning pods to evict
        evicted_pods = fault.config.get("evicted_pods", 3)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=FaultType.node_drain,
            command=cmd,
            success=True,
            output=f"Node drain simulated: cordoned and evicted {evicted_pods} pods from {target.resource_name}",
            completed_at=__import__("datetime").datetime.utcnow(),
        )

    def rollback(self, result: FaultResult) -> bool:
        return True

    def build_command(self, fault: Fault, target: Target) -> str:
        if target.resource_name:
            return (
                f"kubectl cordon {target.resource_name}\n"
                f"kubectl drain {target.resource_name} --ignore-daemonsets --delete-emptydir-data"
            )
        return "# Node drain requires resource_name (node name)"
