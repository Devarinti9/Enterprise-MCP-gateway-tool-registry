# MCP Integration

The project includes two complementary surfaces:

1. A secured REST gateway for browser testing, registry management, audit logs, RBAC, and rate limiting.
2. An optional `mcp_server.py` entrypoint using the official Python MCP SDK `FastMCP` class and Streamable HTTP transport.

Run the standards-based MCP server:
```bash
python -m pip install -r requirements-mcp.txt
python mcp_server.py
```
Then connect MCP Inspector or another client to:
```text
http://localhost:8000/mcp
```

For remote MCP deployment, place the MCP server behind a production OAuth 2.1 resource-server flow rather than relying on demo credentials.
