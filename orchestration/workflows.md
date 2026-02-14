# n8n workflows

Import JSON files from `orchestration/n8n_workflows/`.

## Expected services

- Availability checker: `http://availability:8001/check`
- Classifier: (currently used as an in-workflow function node; can be moved to a service later)
- Writeups: `http://writeups:8002/writeup` (requires `X-API-Key`)
- MCP: `http://mcp:8004/rpc` (requires `Authorization: Bearer <JWT>`)

## Credentials (placeholders)

- `WRITEUP_API_KEY`
- `MCP_JWT`
- MinIO creds
- Slack creds (for approval)
