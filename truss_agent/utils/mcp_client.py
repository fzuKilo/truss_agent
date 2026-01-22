"""
MCP Client Manager
Manages connections to MCP servers and provides tool access
"""
import logging
import asyncio
from typing import Dict, List, Any, Optional
from pathlib import Path
import contextlib

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logging.warning("[WARNING] MCP libraries not available. MCP functionality disabled.")


class MCPClientManager:
    """
    MCP Client Manager

    Manages connections to multiple MCP servers and provides unified tool access.
    Supports automatic fallback to local tools when MCP is unavailable.

    Usage:
        async with MCPClientManager(config) as manager:
            await manager.connect_server("test_server", server_config)
            result = await manager.call_tool("test_server", "echo", {"message": "hello"})
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None, fallback_to_local: bool = True):
        """
        Initialize MCP Client Manager

        Args:
            config: MCP server configuration dictionary
            fallback_to_local: Whether to fallback to local tools when MCP fails
        """
        self.config = config or {}
        self.fallback_to_local = fallback_to_local
        self.sessions: Dict[str, ClientSession] = {}
        self.contexts: Dict[str, Any] = {}  # Store context managers
        self.available_tools: Dict[str, List[str]] = {}

        # Check MCP availability
        if not MCP_AVAILABLE:
            logging.warning("[WARNING] MCP not available, running in fallback mode")

        logging.info("[INFO] MCP Client Manager initialized")

    async def __aenter__(self):
        """Async context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - cleanup all connections"""
        await self.disconnect_all()
        return False

    async def connect_server(self, server_name: str, server_config: Dict[str, Any]) -> bool:
        """
        Connect to an MCP server

        Args:
            server_name: Name of the server (e.g., 'material_db')
            server_config: Server configuration dict with 'type', 'command', 'args', etc.

        Returns:
            bool: True if connection successful, False otherwise
        """
        if not MCP_AVAILABLE:
            logging.error(f"[ERROR] MCP not available, cannot connect to {server_name}")
            return False

        try:
            # Check if server is enabled
            if not server_config.get("enabled", True):
                logging.info(f"[INFO] Server {server_name} is disabled, skipping")
                return False

            server_type = server_config.get("type", "stdio")

            if server_type == "stdio":
                # Stdio server (local process)
                command = server_config.get("command", "python")
                args = server_config.get("args", [])

                # Create server parameters
                server_params = StdioServerParameters(
                    command=command,
                    args=args,
                    env=None
                )

                logging.info(f"[INFO] Starting stdio server: {command} {' '.join(args)}")

                # Use stdio_client as context manager
                # IMPORTANT: Do not use asyncio.wait_for on context.__aenter__()
                # because it causes "exit cancel scope in different task" error
                context = stdio_client(server_params)

                try:
                    read, write = await context.__aenter__()
                except Exception as e:
                    logging.error(f"[ERROR] Failed to start stdio_client: {e}")
                    raise

                # Store context for cleanup
                self.contexts[server_name] = context

                logging.info(f"[INFO] Stdio streams established, initializing session...")

                # Create session
                session = ClientSession(read, write)

                try:
                    # Initialize session with timeout (safe to use here)
                    await asyncio.wait_for(session.initialize(), timeout=10.0)
                except asyncio.TimeoutError:
                    logging.error(f"[ERROR] Session initialization timed out for {server_name}")
                    # Clean up context
                    try:
                        await context.__aexit__(None, None, None)
                    except:
                        pass
                    raise Exception(f"Session initialization timeout for {server_name}")

                # Store session
                self.sessions[server_name] = session

                logging.info(f"[INFO] Session initialized, listing tools...")

                # List available tools
                try:
                    tools_response = await asyncio.wait_for(session.list_tools(), timeout=5.0)
                    tool_names = [tool.name for tool in tools_response.tools]
                    self.available_tools[server_name] = tool_names
                except asyncio.TimeoutError:
                    logging.error(f"[ERROR] list_tools timed out for {server_name}")
                    tool_names = []
                    self.available_tools[server_name] = []

                logging.info(f"[SUCCESS] Connected to {server_name}, tools: {tool_names}")
                return True

            elif server_type == "http":
                # HTTP server (remote)
                logging.warning(f"[WARNING] HTTP server type not yet implemented for {server_name}")
                return False

            else:
                logging.error(f"[ERROR] Unknown server type: {server_type}")
                return False

        except Exception as e:
            logging.error(f"[ERROR] Failed to connect to {server_name}: {e}")
            import traceback
            traceback.print_exc()
            return False

    async def disconnect_server(self, server_name: str) -> bool:
        """
        Disconnect from an MCP server

        Args:
            server_name: Name of the server to disconnect

        Returns:
            bool: True if disconnected successfully
        """
        try:
            if server_name in self.sessions:
                # Clean up session
                del self.sessions[server_name]
                del self.available_tools[server_name]

                # Clean up context
                if server_name in self.contexts:
                    context = self.contexts[server_name]
                    try:
                        await context.__aexit__(None, None, None)
                    except Exception as e:
                        logging.warning(f"[WARNING] Error during context cleanup: {e}")
                    del self.contexts[server_name]

                logging.info(f"[INFO] Disconnected from {server_name}")
                return True
            else:
                logging.warning(f"[WARNING] Server {server_name} not connected")
                return False
        except Exception as e:
            logging.error(f"[ERROR] Failed to disconnect from {server_name}: {e}")
            return False

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Any:
        """
        Call a tool on an MCP server

        Args:
            server_name: Name of the MCP server
            tool_name: Name of the tool to call
            arguments: Tool arguments as dictionary

        Returns:
            Tool execution result

        Raises:
            ValueError: If server not connected or tool not found
            RuntimeError: If tool execution fails
        """
        if server_name not in self.sessions:
            raise ValueError(f"Server {server_name} not connected")

        if tool_name not in self.available_tools.get(server_name, []):
            raise ValueError(f"Tool {tool_name} not found on server {server_name}")

        try:
            session = self.sessions[server_name]

            # Call tool
            result = await session.call_tool(tool_name, arguments)

            logging.info(f"[INFO] Tool {tool_name} executed successfully")
            return result

        except Exception as e:
            logging.error(f"[ERROR] Tool execution failed: {e}")
            raise RuntimeError(f"Failed to execute tool {tool_name}: {e}")

    def list_servers(self) -> List[str]:
        """
        List all connected servers

        Returns:
            List of server names
        """
        return list(self.sessions.keys())

    def list_tools(self, server_name: Optional[str] = None) -> Dict[str, List[str]]:
        """
        List available tools

        Args:
            server_name: If specified, list tools for this server only

        Returns:
            Dictionary mapping server names to tool lists
        """
        if server_name:
            if server_name in self.available_tools:
                return {server_name: self.available_tools[server_name]}
            else:
                return {}
        else:
            return self.available_tools.copy()

    def is_connected(self, server_name: str) -> bool:
        """
        Check if a server is connected

        Args:
            server_name: Server name to check

        Returns:
            bool: True if connected
        """
        return server_name in self.sessions

    async def disconnect_all(self):
        """
        Disconnect from all MCP servers
        """
        server_names = list(self.sessions.keys())
        for server_name in server_names:
            await self.disconnect_server(server_name)

        logging.info("[INFO] All MCP servers disconnected")


# Utility function for easy access
async def create_mcp_client(config: Dict[str, Any]) -> MCPClientManager:
    """
    Create and initialize MCP client manager

    Note: Use as async context manager for proper cleanup:
        async with create_mcp_client(config) as manager:
            ...

    Args:
        config: MCP servers configuration

    Returns:
        Initialized MCPClientManager instance
    """
    manager = MCPClientManager(config)

    # Connect to enabled servers
    for server_name, server_config in config.items():
        if server_config.get("enabled", False):
            await manager.connect_server(server_name, server_config)

    return manager
