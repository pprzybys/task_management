from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID


@dataclass
class DomainEvent:
    """Base class for all domain events."""

    occurred_at: datetime = field(default_factory=datetime.now, init=False)


@dataclass
class TaskCompleted(DomainEvent):
    """Fired when a task is successfully marked as completed."""

    task_id: UUID


@dataclass
class TaskReopened(DomainEvent):
    """Fired when a completed task is set back to open."""

    task_id: UUID


@dataclass
class ProjectDeadlineAdjusted(DomainEvent):
    """
    Fired when a project's deadline is updated, specifically when moved
    to an earlier date, triggering task deadline adjustments.
    """

    project_id: UUID
    old_deadline: Optional[datetime]
    new_deadline: Optional[datetime]
