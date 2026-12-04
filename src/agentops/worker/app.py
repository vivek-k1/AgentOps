from celery import Celery
from celery.schedules import crontab

from agentops.core.config import settings

celery_app = Celery("agentops", broker=settings.celery_broker_url, backend=settings.celery_result_backend)
celery_app.conf.task_acks_late = True
celery_app.conf.worker_prefetch_multiplier = 1
celery_app.conf.task_serializer = "json"
celery_app.conf.accept_content = ["json"]
celery_app.conf.timezone = "UTC"
celery_app.conf.beat_schedule = {
    "housekeeping": {
        "task": "agentops.worker.tasks.housekeeping",
        "schedule": crontab(minute="*"),
    }
}

# alias used by Dockerfile
app = celery_app
