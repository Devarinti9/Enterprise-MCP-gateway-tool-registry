# Security Notes

## Demonstrated Controls
- HMAC-signed JWT bearer tokens
- role-based authorization
- outbound HTTP allowlist to reduce SSRF risk
- per-user and per-tool rate limits
- persistent audit trail
- optional distributed tracing

## Demo-Only Choices
The in-repo user accounts and passwords are for demonstration only. For production, use an external OAuth 2.1 / OIDC provider, rotate secrets, use TLS, store credentials outside the repository, and define stricter network egress policies.
