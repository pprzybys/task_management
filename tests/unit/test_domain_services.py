from datetime import datetime, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from task_manager.domain.events import ProjectDeadlineAdjusted, TaskCompleted
from task_manager.domain.exceptions import (
    DeadlineConstraintError,
    ProjectNotCompleteError,
)
from task_manager.domain.models import Project, Task
from task_manager.domain.services import TaskProjectService
from task_manager.infrastructure.config import APP_CONFIG
from task_manager.infrastructure.notifications import InMemoryEventPublisher

# Import concrete classes for type hinting the mock specifications
from task_manager.infrastructure.sqlite_repo import (
    SQLAlchemyProjectRepository,
    SQLAlchemyTaskRepository,
)

# ----------------------------------------------------------------------------------
# Layer 3: Service Logic Unit Tests (Mocking Repositories)
# ----------------------------------------------------------------------------------


@pytest.fixture
def mock_repos():
    """Provides mock repository objects and the service."""
    # Use the concrete classes for spec to ensure the mocks have the right methods
    mock_task_repo = MagicMock(spec=SQLAlchemyTaskRepository)
    mock_project_repo = MagicMock(spec=SQLAlchemyProjectRepository)
    mock_publisher = MagicMock(spec=InMemoryEventPublisher)
    service = TaskProjectService(
        mock_task_repo, mock_project_repo, mock_publisher, APP_CONFIG
    )
    return mock_task_repo, mock_project_repo, mock_publisher, service


def test_service_link_task_deadline_constraint(mock_repos):
    """Tests the core business rule: Task deadline must be <= Project deadline."""
    mock_task_repo, mock_project_repo, _, service = mock_repos

    project_id = uuid4()
    task_id = uuid4()

    # Setup mocks for dependencies
    project_deadline = datetime.now() + timedelta(days=10)
    task_deadline = datetime.now() + timedelta(
        days=11
    )  # > Project Deadline (VIOLATION)

    mock_project = Project(id=project_id, title="P1", deadline=project_deadline)
    mock_task = Task(id=task_id, title="T1", deadline=task_deadline)

    mock_task_repo.get_by_id.return_value = mock_task
    mock_project_repo.get_by_id.return_value = mock_project

    # Assert that the service raises the domain exception
    with pytest.raises(DeadlineConstraintError):
        service.link_task_to_project(task_id, project_id)

    # Check that save was NOT called
    mock_task_repo.save.assert_not_called()


def test_service_mark_task_completed_publishes_event(mock_repos):
    """Tests that completing a task publishes the TaskCompleted event."""
    mock_task_repo, _, mock_publisher, service = mock_repos

    task_id = uuid4()
    mock_task = Task(id=task_id, title="T1", deadline=datetime.now())

    mock_task_repo.get_by_id.return_value = mock_task

    service.mark_task_completed(task_id)

    # Assert the task was saved as completed
    assert mock_task.completed is True
    mock_task_repo.save.assert_called_once()

    # Assert the event was published
    mock_publisher.publish.assert_called_once()
    published_event = mock_publisher.publish.call_args[0][0]
    assert isinstance(published_event, TaskCompleted)
    assert published_event.task_id == task_id


def test_service_update_project_deadline_publishes_event(mock_repos):
    """Tests that updating a project deadline triggers the ProjectDeadlineAdjusted event."""
    mock_task_repo, mock_project_repo, mock_publisher, service = mock_repos

    project_id = uuid4()
    old_deadline = datetime.now() + timedelta(days=30)
    new_deadline = datetime.now() + timedelta(days=10)

    mock_project = Project(id=project_id, title="P1", deadline=old_deadline)
    mock_project_repo.get_by_id.return_value = mock_project
    service.update_project(project_id, {"deadline": new_deadline})

    # Assert the project was saved with the new deadline
    assert mock_project.deadline == new_deadline
    mock_project_repo.save.assert_called_once()

    # Assert the event was published
    mock_publisher.publish.assert_called_once()
    published_event = mock_publisher.publish.call_args[0][0]
    assert isinstance(published_event, ProjectDeadlineAdjusted)
    assert published_event.project_id == project_id
    assert published_event.new_deadline == new_deadline


def test_service_project_cannot_be_completed_with_open_tasks(mock_repos):
    """Tests the rule that a project cannot be completed if it has open tasks."""
    mock_task_repo, mock_project_repo, _, service = mock_repos

    project_id = uuid4()
    mock_project = Project(id=project_id, title="P1", deadline=datetime.now())

    # Simulate one open task remaining
    mock_task_repo.get_tasks_by_project.return_value = [
        Task(title="Open", completed=False, deadline=datetime.now())
    ]
    mock_project_repo.get_by_id.return_value = mock_project

    # Attempt to update the project to completed=True
    with pytest.raises(ProjectNotCompleteError):
        service.update_project(project_id, {"completed": True})
