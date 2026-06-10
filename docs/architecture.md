# Architecture

## Purpose
The project demonstrates a secure control plane for AI tools. Instead of letting an AI client call arbitrary services directly, the gateway centralizes discovery, registration, authorization, rate limiting, execution, and auditing.

## Main Flow
```text
Client -> JWT Login -> Tool Discovery -> RBAC Check -> Rate-Limit Check
       -> Tool Execution -> Audit Log -> Response
```

## Components
- **FastAPI Gateway:** browser-testable REST surface and OpenAPI docs.
- **Tool Registry:** SQLAlchemy-backed metadata store for built-in and allowlisted HTTP tools.
- **Security Layer:** signed bearer tokens and role checks.
- **Rate Limiter:** Redis when enabled; safe in-memory fallback for quick start.
- **Audit Store:** records actor, role, tool, action, outcome, trace ID, and latency.
- **OpenTelemetry Bridge:** optional span export for tool execution.
- **MCP Server:** optional FastMCP Streamable HTTP entrypoint exposing selected built-in tools.
