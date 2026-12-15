import importlib
from datetime import timedelta
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings


def make_sandwich():
    """make a sandwich task"""
    return "<bread>(picles)(lettuce)(onion)(tomato)(tofu)</bread>"


FUNC_NAME = make_sandwich.__name__
FUNC_PATH = f"{make_sandwich.__module__}.{FUNC_NAME}"


class TestTaskScheduler(TestCase):
    def setUp(self):
        super().setUp()

    def test_command_output(self):
        with self.assertRaisesMessage(
            CommandError,
            'Error: the following arguments are required: --id, --path',
        ):
            call_command('task-scheduler')

    def test_schedule_a_task(self):
        out = StringIO()
        call_command(
            'task-scheduler',
            '--id',
            FUNC_NAME,
            '--path',
            FUNC_PATH,
            '--interval',
            '45',
            stdout=out
        )
        self.assertIn(
            f"{FUNC_NAME} scheduled for every 0:45:00 minutes.",
            out.getvalue()
        )
        TaskSchedule = importlib.import_module("pulpcore.app.models").TaskSchedule
        task = TaskSchedule.objects.get(name=FUNC_NAME)
        assert task.dispatch_interval == timedelta(minutes=45)
        assert task.task_name == FUNC_PATH

    def test_schedule_interval_seconds(self):
        call_command(
            'task-scheduler',
            '--id',
            FUNC_NAME,
            '--path',
            FUNC_PATH,
            '--interval-seconds',
            '30',
        )
        TaskSchedule = importlib.import_module("pulpcore.app.models").TaskSchedule
        task = TaskSchedule.objects.get(name=FUNC_NAME)
        assert task.dispatch_interval == timedelta(seconds=30)

    @override_settings(RESOURCE_SYNC_INTERVAL_SECONDS=1800)
    def test_schedule_from_resource_sync_setting(self):
        call_command(
            'task-scheduler',
            '--id',
            FUNC_NAME,
            '--path',
            FUNC_PATH,
        )
        TaskSchedule = importlib.import_module("pulpcore.app.models").TaskSchedule
        task = TaskSchedule.objects.get(name=FUNC_NAME)
        assert task.dispatch_interval == timedelta(seconds=1800)

    def test_interval_and_interval_seconds_conflict(self):
        with self.assertRaisesMessage(
            CommandError, 'Use only one of --interval and --interval-seconds.'
        ):
            call_command(
                'task-scheduler',
                '--id',
                FUNC_NAME,
                '--path',
                FUNC_PATH,
                '--interval',
                '15',
                '--interval-seconds',
                '900',
            )

    def test_reconcile_existing_schedule_preserves_next_dispatch(self):
        TaskSchedule = importlib.import_module("pulpcore.app.models").TaskSchedule
        call_command(
            'task-scheduler',
            '--id',
            FUNC_NAME,
            '--path',
            FUNC_PATH,
            '--interval-seconds',
            '900',
        )
        original = TaskSchedule.objects.get(name=FUNC_NAME)
        next_dispatch = original.next_dispatch

        call_command(
            'task-scheduler',
            '--id',
            FUNC_NAME,
            '--path',
            FUNC_PATH,
            '--interval-seconds',
            '1800',
        )
        updated = TaskSchedule.objects.get(name=FUNC_NAME)
        assert updated.dispatch_interval == timedelta(seconds=1800)
        assert updated.next_dispatch == next_dispatch
