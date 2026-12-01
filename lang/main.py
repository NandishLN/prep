import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langfuse import observe,get_client
load_dotenv()

class ChatRequest(BaseModel):
    message:str
    user_id:str="u100"

@asynccontextmanager
async def lifespan(app:FastAPI):
    # BUG L1: configured transport doesn't match the HTTP MCP server.
    app.state.mcp=MultiServerMCPClient({"food":{"url":os.getenv("MCP_URL"),"transport":"stdio"}})
    tools=await app.state.mcp.get_tools()
    model=ChatGroq(model=os.getenv("GROQ_MODEL","llama-3.3-70b-versatile"))
    # BUG L2: wrong factory keyword.
    app.state.agent=create_react_agent(model=model,tool=tools)
    yield

app=FastAPI(title="Food Ordering LangGraph Agent",lifespan=lifespan)

@app.get("/health")
def health(): return {"status":"ok","service":"lang"}

@app.post("/chat")
@observe(name="food-ordering-langgraph-chat")
async def chat(req:ChatRequest):
    try:
        get_client().update_current_trace(user_id=req.user_id,tags=["interview-lab","langgraph"])
        # BUG L3: graph expects messages state, not a raw string.
        result=await app.state.agent.ainvoke(req.message)
        return {"answer":result["messages"][-1].content}
    except Exception as e:
        raise HTTPException(500,detail=str(e))
