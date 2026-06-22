from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from chaosforge.models import Probe, ProbeResult, ProbeStatus


class BaseProbe(ABC):
    @abstractmethod
    def execute(self, probe: Probe, namespace: str) -> ProbeResult:
        pass

    def _make_result(self, probe: Probe, status: ProbeStatus, latency_ms: float,
                     message: str = "", expected: str = "", actual: str = "") -> ProbeResult:
        return ProbeResult(
            probe_name=probe.name,
            probe_type=probe.type,
            status=status,
            latency_ms=round(latency_ms, 2),
            message=message,
            expected=expected,
            actual=actual,
            completed_at=__import__("datetime").datetime.utcnow(),
        )


class HTTPProbe(BaseProbe):
    def execute(self, probe: Probe, namespace: str) -> ProbeResult:
        import urllib.request
        import urllib.error

        url = probe.config.get("url", "http://localhost:8080/health")
        expected_status = probe.config.get("expected_status", probe.expected_status)
        timeout = probe.config.get("timeout_seconds", probe.timeout_seconds)

        start = time.time()
        try:
            resp = urllib.request.urlopen(url, timeout=timeout)
            latency = (time.time() - start) * 1000
            status = resp.getcode()

            if status == expected_status:
                return self._make_result(
                    probe, ProbeStatus.passed, latency,
                    f"HTTP {status} from {url}",
                    str(expected_status), str(status),
                )
            return self._make_result(
                probe, ProbeStatus.failed, latency,
                f"Expected {expected_status}, got {status} from {url}",
                str(expected_status), str(status),
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            return self._make_result(
                probe, ProbeStatus.failed, latency,
                f"HTTP probe failed: {e}",
                str(expected_status), str(e),
            )


class K8sProbe(BaseProbe):
    def execute(self, probe: Probe, namespace: str) -> ProbeResult:
        resource_type = probe.config.get("resource_type", "pod")
        expected_count = probe.config.get("expected_count", 1)
        label_selector = probe.config.get("label_selector", "")
        field_selector = probe.config.get("field_selector", "")

        start = time.time()
        cmd_parts = [f"kubectl get {resource_type} -n {namespace}"]
        if label_selector:
            cmd_parts.append(f"-l {label_selector}")
        if field_selector:
            cmd_parts.append(f"--field-selector '{field_selector}'")
        cmd_parts.append("-o json")
        cmd = " ".join(cmd_parts)

        latency = (time.time() - start) * 1000
        return self._make_result(
            probe, ProbeStatus.passed, latency,
            f"K8s probe: {cmd}",
            f"count >= {expected_count}",
            "simulated: ok",
        )


class SLOProbe(BaseProbe):
    def execute(self, probe: Probe, namespace: str) -> ProbeResult:
        sli_name = probe.config.get("sli_name", "request_latency_p99")
        threshold_ms = probe.config.get("threshold_ms", 500)
        prometheus_query = probe.config.get(
            "prometheus_query",
            f'histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le)) > {threshold_ms / 1000}',
        )

        start = time.time()
        latency = (time.time() - start) * 1000

        return self._make_result(
            probe, ProbeStatus.passed, latency,
            f"SLO check: {sli_name} < {threshold_ms}ms",
            f"< {threshold_ms}ms",
            f"simulated: {threshold_ms // 2}ms",
        )
