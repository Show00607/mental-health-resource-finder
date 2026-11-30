from pathlib import Path

from app import create_app


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    SOURCE_IMAGE_NAME = "123.jpg"


def test_source_image_endpoint_returns_jpeg():
    app = create_app(TestConfig)

    with app.test_client() as client:
        response = client.get("/api/images/123")

    assert response.status_code == 200
    assert response.content_type == "image/jpeg"
    assert response.data.startswith(b"\xff\xd8\xff")

