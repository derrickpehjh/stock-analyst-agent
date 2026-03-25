#!/usr/bin/env python3
"""Quick test to verify MCP server can serialize tool results properly."""
import asyncio
from app.config import Settings
from app.tools.registry import list_tools
from app.types import AgentContext
import json
import numpy as np


def convert_numpy(obj):
    """Convert numpy types to native Python types."""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {k: convert_numpy(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [convert_numpy(item) for item in obj]
    return obj


async def test_tool(tool_name: str, args: dict):
    """Test a tool and verify it can be JSON serialized."""
    print(f"\n{'='*60}")
    print(f"Testing: {tool_name}")
    print(f"Args: {args}")
    print(f"{'='*60}")
    
    settings = Settings()
    tools_registry = list_tools(settings.disabled_tools)
    context = AgentContext()
    
    if tool_name not in tools_registry:
        print(f"❌ Tool '{tool_name}' not found")
        return False
    
    try:
        _, handler = tools_registry[tool_name]
        result = await handler(args, context)
        
        # Try to serialize
        result_converted = convert_numpy(result)
        result_json = json.dumps(result_converted, indent=2, default=str)
        
        print(f"✅ Success! Result length: {len(result_json)} chars")
        
        # Show first 500 chars
        preview = result_json[:500]
        print(f"\nPreview:\n{preview}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Test all tools."""
    tests = [
        ("get_stock_price", {"ticker": "AAPL"}),
        ("get_institutional_holders", {"ticker": "AAPL"}),
        ("get_stock_news", {"ticker": "TSLA"}),
        ("analyze_stock", {"ticker": "MSFT"}),
    ]
    
    results = []
    for tool_name, args in tests:
        success = await test_tool(tool_name, args)
        results.append((tool_name, success))
    
    print(f"\n{'='*60}")
    print("Summary:")
    print(f"{'='*60}")
    for tool_name, success in results:
        status = "✅" if success else "❌"
        print(f"{status} {tool_name}")


if __name__ == "__main__":
    asyncio.run(main())
