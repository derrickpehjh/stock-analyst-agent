#!/usr/bin/env python3
"""Test persistent rate limiting across multiple process invocations."""
import subprocess
import time
import sys

def run_tool_test(ticker: str):
    """Run a single tool test in a separate process."""
    start_time = time.time()
    
    result = subprocess.run(
        [".venv/bin/python", "-c", f"""
import asyncio
from app.tools.registry import list_tools
from app.config import Settings
from app.types import AgentContext

async def test():
    settings = Settings()
    tools = list_tools(settings.disabled_tools)
    ctx = AgentContext()
    _, handler = tools['get_stock_price']
    result = await handler({{'ticker': '{ticker}'}}, ctx)
    
    # Check for rate limit or error
    if 'error' in result:
        print(f"ERROR: {{result['error']}}")
        return False
    else:
        print(f"SUCCESS: Got price {{result['price_data']['current_price']}}")
        return True

asyncio.run(test())
"""],
        capture_output=True,
        text=True
    )
    
    elapsed = time.time() - start_time
    return result.stdout.strip(), elapsed


def main():
    """Test rate limiting by making rapid sequential calls."""
    print("Testing persistent rate limiting across processes...")
    print("=" * 60)
    
    tickers = ["AAPL", "MSFT", "GOOGL", "TSLA"]
    
    for i, ticker in enumerate(tickers):
        print(f"\nCall {i+1}/4: {ticker}")
        output, elapsed = run_tool_test(ticker)
        print(f"  Output: {output}")
        print(f"  Time: {elapsed:.2f}s")
        
        # Check if we got rate limited
        if "429" in output or "rate limit" in output.lower():
            print("  ❌ Got rate limited!")
        elif "SUCCESS" in output:
            print("  ✅ Success")
        elif "ERROR" in output:
            print(f"  ⚠️  Error (but not rate limit)")
    
    print("\n" + "=" * 60)
    print("If all calls succeeded without 429 errors, rate limiting is working!")


if __name__ == "__main__":
    main()
