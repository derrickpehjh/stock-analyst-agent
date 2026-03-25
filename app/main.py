import asyncio
import os
from typing import Dict

import structlog
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agent import Agent
from app.config import Settings, get_settings
from app.tools.registry import list_tools
from app.types import ChatRequest, ChatResponse

logger = structlog.get_logger("api")

app = FastAPI(title="GenAI Agent Showcase", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_agent(settings: Settings = Depends(get_settings)) -> Agent:
    return Agent(settings)


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/tools")
async def tools(settings: Settings = Depends(get_settings)) -> Dict[str, Dict]:
    registry = list_tools(settings.disabled_tools)
    return {
        name: {
            "description": definition.description,
            "parameters": definition.parameters,
        }
        for name, (definition, _) in registry.items()
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, agent: Agent = Depends(get_agent)) -> ChatResponse:
    if not body.prompt or not body.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt is required")
    reply = await agent.run(body.prompt, model=body.model, disable_tools=body.disable_tools)
    return reply


@app.exception_handler(Exception)
async def unhandled_exc_handler(request, exc):  # type: ignore[override]
    logger.exception("Unhandled error", error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
