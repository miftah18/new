from fastapi.testclient import TestClient

from app.main import app


def test_frontend_is_served_from_separate_directory() -> None:
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert "Gemini Automation" in response.text
    assert '/static/app.js' in response.text
    assert '/static/styles.css' in response.text
