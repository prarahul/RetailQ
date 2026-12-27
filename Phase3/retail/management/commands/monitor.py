import time, traceback
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from config.worker import daily, escalate


class Command(BaseCommand):
    def handle(self, *args, **options):
        while True:
            for task in (escalate, daily):
                try:
                    close_old_connections()
                    task.run()
                except Exception:
                    traceback.print_exc()
            time.sleep(60)
