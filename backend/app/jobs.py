from celery import Celery
from app.config import settings

celery_app = Celery("flowforge", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json", timezone="UTC", enable_utc=True)

@celery_app.task(name="notifications.send")
def send_notification(user_id: int, message: str):
    # Portfolio demo task: persist/deliver through a provider adapter in a later deployment.
    return {"user_id": user_id, "message": message, "status": "queued-for-delivery"}
