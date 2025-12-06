from datetime import datetime, timedelta
from uuid import UUID, uuid4

from task_manager.domain.models import Project, Task

# ----------------------------------------------------------------------------------
# Layer 1: Domain Model Unit Tests
# ----------------------------------------------------------------------------------


def test_task_creation():
    """Tests basic Task model initialization."""
    task = Task(title="New Task", deadline=datetime.now() + timedelta(days=1))
    assert task.title == "New Task"
    assert task.completed is False
    assert isinstance(task.id, UUID)


def test_project_creation():
    """Tests basic Project model initialization."""
    project = Project(title="New Project", deadline=datetime.now() + timedelta(days=30))
    assert project.title == "New Project"
    assert project.completed is False


def test_task_mark_completed():
    """Tests the domain method for marking a task complete."""
    task = Task(title="Test Completion", deadline=datetime.now())
    task.mark_completed()
    assert task.completed is True


def test_project_can_be_completed_with_no_open_tasks():
    """Tests the domain method for project completion check."""
    project = Project(title="Test Project", deadline=datetime.now())
    # No open tasks are provided, should return True
    assert project.can_be_completed([]) is True


def test_project_cannot_be_completed_with_open_tasks():
    """Tests the domain method for project completion check with open tasks."""
    project = Project(title="Test Project", deadline=datetime.now())
    open_tasks = [Task(title="Open 1", completed=False, deadline=datetime.now())]
    # Should return False if open tasks exist
    assert project.can_be_completed(open_tasks) is False


def test_task_unlink_from_project():
    """Tests removing a project association."""
    project_id = uuid4()
    task = Task(title="Linked Task", project_id=project_id, deadline=datetime.now())
    task.unlink_from_project()
    assert task.project_id is None
