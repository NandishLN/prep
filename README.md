# Food Ordering Agent Interview Lab (intentionally buggy)

Practice repo: FastAPI + LangGraph/Groq + FastMCP JSON tools + separate Google ADK FastAPI service + Langfuse tracing.

## Setup (Python 3.11 recommended)

Install `uv` if you don't already have it. On macOS or Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
Then open a new terminal (or reload your shell) and check that `uv --version` works. You don't need to install Python again if Python 3.11 is already available.

From the project root, create and activate a virtual environment, then install the project dependencies:
```bash
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
```
Add Groq and Langfuse keys to `.env`. Never commit `.env`.

In Langfuse Prompt Management, create a **text** prompt named `food-ordering-system` and assign it the `production` label. The agent fetches this prompt at request time and compiles the `{{user_id}}` variable. For example:
```text
You are a helpful food-ordering support assistant. The request's user ID is {{user_id}}.
Use the available tools to look up that user's profile, account, or plan. Do not invent details; if a lookup returns no result, say so clearly.
```
Set `LANGFUSE_PROMPT_NAME` in `.env` if you want to use a different prompt name.

## Run services (3 terminals, from project root, venv active)
Terminal 1:
```bash
python mcp/server.py
```
MCP endpoint: `http://127.0.0.1:8001/mcp`. Use an MCP client or the agent service to list/call tools; this is an MCP endpoint, not a regular REST API.

Terminal 2:
```bash
uvicorn lang.main:app --reload --port 8000
```
Docs: `http://127.0.0.1:8000/docs`
```bash
curl -X POST http://127.0.0.1:8000/chat -H 'Content-Type: application/json' -d '{"message":"What plan is u100 on?","user_id":"u100"}'
```

Terminal 3 (optional alternative agent):
```bash
uvicorn adk.main:app --reload --port 8002
```
Docs: `http://127.0.0.1:8002/docs`

## Error hunt — hints, not solutions
This repo intentionally contains bugs. Dependencies are intended to install; runtime behavior is not expected to work until you debug it.

**MCP**
- M1: inspect FastMCP startup arguments and transport.
- M2: one JSON lookup references a key that is not present.
- M3: one tool returns a field name inconsistent with the dataset.

**LangGraph**
- L3: check the graph's input state format.
- L4: trace the response schema and endpoint return.
- L5: confirm Langfuse trace metadata is attached to the active observation.

**ADK**
- A1: inspect MCP connection parameters and required transport settings.
- A2: Agent and Runner app names differ.
- A3: ADK run produces an async stream of events; inspect session IDs and response extraction.

## Interview method
Run first, read traceback bottom-up, fix one root cause, add a test, rerun. Don't log secrets or raw customer PII. The dataset is synthetic and no real ordering service is called.
