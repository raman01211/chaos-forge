from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class FaultType(str, Enum):
    pod_kill = "pod-kill"
    network_latency = "network-latency"
    cpu_stress = "cpu-stress"
    memory_stress = "memory-stress"
    disk_fill = "disk-fill"
    node_drain = "node-drain"


class ExperimentStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    rolled_back = "rolled_back"
    cancelled = "cancelled"


class ProbeType(str, Enum):
    http = "http"
    k8s = "k8s"
    slo = "slo"
    command = "command"


class ProbeStatus(str, Enum):
    passed = "passed"
    failed = "failed"
    error = "error"
    skipped = "skipped"


class Target(BaseModel):
    namespace: str = "default"
    resource_name: Optional[str] = None
    label_selector: Optional[str] = None
    container_name: Optional[str] = None


class Fault(BaseModel):
    type: FaultType
    config: dict[str, Any] = Field(default_factory=dict)
    duration: int = 30
    action: str = "inject"


class Probe(BaseModel):
    type: ProbeType
    name: str
    config: dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = 10
    expected_status: int = 200
    expected_pattern: Optional[str] = None


class RollbackStep(BaseModel):
    fault_index: int
    action: str
    success: bool = False
    message: str = ""


class Experiment(BaseModel):
    name: str
    description: str = ""
    target: Target
    faults: list[Fault]
    probes: list[Probe] = Field(default_factory=list)
    duration: int = 60
    rollback_on_failure: bool = True
    blast_radius: str = "single-pod"
    schedule: Optional[str] = None  # cron expression
    metadata: dict[str, str] = Field(default_factory=dict)


class FaultResult(BaseModel):
    fault_index: int
    fault_type: FaultType
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    success: bool = False
    error: Optional[str] = None
    command: str = ""
    output: str = ""


class ProbeResult(BaseModel):
    probe_name: str
    probe_type: ProbeType
    status: ProbeStatus
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    latency_ms: float = 0.0
    message: str = ""
    expected: str = ""
    actual: str = ""


class ExperimentResult(BaseModel):
    experiment_name: str
    status: ExperimentStatus
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: int = 0
    target: Target
    fault_results: list[FaultResult] = Field(default_factory=list)
    probe_results: list[ProbeResult] = Field(default_factory=list)
    rollback_steps: list[RollbackStep] = Field(default_factory=list)
    pre_checks: list[ProbeResult] = Field(default_factory=list)
    post_checks: list[ProbeResult] = Field(default_factory=list)
    summary: str = ""


class Schedule(BaseModel):
    experiment_name: str
    cron_expression: str
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
