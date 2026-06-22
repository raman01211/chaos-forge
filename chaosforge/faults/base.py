from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from chaosforge.models import Fault, FaultResult, Target


class BaseFault(ABC):
    @abstractmethod
    def inject(self, fault: Fault, target: Target) -> FaultResult:
        pass

    @abstractmethod
    def rollback(self, result: FaultResult) -> bool:
        pass

    def build_command(self, fault: Fault, target: Target) -> str:
        return ""

    def simulate_inject(self, fault: Fault, target: Target) -> FaultResult:
        cmd = self.build_command(fault, target)
        return FaultResult(
            fault_index=fault.config.get("index", 0),
            fault_type=fault.type,
            command=cmd,
            output=f"Simulated injection of {fault.type.value} on {target.namespace}/{target.resource_name or target.label_selector}",
            success=True,
            completed_at=__import__("datetime").datetime.utcnow(),
        )
