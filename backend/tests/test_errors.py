from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import BusinessRuleError, NotFoundError
from app.main import create_app


class RoomIn(BaseModel):
    number: str
    floor: int


def _app_with_test_routes() -> FastAPI:
    app = create_app()

    @app.get("/test/not-found")
    def not_found() -> None:
        raise NotFoundError("Bill not found.")

    @app.get("/test/rule")
    def rule() -> None:
        raise BusinessRuleError("This bill is already paid.", code="bill_already_paid")

    @app.post("/test/rooms")
    def create_room(room: RoomIn) -> RoomIn:
        return room

    @app.get("/test/crash")
    def crash() -> None:
        raise RuntimeError("secret internal detail")

    return app


@pytest.fixture
def client() -> Iterator[TestClient]:
    # raise_server_exceptions=False: behave like production and return the 500 response
    with TestClient(_app_with_test_routes(), raise_server_exceptions=False) as test_client:
        yield test_client


def test_app_error_uses_standard_format(client: TestClient) -> None:
    response = client.get("/test/not-found")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert error["message"] == "Bill not found."
    assert error["details"] == []
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_business_rule_error_can_have_custom_code(client: TestClient) -> None:
    response = client.get("/test/rule")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "bill_already_paid"


def test_validation_error_lists_fields(client: TestClient) -> None:
    response = client.post("/test/rooms", json={"floor": "not-a-number"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    fields = {d["field"] for d in error["details"]}
    assert fields == {"number", "floor"}
    assert all("input" not in d for d in error["details"])


def test_unknown_url_uses_standard_format(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_unhandled_error_hides_internal_details(client: TestClient) -> None:
    response = client.get("/test/crash")

    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "secret" not in response.text
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_safe_incoming_request_id_is_kept(client: TestClient) -> None:
    response = client.get("/api/health", headers={"X-Request-ID": "abc12345-from-proxy"})

    assert response.headers["X-Request-ID"] == "abc12345-from-proxy"


def test_unsafe_incoming_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/api/health", headers={"X-Request-ID": "bad id\nwith newline"})

    assert response.headers["X-Request-ID"] != "bad id\nwith newline"
    assert len(response.headers["X-Request-ID"]) == 32
