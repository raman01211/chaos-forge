from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from chaosforge.models import (
    ExperimentResult,
    ExperimentStatus,
    ProbeStatus,
)

console = Console()


class ExperimentReporter:
    def __init__(self, output_dir: str = "./reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(self, result: ExperimentResult) -> str:
        report = {
            "experiment_name": result.experiment_name,
            "status": result.status.value,
            "started_at": result.started_at.isoformat(),
            "completed_at": result.completed_at.isoformat() if result.completed_at else "",
            "duration_seconds": result.duration_seconds,
            "target": {
                "namespace": result.target.namespace,
                "resource_name": result.target.resource_name,
                "label_selector": result.target.label_selector,
            },
            "summary": result.summary,
            "pre_checks": [
                {
                    "probe": p.probe_name,
                    "status": p.status.value,
                    "latency_ms": p.latency_ms,
                    "message": p.message,
                }
                for p in result.pre_checks
            ],
            "faults": [
                {
                    "index": f.fault_index,
                    "type": f.fault_type.value,
                    "success": f.success,
                    "command": f.command,
                    "error": f.error,
                }
                for f in result.fault_results
            ],
            "post_checks": [
                {
                    "probe": p.probe_name,
                    "status": p.status.value,
                    "latency_ms": p.latency_ms,
                    "message": p.message,
                }
                for p in result.post_checks
            ],
            "rollback_steps": [
                {
                    "fault_index": r.fault_index,
                    "action": r.action,
                    "success": r.success,
                    "message": r.message,
                }
                for r in result.rollback_steps
            ],
        }

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        safe_name = result.experiment_name.replace(" ", "_")
        filename = f"experiment-{safe_name}-{timestamp}.json"
        filepath = self.output_dir / filename

        with open(filepath, "w") as f:
            json.dump(report, f, indent=2, default=str)

        return str(filepath)

    def summary_table(self, result: ExperimentResult):
        status_style = {
            ExperimentStatus.completed: "green",
            ExperimentStatus.failed: "red",
            ExperimentStatus.rolled_back: "yellow",
            ExperimentStatus.running: "blue",
            ExperimentStatus.pending: "white",
        }
        style = status_style.get(result.status, "white")

        console.print(Panel(f"[bold]Experiment: {result.experiment_name}[/bold]", expand=False))

        table = Table(show_header=False)
        table.add_column("Metric", style="cyan")
        table.add_column("Value")
        table.add_row("Status", f"[{style}]{result.status.value}[/{style}]")
        table.add_row("Duration", f"{result.duration_seconds}s")
        table.add_row("Faults executed", str(len(result.fault_results)))
        table.add_row("Pre-checks", f"{sum(1 for p in result.pre_checks if p.status == ProbeStatus.passed)}/{len(result.pre_checks)}")
        table.add_row("Post-checks", f"{sum(1 for p in result.post_checks if p.status == ProbeStatus.passed)}/{len(result.post_checks)}")
        table.add_row("Summary", result.summary)
        console.print(table)

        if result.fault_results:
            fault_table = Table(title="Fault Results")
            fault_table.add_column("Step", style="cyan")
            fault_table.add_column("Type", style="yellow")
            fault_table.add_column("Success")
            fault_table.add_column("Command")
            for f in result.fault_results:
                mark = "[green]✓[/green]" if f.success else "[red]✗[/red]"
                fault_table.add_row(str(f.fault_index), f.fault_type.value, mark, f.command[:60])
            console.print(fault_table)

        if result.rollback_steps:
            rb_table = Table(title="Rollback Steps")
            rb_table.add_column("Fault", style="cyan")
            rb_table.add_column("Action")
            rb_table.add_column("Success")
            rb_table.add_column("Message")
            for r in result.rollback_steps:
                mark = "[green]✓[/green]" if r.success else "[red]✗[/red]"
                rb_table.add_row(str(r.fault_index), r.action, mark, r.message)
            console.print(rb_table)

    def list_experiments(self, limit: int = 10) -> list[dict]:
        files = sorted(self.output_dir.glob("experiment-*.json"), reverse=True)[:limit]
        experiments = []
        for f in files:
            try:
                data = json.loads(f.read_text())
                experiments.append({
                    "name": data.get("experiment_name", ""),
                    "status": data.get("status", ""),
                    "started_at": data.get("started_at", ""),
                    "duration_seconds": data.get("duration_seconds", 0),
                    "fault_count": len(data.get("faults", [])),
                    "probes_passed": sum(1 for p in data.get("post_checks", []) if p["status"] == "passed"),
                    "probes_total": len(data.get("post_checks", [])),
                })
            except Exception:
                continue
        return experiments
