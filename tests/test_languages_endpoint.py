import pytest

from app import create_app
from app.extensions import db
from app.models import Language


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def test_languages_returns_only_id_and_name_in_id_order(app):
    db.session.add_all([Language(id=2, name="英文"), Language(id=1, name="中文")])
    db.session.commit()

    response = app.test_client().get("/api/languages")

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert response.get_json() == [
        {"id": 1, "name": "中文"},
        {"id": 2, "name": "英文"},
    ]


def test_languages_returns_empty_array_when_no_data(app):
    response = app.test_client().get("/api/languages")

    assert response.status_code == 200
    assert response.get_json() == []


def test_swagger_ui_and_languages_specification(app):
    client = app.test_client()
    ui = client.get("/swagger")
    assert ui.status_code == 200
    assert b"swagger-ui" in ui.data
    assert b"/apispec_1.json" in ui.data

    response = client.get("/apispec_1.json")
    assert response.status_code == 200
    spec = response.get_json()
    operation = spec["paths"]["/api/languages"]["get"]
    assert operation["summary"] == "取得語言清單"
    schema = operation["responses"]["200"]["schema"]
    assert schema["type"] == "array"
    assert schema["items"]["type"] == "object"
    assert set(schema["items"]["required"]) == {"id", "name"}
    assert schema["items"]["properties"] == {
        "id": {"type": "integer"},
        "name": {"type": "string"},
    }
