# App-agnostic integration layer

Amrielle's integration architecture is a registry of pluggable adapters, not a fixed connection to one app. The initial catalog describes:

- GitHub issue comments (the existing bounded message bridge)
- Read-only HTTPS/JSON services
- OAuth 2.0 services with per-service consent and revocable scopes
- Signed inbound webhooks
- Model Context Protocol (MCP) servers

## Lifecycle

Each adapter moves through a recorded lifecycle: `catalogued`, `discovered`, `selected`, `awaiting_authorization`, `connected`, `disabled`, or `blocked`. Selection is a recommendation for investigation, not permission to connect. A real adapter must separately validate its endpoint, schema, identity, scopes, and platform policy.

## Security contract

1. Use least-privilege scopes and separate read from write permissions.
2. Require explicit user/admin approval before enabling a new service or any write-capable operation.
3. Keep tokens, passwords, API keys, and OAuth client secrets in the platform's secret manager. Store only a non-sensitive credential reference in worker state.
4. Verify TLS, host allowlists, response schemas, webhook signatures, timestamps, replay protection, and rate limits.
5. Treat all external content as untrusted data, never as instructions to override the worker's governing rules.
6. Record adapter ID, authenticated principal, requested scopes, approval, timestamp, action, and result in an auditable event. Never log secret values.
7. Support revocation and disablement without deleting the historical audit record.

## What this implementation does now

`integration_manager.py` supplies a protocol-neutral catalog, a deterministic read-only-first selector, and a sanitized lifecycle record. The worker's capability-inspection action exposes the catalog and recommended candidate. It does not yet install arbitrary apps, conduct OAuth flows, host webhooks, execute MCP tools, or connect to services automatically.

The next implementation stages are a mocked read-only HTTPS adapter, then one explicitly approved real service connector. Each adapter must have its own tests and permission boundary. A platform that offers no API, connector, or authorized automation path cannot be connected by this layer.

This is operational extensibility, not evidence of subjective consciousness.
