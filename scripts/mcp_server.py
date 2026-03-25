#!/usr/bin/env python3
"""Entry point script for running the MCP server."""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.mcp_server import main

if __name__ == "__main__":
    asyncio.run(main())
