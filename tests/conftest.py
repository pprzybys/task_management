import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from task_manager.api.app import app
from task_manager.infrastructure.database import Base, get_db

# Use a separate, in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite:///:memory:"

# Create a test engine and session
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """Fixture to create a fresh DB structure and session for each test."""
    # Create the tables in the in-memory database
    Base.metadata.create_all(bind=test_engine)

    # Get a new session
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        # Drop all tables after the test runs
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    TestClient that forces the application to use the in-memory db_session
    by overriding the get_db dependency for the duration of the test.
    """

    def _get_test_db():
        try:
            yield db_session
        finally:
            pass

    # install override
    app.dependency_overrides[get_db] = _get_test_db

    with TestClient(app) as c:
        yield c

    # remove override to avoid leaking between tests
    app.dependency_overrides.pop(get_db, None)
