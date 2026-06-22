from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from chaosforge.models import Schedule


class ExperimentScheduler:
    def __init__(self, storage_path: str = "~/.chaosforge/schedules"):
        self.storage_path = Path(storage_path).expanduser()
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def add_schedule(self, experiment_name: str, cron_expression: str) -> Schedule:
        schedule = Schedule(
            experiment_name=experiment_name,
            cron_expression=cron_expression,
            enabled=True,
            next_run=self._calculate_next_run(cron_expression),
        )
        self._save(schedule)
        return schedule

    def remove_schedule(self, experiment_name: str) -> bool:
        path = self._get_path(experiment_name)
        if path.exists():
            path.unlink()
            return True
        return False

    def list_schedules(self) -> list[Schedule]:
        schedules = []
        for f in self.storage_path.glob("*.json"):
            try:
                data = json.loads(f.read_text())
                schedules.append(Schedule(**data))
            except Exception:
                continue
        return schedules

    def get_schedule(self, experiment_name: str) -> Optional[Schedule]:
        path = self._get_path(experiment_name)
        if path.exists():
            return Schedule(**json.loads(path.read_text()))
        return None

    def mark_run(self, experiment_name: str):
        schedule = self.get_schedule(experiment_name)
        if schedule:
            schedule.last_run = datetime.now(timezone.utc)
            schedule.next_run = self._calculate_next_run(schedule.cron_expression)
            self._save(schedule)

    def toggle(self, experiment_name: str, enabled: bool) -> Optional[Schedule]:
        schedule = self.get_schedule(experiment_name)
        if schedule:
            schedule.enabled = enabled
            self._save(schedule)
        return schedule

    def _save(self, schedule: Schedule):
        path = self._get_path(schedule.experiment_name)
        with open(path, "w") as f:
            json.dump(schedule.model_dump(), f, indent=2, default=str)

    def _get_path(self, experiment_name: str) -> Path:
        safe_name = experiment_name.replace(" ", "_").replace("/", "_")
        return self.storage_path / f"{safe_name}.json"

    def _calculate_next_run(self, cron_expression: str) -> Optional[datetime]:
        try:
            from croniter import croniter
            now = datetime.now(timezone.utc)
            cron = croniter(cron_expression, now)
            return cron.get_next(datetime)
        except ImportError:
            return None
