import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Admin


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        a = Admin(username="boss")
        a.set_password("correct-horse")
        db.session.add(a)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(client):
    client.post("/admin/login", data={"username": "boss", "password": "correct-horse"})
    return client


GOOD = {"name": "Ann Lee", "email": "ann@example.com", "subject": "Hello",
        "message": "I would like to talk about a partnership.", "category": "Business Partnership"}
