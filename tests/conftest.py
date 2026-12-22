import pytest
from helpers import REG, bearer

from app import create_app
from app.extensions import db
from app.models import Role, User


@pytest.fixture()
def app(tmp_path):
    app = create_app("testing")
    app.config["UPLOAD_DIR"] = str(tmp_path / "uploads")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def student(client):
    r = client.post("/api/v1/auth/register", json=REG)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


@pytest.fixture()
def admin_headers(client):
    u = User(email="admin@test.ge", role=Role.ADMIN)
    u.set_password("adminpass1")
    db.session.add(u)
    db.session.commit()
    r = client.post("/api/v1/auth/login", json={"email": "admin@test.ge", "password": "adminpass1"})
    return bearer(r.get_json()["access_token"])
