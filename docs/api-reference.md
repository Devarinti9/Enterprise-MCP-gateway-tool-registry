# API Reference

## Public
- `GET /health`
- `GET /metrics`
- `POST /auth/token`
- `GET /.well-known/oauth-protected-resource`

## Authenticated
- `GET /api/v1/users/me`
- `GET /api/v1/tools`
- `POST /api/v1/tools/{tool_name}/execute`
- `GET /mcp/tools/list`
- `POST /mcp/tools/call?tool_name=calculator`

## Admin
- `POST /api/v1/tools`
- `GET /api/v1/audit-logs`
- `GET /api/v1/audit-summary`

## Sample Login
```json
{"username":"developer","password":"developer123"}
```

## Sample Calculator Call
```json
{"arguments":{"expression":"8 * (4 + 1)"}}
```
