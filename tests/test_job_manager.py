from __future__ import annotations

import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from functions.main_hub.controller import CommandResult
from functions.main_hub.job_manager import (
    cancel_pipeline_job,
    enqueue_pipeline_job,
    get_pipeline_job,
    list_pipeline_jobs,
    read_pipeline_job_log,
    reconcile_pipeline_jobs,
    update_pipeline_job,
)
from functions.main_hub.job_worker import (
    _send_completion_notification,
    execute_job,
    run_scheduler,
)


class BackgroundPipelineJobTests(unittest.TestCase):
    def _create_run(self, root: Path, name: str = "260724_jobs_r1") -> Path:
        run = root / name
        (run / "raw_data").mkdir(parents=True)
        config = {
            "data_file": f"{name}.xlsx",
            "data_import": {
                "file": "platereader_snap",
                "params": {"module_type": "extract_2_wavelengths_snap_data"},
            },
            "df_transform": {
                "file": "data_transform",
                "params": {
                    "module_type": "df_transform_data",
                    "plotting_label": {},
                },
            },
            "data_analysis": {"enabled": False, "scripts": []},
            "plotting": {
                "file": "bar_graph",
                "params": {"module_type": "plot_bar_graph"},
            },
            "reporting": {"enabled": True},
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        (run / "template.xlsx").write_bytes(b"template")
        (run / "plate_setup.xlsx").write_bytes(b"plate")
        (run / "raw_data" / f"{name}.xlsx").write_bytes(b"raw")
        return run

    def test_enqueue_search_and_cancel_queued_attempt(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"

            job = enqueue_pipeline_job(
                run,
                stages=("plotting", "reporting"),
                stdin_text="1\n",
                notify_when_complete=False,
                job_root=job_root,
                start_scheduler=False,
            )

            self.assertEqual(job.status, "queued")
            self.assertTrue(job.log_path.is_file())
            self.assertEqual(
                list_pipeline_jobs(
                    query="plotting",
                    job_root=job_root,
                )[0].id,
                job.id,
            )
            self.assertEqual(
                list_pipeline_jobs(
                    status="queued",
                    job_root=job_root,
                )[0].run_name,
                run.name,
            )

            canceled = cancel_pipeline_job(job.id, job_root=job_root)

            self.assertEqual(canceled.status, "canceled")
            self.assertTrue(canceled.cancel_requested)
            self.assertIsNotNone(canceled.completed_at)

    def test_worker_records_stage_progress_and_searchable_attempt_log(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"
            job = enqueue_pipeline_job(
                run,
                stages=("plotting", "reporting"),
                notify_when_complete=False,
                job_root=job_root,
                start_scheduler=False,
            )

            def fake_run_pipeline(_run, **kwargs):
                callback = kwargs["on_output"]
                callback(
                    'MAIN_HUB_EVENT {"event":"pipeline_started",'
                    '"stages":["plotting","reporting"]}'
                )
                callback(
                    'MAIN_HUB_EVENT {"event":"stage_started",'
                    '"stage":"plotting"}'
                )
                callback("plotting searchable-needle")
                callback(
                    'MAIN_HUB_EVENT {"event":"stage_completed",'
                    '"stage":"plotting","duration_seconds":1.0}'
                )
                callback(
                    'MAIN_HUB_EVENT {"event":"stage_started",'
                    '"stage":"reporting"}'
                )
                callback(
                    'MAIN_HUB_EVENT {"event":"stage_completed",'
                    '"stage":"reporting","duration_seconds":0.5}'
                )
                callback(
                    'MAIN_HUB_EVENT {"event":"pipeline_completed",'
                    '"stages":["plotting","reporting"]}'
                )
                return CommandResult(
                    command=("python", "master_main.py"),
                    returncode=0,
                    output="",
                    started_at="2026-07-24T10:00:00-04:00",
                    completed_at="2026-07-24T10:00:02-04:00",
                    duration_seconds=2.0,
                )

            with patch(
                "functions.main_hub.job_worker.run_pipeline",
                side_effect=fake_run_pipeline,
            ):
                returncode = execute_job(job.id, job_root)

            finished = get_pipeline_job(job.id, job_root=job_root)
            self.assertEqual(returncode, 0)
            self.assertEqual(finished.status, "succeeded")
            self.assertEqual(
                finished.completed_stages,
                ("plotting", "reporting"),
            )
            self.assertEqual(finished.progress_percent, 100)
            self.assertIsNone(finished.current_stage)
            self.assertIn(
                "searchable-needle",
                read_pipeline_job_log(job.id, job_root=job_root),
            )
            self.assertEqual(
                list_pipeline_jobs(
                    query="searchable-needle",
                    job_root=job_root,
                )[0].id,
                job.id,
            )

    def test_worker_prepares_selected_sources_when_import_job_starts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"
            primary = root / "primary.xlsx"
            secondary = root / "secondary.xlsx"
            primary.write_bytes(b"primary")
            secondary.write_bytes(b"secondary")
            prepared = (
                run / "raw_data" / f"{run.name}.xlsx",
                run / "raw_data" / secondary.name,
            )
            job = enqueue_pipeline_job(
                run,
                stages=("data_import", "df_transform"),
                source_files=(primary, secondary),
                copy_sources=True,
                notify_when_complete=False,
                job_root=job_root,
                start_scheduler=False,
            )
            successful_result = CommandResult(
                command=("python", "master_main.py"),
                returncode=0,
                output="",
                started_at="2026-07-24T10:00:00-04:00",
                completed_at="2026-07-24T10:00:02-04:00",
                duration_seconds=2.0,
            )

            with (
                patch(
                    "functions.main_hub.job_worker.copy_source_files",
                    return_value=prepared,
                ) as copy_mock,
                patch(
                    "functions.main_hub.job_worker.build_pipeline_stdin",
                    return_value="2\n1\n",
                ) as stdin_mock,
                patch(
                    "functions.main_hub.job_worker.run_pipeline",
                    return_value=successful_result,
                ) as pipeline_mock,
            ):
                returncode = execute_job(job.id, job_root)

            self.assertEqual(returncode, 0)
            copy_mock.assert_called_once_with(
                run.resolve(),
                (primary.resolve(), secondary.resolve()),
                overwrite=True,
            )
            stdin_mock.assert_called_once_with(
                run.resolve(),
                prepared[0],
                prepared[1],
            )
            self.assertEqual(
                pipeline_mock.call_args.kwargs["stdin_text"],
                "2\n1\n",
            )
            record = yaml.safe_load(
                (job_root / f"{job.id}.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                record["prepared_sources"],
                [str(path) for path in prepared],
            )
            self.assertIn(
                "prepared_sources:",
                read_pipeline_job_log(job.id, job_root=job_root),
            )

    def test_failed_interactive_plot_rerun_restores_config_and_outputs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            results = run / "results"
            plot = results / "svg" / "plots" / "01_intensity.svg"
            plot.parent.mkdir(parents=True)
            plot.write_text("<svg>original</svg>", encoding="utf-8")
            config_path = run / "master_config.yaml"
            original_config = config_path.read_text(encoding="utf-8")
            config = yaml.safe_load(original_config)
            config["plotting"]["params"]["ylim"] = [0, 5000]
            queued_config = yaml.safe_dump(config, sort_keys=False)
            job_root = root / "jobs"
            job = enqueue_pipeline_job(
                run,
                stages=("plotting", "reporting"),
                config_text=queued_config,
                notify_when_complete=False,
                job_root=job_root,
                start_scheduler=False,
            )

            def fake_failed_pipeline(_run, **_kwargs):
                plot.write_text("<svg>partial</svg>", encoding="utf-8")
                return CommandResult(
                    command=("python", "master_main.py"),
                    returncode=1,
                    output="failed",
                    started_at="2026-07-24T10:00:00-04:00",
                    completed_at="2026-07-24T10:00:02-04:00",
                    duration_seconds=2.0,
                )

            with patch(
                "functions.main_hub.job_worker.run_pipeline",
                side_effect=fake_failed_pipeline,
            ):
                returncode = execute_job(job.id, job_root)

            finished = get_pipeline_job(job.id, job_root=job_root)
            self.assertEqual(returncode, 1)
            self.assertEqual(finished.status, "failed")
            self.assertEqual(
                config_path.read_text(encoding="utf-8"),
                original_config,
            )
            self.assertEqual(
                plot.read_text(encoding="utf-8"),
                "<svg>original</svg>",
            )
            self.assertTrue(
                (
                    results
                    / ".plot_versions"
                    / f"before-{job.id}"
                    / "metadata.json"
                ).is_file()
            )

    def test_reconcile_marks_dead_worker_failed_or_canceled(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"
            failed_job = enqueue_pipeline_job(
                run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            update_pipeline_job(
                failed_job.id,
                {"status": "running", "pid": 999_999_999},
                job_root=job_root,
            )

            reconciled = reconcile_pipeline_jobs(job_root=job_root)

            self.assertEqual(reconciled[0].status, "failed")
            self.assertIn("Worker exited", reconciled[0].error)

            canceled_job = enqueue_pipeline_job(
                run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            update_pipeline_job(
                canceled_job.id,
                {
                    "status": "cancelling",
                    "pid": 999_999_998,
                    "cancel_requested": True,
                },
                job_root=job_root,
            )

            reconcile_pipeline_jobs(job_root=job_root)

            self.assertEqual(
                get_pipeline_job(
                    canceled_job.id,
                    job_root=job_root,
                ).status,
                "canceled",
            )

    def test_cancel_running_job_terminates_worker_process_group(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"
            job = enqueue_pipeline_job(
                run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    "import time; time.sleep(30)",
                ],
                start_new_session=True,
            )
            try:
                update_pipeline_job(
                    job.id,
                    {"status": "running", "pid": process.pid},
                    job_root=job_root,
                )

                cancelling = cancel_pipeline_job(
                    job.id,
                    job_root=job_root,
                )
                process.wait(timeout=3)
                reconcile_pipeline_jobs(job_root=job_root)

                self.assertEqual(cancelling.status, "cancelling")
                self.assertEqual(
                    get_pipeline_job(
                        job.id,
                        job_root=job_root,
                    ).status,
                    "canceled",
                )
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=3)

    def test_scheduler_runs_different_runs_concurrently_and_serializes_same_run(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            first_run = self._create_run(root, "260724_jobs_a_r1")
            second_run = self._create_run(root, "260724_jobs_b_r1")
            job_root = root / "jobs"
            first = enqueue_pipeline_job(
                first_run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            same_run = enqueue_pipeline_job(
                first_run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            other_run = enqueue_pipeline_job(
                second_run,
                stages=("reporting",),
                job_root=job_root,
                start_scheduler=False,
            )
            update_pipeline_job(
                first.id,
                {"queued_at": "2026-07-24T10:00:00-04:00"},
                job_root=job_root,
            )
            update_pipeline_job(
                same_run.id,
                {"queued_at": "2026-07-24T10:01:00-04:00"},
                job_root=job_root,
            )
            update_pipeline_job(
                other_run.id,
                {"queued_at": "2026-07-24T10:02:00-04:00"},
                job_root=job_root,
            )

            fake_processes = [
                type("Process", (), {"pid": 321_001})(),
                type("Process", (), {"pid": 321_002})(),
            ]
            with (
                patch(
                    "functions.main_hub.job_worker.subprocess.Popen",
                    side_effect=fake_processes,
                ),
                patch(
                    "functions.main_hub.job_worker.time.sleep",
                    side_effect=StopIteration,
                ),
                self.assertRaises(StopIteration),
            ):
                run_scheduler(job_root, max_workers=2)

            self.assertEqual(
                get_pipeline_job(first.id, job_root=job_root).status,
                "starting",
            )
            self.assertEqual(
                get_pipeline_job(other_run.id, job_root=job_root).status,
                "starting",
            )
            self.assertEqual(
                get_pipeline_job(same_run.id, job_root=job_root).status,
                "queued",
            )

    def test_long_job_notification_uses_macos_notification(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            job_root = root / "jobs"
            job = enqueue_pipeline_job(
                run,
                stages=("reporting",),
                notify_when_complete=True,
                notification_threshold_seconds=0,
                job_root=job_root,
                start_scheduler=False,
            )
            finished = update_pipeline_job(
                job.id,
                {
                    "status": "succeeded",
                    "duration_seconds": 2.0,
                },
                job_root=job_root,
            )
            fake_result = type("Result", (), {"returncode": 0})()

            with (
                patch(
                    "functions.main_hub.job_worker.sys.platform",
                    "darwin",
                ),
                patch(
                    "functions.main_hub.job_worker.subprocess.run",
                    return_value=fake_result,
                ) as run_mock,
            ):
                sent = _send_completion_notification(
                    finished,
                    "succeeded",
                )

            self.assertTrue(sent)
            self.assertEqual(run_mock.call_args.args[0][0], "osascript")


if __name__ == "__main__":
    unittest.main()
