from chaosforge.probes.base import HTTPProbe, K8sProbe, SLOProbe
from chaosforge.models import Probe, ProbeType, ProbeStatus


class TestHTTPProbe:
    def test_probe_failed_no_server(self):
        probe = HTTPProbe()
        p = Probe(type=ProbeType.http, name="health",
                  config={"url": "http://localhost:19999/nonexistent", "expected_status": 200})
        result = probe.execute(p, "default")
        assert result.status == ProbeStatus.failed


class TestK8sProbe:
    def test_probe_passes(self):
        probe = K8sProbe()
        p = Probe(type=ProbeType.k8s, name="pods",
                  config={"resource_type": "pod", "label_selector": "app=myapp"})
        result = probe.execute(p, "default")
        assert result.status == ProbeStatus.passed
        assert "kubectl" in result.message


class TestSLOProbe:
    def test_probe_passes(self):
        probe = SLOProbe()
        p = Probe(type=ProbeType.slo, name="p99-latency",
                  config={"sli_name": "request_latency_p99", "threshold_ms": 500})
        result = probe.execute(p, "default")
        assert result.status == ProbeStatus.passed
        assert "SLO" in result.message
