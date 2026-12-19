# K-Prompt MCP server — install and verification

This file is written for an AI agent (Cline, Claude Code, Cursor, Codex, …) that has to connect a
client to the **K-Prompt MCP server**. The server is hosted: there is nothing to clone, build, or
run locally. One remote endpoint is the whole setup.

- Repository (this docs/skill repo): <https://github.com/ymchominzzo/k-prompt-skill>
- Endpoint: `https://k-prompt.ai.studio/api/mcp`
- Transport: Streamable HTTP, JSON-RPC 2.0, protocol version `2025-06-18`
- Official MCP Registry name: `io.github.ymchominzzo/k-prompt`
- Website: <https://k-prompt.ai.studio>

K-Prompt is a Korean-first marketplace of productized AI prompts, personas (SOUL) and work skill
packs — a live catalog; the current listing count is kept in [README.md](README.md) and synced
daily from the public API.

## 1. Add the server

Write this entry into the client's MCP configuration (Claude Desktop `claude_desktop_config.json`,
Cursor `~/.cursor/mcp.json`, Cline's MCP config, Codex config, or the equivalent):

```json
{
  "mcpServers": {
    "k-prompt": {
      "type": "http",
      "url": "https://k-prompt.ai.studio/api/mcp"
    }
  }
}
```

Nothing else is required — no `command`, no `args`, no environment variable, no key.

- Clients that ask for a remote server URL instead of a JSON file: paste
  `https://k-prompt.ai.studio/api/mcp` and choose the HTTP / streamable-HTTP transport.
- Clients that name the transport differently (`streamableHttp`, `remote`, …): use that name for a
  remote HTTP server. The URL is what matters.
- There is no stdio mode and no npm package; do not try `npx` for this server.

## 2. Optional API key (paid prompts and execution only)

Everything needed to search and to read free prompts works without a key. A key is only for paid
prompt originals and for running a prompt:

1. Create a key at <https://k-prompt.ai.studio> (Google sign-in; keys look like `kp_live_...`).
2. Add it as a header on the same entry:

```json
{
  "mcpServers": {
    "k-prompt": {
      "type": "http",
      "url": "https://k-prompt.ai.studio/api/mcp",
      "headers": { "Authorization": "Bearer kp_live_..." }
    }
  }
}
```

Keep the key out of commits and out of chat. If the client supports environment expansion, a
variable such as `${KP_LIVE_KEY}` is preferable to the literal value.

## 3. Tools

| Tool | Arguments | What it returns | Key |
| --- | --- | --- | --- |
| `search_k_prompts` | `query`, `category`, `freeOnly`, `limit` (default 10, max 25) | matching listings with id, title, price, category, listing URL | no |
| `get_k_prompt` | `promptId` | one listing's spec, plus the original prompt text when the listing is FREE | no for free listings |
| `execute_k_prompt` | `promptId`, `textInput` | one run of an executable prompt on K-Prompt's engine (10P for text, 20P for text+image; a failed run is 0P) | yes |

A listing opens in the browser at
`https://k-prompt.ai.studio/?view=prompts&promptId={id}`.

## 4. Verify the connection

After adding the entry, the client should list three tools. To check the endpoint by hand before
touching any client configuration:

```bash
curl -s -X POST https://k-prompt.ai.studio/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"verify","version":"0.1"}}}'
```

Expected: HTTP 200 with `"serverInfo":{"name":"k-prompt-mcp","version":"1.0.0"}`.

```bash
curl -s -X POST https://k-prompt.ai.studio/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
```

Expected: `search_k_prompts`, `get_k_prompt`, `execute_k_prompt`.

A free listing read, still without any key:

```bash
curl -s -X POST https://k-prompt.ai.studio/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_k_prompt","arguments":{"promptId":"Ppkpl4mxQAikO7i8TdCU"}}}'
```

Expected: the 여행플래너 listing with `"distributionType":"FREE"` and its `content` text.

## 5. When something fails

- `initialize` or `tools/list` returns an error: check that the URL is exactly
  `https://k-prompt.ai.studio/api/mcp` (no trailing path) and that the client is sending
  `Content-Type: application/json` with `Accept: application/json, text/event-stream`.
- Search works but a paid original or `execute_k_prompt` returns an authentication error: that is
  the optional key — add `Authorization: Bearer kp_live_...` as in section 2.
- Execution returns a points error: execution spends 10P (text) or 20P (text+image) from the
  account that owns the key; points are bought on the site. A failed run is not charged.
