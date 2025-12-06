from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from task_manager.domain.exceptions import DeadlineConstraintError


class Task:
    """Core Domain Entity for a Task."""

    def __init__(
        self,
        title: str,
        description: Optional[str] = None,
        deadline: datetime = None,
        id: UUID = None,
        created_at: datetime = None,
        updated_at: datetime = None,
        completed: bool = False,
        project_id: Optional[UUID] = None,
    ):
        self._id = id or uuid4()
        self._created_at = created_at or datetime.now()
        self._updated_at = updated_at or self._created_at
        self._title = title
        self._description = description
        self._deadline = deadline
        self._completed = completed
        self._project_id = project_id

        # Internal context field for project deadline constraint (set by Service Layer)
        self._project_deadline_context: Optional[datetime] = None

    # --- Utility Methods for Context (Used by Service Layer to enforce constraints) ---

    def set_project_deadline_context(self, project_deadline: datetime):
        """
        Used by Service Layer to pass project deadline for constraint checks
        during updates.
        """
        self._project_deadline_context = project_deadline

    def clear_project_deadline_context(self):
        """Clears temporary context after update operation is complete."""
        self._project_deadline_context = None

    def link_to_project(self, project_id: UUID):
        """Directly links the task to a project."""
        self.project_id = project_id 
        self._updated_at = datetime.now()

    def unlink_from_project(self):
        """Removes the project link."""
        self.project_id = None
        self._updated_at = datetime.now()

    def mark_completed(self):
        """Convenience method used by tests to mark task complete."""
        self.completed = True
        self._updated_at = datetime.now()

    # --- Properties (Read-Only access for public attributes) ---

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    # --- Project ID Property ---
    @property
    def project_id(self) -> Optional[UUID]:
        return self._project_id

    @project_id.setter
    def project_id(self, new_project_id: Optional[UUID]):
        self._project_id = new_project_id
        self._updated_at = datetime.now()

    # --- Title Property ---
    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, new_title: str):
        self._title = new_title
        self._updated_at = datetime.now()

    # --- Description Property (Read/Write) ---
    @property
    def description(self) -> Optional[str]:
        return self._description

    @description.setter
    def description(self, new_description: Optional[str]):
        self._description = new_description
        self._updated_at = datetime.now()

    # --- Deadline Property (The Fix is here!) ---

    @property
    def deadline(self) -> datetime:
        return self._deadline

    @deadline.setter
    def deadline(self, new_deadline: datetime):
        """
        Allows setting the deadline and includes validation, using contextual
        project deadline if available.
        """
        # Constraint 1: Cannot set a deadline in the past for an incomplete task
        if new_deadline < datetime.now() and not self._completed:
            raise DeadlineConstraintError(
                "Cannot set a deadline in the past for an incomplete task."
            )

        # Constraint 2: Must respect project deadline if context is provided
        if (
            self._project_deadline_context
            and new_deadline > self._project_deadline_context
        ):
            raise DeadlineConstraintError(
                f"Task deadline {new_deadline} cannot be later than project deadline {self._project_deadline_context}."
            )

        self._deadline = new_deadline
        self._updated_at = datetime.now()

    # --- Completed Property ---

    @property
    def completed(self) -> bool:
        return self._completed

    @completed.setter
    def completed(self, is_completed: bool):
        """Allows setting the completion status."""
        self._completed = is_completed
        self._updated_at = datetime.now()

    # --- Serialization ---

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "deadline": self.deadline,
            "completed": self.completed,
            "project_id": self.project_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


# --- Project Entity ---


class Project:
    """Core Domain Entity for a Project."""

    def __init__(
        self,
        title: str,
        id: UUID = None,
        created_at: datetime = None,
        updated_at: datetime = None,
        deadline: datetime = None,
        completed: bool = False,
    ):
        self._id = id or uuid4()
        self._created_at = created_at or datetime.now()
        self._updated_at = updated_at or self._created_at
        self._title = title
        self._deadline = deadline
        self._completed = completed

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, new_title: str):
        self._title = new_title
        self._updated_at = datetime.now()

    # --- Deadline Property ---
    @property
    def deadline(self) -> datetime:
        return self._deadline

    @deadline.setter
    def deadline(self, new_deadline: datetime):
        self._deadline = new_deadline
        self._updated_at = datetime.now()

    @property
    def completed(self) -> bool:
        return self._completed

    @completed.setter
    def completed(self, is_completed: bool):
        self._completed = is_completed
        self._updated_at = datetime.now()

    # --- Serialization ---

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "deadline": self.deadline,
            "completed": self.completed,
            "created_at": self._created_at,
            "updated_at": self._updated_at,
        }

    def can_be_completed(self, tasks: List[Task]) -> bool:
        """Return True if project can be marked completed (i.e., no open tasks)."""
        return all(t.completed for t in tasks)
