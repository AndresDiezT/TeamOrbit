from celery import Celery
from app.core.config import settings

# Initialize Celery application
celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Load task modules from all registered
celery_app.conf.task_routes = {"app.tasks.*": {"queue": "default"}}

# Additional Celery configurations
celery_app.conf.update(
    result_expires=3600,
    broker_connection_retry_on_startup=True,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
)