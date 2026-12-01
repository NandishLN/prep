import os,uuid
from dotenv import load_dotenv
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset,StreamableHTTPConnectionParams
from google.genai import types
from langfuse import observe,get_client
load_dotenv()
APP_NAME="food-ordering-adk"

class ChatRequest(BaseModel):
    message:str
    user_id:str="u100"

app=FastAPI(title="Food Ordering ADK Agent")
sessions=InMemorySessionService()

@app.on_event("startup")
async def startup():
    # BUG A1: MCP connection params need the correct transport/config.
    mcp_tools=MCPToolset(connection_params=StreamableHTTPConnectionParams(url=os.getenv("MCP_URL")))
    agent=Agent(name="food_ordering_agent",model="gemini-2.0-flash",instruction="Use customer tools to answer food ordering questions.",tools=[mcp_tools])
    # BUG A2: app_name must match the session app name.
    app.state.runner=Runner(agent=agent,app_name="food-ordering-agent",session_service=sessions)

@app.get("/health")
def health(): return {"status":"ok","service":"adk"}

@app.post("/chat")
@observe(name="food-ordering-adk-chat")
async def chat(req:ChatRequest):
    try:
        get_client().update_current_trace(user_id=req.user_id,tags=["interview-lab","adk"])
        sid=str(uuid.uuid4())
        await sessions.create_session(app_name=APP_NAME,user_id=req.user_id,session_id=sid)
        msg=types.Content(role="user",parts=[types.Part(text=req.message)])
        # BUG A3: run_async returns an async event iterator, not one response object.
        events=await app.state.runner.run_async(user_id=req.user_id,session_id=sid,new_message=msg)
        return {"answer":events}
    except Exception as e:
        raise HTTPException(500,detail=str(e))
