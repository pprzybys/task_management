from datetime import datetime, timedelta

# ----------------------------------------------------------------------------------
# Test Cases
# ----------------------------------------------------------------------------------


def iso(dt: datetime) -> str:
    """
    Helper to convert datetime to ISO format string.
    Ensure to drop microseconds for DB stability.
    """
    # Normalize to UTC-aware
    if dt is None:
        return None
    # Zero microseconds for consistent DB comparisons
    return dt.replace(microsecond=0).isoformat()


def test_client_and_db_are_setup_correctly(client):
    # Simply ensures the client can make a request without crashing the setup
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_api_create_read_update_delete_project(client):
    """E2E test for POST, GET, PUT, DELETE /projects endpoint."""

    # 1. POST /projects
    # Create the datetime once and zero out microseconds for reliable comparison later
    initial_deadline = (datetime.now() + timedelta(days=10)).replace(microsecond=0)

    create_resp = client.post(
        "/projects",
        json={"title": "Test Project", "deadline": iso(initial_deadline)},
    )
    assert create_resp.status_code == 201
    project_data = create_resp.json()
    project_id = project_data["id"]

    assert project_data["title"] == "Test Project"

    # Compare with the microsecond-free datetime object
    assert datetime.fromisoformat(project_data["deadline"]) == initial_deadline

    # 2. GET /projects/{id}
    get_resp = client.get(f"/projects/{project_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == project_id
    assert get_resp.json()["title"] == "Test Project"

    # 3. PUT /projects/{id}
    updated_deadline = (initial_deadline + timedelta(days=5)).replace(microsecond=0)
    update_resp = client.put(
        f"/projects/{project_id}",
        json={"title": "Updated Project", "deadline": iso(updated_deadline)},
    )
    assert update_resp.status_code == 200
    updated_data = update_resp.json()
    assert updated_data["title"] == "Updated Project"

    # Compare with the microsecond-free datetime object
    assert datetime.fromisoformat(updated_data["deadline"]) == updated_deadline

    # 4. DELETE /projects/{id}
    delete_resp = client.delete(f"/projects/{project_id}")
    assert delete_resp.status_code == 204

    # 5. Verify deletion
    verify_resp = client.get(f"/projects/{project_id}")
    assert verify_resp.status_code == 404


def test_api_create_read_update_delete_task(client):
    """E2E test for POST, GET, PUT, DELETE /tasks endpoint."""

    # 1. POST /tasks
    initial_deadline = (datetime.now() + timedelta(days=7)).replace(microsecond=0)
    create_resp = client.post(
        "/tasks", json={"title": "Test Task", "deadline": iso(initial_deadline)}
    )
    assert create_resp.status_code == 201
    task_data = create_resp.json()
    task_id = task_data["id"]
    assert task_data["title"] == "Test Task"

    # Compare with the microsecond-free datetime object
    assert datetime.fromisoformat(task_data["deadline"]) == initial_deadline

    # 2. GET /tasks/{id}
    get_resp = client.get(f"/tasks/{task_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == task_id

    # 3. PUT /tasks/{id}
    updated_deadline = (initial_deadline + timedelta(days=2)).replace(microsecond=0)
    update_resp = client.put(
        f"/tasks/{task_id}",
        json={
            "title": "Updated Task",
            "description": "New Description",
            "deadline": iso(updated_deadline),
        },
    )
    assert update_resp.status_code == 200
    updated_data = update_resp.json()
    assert updated_data["title"] == "Updated Task"
    assert updated_data["description"] == "New Description"

    # 4. DELETE /tasks/{id}
    delete_resp = client.delete(f"/tasks/{task_id}")
    assert delete_resp.status_code == 204

    # 5. Verify deletion
    verify_resp = client.get(f"/tasks/{task_id}")
    assert verify_resp.status_code == 404


def test_api_link_and_get_tasks_by_project(client):
    """E2E test for POST /projects/{project_id}/tasks/{task_id}/link and GET /projects/{project_id}/tasks endpoints."""

    # 1. Create Project
    project_deadline = (datetime.now() + timedelta(days=30)).replace(microsecond=0)
    project_resp = client.post(
        "/projects",
        json={
            "title": "Tasks Project",
            "deadline": iso(project_deadline),
        },
    )
    project_id = project_resp.json()["id"]

    # 2. Create Task A (within project deadline)
    task_a_deadline = (datetime.now() + timedelta(days=10)).replace(microsecond=0)
    task_a_resp = client.post(
        "/tasks",
        json={
            "title": "Linked Task A",
            "deadline": iso(task_a_deadline),
        },
    )
    task_a_id = task_a_resp.json()["id"]

    # 3. Create Task B (within project deadline)
    task_b_deadline = (datetime.now() + timedelta(days=5)).replace(microsecond=0)
    task_b_resp = client.post(
        "/tasks",
        json={
            "title": "Linked Task B",
            "deadline": iso(task_b_deadline),
        },
    )
    task_b_id = task_b_resp.json()["id"]

    # 4. Link tasks to project - FIX URL construction
    link_a_resp = client.post(f"/projects/{project_id}/tasks/{task_a_id}/link")
    assert link_a_resp.status_code == 200

    link_b_resp = client.post(f"/projects/{project_id}/tasks/{task_b_id}/link")
    assert link_b_resp.status_code == 200

    # 5. GET /projects/{id}/tasks
    tasks_resp = client.get(f"/projects/{project_id}/tasks")
    assert tasks_resp.status_code == 200
    project_tasks = tasks_resp.json()

    assert len(project_tasks) == 2
    assert {t["title"] for t in project_tasks} == {"Linked Task A", "Linked Task B"}


def test_api_unlink_task(client):
    """E2E test for DELETE /projects/{project_id}/tasks/{task_id}/unlink endpoint."""

    # 1. Create Project
    project_deadline = (datetime.now() + timedelta(days=20)).replace(microsecond=0)
    project_resp = client.post(
        "/projects",
        json={
            "title": "Unlink Project",
            "deadline": iso(project_deadline),
        },
    )
    project_id = project_resp.json()["id"]

    # 2. Create Task and Link
    task_deadline = (datetime.now() + timedelta(days=5)).replace(microsecond=0)
    task_resp = client.post(
        "/tasks",
        json={
            "title": "To Unlink",
            "deadline": iso(task_deadline),
        },
    )
    task_id = task_resp.json()["id"]

    # Link the task - FIX URL construction (removed 'f/')
    client.post(f"/projects/{project_id}/tasks/{task_id}/link")

    # Verify it is linked
    linked_task = client.get(f"/tasks/{task_id}").json()
    assert linked_task["project_id"] == project_id  # This assertion will now pass

    # 3. Unlink the task - FIX URL construction
    unlink_resp = client.delete(f"/projects/{project_id}/tasks/{task_id}/unlink")
    assert unlink_resp.status_code == 200

    # 4. Verify it is unlinked
    unlinked_task = client.get(f"/tasks/{task_id}").json()
    assert unlinked_task["project_id"] is None  # This assertion will now pass
