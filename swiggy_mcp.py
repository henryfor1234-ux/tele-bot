import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SWIGGY_FOOD_ENDPOINT = "https://mcp.swiggy.com/food"

async def call_tool(access_token: str, tool_name: str, arguments: dict):
    """Call a documented Swiggy Food MCP tool using the official MCP transport."""
    headers = {"Authorization": f"Bearer {access_token}"}
    async with streamablehttp_client(SWIGGY_FOOD_ENDPOINT, headers=headers) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            if getattr(result, "isError", False):
                message = "Swiggy returned an error for this request."
                if getattr(result, "content", None):
                    message = " ".join(getattr(c, "text", "") for c in result.content if getattr(c, "text", ""))
                raise RuntimeError(message[:1200])
            structured = getattr(result, "structuredContent", None)
            if structured is not None:
                return structured
            texts = [getattr(c, "text", "") for c in (getattr(result, "content", None) or [])]
            return {"content": [t for t in texts if t]}
