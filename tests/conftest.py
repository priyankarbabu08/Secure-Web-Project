import os
import secrets

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = secrets.token_hex(32)

import pytest
from app import app, db


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.app_context():
        assert db.engine.url.database == ":memory:"
        db.create_all()

    try:
        yield app.test_client()
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()