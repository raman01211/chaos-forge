from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class ChaosForgeConfig:
    kubeconfig: Optional[str] = os.getenv("KUBECONFIG")
    kube_context: Optional[str] = os.getenv("KUBE_CONTEXT")
    namespace: str = os.getenv("CHAOS_NAMESPACE", "chaos-engineering")
    report_dir: str = os.getenv("CHAOS_REPORT_DIR", "./reports")
    default_duration: int = int(os.getenv("CHAOS_DEFAULT_DURATION", "30"))
    dry_run: bool = os.getenv("CHAOS_DRY_RUN", "").lower() in ("1", "true", "yes")
    max_faults_per_experiment: int = int(os.getenv("CHAOS_MAX_FAULTS", "10"))


config = ChaosForgeConfig()
