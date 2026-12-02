import json
from pathlib import Path
from fastapi import FastAPI
from fastmcp import FastMCP

DATA=json.loads((Path(__file__).resolve().parents[1]/"data"/"food_users.json").read_text())
mcp=FastMCP("Food Ordering User MCP")
health_app=FastAPI(title="MCP health")

@health_app.get("/health")
def health(): return {"status":"ok"}

@health_app.get("/tools")
def tools():
    return {
        "tools": [
            "get_user_details",
            "get_user_account_details",
            "get_user_plan",
            "get_order_status",
            "get_order_delivery_events",
        ]
    }

def find(collection,user_id):
    return next((x for x in DATA[collection] if x["user_id"]==user_id),None)


def _find_user_order(data: dict, user_id: str, order_id: str | None = None):
    """Return an order only when it belongs to the requesting user."""
    if order_id is None:
        account = next(
            (item for item in data["accounts"] if item["user_id"] == user_id),
            None,
        )
        if account is None:
            return None
        order_id = account.get("last_order_id")

    return next(
        (
            order
            for order in data["orders"]
            if order["order_id"] == order_id and order["user_id"] == user_id
        ),
        None,
    )


def _tool_error(code: str, message: str) -> dict:
    """Return a consistent, readable error result for an MCP tool."""
    return {"error": {"code": code, "message": message, "retryable": False}}


def _invalid_user_id(user_id: str) -> dict | None:
    if not isinstance(user_id, str) or not user_id.strip():
        return _tool_error("INVALID_USER_ID", "A non-empty user_id is required.")
    return None


def order_status_result(data: dict, user_id: str, order_id: str | None = None) -> dict:
    """Build the deterministic result returned by the order-status tool."""
    user_error = _invalid_user_id(user_id)
    if user_error:
        return user_error
    if order_id is not None and (not isinstance(order_id, str) or not order_id.strip()):
        return _tool_error("INVALID_ORDER_ID", "order_id must be non-empty when provided.")

    order = _find_user_order(data, user_id, order_id)
    if order is None:
        return _tool_error(
            "ORDER_NOT_FOUND",
            "No matching order was found for this user. Check the order ID or ask which order they mean.",
        )

    return {
        "order_id": order["order_id"],
        "order_status": order["order_status"],
        "restaurant_name": order["restaurant_name"],
        "ordered_at": order["ordered_at"],
        "estimated_delivery_at": order["estimated_delivery_at"],
        "delivered_at": order["delivered_at"],
        "data_as_of": data["data_as_of"],
    }


def order_delivery_events_result(
    data: dict, user_id: str, order_id: str | None = None
) -> dict:
    """Build the deterministic result returned by the order-events tool."""
    user_error = _invalid_user_id(user_id)
    if user_error:
        return user_error
    if order_id is not None and (not isinstance(order_id, str) or not order_id.strip()):
        return _tool_error("INVALID_ORDER_ID", "order_id must be non-empty when provided.")

    order = _find_user_order(data, user_id, order_id)
    if order is None:
        return _tool_error(
            "ORDER_NOT_FOUND",
            "No matching order was found for this user. Check the order ID or ask which order they mean.",
        )

    events = sorted(
        (event for event in data["delivery_events"] if event["order_id"] == order["order_id"]),
        key=lambda event: event["event_time"],
    )
    return {
        "order_id": order["order_id"],
        "events": events,
        "data_as_of": data["data_as_of"],
    }

@mcp.tool()
def get_user_details(user_id:str)->dict:
    """Get a food-ordering user's profile."""
    user_error = _invalid_user_id(user_id)
    if user_error:
        return user_error
    return find("users", user_id) or _tool_error("USER_NOT_FOUND", "No user was found.")

@mcp.tool()
def get_user_account_details(user_id:str)->dict:
    """Get wallet, loyalty and last-order details."""
    user_error = _invalid_user_id(user_id)
    if user_error:
        return user_error
    return find("accounts", user_id) or _tool_error(
        "ACCOUNT_NOT_FOUND", "No account was found for this user."
    )

@mcp.tool()
def get_user_plan(user_id:str)->dict:
    """Get subscription plan details."""
    user_error = _invalid_user_id(user_id)
    if user_error:
        return user_error
    plan=find("plans",user_id)
    if not plan:
        return _tool_error("PLAN_NOT_FOUND", "No subscription plan was found for this user.")
    return {
        "user_id": user_id,
        "plan": plan["plan_name"],
        "monthly_fee_gbp": plan["monthly_fee_gbp"],
        "free_delivery": plan["free_delivery"],
    }


@mcp.tool()
def get_order_status(user_id: str, order_id: str | None = None) -> dict:
    """Get a user's order status and delivery estimate.

    If order_id is omitted, returns the user's most recent order from their
    account record. The order is returned only if it belongs to user_id.
    """
    return order_status_result(DATA, user_id, order_id)


@mcp.tool()
def get_order_delivery_events(user_id: str, order_id: str | None = None) -> dict:
    """Get the chronological delivery event timeline for a user's order.

    If order_id is omitted, uses the user's most recent order. Events are
    returned only after confirming that the order belongs to user_id.
    """
    return order_delivery_events_result(DATA, user_id, order_id)

if __name__=="__main__":
    # BUG M1: fix startup/transport arguments for your installed FastMCP version.
    mcp.run(transport="streamable-http",host="127.0.0.1",port=8001)
