import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest


API = os.getenv("TICKETVAULT_TEST_API")
pytestmark = pytest.mark.skipif(not API, reason="Requiere una instancia de TicketVault con PostgreSQL")


def request(path, *, token=None, data=None, method="GET"):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    req = Request(f"{API}{path}", headers=headers, data=data, method=method)
    try:
        with urlopen(req, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as response:
        return response.code, json.load(response)


@pytest.fixture(scope="module")
def token():
    status, body = request(
        "/auth/login",
        method="POST",
        data={"username": "estudiante", "password": "espe2026"},
    )
    assert status == 200
    return body["access_token"]


def test_login_protected_history_and_rejection(token):
    status, body = request("/orders/my")
    assert (status, body["error_code"]) == (401, "UNAUTHORIZED")
    assert request("/orders/my", token=token)[0] == 200
    assert request("/demo/logs")[0] == 401


@pytest.mark.parametrize(
    ("scenario", "expected_status", "error_code"),
    [("atomicity", 402, "PAYMENT_FAILED"), ("consistency", 409, "INSUFFICIENT_STOCK")],
)
def test_rejected_purchase_preserves_committed_state(token, scenario, expected_status, error_code):
    status, body = request(f"/demo/{scenario}", token=token, method="POST")
    assert (status, body["error_code"]) == (expected_status, error_code)
    assert body["details"]["before"] == body["details"]["after"] == {
        "stock": 1,
        "confirmed_order_ids": [],
    }


def test_two_concurrent_purchases_persist_one_order(token):
    status, body = request("/demo/concurrency", token=token, method="POST")
    assert status == 200
    assert body["before"] == {"stock": 1, "confirmed_order_ids": []}
    results = {result["status"]: result for result in body["results"]}
    assert set(results) == {"SUCCESS", "REJECTED"}
    assert results["REJECTED"]["error_code"] == "INSUFFICIENT_STOCK"
    confirmed = results["SUCCESS"]
    assert body["after"] == {"stock": 0, "confirmed_order_ids": [confirmed["order_id"]]}

    _, orders = request("/orders/my", token=token)
    order = next(order for order in orders if order["id"] == confirmed["order_id"])
    assert body["trace_id"] and order["trace_id"] == body["trace_id"]

    _, events = request("/events")
    assert all(event["id"] != body["event_id"] for event in events)
