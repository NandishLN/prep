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
def tools(): return {"tools":["get_user_details","get_user_account_details","get_user_plan"]}

def find(collection,user_id):
    return next((x for x in DATA[collection] if x["user_id"]==user_id),None)

@mcp.tool()
def get_user_details(user_id:str)->dict:
    """Get a food-ordering user's profile."""
    return find("users",user_id) or {"error":"user not found"}

@mcp.tool()
def get_user_account_details(user_id:str)->dict:
    """Get wallet, loyalty and last-order details."""
    return find("accounts",user_id) or {"error":"account not found"}

@mcp.tool()
def get_user_plan(user_id:str)->dict:
    """Get subscription plan details."""
    plan=find("plans",user_id)
    if not plan: return {"error":"plan not found"}
    # BUG M3: source key is plan_name, not plan.
    return {"user_id":user_id,"plan":plan["plan"],"monthly_fee_gbp":plan["monthly_fee_gbp"]}

if __name__=="__main__":
    # BUG M1: fix startup/transport arguments for your installed FastMCP version.
    mcp.run(transport="streamable-http",host="127.0.0.1",port="8001")
