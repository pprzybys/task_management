from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.orm import Session

from task_manager.api.schemas import (
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from task_manager.domain.exceptions import (
    DeadlineConstraintError,
    ProjectNotCompleteError,
    ProjectNotFoundError,
    TaskNotFoundError,
)
from task_manager.domain.models import Project, Task
from task_manager.domain.services import DomainEventHandler, TaskProjectService
from task_manager.infrastructure import database
from task_manager.infrastructure.config import APP_CONFIG
from task_manager.infrastructure.database import get_db
from task_manager.infrastructure.notifications import (
    ConsoleNotificationService,
    InMemoryEventPublisher,
)
from task_manager.infrastructure.sqlite_repo import (
    SQLAlchemyProjectRepository,
    SQLAlchemyTaskRepository,
)

# ----------------------------------------------------------------------
# 1. Dependency Injection / Wiring (Ports & Adapters)
# ----------------------------------------------------------------------

# Global components
notification_service = ConsoleNotificationService()


# Repositories (Adapters for Persistence Ports) - use session dependency
def get_task_repo(db: Session = Depends(get_db)) -> SQLAlchemyTaskRepository:
    return SQLAlchemyTaskRepository(db)


def get_project_repo(db: Session = Depends(get_db)) -> SQLAlchemyProjectRepository:
    return SQLAlchemyProjectRepository(db)


# Event Handler (Adapter for Notification/Reaction Port)
event_handler = DomainEventHandler(None, None, notification_service)
event_publisher = InMemoryEventPublisher(event_handler)


# Domain Service (The core Hexagon/Business Logic)
def get_task_service(
    task_repo: SQLAlchemyTaskRepository = Depends(get_task_repo),
    project_repo: SQLAlchemyProjectRepository = Depends(get_project_repo),
) -> TaskProjectService:
    # Ensure the handler has the correct repos for reaction logic
    event_handler.task_repo = task_repo
    event_handler.publisher = event_publisher

    return TaskProjectService(task_repo, project_repo, event_publisher, APP_CONFIG)


# ----------------------------------------------------------------------
# 2. FastAPI Application Setup
# ----------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Create tables on startup and shutdown DB cleanly on exit."""
    # startup
    database.create_tables()
    try:
        yield
    finally:
        # shutdown
        database.shutdown_db()


app = FastAPI(
    title="Hexagonal Task Manager",
    description="A task management tool.",
    version="1.0.0",
    lifespan=lifespan,
)

# ----------------------------------------------------------------------
# 3. API Endpoints (Controllers/Adapters)
# ----------------------------------------------------------------------

# --- A. Task Management ---


@app.get("/tasks", response_model=List[TaskOut], tags=["Tasks"])
def get_all_tasks(service: TaskProjectService = Depends(get_task_service)):
    """Retrieve a list of all tasks."""
    return service.task_repo.get_all()


@app.get("/tasks/{id}", response_model=TaskOut, tags=["Tasks"])
def get_task_by_id(id: UUID, service: TaskProjectService = Depends(get_task_service)):
    """Retrieve a single task by ID."""
    task = service.task_repo.get_by_id(id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return task


@app.post(
    "/tasks",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Tasks"],
)
def create_task(
    task_in: TaskCreate, service: TaskProjectService = Depends(get_task_service)
):
    """Create a new task."""
    try:
        new_task = Task(**task_in.model_dump(exclude_unset=True))
        created_task = service.create_task(new_task)
        return created_task
    except DeadlineConstraintError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@app.put("/tasks/{id}", response_model=TaskOut, tags=["Tasks"])
def update_task(
    id: UUID,
    task_update: TaskUpdate,
    service: TaskProjectService = Depends(get_task_service),
):
    """Update an existing task."""
    try:
        updates = task_update.model_dump(exclude_unset=True)
        updated_task = service.update_task(id, updates)
        return updated_task
    except (TaskNotFoundError, ProjectNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DeadlineConstraintError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.delete("/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Tasks"])
def delete_task(id: UUID, service: TaskProjectService = Depends(get_task_service)):
    """Delete a task."""
    task = service.task_repo.get_by_id(id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    service.task_repo.delete(id)


@app.patch("/tasks/{id}/complete", response_model=TaskOut, tags=["Tasks"])
def mark_task_as_completed(
    id: UUID, service: TaskProjectService = Depends(get_task_service)
):
    """Mark a task as completed."""
    try:
        completed_task = service.mark_task_completed(id)
        return completed_task
    except TaskNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@app.get("/tasks/filter", response_model=List[TaskOut], tags=["Tasks"])
def filter_tasks(
    completed: Optional[bool] = None,
    overdue: Optional[bool] = None,
    project_id: Optional[UUID] = None,
    service: TaskProjectService = Depends(get_task_service),
):
    """Filter tasks by completion status, overdue status, or project."""
    tasks = service.task_repo.get_all(
        completed=completed, overdue=overdue, project_id=project_id
    )
    return tasks


# --- B. Project Management ---


@app.get("/projects", response_model=List[ProjectOut], tags=["Projects"])
def get_all_projects(service: TaskProjectService = Depends(get_task_service)):
    """Retrieve a list of all projects."""
    return service.project_repo.get_all()


@app.get("/projects/{id}", response_model=ProjectOut, tags=["Projects"])
def get_project_by_id(
    id: UUID, service: TaskProjectService = Depends(get_task_service)
):
    """Retrieve a single project by ID."""
    project = service.project_repo.get_by_id(id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return project


@app.post(
    "/projects",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Projects"],
)
def create_project(
    project_in: ProjectCreate, service: TaskProjectService = Depends(get_task_service)
):
    """Create a new project."""
    new_project = Project(**project_in.model_dump())
    created_project = service.create_project(new_project)
    return created_project


@app.put("/projects/{id}", response_model=ProjectOut, tags=["Projects"])
def update_project(
    id: UUID,
    project_update: ProjectUpdate,
    service: TaskProjectService = Depends(get_task_service),
):
    """Update an existing project (handles deadline change events)."""
    try:
        updates = project_update.model_dump(exclude_unset=True)
        updated_project = service.update_project(id, updates)
        return updated_project
    except ProjectNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ProjectNotCompleteError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.delete("/projects/{id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Projects"])
def delete_project(id: UUID, service: TaskProjectService = Depends(get_task_service)):
    """Delete a project."""
    project = service.project_repo.get_by_id(id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    service.project_repo.delete(id)


@app.get("/projects/{id}/tasks", response_model=List[TaskOut], tags=["Projects"])
def get_tasks_by_project(
    id: UUID, service: TaskProjectService = Depends(get_task_service)
):
    """Retrieve all tasks associated with a specific project."""
    if not service.project_repo.get_by_id(id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    tasks = service.task_repo.get_tasks_by_project(id)
    return tasks


# --- C. Task-Project Association ---


@app.post(
    "/projects/{project_id}/tasks/{task_id}/link",
    response_model=TaskOut,
    tags=["Task-Project Association"],
)
def link_task_to_project(
    task_id: UUID,
    project_id: UUID,
    service: TaskProjectService = Depends(get_task_service),
):
    """Link a task to an existing project, enforcing the deadline constraint."""
    try:
        task = service.link_task_to_project(task_id, project_id)
        return task
    except (TaskNotFoundError, ProjectNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DeadlineConstraintError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.delete(
    "/projects/{project_id}/tasks/{task_id}/unlink",
    response_model=TaskOut,
    tags=["Task-Project Association"],
)
def unlink_task_from_project(
    task_id: UUID,
    project_id: UUID,
    service: TaskProjectService = Depends(get_task_service),
):
    """Unlink a task from its associated project."""
    try:
        task = service.task_repo.get_by_id(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found.",
            )

        if task.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Task {task_id} is not linked to project {project_id}.",
            )

        task.unlink_from_project()
        service.task_repo.save(task)
        return task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )
