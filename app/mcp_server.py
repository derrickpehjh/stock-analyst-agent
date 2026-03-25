"""MCP Server that exposes agent tools via the Model Context Protocol."""
import asyncio
import json
from typing import Any
import numpy as np

import structlog
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from app.config import Settings
from app.tools.registry import list_tools
from app.types import AgentContext

logger = structlog.get_logger("mcp")

# Global variables - initialized in main()
settings = None
tools_registry = None
context = None

# Create MCP server
server = Server("stock-analyst-mcp")

@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Return list of available tools in MCP format."""
    tools = []
    for name, (definition, _) in tools_registry.items():
        tool = Tool(
            name=definition.name,
            description=definition.description,
            inputSchema=definition.parameters,
        )
        tools.append(tool)
    
    logger.info("list_tools_called", count=len(tools))
    return tools

@server.call_tool()
async def handle_call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Execute a tool and return results."""
    logger.info("call_tool_requested", tool_name=name, arguments=arguments)
    
    if name not in tools_registry:
        error_msg = f"Tool '{name}' not found"
        logger.error("tool_not_found", tool_name=name)
        return [TextContent(type="text", text=error_msg)]
    
    try:
        _, handler = tools_registry[name]
        result = await handler(arguments, context)
        
        # Convert result to string if needed
        if isinstance(result, (dict, list)):
            # Custom JSON encoder to handle numpy types
            def convert_numpy(obj):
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
            
            # Convert numpy types before JSON serialization
            result_converted = convert_numpy(result)
            result_text = json.dumps(result_converted, indent=2, default=str)
        else:
            result_text = str(result)
        
        logger.info("tool_executed_successfully", tool_name=name)
        return [TextContent(type="text", text=result_text)]
        
    except Exception as e:
        error_msg = f"Error executing tool '{name}': {str(e)}"
        logger.error("tool_execution_failed", tool_name=name, error=str(e))
        return [TextContent(type="text", text=error_msg)]

async def run_server():
    """Run the MCP server using stdio transport."""
    logger.info("starting_mcp_server", tool_count=len(tools_registry))
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


async def main():
    """Main entry point for MCP server."""
    import structlog
    import logging
    import sys
    
    # Configure logging to stderr (MCP requires stdout for JSON-RPC only)
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=False,
    )
    
    # Initialize settings and tools AFTER logging is configured
    global settings, tools_registry, context
    settings = Settings()
    tools_registry = list_tools(settings.disabled_tools)
    context = AgentContext()
    
    await run_server()


if __name__ == "__main__":
    asyncio.run(main())
