"""
Test MCP Server
Simple server for validating MCP infrastructure
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp.server import Server
from mcp.types import Tool, TextContent


# Create server instance
app = Server("test-server")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """
    List available tools in this server

    Returns:
        List of tool definitions
    """
    return [
        Tool(
            name="echo",
            description="Echo back the input message",
            inputSchema={
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Message to echo back"
                    }
                },
                "required": ["message"]
            }
        ),
        Tool(
            name="add",
            description="Add two numbers",
            inputSchema={
                "type": "object",
                "properties": {
                    "a": {
                        "type": "number",
                        "description": "First number"
                    },
                    "b": {
                        "type": "number",
                        "description": "Second number"
                    }
                },
                "required": ["a", "b"]
            }
        ),
        Tool(
            name="get_info",
            description="Get server information",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Handle tool execution requests

    Args:
        name: Tool name
        arguments: Tool arguments

    Returns:
        Tool execution result
    """
    if name == "echo":
        message = arguments.get("message", "")
        return [
            TextContent(
                type="text",
                text=f"Echo: {message}"
            )
        ]

    elif name == "add":
        a = arguments.get("a", 0)
        b = arguments.get("b", 0)
        result = a + b
        return [
            TextContent(
                type="text",
                text=f"Result: {a} + {b} = {result}"
            )
        ]

    elif name == "get_info":
        info = {
            "server_name": "test-server",
            "version": "1.0.0",
            "description": "Simple test server for MCP infrastructure validation",
            "tools": ["echo", "add", "get_info"]
        }
        return [
            TextContent(
                type="text",
                text=f"Server Info: {info}"
            )
        ]

    else:
        return [
            TextContent(
                type="text",
                text=f"[ERROR] Unknown tool: {name}"
            )
        ]


async def main():
    """
    Main entry point for the server
    """
    # Import the stdio server runner
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
