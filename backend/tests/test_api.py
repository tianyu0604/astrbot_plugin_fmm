from __future__ import annotations

from fastapi.testclient import TestClient

from fmm_api.main import create_app
from fmm_api.security.session import PasswordManager

from fakes import build_services


class FakeDatabase:
    def ping(self) -> None:
        return None

    def close(self) -> None:
        return None


class FakeRedis:
    available = False

    def close(self) -> None:
        return None


def test_login_protected_routes_and_response_shape(tmp_path):
    config, services, _repos = build_services(tmp_path)
    app = create_app(
        config,
        database=FakeDatabase(),
        redis_gateway=FakeRedis(),
        services=services,
        password_manager=PasswordManager(
            config.auth.web_password, config.auth.password_file
        ),
    )
    client = TestClient(app)

    assert client.get("/api/v1/fmm/archive_field/getCustomFields").status_code == 401
    assert client.post("/api/v1/fmm/login", json={"password": "wrong"}).status_code == 401
    response = client.post(
        "/api/v1/fmm/login", json={"password": "test-password-12345"}
    )
    assert response.status_code == 200
    assert response.json()["code"] == 200

    response = client.get("/api/v1/fmm/archive_field/getCustomFields")
    assert response.status_code == 200
    assert response.json()["data"] == {"customFields": []}

    response = client.post(
        "/api/v1/fmm/archive_field/saveChanges",
        json={"operations": [{"opType": "create", "id": "tmp", "name": "部门", "type": "text"}]},
    )
    assert response.status_code == 200
    assert response.json()["msg"] == "所有更改已保存"

    assert client.post("/api/v1/fmm/logout", json={}).status_code == 200
    assert client.get("/api/v1/fmm/archive_field/getCustomFields").status_code == 401
