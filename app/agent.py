from __future__ import annotations
import json
from typing import Dict, List

import structlog
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import Settings
from app.tools.registry import list_tools
from app.types import AgentContext, ChatResponse

logger = structlog.get_logger("agent")


class Agent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    @retry(wait=wait_exponential(multiplier=0.5, min=0.5, max=4), stop=stop_after_attempt(3))
    async def run(self, prompt: str, model: str | None = None, disable_tools: List[str] | None = None) -> ChatResponse:
        registry = list_tools(disable_tools or self.settings.disabled_tools)
        tool_specs = [
            {
                "type": "function",
                "function": {
                    "name": definition.name,
                    "description": definition.description,
                    "parameters": definition.parameters,
                },
            }
            for definition, _ in registry.values()
        ]

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": "You are a helpful stock analyst AI. Use the available tools to get real-time stock data, news, fundamentals, and institutional holdings. Provide clear, concise analysis based on the data."},
            {"role": "user", "content": prompt},
        ]

        ctx = AgentContext()
        used_tools: List[str] = []
        selected_model = model or self.settings.openai_model
        print(f"[agent] model={selected_model} prompt={prompt[:80]!r}")
        
        for _ in range(self.settings.max_tool_rounds):
            completion = await self.client.chat.completions.create(
                model=selected_model,
                messages=messages,
                    tools=tool_specs,
                    tool_choice="auto",
                )

            choice = completion.choices[0]
            tool_calls = choice.message.tool_calls
            if not tool_calls:
                reply = choice.message.content or ""
                print(f"[agent] model replied without tools -> {reply[:120]!r}")
                return ChatResponse(reply=reply.strip(), used_tools=used_tools)

            messages.append(
                {
                    "role": "assistant",
                    "content": choice.message.content,
                    "tool_calls": choice.message.tool_calls,
                }
            )

            for call in tool_calls:
                name = call.function.name
                arguments_raw = call.function.arguments or "{}"
                try:
                    arguments = json.loads(arguments_raw)
                except json.JSONDecodeError:
                    logger.warning("Failed to parse tool arguments", tool=name, raw=arguments_raw)
                    arguments = {}
                print(f"[agent] tool_call name={name} args={arguments}")

                definition_handler = registry.get(name)
                if not definition_handler:
                    logger.warning("Unknown tool requested", tool=name)
                    print(f"[agent] unknown tool requested: {name}")
                    continue

                definition, handler = definition_handler
                result = await handler(arguments, ctx)
                used_tools.append(name)
                print(f"[agent] tool_result name={name} result={result}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": json.dumps(result),
                    }
                )

        return ChatResponse(reply="No answer produced within tool budget.", used_tools=used_tools)
