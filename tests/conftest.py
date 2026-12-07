import os
import tempfile
from pathlib import Path

# This must be set before app/backend/config.py or app/backend/database.py are imported.
_TEST_DB_DIR = tempfile.TemporaryDirectory(prefix="devassist-tests-")
_TEST_DB_PATH = Path(_TEST_DB_DIR.name) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def test_database_url():
    yield os.environ["DATABASE_URL"]

    try:
        from app.backend.database import engine
        engine.dispose()
    except ImportError:
        pass
    _TEST_DB_DIR.cleanup()


@pytest.fixture()
def client(test_database_url):
    from app.backend.database import Base, engine
    from app.backend.main import app

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)

    try:
        from app.backend.services.rag_loader import get_engine
        get_engine.cache_clear()
    except ImportError:
        pass

    engine.dispose()
