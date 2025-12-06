from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from .events import DomainEvent
from .models import Project, Task


class TaskRepository(ABC):
    """Port for persistence operations related to Tasks."""

    @abstractmethod
    def save(self, task: Task):
        """Creates or updates a task."""
        pass

    @abstractmethod
    def get_by_id(self, task_id: UUID) -> Optional[Task]:
        """Retrieves a single task by ID."""
        pass

    @abstractmethod
    def get_all(
        self,
        completed: Optional[bool] = None,
        overdue: Optional[bool] = None,
        project_id: Optional[UUID] = None,
    ) -> List[Task]:
        """Retrieves and optionally filters tasks."""
        pass

    @abstractmethod
    def delete(self, task_id: UUID):
        """Deletes a task by ID."""
        pass

    @abstractmethod
    def get_tasks_by_project(self, project_id: UUID) -> List[Task]:
        """Retrieves all tasks associated with a specific project."""
        pass


class ProjectRepository(ABC):
    """Port for persistence operations related to Projects."""

    @abstractmethod
    def save(self, project: Project):
        pass

    @abstractmethod
    def get_by_id(self, project_id: UUID) -> Optional[Project]:
        pass

    @abstractmethod
    def get_all(self) -> List[Project]:
        pass

    @abstractmethod
    def delete(self, project_id: UUID):
        pass


class NotificationService(ABC):
    """Port for notifying external systems or logging events."""

    @abstractmethod
    def notify(self, message: str, level: str = "INFO"):
        pass


class EventPublisher(ABC):
    """Port for distributing Domain Events to interested listeners/handlers."""

    @abstractmethod
    def publish(self, event: DomainEvent):
        pass
