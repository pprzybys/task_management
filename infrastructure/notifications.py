import logging

from task_manager.domain.events import DomainEvent
from task_manager.domain.ports import NotificationService

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class ConsoleNotificationService(NotificationService):
    def notify(self, message: str, level: str = "INFO"):
        if level == "SUCCESS":
            logging.info(f"🟢 NOTIFICATION: {message}")
        elif level == "WARNING":
            logging.warning(f"⚠️ NOTIFICATION: {message}")
        else:
            logging.info(f"🔵 NOTIFICATION: {message}")


class InMemoryEventPublisher:
    """Simple in-memory publisher that immediately calls handlers."""

    def __init__(self, handler):
        self.handler = handler

    def publish(self, event: DomainEvent):
        # In a real app, this would push to a queue (e.g., Redis, Kafka)
        self.handler.handle(event)
