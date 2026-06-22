from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml

from chaosforge.models import (
    Experiment,
    Fault,
    FaultType,
    Probe,
    ProbeType,
    Target,
)


class ExperimentParser:
    def parse_file(self, path: str) -> Experiment:
        filepath = Path(path).expanduser()
        if not filepath.exists():
            raise FileNotFoundError(f"Experiment file not found: {path}")

        raw = yaml.safe_load(filepath.read_text())
        return self.parse_dict(raw)

    def parse_dict(self, data: dict) -> Experiment:
        target_data = data.get("target", {})
        target = Target(
            namespace=target_data.get("namespace", "default"),
            resource_name=target_data.get("resource_name"),
            label_selector=target_data.get("label_selector"),
            container_name=target_data.get("container_name"),
        )

        faults = []
        for i, f in enumerate(data.get("faults", [])):
            fault_type = FaultType(f["type"])
            faults.append(Fault(
                type=fault_type,
                config={**f.get("config", {}), "index": i},
                duration=f.get("duration", data.get("duration", 30)),
            ))

        probes = []
        for p in data.get("probes", []):
            probes.append(Probe(
                type=ProbeType(p["type"]),
                name=p.get("name", f"probe-{ProbeType(p['type']).value}"),
                config=p.get("config", {}),
                timeout_seconds=p.get("timeout_seconds", 10),
                expected_status=p.get("expected_status", 200),
            ))

        return Experiment(
            name=data.get("name", "unnamed-experiment"),
            description=data.get("description", ""),
            target=target,
            faults=faults,
            probes=probes,
            duration=data.get("duration", 60),
            rollback_on_failure=data.get("rollback_on_failure", True),
            blast_radius=data.get("blast_radius", "single-pod"),
            schedule=data.get("schedule"),
            metadata=data.get("metadata", {}),
        )

    def generate_template(self) -> str:
        return """# Chaos Forge Experiment Definition
name: my-experiment
description: "Describe what this experiment validates"
duration: 60  # seconds
rollback_on_failure: true
blast_radius: "single-pod"

target:
  namespace: default
  # Specify one of:
  resource_name: my-pod
  # label_selector: "app=my-service"
  # container_name: my-container

faults:
  - type: pod-kill
    config:
      grace_period: 0

  - type: network-latency
    config:
      latency_ms: 1000

probes:
  - type: http
    name: health-check
    config:
      url: "http://my-service:8080/health"
      expected_status: 200
    timeout_seconds: 5

  - type: k8s
    name: pod-running
    config:
      resource_type: pod
      label_selector: "app=my-service"
      expected_count: 1
"""
