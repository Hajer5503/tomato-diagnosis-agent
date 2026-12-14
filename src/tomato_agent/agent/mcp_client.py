"""Client side of MCP: start the tomato server as a subprocess and call its tools."""

import os
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tomato_agent.agent.react import to_openai_tools


class McpTools:
    """The real implementation of react.Tools: every call goes to the MCP server over stdio."""

    def __init__(self, session: ClientSession, schemas: list[dict]):
        self.session = session
        self.schemas = schemas

    async def call(self, name: str, arguments: dict) -> str:
        result = await self.session.call_tool(name, arguments)
        text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
        return f"ERROR (tool_failed): {text}" if result.isError else text


@asynccontextmanager
async def connect_tools(extra_env: dict | None = None):
    """Start `python -m tomato_agent.server` and yield McpTools; the server stops on exit.

    The MCP SDK only passes a few safe variables to the subprocess by default, so we pass
    the whole environment explicitly: WEATHER_MODE, YOLO_WEIGHTS... must reach the server.
    """
    params = StdioServerParameters(command=sys.executable, args=["-m", "tomato_agent.server"],
                                   env={**os.environ, **(extra_env or {})})
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        listed = await session.list_tools()
        yield McpTools(session, to_openai_tools(listed.tools))
