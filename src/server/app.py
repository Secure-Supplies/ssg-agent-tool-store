"""MCP server. stdio by default; MCP_TRANSPORT=http serves /mcp."""
import os

from mcp.server.mcpserver import MCPServer

from src.tools.native_free.toolkit import TOOLS

mcp = MCPServer("SSG-Agent-Tool-Store", version="1.0.0")
for tool in TOOLS:
    mcp.tool()(tool)

if __name__ == "__main__":
    if os.getenv("MCP_TRANSPORT", "stdio").lower() == "http":
        mcp.run(transport="streamable-http", host=os.getenv("HOST", "127.0.0.1"),
                port=int(os.getenv("PORT", "8000")), stateless_http=True, json_response=True)
    else:
        mcp.run(transport="stdio")
