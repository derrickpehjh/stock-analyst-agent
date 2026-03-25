from typing import Any, Awaitable, Callable, Dict, List, Optional, Protocol

from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]


class AgentContext(BaseModel):
    tasks: List[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    prompt: str
    model: Optional[str] = None
    disable_tools: Optional[List[str]] = None


class ChatResponse(BaseModel):
    reply: str
    used_tools: List[str] = Field(default_factory=list)


class ToolHandler(Protocol):
    def __call__(self, args: Dict[str, Any], ctx: AgentContext) -> Awaitable[Any]:
        ...
