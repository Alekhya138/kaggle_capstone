"""
Tiffin Mitra - MCP Client Wrapper
Provides a simple sync interface for agents to call MCP server tools.
This launches mcp_server/server.py as a subprocess and communicates over
stdio using the official MCP protocol — agents never read data files directly.
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_SCRIPT = str(Path(__file__).parent / "server.py")


async def _call_tool_async(tool_name: str, arguments: dict) -> dict:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            text = result.content[0].text if result.content else "{}"
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}


def call_mcp_tool(tool_name: str, arguments: dict) -> dict:
    """Synchronous helper agents use to call any MCP tool by name."""
    return asyncio.run(_call_tool_async(tool_name, arguments))


# Convenience wrappers used by agents
def get_business_info(business_id: str) -> dict:
    return call_mcp_tool("get_business_info", {"business_id": business_id})


def get_menu(business_id: str) -> dict:
    return call_mcp_tool("get_menu", {"business_id": business_id})


def get_sales_data(business_id: str, days: int = 14) -> dict:
    return call_mcp_tool("get_sales_data", {"business_id": business_id, "days": days})


def get_customer_stats(business_id: str) -> dict:
    return call_mcp_tool("get_customer_stats", {"business_id": business_id})


if __name__ == "__main__":
    # Quick smoke test
    print(get_business_info("TIF001"))
    print(get_menu("TIF001"))
    print(get_customer_stats("TIF001"))
    print("--- scoping test (should be REJECTED) ---")
    print(get_business_info("TIF002"))
