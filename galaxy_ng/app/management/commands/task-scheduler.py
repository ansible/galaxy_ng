import importlib
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now


class Command(BaseCommand):
    """Schedules a task for execution using Pulp Tasking System."""

    def add_arguments(self, parser):
        parser.add_argument(
            '--id',
            required=True,
            type=str,
            help="Unique str identifier for scheduled task e.g: make_sandwich"
        )
        parser.add_argument(
            '--path',
            required=True,
            help="Importable path for the callable e.g: galaxy_ng.app.foo.bar"
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=None,
            help="Interval in minutes"
        )
        parser.add_argument(
            '--interval-seconds',
            type=int,
            default=None,
            help=(
                "Interval in seconds. If neither interval flag is set, "
                "uses RESOURCE_SYNC_INTERVAL_SECONDS (default 900)."
            ),
        )
        parser.add_argument(
            '--force',
            action="store_true",
            default=False,
            help="Override existing scheduled task with the same identifier"
        )

    def handle(self, *args, **options):
        # bypass pulp bad import check because the model is not exposed on plugins path
        TaskSchedule = importlib.import_module("pulpcore.app.models").TaskSchedule
        identifier = options["id"]
        function_path = options["path"]
        dispatch_interval = self._dispatch_interval(options)
        next_dispatch = now() + dispatch_interval

        existing = TaskSchedule.objects.filter(name=identifier).first()
        if existing is not None:
            if options["force"]:
                existing.delete()
            else:
                # Reconcile interval in place; keep next_dispatch so startup
                # does not delay the next run when only the setting changed.
                existing.task_name = function_path
                existing.dispatch_interval = dispatch_interval
                existing.save(
                    update_fields=["task_name", "dispatch_interval"]
                )
                self.stdout.write(
                    f"{existing.name} updated to every {dispatch_interval}. "
                    f"next execution on: {existing.next_dispatch}"
                )
                return

        task = TaskSchedule(
            name=identifier,
            task_name=function_path,
            dispatch_interval=dispatch_interval,
            next_dispatch=next_dispatch
        )
        task.save()
        self.stdout.write(
            f"{task.name} scheduled for every {dispatch_interval} minutes. "
            f"next execution on: {next_dispatch}"
        )

    def _dispatch_interval(self, options):
        if options["interval"] is not None and options["interval_seconds"] is not None:
            raise CommandError("Use only one of --interval and --interval-seconds.")
        if options["interval_seconds"] is not None:
            return timedelta(seconds=options["interval_seconds"])
        if options["interval"] is not None:
            return timedelta(minutes=options["interval"])
        # DAB setting; keep 900 when older DAB lacks it.
        seconds = getattr(settings, "RESOURCE_SYNC_INTERVAL_SECONDS", 900)
        return timedelta(seconds=seconds)
