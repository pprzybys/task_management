from datetime import datetime, timedelta
from uuid import uuid4

from task_manager.domain.models import Project, Task
from task_manager.infrastructure.sqlite_repo import (
    SQLAlchemyProjectRepository,
    SQLAlchemyTaskRepository,
)

# ----------------------------------------------------------------------------------
#  Persistence Adapter Integration Tests (SQLAlchemy Repository)
# ----------------------------------------------------------------------------------


def test_task_repo_save_and_retrieve(db_session):
    """Tests creating and fetching a Task using the SQL repository."""
    repo = SQLAlchemyTaskRepository(db_session)
    task_id = uuid4()
    original_task = Task(id=task_id, title="Test Save", deadline=datetime.now())

    repo.save(original_task)
    retrieved_task = repo.get_by_id(task_id)

    assert retrieved_task is not None
    assert retrieved_task.title == "Test Save"


def test_project_repo_save_and_retrieve(db_session):
    """Tests creating and fetching a Project using the SQL repository."""
    repo = SQLAlchemyProjectRepository(db_session)
    project_id = uuid4()
    original_project = Project(
        id=project_id, title="Test Project Save", deadline=datetime.now()
    )

    repo.save(original_project)
    retrieved_project = repo.get_by_id(project_id)

    assert retrieved_project is not None
    assert retrieved_project.title == "Test Project Save"


def test_task_repo_filter_completed_and_overdue(db_session):
    """Tests filtering logic in the Task repository."""
    repo = SQLAlchemyTaskRepository(db_session)
    now = datetime.now()

    # 1. Open and Overdue
    repo.save(Task(title="Overdue Open", deadline=now - timedelta(hours=1)))
    # 2. Completed (not overdue, despite deadline)
    repo.save(
        Task(title="Completed", deadline=now - timedelta(hours=1), completed=True)
    )
    # 3. Open and Not Overdue
    repo.save(Task(title="Current Open", deadline=now + timedelta(hours=1)))

    all_tasks = repo.get_all()
    assert len(all_tasks) == 3

    completed_tasks = repo.get_all(completed=True)
    assert len(completed_tasks) == 1
    assert completed_tasks[0].title == "Completed"

    # Overdue filtering relies on comparing against the current time
    overdue_tasks = repo.get_all(overdue=True)
    assert len(overdue_tasks) == 1
    assert overdue_tasks[0].title == "Overdue Open"

    open_tasks = repo.get_all(completed=False)
    assert len(open_tasks) == 2


def test_task_repo_get_tasks_by_project(db_session):
    """Tests retrieving tasks linked to a specific project."""
    repo = SQLAlchemyTaskRepository(db_session)
    project_id = uuid4()

    repo.save(Task(title="Task 1", project_id=project_id, deadline=datetime.now()))
    repo.save(Task(title="Task 2", project_id=project_id, deadline=datetime.now()))
    repo.save(Task(title="Task 3 (Other)", deadline=datetime.now()))

    project_tasks = repo.get_tasks_by_project(project_id)
    assert len(project_tasks) == 2
    assert all(t.project_id == project_id for t in project_tasks)
