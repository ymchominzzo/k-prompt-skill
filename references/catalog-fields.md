# K-Prompt catalog API — field reference

Verified against the live API on **2026-12-19** (78 listings). Re-check before relying on a
detail; the platform changes.

## Endpoints

```
GET https://k-prompt.ai.studio/api/v1/prompts            -> { success, total, prompts: [ ... ] }
GET https://k-prompt.ai.studio/api/v1/prompts/{id}       -> { success, prompt: { ... } }
GET https://k-prompt.ai.studio/api/v1/prompts/{id}/image -> image/jpeg (200) | 404
GET https://k-prompt.ai.studio/api/v1/content/{id}       -> { success, content } | 403 | 404
```

Payload sizes measured 2026-12-19: the **list** is **156,446 bytes** for 78 rows (~2.0 KB a row);
a **single-listing** response is 0.9–4 KB, or ~150 KB when that id has a thumbnail still embedded as
base64 (see `imageUrl` below); one thumbnail is ~110 KB of JPEG (666×1000).

The three JSON endpoints are anonymous (no `Authorization`, no `x-api-key`), CORS-open
(`access-control-allow-origin: *`), and return `application/json`; `/image` follows the same open
access but returns `image/jpeg`. Reading is free; there is nothing to register.

### `/api/v1/content/{id}` — the original text

| Status | Body | Meaning |
| --- | --- | --- |
| 200 | `{success: true, content: "..."}` | Public body — every free listing whose text lives on the server. 15 of the 16 free listings today (286–12,975 chars) |
| 403 | `{error: "본문 열람 권한이 없습니다. 먼저 구매나 소장을 완료해주세요."}` | Paid or locked. The platform deliberately does not send paid bodies to the browser before purchase |
| 404 | `{error: "본문 내용을 찾을 수 없습니다."}` | No server-side body for this row — the web client falls back to Firestore, so only the page shows it. Today this is the free listing `Ppkpl4mxQAikO7i8TdCU` (여행플래너) |

Send no credentials. A 403 is a closed door, not a prompt to try tokens or other ids.

Known gaps: no `?q=` search, no `?limit=`/`?page=` paging (they are ignored and all rows come back),
and the detail payload's `prompt.id` is always `""` — use the id from the URL or the list row.

## List row fields

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | Not one format: `prompt_1796830350583_6m1bpnppc`, `Ppkpl4mxQAikO7i8TdCU`, `ap-ai-soul-portrait`, `p8`, `f1`. Always use it verbatim in URLs |
| `title` | string | Korean, up to 69 chars; often carries a `[분야]` prefix |
| `description` | string | Korean marketing copy, up to ~414 chars, may contain newlines |
| `category` | string | **Free-form, not normalized** — `System Prompt`, `Skill Set`, `Harness`, `Lifestyle` and `라이프스타일`, `IT/개발` and `개발`, `Other` and `기타` all coexist. Match loosely |
| `distributionType` | enum | `FREE` · `PROMPT_SALE` · `EXECUTION_ONLY` · `EXECUTION_AND_PROMPT_SALE` |
| `isForSale` | bool | `true` = the original is sold for KRW |
| `price` | number | KRW for the original text; `0` when not for sale. Today: 0 (execution-only), then 100–500원, 3,000원 ×34, 9,900 / 10,000 / 19,900원, 40,000원 ×2 |
| `executionPrice` | number | **Legacy and unreliable** — mostly `0` even where the UI charges 10P. Ignore it and use the platform rule (10P single / 20P combo) |
| `allowSingleExecution` | bool | `false` on 36 listings = no single run offered |
| `isExecutionDisabled` | bool | `true` on the same 36 listings |
| `executionSpec` | object? | Present on 49/78. Absent = treat as `text`, 10P |
| `executionSpec.outputType` | enum | `text` (32) · `image` (12) · `text_and_image` (5) |
| `executionSpec.textInput` | enum | `required` on 48 of 49 today (`optional` on 1) |
| `executionSpec.imageInput` | enum | `none` (47) · `optional` (1) · `required` (1) |
| `executionSpec.useSeed` | bool | image reproducibility flag |
| `executionSpec.imageOutputMode` | enum | `image_only` · `image_with_caption` · `image_with_in_image_text` |
| `keywords` | string[] | Korean tags; useful for search. Sometimes empty |
| `authorName` / `authorRole` | string | `갈리자` appears as both `ADMIN` and `USER` |
| `sellerType` | enum | `official` · `normal` |
| `braincellTier` | enum | `master` · `cell` |
| `createdAt` / `updatedAt` | ISO 8601 | Some legacy rows carry old dates |
| `likes`, `views`, `downloads`, `rating`, `reviewCount` | number | Mostly 0 today; do not present as social proof |
| `prerequisites` | object? | 53/78: `requiresPaidApiKey`, `requiresSubscription`, `requiredModelOrService`, `estimatedExternalCost`, `requiredMcpOrTools`, `environmentNotice` — mostly empty/false; today 1 listing sets `requiresPaidApiKey` true (「성격까지 설계된 비서 — 맞춤형 에이전트 설계 키트」, CellMath-linked) and 1 sets `requiresSubscription` true (「시니어 코딩 하네스 v2」, external coding-agent subscription) |
| `requiresOwnApiKey` | bool | **`false` on 77/78** — the platform engine runs it; the one `true` row is the CellMath-linked assistant kit (「성격까지 설계된 비서 — 맞춤형 에이전트 설계 키트」) that asks for its own CellMath account and API key or OAuth 2.1 |
| `isSkillSetType` | bool | 19/78 are multi-step skill packs |
| `isBlackbox` | bool | 1 listing; body never exposed |
| `exposeApi` | bool | `true` everywhere |
| `kUnit` | object? | 55/78. `{mode: creative|strict, rules:{model,license}, availability:{hasJob,hasInputs,...}}` (creative 30, strict 19); 6 older rows use `{job,in,out,rules,steps,demo,done,fail,usage}` |
| `imageUrl` | string? | 30/78. In the **list** it is a relative path `/api/v1/prompts/{id}/image` (29 rows) or an absolute Unsplash URL (1 row) — prepend `https://k-prompt.ai.studio` to relative values to get the JPEG. `GET /api/v1/prompts/{id}` still returns the thumbnail as a base64 `data:` URI for those ids, which is what makes that response ~150 KB. No base64 anywhere in the list |

## Detail response additions

| Field | Notes |
| --- | --- |
| `content` | **Usually absent from the metadata endpoints.** Fetch the body from `/api/v1/content/{id}` instead; the one listing that does include it here is an outlier, not a rule |
| `id` | Always `""` — a response bug. Keep the id you asked with |

## What the numbers mean in money

- Execution is charged in platform points: **10P** single text or single image, **20P** text+image
  (both must succeed; failure or an empty response = 0P).
- 1P ≒ 30원 of service value (points are charged with VAT and fee on top when bought in the app).
- Buying the original of a paid listing is a separate one-time KRW card payment, 100–40,000원,
  and is not bought with points.

## Categories seen today (raw values, 78 rows)

`System Prompt` 38 · `Skill Set` 18 · `Lifestyle` 4 · `Harness` 3 · `Other` 2 ·
`라이프스타일` 2 · `IT/개발`, `개발`, `마케팅/크리에이터`, `영업/마케팅`, `사무/행정`, `회계/세무`,
`서비스업`, `소매업`, `음식점`, `아트 & 디자인`, `기타` 1 each.

A category-filtered human page is `https://k-prompt.ai.studio/?view=prompts&cat={category}`
(URL-encode spaces, e.g. `cat=Skill%20Set`).
