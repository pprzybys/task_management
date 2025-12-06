# Task Manager (Hexagonal Architecture)

Project management backend implemented in Python with FastAPI, SQLAlchemy and SQLite.  
Core business logic lives in a framework-agnostic domain layer (Hexagonal / Ports & Adapters). Tests exist at unit, integration and e2e layers.

---

## Features

- Task CRUD: create, read (single/all), update, delete
- Mark tasks completed
- Filtering tasks: completed, overdue, by project
- Project CRUD and listing tasks for a project
- Link / unlink tasks <-> projects (one project per task)
- Domain-enforced deadline constraint: a task's deadline cannot exceed its project's deadline
- Project completion lifecycle rules (configurable auto-complete)
- In-memory event publisher and console notifications for domain events
- API documented with OpenAPI (/docs)

---

## Repository layout (important files)

- task_manager/
  - api/app.py — FastAPI app, routing and DI wiring
  - domain/
    - models.py — Task & Project domain entities and business rules
    - services.py — Application services implementing use-cases
    - events.py, exceptions.py, ports.py — domain events, errors, and interfaces
  - infrastructure/
    - sqlite_repo.py — SQLAlchemy repository adapters
    - database.py — engine, Base, get_db dependency
    - config.py — runtime config (DATABASE_URL, AUTO_COMPLETE_PROJECTS)
    - notifications.py — event publisher / notifiers
  - tests/ — unit, integration and e2e tests
  - docker-compose.yml, Dockerfile

---

## Quickstart (macOS)

1. Clone  project
   - git clone https://github.com/pprzybys/task_management

2. Create virtualenv and install deps
   - python -m venv .venv
   - source .venv/bin/activate
   - pip install -r requirements.txt

3. Configure DB (env var)
   - export DATABASE_URL="sqlite:///./task_manager.db"
   - By default the code expects a file at ./task_manager.db if DATABASE_URL not set.

4. Create DB schema
   - python -c "from task_manager.infrastructure.database import engine, Base; Base.metadata.create_all(bind=engine)"

5. Run the API locally
   - uvicorn task_manager.api.app:app --host 0.0.0.0 --port 8000 --reload
   - Open Swagger UI: http://localhost:8000/docs

---

## Running tests

- Unit + Integration + E2E:
  - pytest -q

---

## Docker / docker-compose

1. Start services
   - docker compose up --build -d

2. Verify containers
   - docker compose ps
   - docker compose logs -f backend

3. Use a host-mounted DB (dev)
   - docker-compose mounts a named volume `task_manager_data` by default. To bind to host folder, modify `docker-compose.yml` volumes to:
     - ./data:/usr/src/app/data
   - Ensure `DATABASE_URL` points to `/usr/src/app/data/task_manager.db` inside the container.

4. Inspect DB file (if bind-mounted)
   - ls -la ./data/task_manager.db
   - sqlite3 ./data/task_manager.db ".tables"

5. Run tests inside container (optional)
   - docker compose exec backend pytest -q

---

## API Endpoints (summary)

- Tasks
  - GET /tasks
  - GET /tasks/{id}
  - POST /tasks
  - PUT /tasks/{id}
  - DELETE /tasks/{id}
  - PATCH /tasks/{id}/complete
- Projects
  - GET /projects
  - GET /projects/{id}
  - POST /projects
  - PUT /projects/{id}
  - DELETE /projects/{id}
  - POST /projects/{project_id}/tasks/{task_id}/link
  - DELETE /projects/{project_id}/tasks/{task_id}/unlink
  - GET /projects/{id}/tasks

Explore full schemas at /docs (OpenAPI UI).

---

## Notable implementation details

- Domain first: deadline constraint is enforced inside Task/Project domain model. Services publish events (e.g., ProjectDeadlineAdjusted) when changes need cascading handling.
- AUTO_COMPLETE_PROJECTS is configurable via APP_CONFIG in infrastructure/config.py.
- FastAPI app uses a lifespan handler instead of deprecated @app.on_event startup/shutdown for robust TestClient behavior.
