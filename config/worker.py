import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from celery import Celery
from celery.schedules import crontab

app = Celery("retailiq", broker=os.getenv("BROKER", "redis://localhost:6379/0"))
app.conf.update(
    timezone="Asia/Kolkata",
    beat_schedule={
        "daily": dict(task="publish_daily", schedule=crontab(hour=9, minute=0)),
        "overdue": dict(task="escalate", schedule=300.0),
    },
)


@app.task(name="publish_daily")
def daily():
    from retail.services import Client, publish, transaction

    for c in Client.objects.all():
        with transaction.atomic():
            publish(c, "scheduler")


@app.task(name="escalate")
def escalate():
    from retail.services import Case, log, now, transaction

    with transaction.atomic():
        for t in Case.objects.select_for_update().filter(
            due__lt=now(), resolved=None, escalated=False
        ):
            t.escalated = True
            t.save()
            log(t.client, "scheduler", "Resolution overdue", t)
