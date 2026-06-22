from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.syntax import Syntax

from chaosforge.models import Experiment, ExperimentStatus, FaultType
from chaosforge.experiment.parser import ExperimentParser
from chaosforge.experiment.runner import ExperimentRunner
from chaosforge.reporter.reporter import ExperimentReporter

app = typer.Typer(help="Chaos Forge — enterprise chaos engineering platform")
console = Console()


@app.callback()
def callback():
    pass


@app.command()
def run(
    experiment_file: str = typer.Argument(..., help="Path to experiment YAML file"),
    dry_run: bool = typer.Option(False, "--dry-run", "-d", help="Validate without executing faults"),
    report_dir: str = typer.Option("./reports", "--report-dir", "-r", help="Report output directory"),
):
    parser = ExperimentParser()
    experiment = parser.parse_file(experiment_file)

    console.print(Panel(f"[bold cyan]Chaos Forge[/bold cyan] — {experiment.name}", expand=False))
    console.print(f"  Target: {experiment.target.namespace}/{experiment.target.label_selector or experiment.target.resource_name}")
    console.print(f"  Duration: {experiment.duration}s")
    console.print(f"  Faults: {', '.join(f.type.value for f in experiment.faults)}")
    console.print(f"  Probes: {len(experiment.probes)}")

    if dry_run:
        console.print("\n[yellow]DRY RUN — no faults will be executed[/yellow]")
        _print_experiment_plan(experiment)
        return

    runner = ExperimentRunner()
    result = runner.execute(experiment, report_dir=report_dir)

    reporter = ExperimentReporter(output_dir=report_dir)
    report_path = reporter.generate_report(result)
    reporter.summary_table(result)

    if result.status == ExperimentStatus.completed:
        console.print(f"\n[green]Experiment completed. Report: {report_path}[/green]")
    elif result.status == ExperimentStatus.failed:
        console.print(f"\n[red]Experiment failed. See report: {report_path}[/red]")
    elif result.status == ExperimentStatus.rolled_back:
        console.print(f"\n[yellow]Experiment rolled back. Report: {report_path}[/yellow]")

    return result


@app.command()
def validate(
    experiment_file: str = typer.Argument(..., help="Path to experiment YAML file"),
):
    parser = ExperimentParser()
    try:
        experiment = parser.parse_file(experiment_file)
        console.print("[green]✓ Valid experiment definition[/green]")
        _print_experiment_plan(experiment)
    except Exception as e:
        console.print(f"[red]✗ Invalid experiment: {e}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list_faults():
    table = Table(title="Available Fault Types")
    table.add_column("Fault", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Target Type")
    table.add_column("Default Duration", style="green")

    faults = [
        ("pod-kill", "Terminate target pod(s) gracefully or forcefully", "Pod", "30s"),
        ("network-latency", "Add latency to pod network traffic", "Pod", "60s"),
        ("cpu-stress", "Burn CPU cores on target container(s)", "Pod/Node", "60s"),
        ("memory-stress", "Consume memory on target container(s)", "Pod/Node", "60s"),
        ("disk-fill", "Fill disk space on node", "Node", "30s"),
        ("node-drain", "Drain a node (cordon + evict pods)", "Node", "120s"),
    ]
    for f in faults:
        table.add_row(*f)
    console.print(table)


@app.command()
def history(
    report_dir: str = typer.Option("./reports", "--report-dir", "-r"),
    limit: int = typer.Option(10, "--limit", "-l"),
):
    reporter = ExperimentReporter(output_dir=report_dir)
    experiments = reporter.list_experiments(limit=limit)
    if not experiments:
        console.print("[yellow]No experiment history found[/yellow]")
        return

    table = Table(title="Experiment History")
    table.add_column("Date", style="dim")
    table.add_column("Name", style="cyan")
    table.add_column("Status")
    table.add_column("Faults")
    table.add_column("Duration")
    table.add_column("Probes Pass")

    for exp in experiments:
        status_style = {
            "completed": "green",
            "failed": "red",
            "rolled_back": "yellow",
            "running": "blue",
        }
        style = status_style.get(exp.get("status", ""), "white")
        table.add_row(
            exp.get("started_at", "")[:19],
            exp.get("name", ""),
            f"[{style}]{exp.get('status', '')}[/{style}]",
            str(exp.get("fault_count", 0)),
            f"{exp.get('duration_seconds', 0)}s",
            f"{exp.get('probes_passed', 0)}/{exp.get('probes_total', 0)}",
        )
    console.print(table)


def _print_experiment_plan(experiment: Experiment):
    table = Table(title="Experiment Plan", show_header=True)
    table.add_column("Step", style="cyan")
    table.add_column("Type", style="yellow")
    table.add_column("Target")
    table.add_column("Duration")
    table.add_column("Details")

    for i, fault in enumerate(experiment.faults, 1):
        details = fault.config.get("duration", f"{experiment.duration}s")
        table.add_row(
            str(i),
            fault.type.value,
            f"{experiment.target.namespace}/{experiment.target.resource_name or experiment.target.label_selector}",
            str(details),
            fault.config.get("action", fault.type.value),
        )
    console.print(table)
