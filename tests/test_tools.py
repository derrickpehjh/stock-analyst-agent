import pytest

from app.agent import Agent
from app.config import Settings
from app.tools.registry import list_tools
from app.types import AgentContext


@pytest.mark.asyncio
async def test_task_tool_adds_and_lists():
    registry = list_tools()
    definition, handler = registry["task_manager"]
    ctx = AgentContext()
    await handler({"action": "add", "item": "demo"}, ctx)
    res = await handler({"action": "list"}, ctx)
    assert "demo" in res["tasks"]


def test_filter_tools_respects_disabled():
    registry = list_tools(["get_weather"])
    assert "get_weather" not in registry


@pytest.mark.asyncio
async def test_rag_search_returns_ranked_results():
    registry = list_tools()
    _, handler = registry["rag_search"]
    ctx = AgentContext()
    res = await handler({"query": "logging"}, ctx)
    assert res, "rag_search should return at least one match"
    assert res[0]["score"] >= res[-1]["score"]

