from chaosforge.faults.pod_kill import (
    PodKillFault, NetworkLatencyFault, CPUStressFault,
    MemoryStressFault, DiskFillFault, NodeDrainFault,
)
from chaosforge.faults.base import BaseFault
from chaosforge.models import Fault, FaultType, Target


class TestPodKillFault:
    def test_inject_by_name(self):
        fault = PodKillFault()
        f = Fault(type=FaultType.pod_kill, config={"index": 0})
        t = Target(namespace="prod", resource_name="api-server-0")
        result = fault.inject(f, t)
        assert result.success is True
        assert "api-server-0" in result.command
        assert "kubectl delete pod" in result.command

    def test_inject_by_label(self):
        fault = PodKillFault()
        f = Fault(type=FaultType.pod_kill, config={"index": 0})
        t = Target(namespace="prod", label_selector="app=api")
        result = fault.inject(f, t)
        assert result.success is True
        assert "-l app=api" in result.command

    def test_inject_with_grace_period(self):
        fault = PodKillFault()
        f = Fault(type=FaultType.pod_kill, config={"index": 0, "grace_period": 30})
        t = Target(namespace="prod", resource_name="pod-1")
        result = fault.inject(f, t)
        assert "--grace-period=30" in result.command


class TestNetworkLatencyFault:
    def test_inject(self):
        fault = NetworkLatencyFault()
        f = Fault(type=FaultType.network_latency, config={"index": 0, "latency_ms": 2000})
        t = Target(namespace="default", resource_name="web-1", container_name="nginx")
        result = fault.inject(f, t)
        assert result.success is True
        assert "2000ms" in result.output

    def test_rollback(self):
        fault = NetworkLatencyFault()
        assert fault.rollback(None) is True


class TestCPUStressFault:
    def test_inject(self):
        fault = CPUStressFault()
        f = Fault(type=FaultType.cpu_stress, config={"index": 0, "cpu_cores": 4})
        t = Target(namespace="default", resource_name="worker-0")
        result = fault.inject(f, t)
        assert "stress-ng" in result.command
        assert "--cpu 4" in result.command


class TestMemoryStressFault:
    def test_inject(self):
        fault = MemoryStressFault()
        f = Fault(type=FaultType.memory_stress, config={"index": 0, "memory_mb": 512})
        t = Target(namespace="default", resource_name="app-0")
        result = fault.inject(f, t)
        assert "--vm-bytes 512M" in result.command


class TestDiskFillFault:
    def test_inject(self):
        fault = DiskFillFault()
        f = Fault(type=FaultType.disk_fill, config={"index": 0, "size_mb": 200})
        t = Target(namespace="default", resource_name="node-1")
        result = fault.inject(f, t)
        assert result.success is True
        assert "dd if=/dev/zero" in result.command


class TestNodeDrainFault:
    def test_inject(self):
        fault = NodeDrainFault()
        f = Fault(type=FaultType.node_drain, config={"index": 0, "evicted_pods": 5})
        t = Target(namespace="default", resource_name="ip-10-0-1-42")
        result = fault.inject(f, t)
        assert "kubectl cordon" in result.command
        assert "kubectl drain" in result.command

    def test_inject_no_resource(self):
        fault = NodeDrainFault()
        f = Fault(type=FaultType.node_drain, config={"index": 0})
        t = Target(namespace="default", label_selector="type=worker")
        result = fault.inject(f, t)
        assert "requires resource_name" in result.command


class TestBaseFault:
    def test_simulate_inject(self):
        class ConcreteFault(BaseFault):
            def inject(self, fault, target):
                return self.simulate_inject(fault, target)
            def rollback(self, result):
                return True
            def build_command(self, fault, target):
                return "echo 'simulated'"

        fault = ConcreteFault()
        f = Fault(type=FaultType.pod_kill, config={"index": 0})
        t = Target(namespace="test", resource_name="pod-1")
        result = fault.inject(f, t)
        assert result.success is True
        assert "Simulated" in result.output
