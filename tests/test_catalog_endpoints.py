import pytest

from app import create_app
from app.extensions import db
from app.models import Language, ServiceType, Specialty, TargetAudience, TransitStation


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


CATALOGS = [
    ("languages", Language, "取得語言清單"),
    ("specialties", Specialty, "取得專長清單"),
    ("service-types", ServiceType, "取得服務類型清單"),
    ("target-audiences", TargetAudience, "取得服務對象清單"),
    ("stations", TransitStation, "取得站點清單"),
]


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.mark.parametrize("path,model,summary", CATALOGS)
def test_catalog_empty_and_populated(app, path, model, summary):
    client = app.test_client()
    response = client.get(f"/api/{path}")
    assert response.status_code == 200
    assert response.get_json() == []

    # Distinct names in every table detect a route querying the wrong model.
    for other_path, other_model, _ in CATALOGS:
        db.session.add_all([
            other_model(id=2, name=f"{other_path}乙"),
            other_model(id=1, name=f"{other_path}甲"),
        ])
    db.session.commit()

    response = client.get(f"/api/{path}")
    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert response.get_json() == [
        {"id": 1, "name": f"{path}甲"},
        {"id": 2, "name": f"{path}乙"},
    ]


def test_all_catalogs_are_documented_and_both_ui_urls_work(app):
    client = app.test_client()
    for url in ("/swagger", "/apidocs"):
        response = client.get(url)
        assert response.status_code == 200
        assert b"swagger-ui" in response.data
        assert b"/apispec_1.json" in response.data

    response = client.get("/apispec_1.json")
    assert response.status_code == 200
    paths = response.get_json()["paths"]
    for path, _, summary in CATALOGS:
        operation = paths[f"/api/{path}"]["get"]
        assert operation["tags"]
        assert operation["summary"] == summary
        assert operation["description"]
        success = operation["responses"]["200"]
        assert success["description"]
        assert success["schema"] == {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "name"],
                "properties": {
                    "id": {"type": "integer"},
                    "name": {"type": "string"},
                },
            },
        }
