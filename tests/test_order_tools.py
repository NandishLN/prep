import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest


class FakeFastMCP:
    """Keep unit tests independent from FastMCP and its transport dependencies."""

    def __init__(self, name):
        self.name = name
        self.registered_tools = {}

    def tool(self):
        def register(function):
            self.registered_tools[function.__name__] = function
            return function

        return register


@pytest.fixture
def server(monkeypatch):
    fastmcp_stub = ModuleType("fastmcp")
    fastmcp_stub.FastMCP = FakeFastMCP
    monkeypatch.setitem(sys.modules, "fastmcp", fastmcp_stub)

    server_path = Path(__file__).resolve().parents[1] / "mcp" / "server.py"
    spec = importlib.util.spec_from_file_location("food_order_mcp_server", server_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assert_tool_error(result, code):
    assert result["error"]["code"] == code
    assert result["error"]["message"]
    assert result["error"]["retryable"] is False


def test_order_status_uses_users_last_order_when_id_is_omitted(server):
    result = server.get_order_status("u100")

    assert result["order_id"] == "ord-7004"
    assert result["order_status"] == "out_for_delivery"
    assert result["restaurant_name"] == "Reading Roast"
    assert result["estimated_delivery_at"] == "2025-12-01T19:00:00Z"
    assert result["data_as_of"] == server.DATA["data_as_of"]


def test_order_status_can_find_a_users_older_order(server):
    result = server.get_order_status("u100", "ord-7001")

    assert result["order_id"] == "ord-7001"
    assert result["order_status"] == "delivered"


@pytest.mark.parametrize(
    ("user_id", "order_id"),
    [
        ("u100", "ord-does-not-exist"),
        ("u100", "ord-7005"),  # Belongs to another user; do not disclose that fact.
        ("u999", None),
    ],
)
def test_order_status_returns_same_not_found_error_for_unknown_or_other_users_orders(
    server, user_id, order_id
):
    result = server.get_order_status(user_id, order_id)

    assert_tool_error(result, "ORDER_NOT_FOUND")


@pytest.mark.parametrize(
    ("user_id", "order_id", "expected_code"),
    [
        ("", None, "INVALID_USER_ID"),
        ("   ", None, "INVALID_USER_ID"),
        (None, None, "INVALID_USER_ID"),
        ("u100", "", "INVALID_ORDER_ID"),
        ("u100", "   ", "INVALID_ORDER_ID"),
        ("u100", 7, "INVALID_ORDER_ID"),
    ],
)
def test_order_status_rejects_empty_identifiers(server, user_id, order_id, expected_code):
    result = server.get_order_status(user_id, order_id)

    assert_tool_error(result, expected_code)


def test_delivery_events_are_returned_in_chronological_order(server):
    result = server.get_order_delivery_events("u100", "ord-7004")

    assert result["order_id"] == "ord-7004"
    assert [event["event_id"] for event in result["events"]] == [
        "evt-9010",
        "evt-9011",
        "evt-9012",
    ]


def test_delivery_events_default_to_the_users_last_order(server):
    result = server.get_order_delivery_events("u101")

    assert result["order_id"] == "ord-7005"
    assert [event["event_type"] for event in result["events"]] == [
        "order_placed",
        "preparing",
    ]


def test_delivery_events_do_not_disclose_another_users_order(server):
    result = server.get_order_delivery_events("u100", "ord-7005")

    assert_tool_error(result, "ORDER_NOT_FOUND")


def test_delivery_events_reject_empty_user_id(server):
    result = server.get_order_delivery_events(" ", "ord-7004")

    assert_tool_error(result, "INVALID_USER_ID")


def test_profile_account_and_plan_tools_return_expected_user_data(server):
    assert server.get_user_details("u100")["name"] == "Asha Rao"
    assert server.get_user_account_details("u100")["last_order_id"] == "ord-7004"
    assert server.get_user_plan("u100") == {
        "user_id": "u100",
        "plan": "Plus",
        "monthly_fee_gbp": 4.99,
        "free_delivery": True,
    }


@pytest.mark.parametrize(
    ("tool_name", "expected_code"),
    [
        ("get_user_details", "USER_NOT_FOUND"),
        ("get_user_account_details", "ACCOUNT_NOT_FOUND"),
        ("get_user_plan", "PLAN_NOT_FOUND"),
    ],
)
def test_profile_account_and_plan_tools_return_errors_for_unknown_users(
    server, tool_name, expected_code
):
    result = getattr(server, tool_name)("u999")

    assert_tool_error(result, expected_code)


@pytest.mark.parametrize(
    ("tool_name",),
    [
        ("get_user_details",),
        ("get_user_account_details",),
        ("get_user_plan",),
    ],
)
def test_profile_account_and_plan_tools_reject_empty_user_id(server, tool_name):
    result = getattr(server, tool_name)("")

    assert_tool_error(result, "INVALID_USER_ID")


def test_all_tools_are_registered_with_fastmcp(server):
    assert set(server.mcp.registered_tools) == {
        "get_user_details",
        "get_user_account_details",
        "get_user_plan",
        "get_order_status",
        "get_order_delivery_events",
    }
