"""Optional standards-based MCP server entrypoint.

Run with:
    python -m pip install -r requirements-mcp.txt
    python mcp_server.py

Then connect an MCP client or Inspector to http://localhost:8000/mcp.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.services.tools import calculator, extract_keywords, gateway_health, summarize_text

mcp = FastMCP("Enterprise MCP Tool Server", json_response=True)


@mcp.tool()
def calculate(expression: str) -> dict:
    """Safely evaluate a basic arithmetic expression."""
    return calculator({"expression": expression})


@mcp.tool()
def summarize(text: str, max_chars: int = 180) -> dict:
    """Create a short extractive summary."""
    return summarize_text({"text": text, "max_chars": max_chars})


@mcp.tool()
def keywords(text: str, limit: int = 5) -> dict:
    """Extract frequent keywords from text."""
    return extract_keywords({"text": text, "limit": limit})


@mcp.tool()
def gateway_status() -> dict:
    """Return MCP gateway health information."""
    return gateway_health({})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
