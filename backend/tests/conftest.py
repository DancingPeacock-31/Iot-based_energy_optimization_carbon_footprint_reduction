import sys
from pathlib import Path

# Ensure the backend directory is importable when pytest loads this file.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import settings


def create_test_engine():
    configured_url = make_url(settings.DATABASE_URL)

    if configured_url.database != "iot_energy_db":
        raise RuntimeError(
            "Unexpected application database configuration. "
            "Expected iot_energy_db."
        )

    test_url = configured_url.set(database="iot_energy_test")

    if test_url.database != "iot_energy_test":
        raise RuntimeError("Refusing to use a non-test database.")

    engine = create_engine(test_url, pool_pre_ping=True)

    # Verify the actual connection target before allowing tests to proceed.
    try:
        with engine.connect() as connection:
            actual_database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if actual_database != "iot_energy_test":
                raise RuntimeError(
                    f"Refusing to run tests against {actual_database!r}."
                )
    except Exception:
        engine.dispose()
        raise

    return engine


@pytest.fixture
def test_engine():
    engine = create_test_engine()
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(test_engine):
    from app.core.database import get_db
    from app.main import app

    original_overrides = app.dependency_overrides.copy()

    # One outer transaction spans the entire test, including multiple
    # HTTP requests. Each request gets a session using a savepoint.
    with test_engine.connect() as connection:
        outer_transaction = connection.begin()

        def override_get_db():
            session = Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
            )
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_get_db

        try:
            with TestClient(app) as test_client:
                yield test_client
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(original_overrides)

            if outer_transaction.is_active:
                outer_transaction.rollback()
