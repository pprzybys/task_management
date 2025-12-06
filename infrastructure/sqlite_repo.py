from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from task_manager.domain.models import Project, Task
from task_manager.domain.ports import ProjectRepository, TaskRepository
from task_manager.infrastructure.database import ProjectORM, TaskORM


# Helper function to convert ORM model to Domain model
def _orm_to_task(orm: TaskORM) -> Task:
    return Task(
        id=UUID(orm.id),
        title=orm.title,
        description=orm.description,
        deadline=orm.deadline,
        completed=orm.completed,
        project_id=UUID(orm.project_id) if orm.project_id else None,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def _orm_to_project(orm: ProjectORM) -> Project:
    return Project(
        id=UUID(orm.id),
        title=orm.title,
        deadline=orm.deadline,
        completed=orm.completed,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


class SQLAlchemyTaskRepository(TaskRepository):
    def __init__(self, db: Session):
        self.db = db

    def save(self, task: Task):
        data = {
            "id": str(task.id),
            "title": task.title,
            "description": task.description,
            "deadline": task.deadline,
            "completed": task.completed,
            "project_id": str(task.project_id) if task.project_id else None,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
        }

        orm_task = self.db.get(TaskORM, str(task.id))

        if orm_task:
            # Update existing
            for key, value in data.items():
                setattr(orm_task, key, value)
        else:
            # Create new
            orm_task = TaskORM(**data)
            self.db.add(orm_task)

        self.db.commit()
        self.db.refresh(orm_task)

    def get_by_id(self, task_id: UUID) -> Optional[Task]:
        orm_task = self.db.get(TaskORM, str(task_id))
        return _orm_to_task(orm_task) if orm_task else None

    def get_all(
        self,
        completed: Optional[bool] = None,
        project_id: Optional[UUID] = None,
        overdue: bool = False,
    ) -> List[Task]:
        """
        Retrieves all tasks, applying optional filters for completion status, overdue status and project_id.
        """
        stmt = select(TaskORM).order_by(TaskORM.created_at)

        if completed is not None:
            stmt = stmt.where(TaskORM.completed == completed)

        if project_id is not None:
            stmt = stmt.where(TaskORM.project_id == str(project_id))

        if overdue:
            # Overdue tasks are those that are NOT completed AND whose deadline has passed.
            stmt = stmt.where(
                TaskORM.completed == False,
                TaskORM.deadline < datetime.now(),
            )

        orm_tasks = self.db.scalars(stmt).all()
        return [_orm_to_task(t) for t in orm_tasks]

    def delete(self, task_id: UUID):
        stmt = delete(TaskORM).where(TaskORM.id == str(task_id))
        self.db.execute(stmt)
        self.db.commit()

    def get_tasks_by_project(self, project_id: UUID) -> List[Task]:
        stmt = select(TaskORM).where(TaskORM.project_id == str(project_id))
        orm_tasks = self.db.scalars(stmt).all()
        return [_orm_to_task(t) for t in orm_tasks]


class SQLAlchemyProjectRepository(ProjectRepository):
    def __init__(self, db: Session):
        self.db = db

    def save(self, project: Project):
        data = {
            "id": str(project.id),
            "title": project.title,
            "deadline": project.deadline,
            "completed": project.completed,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
        }

        orm_project = self.db.get(ProjectORM, str(project.id))

        if orm_project:
            for key, value in data.items():
                setattr(orm_project, key, value)
        else:
            orm_project = ProjectORM(**data)
            self.db.add(orm_project)

        self.db.commit()
        self.db.refresh(orm_project)

    def get_by_id(self, project_id: UUID) -> Optional[Project]:
        orm_project = self.db.get(ProjectORM, str(project_id))
        return _orm_to_project(orm_project) if orm_project else None

    def get_all(self) -> List[Project]:
        stmt = select(ProjectORM).order_by(ProjectORM.created_at)
        orm_projects = self.db.scalars(stmt).all()
        return [_orm_to_project(t) for t in orm_projects]
    
    def delete(self, project_id: UUID):
        stmt = delete(ProjectORM).where(ProjectORM.id == str(project_id))
        self.db.execute(stmt)
        self.db.commit()