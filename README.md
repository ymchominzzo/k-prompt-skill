# k-prompt — an Agent Skill for the K-Prompt marketplace

[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/ymchominzzo/k-prompt-skill)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-ymchominzzo-k-prompt-skill-42313067/badge.svg)](https://www.tensorblock.co/mcp/servers/github-ymchominzzo-k-prompt-skill-42313067)

An [Agent Skill](https://skills.sh) that lets any coding agent (Claude Code, Cursor, Codex,
OpenCode, OpenClaw, Windsurf…) search **K-Prompt**, a Korean-first marketplace of productized AI
prompts, personas (SOUL) and work skill packs — and hand the user either the original text to copy
or a one-click run.

**Why this exists:** the hard part of prompting is no longer writing the prompt, it is knowing which
one already works. K-Prompt publishes its catalog over an open, anonymous JSON API. This skill turns
that API into a habit: when a user asks for a blog prompt, a thumbnail prompt, a travel planner or a
Korean work skill pack, the agent looks in the catalog first, shows real candidates with links, and
stops inventing prompts it cannot vouch for.

- Web: <https://k-prompt.ai.studio>
- Catalog API: <https://k-prompt.ai.studio/api/v1/prompts> (no key, no sign-in)
- Machine index: <https://k-prompt.ai.studio/llms.txt> · <https://k-prompt.ai.studio/llms-full.txt>
- Korean info site: <https://k-prompt.co.kr>

<!-- kprompt-count-start -->
**Catalog snapshot (auto-synced daily from `GET https://k-prompt.ai.studio/api/v1/prompts`):**
**81 listings** — **19 free**, **62 paid** (61 with a KRW price, 1 execution-only).
Paid originals 100원–40,000원 (most common 3,000원).
Output types: text 64 · image 12 · text_and_image 5 (52 listings carry an explicit `executionSpec`; the rest default to text at 10P).
Snapshot 2027-01-02 · 324,503 bytes. <!-- kprompt-snapshot:2ac6de95;2027-01-02 -->
<!-- kprompt-count-end -->

## What it costs (nothing to read)

| Action | Cost |
| --- | --- |
| Read / search the catalog, get a listing link | **0원**, anonymous |
| Copy the original text of a **FREE** listing | **0원** — on the page, or anonymously from `GET /api/v1/content/{id}` for most free listings (the rest are page-only) |
| Buy the original of a paid listing (소장) | one-time KRW card payment, **100원–40,000원** (usually 3,000원) |
| Run a listing once on K-Prompt's engine | **10P** single text/image, **20P** text+image; a failed run is **0P** |

**No personal LLM API key is needed for platform runs or ordinary prompts.** Execution uses the
platform's own engine (10P single text/image, 20P text+image); only a Google sign-in (for points
and purchases) is ever asked for.

Exceptions — a few external-integration or tool-only listings declare their own prerequisite in
the catalog JSON (`requiresOwnApiKey` / `requiresSubscription`):

- 「성격까지 설계된 비서 — 맞춤형 에이전트 설계 키트」 (`requiresOwnApiKey=true`) — runs on CellMath MCP, so it needs a CellMath account and API key (direct MCP: Bearer key or OAuth 2.1; Kakao PlayMCP: `sk_live_` key).
- 「시니어 코딩 하네스 v2」 (`requiresSubscription=true`) — a prompt to run in your own coding agent, so it needs a subscription such as Claude Code, Cursor or Codex.

## Install

### ClawHub / OpenClaw

```bash
clawhub install @ymchominzzo/k-prompt          # ClawHub CLI
openclaw skills install @ymchominzzo/k-prompt  # from inside OpenClaw
```

Published: <https://clawhub.ai/ymchominzzo/skills/k-prompt> (MIT-0). To publish a new version
from this folder: `clawhub skill publish . --slug k-prompt --name "K-Prompt" --version <semver>`

### skills.sh / skills CLI (Claude Code, Cursor, Codex, OpenCode, …)

```bash
npx skills add ymchominzzo/k-prompt-skill
npx skills add ymchominzzo/k-prompt-skill --skill k-prompt -g
```

### Manual

Copy this folder into the client's skills directory, keeping the folder name `k-prompt` (the
frontmatter `name` must match it):

