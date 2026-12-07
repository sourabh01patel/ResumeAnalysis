import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = "sqlite:///./test_resume_analyzer.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only"
os.environ["UPLOAD_DIR"] = str(BACKEND_DIR / "test_uploads")

from app.database import Base, engine as app_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_resume_analyzer.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    app_engine.dispose()
    db_file = Path("./test_resume_analyzer.db")
    if db_file.exists():
        try:
            db_file.unlink()
        except PermissionError:
            pass
    upload_dir = BACKEND_DIR / "test_uploads"
    if upload_dir.exists():
        for f in upload_dir.iterdir():
            f.unlink(missing_ok=True)
        upload_dir.rmdir()


@pytest.fixture()
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
