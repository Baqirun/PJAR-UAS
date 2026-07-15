import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth import hash_password, generate_token
from app.database import Base, get_db
from app.main import app
from app.models import User

TEST_DB_URL = "sqlite:///./test_pjcloud.db"
TEST_UPLOAD_DIR = "test_uploads"

engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

os.environ["UPLOAD_DIR"] = TEST_UPLOAD_DIR
os.environ["SIMULATE_EMAIL"] = "true"
os.environ["DATABASE_URL"] = TEST_DB_URL


@pytest.fixture(autouse=True)
def _db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(_db):
    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=hash_password("password123"),
        is_verified=False,
        verification_token=generate_token(),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def verified_user(db_session):
    user = User(
        username="verifieduser",
        email="verified@example.com",
        hashed_password=hash_password("password123"),
        is_verified=True,
        verification_token=None,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_client(client, db_session, verified_user):
    response = client.post("/login", data={
        "username": "verifieduser",
        "password": "password123",
    }, follow_redirects=False)
    assert response.status_code == 303
    return client