- Claude Code: `~/.claude/skills/k-prompt/`
- Cursor: `~/.cursor/skills/k-prompt/`
- Project scope: `<repo>/.claude/skills/k-prompt/`

## MCP server (hosted — nothing to install)

The same catalog is also a hosted **MCP server**, so an agent can call it as a tool instead of
reading the JSON itself.

- Endpoint: `https://k-prompt.ai.studio/api/mcp` (Streamable HTTP, JSON-RPC 2.0, protocol `2025-06-18`)
- Registry: `io.github.ymchominzzo/k-prompt` in the [Official MCP Registry](https://registry.modelcontextprotocol.io)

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

| Tool | What it does | Key needed |
| --- | --- | --- |
| `search_k_prompts` | search the live catalog by keyword, category or free-only (up to 25) | no |
| `get_k_prompt` | one listing's spec and, when that listing is **FREE**, its original text | no |
| `execute_k_prompt` | run an executable listing once on K-Prompt's engine (10P text / 20P text+image; a failed run is 0P) | yes |

`initialize`, `tools/list`, `search_k_prompts` and a free `get_k_prompt` answer anonymously (HTTP
200) — no account, no key. An optional key, created at <https://k-prompt.ai.studio>, adds the paid
parts (paid prompt originals and `execute_k_prompt`) and is sent as `Authorization: Bearer kp_live_...`.
Client-by-client setup and a manual check: [llms-install.md](llms-install.md).

## Use

The agent reads `SKILL.md` when it activates. The fastest manual check:

```bash
python3 scripts/kprompt.py list --free
python3 scripts/kprompt.py search 여행
python3 scripts/kprompt.py show Ppkpl4mxQAikO7i8TdCU
python3 scripts/kprompt.py content ap-ai-roast-weakness    # the free original as plain text
```

Raw API:

```bash
curl -s https://k-prompt.ai.studio/api/v1/prompts \
 | jq -r '.prompts[] | [.id, .distributionType, .price, (.executionSpec.outputType // "text"), .title] | @tsv'
```

Every listing opens at `https://k-prompt.ai.studio/?view=prompts&promptId={id}`.

The list payload is <!-- kprompt-size-start -->about 325 KB for the whole catalog (324,503 bytes for 81 listings on 2027-01-02)<!-- kprompt-size-end -->:
thumbnails arrive as an `imageUrl` path (`/api/v1/prompts/{id}/image`, so prefix
`https://k-prompt.ai.studio`), not as embedded base64 — the growth is `authorAvatar`, embedded as a
base64 `data:` URI on 3 rows (~143 KB of characters). A single-listing response
(`GET /api/v1/prompts/{id}`) sampled 0.9–55 KB on 2026-12-26; its large end is an embedded
`authorAvatar`, not the thumbnail.

## 한국어 설치 방법과 검색 예시

### 설치

```bash
# skills CLI (Claude Code, Cursor, Codex, OpenCode 등)
npx skills add ymchominzzo/k-prompt-skill

# ClawHub / OpenClaw
clawhub install @ymchominzzo/k-prompt
```

직접 설치할 때는 이 폴더를 클라이언트의 스킬 디렉터리에 폴더 이름 `k-prompt`로 복사합니다.
(Claude Code `~/.claude/skills/k-prompt/`, Cursor `~/.cursor/skills/k-prompt/`, 프로젝트 범위 `<repo>/.claude/skills/k-prompt/`)

### 검색 예시

```bash
python3 scripts/kprompt.py search 여행      # 카탈로그에서 '여행' 검색
python3 scripts/kprompt.py list --free      # 무료 상품만 나열
python3 scripts/kprompt.py show Ppkpl4mxQAikO7i8TdCU
python3 scripts/kprompt.py content ap-ai-roast-weakness    # 무료 상품 원문 출력
```

### 비용과 API 키

| 동작 | 비용 |
| --- | --- |
| 카탈로그 목록 조회·검색, 상품 링크 확인 | **0원**, 로그인·키 불필요 |
| 무료(FREE) 상품 원문 열람·복사 | **0원** (페이지 또는 `GET /api/v1/content/{id}`) |
| 유료 상품 원문 소장 | 100원~40,000원 1회 카드 결제 (보통 3,000원) |
| 플랫폼 엔진에서 1회 실행 | 텍스트 또는 이미지 **10P**, 텍스트+이미지 **20P** (실패 시 0P) |

사이트 안에서의 실행(10P/20P)과 일반 프롬프트에는 **개인 LLM API 키를 등록하지 않아도 됩니다.**
실행은 구글 로그인과 포인트로 합니다. 다만 일부 외부 연동·전용 상품은 해당 환경의 계정·키·구독이
필요하며, 카탈로그 JSON의 `requiresOwnApiKey` / `requiresSubscription`에 표시됩니다.

## Layout

```
SKILL.md                     the skill itself (frontmatter + procedure)
README.md                    this file
llms-install.md              how an agent connects a client to the hosted MCP server
LICENSE                      MIT-0
references/
  prompt-index.md            snapshot of the catalog with ids, prices, links (refresh before a release)
  catalog-fields.md          every API field, enums and quirks
scripts/
  kprompt.py                 read-only helper: list / search / free / show / content / index
  sync_catalog_count.py      syncs the README block, SKILL.md figures and prompt-index.md from the API (daily workflow)
```

## Maintenance

### Catalog snapshot (automatic)

The catalog figures in this README are the `kprompt-count` block above (an HTML comment pair named
`kprompt-count-start` / `kprompt-count-end`) and the `kprompt-size` phrase in *Use*; `SKILL.md`
carries the same figures between its own markers. Every day at 03:00 KST (18:00 UTC), and on a
manual `workflow_dispatch`, [`.github/workflows/sync-catalog-count.yml`](.github/workflows/sync-catalog-count.yml)
runs `scripts/sync_catalog_count.py`. It reads `GET https://k-prompt.ai.studio/api/v1/prompts`,
derives the figures from the JSON (`total`, `distributionType`, `isForSale`/`price`,
`executionSpec.outputType`, payload bytes), aborts without changing anything if the request fails
or `total` is 0/null, and rewrites, only where the text actually changes:

- this README — the count block (now with the snapshot date, payload size and a hidden
  `<!-- kprompt-snapshot:<fingerprint>;<date> -->` marker) and the `kprompt-size` phrase
  (whole-catalog size, byte count, listing count, date);
- `SKILL.md` — the `(N live listings, Korean-first)` phrase in the frontmatter description, the
  `verified YYYY-MM-DD` date and whole-catalog size phrase (between markers), and the
  `~NNN KB, the whole catalog` comment in the `web_fetch` example;
- `references/prompt-index.md` — regenerated with `scripts/kprompt.py index` (the same renderer).

The fingerprint hashes the regenerated index and the derived figures. While the catalog is
unchanged the stored snapshot date is kept, so nothing is committed; as soon as any listing or
figure changes, the date becomes that day (KST), `README.md` changes together with the index, and
the workflow commits everything as `github-actions[bot]` (the workflow step adds `README.md` and
`SKILL.md`; when running in Actions the script also `git add`s `references/prompt-index.md` so it
lands in the same commit). `references/catalog-fields.md`, the worked-example ids/date and the
single-listing size sample in `SKILL.md` are still updated by hand — re-check those before a
release.

Run it by hand:

```bash
gh workflow run sync-catalog-count.yml
python3 scripts/sync_catalog_count.py --dry-run   # show what would change; writes nothing
```

### Listing snapshot

`references/prompt-index.md` is refreshed by the same daily job: free listings first, then the paid
ones grouped by category. For an on-demand refresh:

```bash
python3 scripts/kprompt.py index > references/prompt-index.md
```

## Skill format notes

- Frontmatter: `name` (must equal the folder name, lowercase and hyphens), `description` used as the
  discovery trigger, `version`, `license: MIT-0`, `metadata.openclaw` for emoji/homepage.
- ClawHub publishes every skill under `MIT-0` and does not support per-skill licenses or pricing
  metadata — so this repository ships `MIT-0` and keeps all pricing in prose, not frontmatter.
- The skill declares no required environment variables or binaries: it is plain HTTPS reads, with
  `python3` (stdlib) or `curl` + `jq` as interchangeable paths.
