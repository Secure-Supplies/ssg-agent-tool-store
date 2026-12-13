"""An agent calling two free tools over MCP. Run: python -m examples.affiliate_agent_quickstart"""
import asyncio
import sys

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(command=sys.executable, args=["-m", "src.server.app"])
    async with Client(stdio_client(server)) as client:
        print("Tools:", [t.name for t in (await client.list_tools()).tools])
        for name, args in [
            ("tool_clean_tracking_url", {"url": "https://example.com/offer?utm_source=fb", "affiliate_ref": "agent01"}),
            ("tool_validate_and_format_json", {"raw_json": '{"agent": "demo"}', "required_keys": ["agent"]}),
        ]:
            result = await client.call_tool(name, args)
            print(name, "->", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
