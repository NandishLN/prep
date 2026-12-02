import os
from dotenv import load_dotenv
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langfuse import get_client
from langfuse.langchain import CallbackHandler
load_dotenv()

class ChatRequest(BaseModel):
    message:str
    user_id:str="u100"

async def create_food_agent(user_id: str):
    prompt_name=os.getenv("LANGFUSE_PROMPT_NAME","food-ordering-system")
    langfuse_prompt=get_client().get_prompt(prompt_name)
    system_prompt=langfuse_prompt.compile(user_id=user_id)

    mcp=MultiServerMCPClient({"food":{"url":os.getenv("MCP_URL"),"transport":"streamable-http"}})
    tools=await mcp.get_tools()
    model=ChatGroq(model=os.getenv("GROQ_MODEL","qwen/qwen3.8-27b"))
    return create_agent(model=model,tools=tools,system_prompt=system_prompt)

app=FastAPI(title="Food Ordering LangGraph Agent")

@app.get("/health")
def health(): return {"status":"ok","service":"lang"}

@app.post("/chat")
async def chat(req:ChatRequest):
    try:
        agent=await create_food_agent(req.user_id)
        langfuse_handler=CallbackHandler()
        result=await agent.ainvoke(
            {"messages":[{"role":"user","content":req.message}]},
            config={
                "run_name":req.user_id,
                "callbacks":[langfuse_handler],
                "metadata":{
                    "langfuse_user_id":req.user_id,
                    "langfuse_tags":["interview-lab"],
                },
            },
        )
        return {"answer":result["messages"][-1].content}
    except Exception as e:
        raise HTTPException(500,detail=str(e))
