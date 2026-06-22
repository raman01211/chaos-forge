from chaosforge.scheduler.scheduler import ExperimentScheduler


class TestExperimentScheduler:
    def test_add_and_get_schedule(self, tmp_path):
        scheduler = ExperimentScheduler(storage_path=str(tmp_path / "schedules"))
        schedule = scheduler.add_schedule("weekly-chaos", "0 2 * * 0")
        assert schedule.experiment_name == "weekly-chaos"
        assert schedule.cron_expression == "0 2 * * 0"

        fetched = scheduler.get_schedule("weekly-chaos")
        assert fetched is not None
        assert fetched.experiment_name == "weekly-chaos"

    def test_list_schedules(self, tmp_path):
        scheduler = ExperimentScheduler(storage_path=str(tmp_path / "schedules2"))
        scheduler.add_schedule("exp-1", "*/5 * * * *")
        scheduler.add_schedule("exp-2", "0 * * * *")
        schedules = scheduler.list_schedules()
        assert len(schedules) == 2

    def test_remove_schedule(self, tmp_path):
        scheduler = ExperimentScheduler(storage_path=str(tmp_path / "schedules3"))
        scheduler.add_schedule("temp-exp", "* * * * *")
        assert scheduler.remove_schedule("temp-exp") is True
        assert scheduler.remove_schedule("nonexistent") is False

    def test_toggle_schedule(self, tmp_path):
        scheduler = ExperimentScheduler(storage_path=str(tmp_path / "schedules4"))
        scheduler.add_schedule("toggle-exp", "0 0 * * *")
        updated = scheduler.toggle("toggle-exp", enabled=False)
        assert updated is not None
        assert updated.enabled is False

    def test_mark_run(self, tmp_path):
        scheduler = ExperimentScheduler(storage_path=str(tmp_path / "schedules5"))
        scheduler.add_schedule("run-exp", "*/10 * * * *")
        scheduler.mark_run("run-exp")
        fetched = scheduler.get_schedule("run-exp")
        assert fetched is not None
        assert fetched.last_run is not None
