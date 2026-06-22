# Chaos Forge

Enterprise chaos engineering platform for Kubernetes. Define, schedule, and execute chaos experiments to validate system resilience.

## Features

- **6 Fault Types** — pod-kill, network-latency, cpu-stress, memory-stress, disk-fill, node-drain
- **Declarative Experiments** — YAML-based experiment definitions
- **Health Probes** — HTTP, K8s resource, and SLO probes for pre/post checks
- **Safety Guardrails** — rollback on failure, blast radius limits, pre-checks
- **Scheduling** — cron-based experiment scheduling
- **Rich Reports** — JSON reports with experiment history
- **CLI & Docker** — `chaosforge run experiment.yaml`

## Quick Start

```bash
pip install -e .
chaosforge run examples/pod-kill.yaml
chaosforge list-faults
chaosforge validate experiment.yaml
chaosforge history
```

## Experiment Definition

```yaml
name: pod-kill-test
description: "Validate app recovers from pod termination"
duration: 60
rollback_on_failure: true

target:
  namespace: production
  label_selector: "app=api"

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
      url: "http://api:8080/health"
      expected_status: 200

  - type: k8s
    name: pod-count
    config:
      resource_type: pod
      label_selector: "app=api"
      expected_count: 3
```

## Fault Types

| Fault | Description | Default Duration |
|---|---|---|
| `pod-kill` | Terminate target pod(s) | 30s |
| `network-latency` | Add latency via tc-netem | 60s |
| `cpu-stress` | Burn CPU cores via stress-ng | 60s |
| `memory-stress` | Consume memory via stress-ng | 60s |
| `disk-fill` | Fill disk space on node | 30s |
| `node-drain` | Cordon + drain a node | 120s |

## Architecture

```
chaosforge/
├── cli.py              # Typer CLI
├── models.py           # Pydantic models
├── experiment/         # Experiment engine
│   ├── parser.py       # YAML parser
│   └── runner.py       # Experiment runner
├── faults/             # Fault implementations
│   ├── pod_kill.py     # All 6 fault types
│   └── base.py         # Abstract base
├── probes/             # Health probes
│   └── base.py         # HTTP, K8s, SLO probes
├── scheduler/          # Cron scheduling
└── reporter/           # JSON reports
```
