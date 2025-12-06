from datetime import datetime, timedelta
from typing import List
from uuid import UUID

from .events import DomainEvent, ProjectDeadlineAdjusted, TaskCompleted
from .exceptions import (
    DeadlineConstraintError,
    ProjectNotCompleteError,
    ProjectNotFoundError,
    TaskNotFoundError,
)
from .models import Project, Task
from .ports import (
    EventPublisher,
    NotificationService,
    ProjectRepository,
    TaskRepository,
)


class TaskProjectService:
    def __init__(
        self,
        task_repo: TaskRepository,
        project_repo: ProjectRepository,
        publisher: EventPublisher,
        config: dict,
    ):
        self.task_repo = task_repo
        self.project_repo = project_repo
        self.publisher = publisher
        self.config = config

    def create_task(self, task: Task) -> Task:
        """Creates a new Task, ensuring it respects the project's deadline if linked."""
        if task.project_id:
            project = self.project_repo.get_by_id(task.project_id)
            if not project:
                raise ProjectNotFoundError(
                    f"Project with ID {task.project_id} not found."
                )

            # Pass context before the task is validated/saved
            task.set_project_deadline_context(project.deadline)

        self.task_repo.save(task)
        task.clear_project_deadline_context()
        return task

    def get_task(self, task_id: UUID) -> Task:
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")
        return task

    def get_all_tasks(
        self, completed: bool | None = None, overdue: bool | None = None
    ) -> List[Task]:
        """Retrieves a list of tasks with optional filtering."""
        return self.task_repo.get_all(completed=completed, overdue=overdue)

    def update_task(self, task_id: UUID, updates: dict) -> Task:
        """Applies updates to a Task using generic assignment and property setters."""
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")

        project = None
        if task.project_id:
            project = self.project_repo.get_by_id(task.project_id)
            if project:
                # Set the project deadline constraint context on the task
                task.set_project_deadline_context(project.deadline)

        # Apply all updates generically. This relies on property setters in the Task model.
        for key, value in updates.items():
            if hasattr(task, key) and key not in ["id", "created_at", "updated_at"]:
                try:
                    setattr(task, key, value)
                except DeadlineConstraintError as e:
                    # Clear context before raising
                    task.clear_project_deadline_context()
                    raise e

        # Clean up context after update
        task.clear_project_deadline_context()

        self.task_repo.save(task)

        if "completed" in updates and task.project_id:
            self._check_project_completion(task.project_id)

        return task

    def mark_task_completed(self, task_id: UUID) -> Task:
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")

        if not task.completed:
            task.completed = True
            self.task_repo.save(task)
            self.publisher.publish(TaskCompleted(task_id=task.id))

            if task.project_id:
                self._check_project_completion(task.project_id)

        return task

    def delete_task(self, task_id: UUID):
        """Deletes a Task by ID."""
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")

        self.task_repo.delete(task_id)

        if task.project_id:
            self._check_project_completion(task.project_id)

    def _check_project_completion(self, project_id: UUID):
        """
        Handles the automatic project completion/re-opening logic.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            return

        tasks = self.task_repo.get_tasks_by_project(project_id)
        all_completed = all(t.completed for t in tasks)

        if all_completed and not project.completed:
            # Dynamic Constraint: Project marked complete if all tasks are complete
            if self.config.get("AUTO_COMPLETE_PROJECTS", False):
                project.completed = True
                self.project_repo.save(project)
        elif not all_completed and project.completed:
            # Re-opening any completed task in a completed project sets it back to open
            project.completed = False
            self.project_repo.save(project)

    # --- Project Methods ---

    def create_project(self, project: Project) -> Project:
        self.project_repo.save(project)
        return project

    def update_project(self, project_id: UUID, updates: dict) -> Project:
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project with ID {project_id} not found.")

        old_deadline = project.deadline

        # Check intent to mark completed BEFORE applying changes.
        intended_completed = updates.get("completed", None)
        if intended_completed is True:
            tasks = self.task_repo.get_tasks_by_project(project_id)
            if not all(t.completed for t in tasks):
                raise ProjectNotCompleteError(
                    f"Cannot mark Project {project_id} as complete. Not all tasks are completed."
                )

        # Apply updates generically.
        for key, value in updates.items():
            if hasattr(project, key) and key not in ["id", "created_at", "updated_at"]:
                setattr(project, key, value)

        # If the deadline was decreased, publish event
        new_deadline = project.deadline
        if new_deadline and old_deadline and new_deadline < old_deadline:
            self.publisher.publish(
                ProjectDeadlineAdjusted(
                    project_id=project.id,
                    new_deadline=project.deadline,
                    old_deadline=old_deadline,
                )
            )

        self.project_repo.save(project)
        return project

    def link_task_to_project(self, task_id: UUID, project_id: UUID) -> Task:
        task = self.task_repo.get_by_id(task_id)
        project = self.project_repo.get_by_id(project_id)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found.")
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found.")

        # Pass context, then link (link calls the project_id setter property)
        task.set_project_deadline_context(project.deadline)

        # This will internally re-validate the current task deadline against the new project deadline
        try:
            task.deadline = task.deadline  # Trigger deadline setter for validation
        except DeadlineConstraintError as e:
            task.clear_project_deadline_context()
            raise e

        task.link_to_project(project_id)

        task.clear_project_deadline_context()
        self.task_repo.save(task)
        return task

    def unlink_task_from_project(self, task_id: UUID, project_id: UUID) -> Task:
        task = self.task_repo.get_by_id(task_id)
        project = self.project_repo.get_by_id(project_id)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found.")
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found.")

        task.unlink_from_project()
        self.task_repo.save(task)
        return task

    def get_project(self, project_id: UUID) -> Project:
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project with ID {project_id} not found.")
        return project

    def get_all_projects(self) -> List[Project]:
        return self.project_repo.get_all()

    def delete_project(self, project_id: UUID):
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project with ID {project_id} not found.")

        self.project_repo.delete(project_id)


class DomainEventHandler:
    """Reacts to Domain Events."""

    def __init__(
        self,
        task_repo: TaskRepository,
        publisher: EventPublisher,
        notification_service: NotificationService,
    ):
        self.task_repo = task_repo
        self.publisher = publisher
        self.notification_service = notification_service

    def handle(self, event: DomainEvent):
        if isinstance(event, TaskCompleted):
            self.notification_service.notify(
                f"Task {event.task_id} marked as completed.", level="SUCCESS"
            )

        elif isinstance(event, ProjectDeadlineAdjusted):
            self._handle_project_deadline_adjusted(event)

    def _handle_project_deadline_adjusted(self, event: ProjectDeadlineAdjusted):
        """Intelligently handles earlier project deadlines."""

        # Retrieve all tasks associated with the project
        tasks = self.task_repo.get_tasks_by_project(event.project_id)

        for task in tasks:
            # If the task deadline is now after the new project deadline, adjust it down.
            if task.deadline > event.new_deadline:
                # Set the project context to allow the setter to validate and apply the new deadline
                # (although here we just need to ensure the setter is called to update updated_at)
                task.set_project_deadline_context(event.new_deadline)

                # Automatically adjust task deadline to the new, earlier project deadline
                task.deadline = event.new_deadline  # Calls the @deadline.setter
                self.task_repo.save(task)

                task.clear_project_deadline_context()

                self.notification_service.notify(
                    f"INFO: Task '{task.title}' deadline automatically adjusted to {event.new_deadline} "
                    f"due to project {event.project_id} deadline change.",
                    level="WARNING",
                )

    def check_and_notify_approaching_deadlines(self):
        """Checks for tasks approaching deadline within 24 hours."""
        now = datetime.now()
        in_24_hours = now + timedelta(hours=24)

        tasks = self.task_repo.get_all(completed=False)

        for task in tasks:
            if now < task.deadline < in_24_hours:
                self.notification_service.notify(
                    f"WARNING: Task '{task.title}' ({task.id}) is approaching its deadline on {task.deadline}.",
                    level="WARNING",
                )
