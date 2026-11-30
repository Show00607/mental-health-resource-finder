from app import create_app


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


def test_homepage_assets_and_existing_routes():
    client = create_app(TestConfig).test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert "找到適合你的心理諮商服務" in response.get_data(as_text=True)
    for url in ("/static/css/search.css", "/static/js/search.js", "/swagger", "/apispec_1.json"):
        assert client.get(url).status_code == 200
    assert client.get("/api/health").get_json() == {"status": "ok"}
