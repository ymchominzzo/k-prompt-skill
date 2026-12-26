# K-Prompt catalog API — field reference

Verified against the live API on **2026-12-26** (81 listings). Re-check before relying on a
detail; the platform changes.

## Endpoints

```
GET https://k-prompt.ai.studio/api/v1/prompts            -> { success, total, prompts: [ ... ] }
GET https://k-prompt.ai.studio/api/v1/prompts/{id}       -> { success, prompt: { ... } }
GET https://k-prompt.ai.studio/api/v1/prompts/{id}/image -> image/jpeg (200) | 404
GET https://k-prompt.ai.studio/api/v1/content/{id}       -> { success, content } | 403 | 404
```

Payload sizes measured 2026-12-26: the **list** is **324,601 bytes** for 81 rows (~4.0 KB a row) —
it grew because rows now carry `authorAvatar` (a value on 78 of 81 rows; 3 rows embed it as a base64
`data:` URI, ~143 KB of characters in total). A **single-listing** response sampled the same day
was 0.9–55 KB, the large end again being an embedded `authorAvatar`; thumbnails sampled via
`/image` were 53–149 KB of JPEG (1000×563).

The three JSON endpoints are anonymous (no `Authorization`, no `x-api-key`), CORS-open
(`access-control-allow-origin: *`), and return `application/json`; `/image` follows the same open
access but returns `image/jpeg`. Reading is free; there is nothing to register.

### `/api/v1/content/{id}` — the original text

| Status | Body | Meaning |
| --- | --- | --- |
| 200 | `{success: true, content: "..."}` | Public body — every free listing whose text lives on the server. 18 of the 19 `FREE` listings today (286–12,975 chars); the one `EXECUTION_ONLY` row (price 0) returns 403 here |
| 403 | `{error: "본문 열람 권한이 없습니다. 먼저 구매나 소장을 완료해주세요."}` | Paid or locked. The platform deliberately does not send paid bodies to the browser before purchase. The `EXECUTION_ONLY` row answers 403 with its own message (`원문 비공개(실행 전용) 상품이므로 원문 조회가 차단되었습니다. 실행 엔진을 이용해주세요.`) |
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
| `price` | number | KRW for the original text; `0` on 20 rows (19 `FREE` + 1 execution-only). Today: 100–500원 ×20, 3,000원 ×34, 9,900원 ×2, 10,000원 ×2, 19,900원 ×1, 40,000원 ×2 |
| `executionPrice` | number | `0` on 36 rows (= the 36 execution-disabled rows), `10` on 28 rows, `20` on 17 rows (2026-12-26). Still prefer the platform rule (10P single / 20P combo) over trusting this field |
| `allowSingleExecution` | bool | `false` on 36 listings = no single run offered |
| `isExecutionDisabled` | bool | `true` on the same 36 listings |
| `executionSpec` | object? | Present on 52/81. Absent = treat as `text`, 10P |
| `executionSpec.outputType` | enum | `text` (35) · `image` (12) · `text_and_image` (5) |
| `executionSpec.textInput` | enum | `required` on 51 of 52 today (`optional` on 1) |
| `executionSpec.imageInput` | enum | `none` (50) · `optional` (1) · `required` (1) |
| `executionSpec.useSeed` | bool | image reproducibility flag |
| `executionSpec.imageOutputMode` | enum | `image_only` · `image_with_caption` · `image_with_in_image_text` |
| `keywords` | string[] | Korean tags; useful for search. Sometimes empty |
| `authorName` / `authorRole` | string | `갈리자` appears as both `ADMIN` and `USER` |
| `sellerType` | enum | `official` · `normal` |
| `braincellTier` | enum | `master` · `cell` |
| `createdAt` / `updatedAt` | ISO 8601 | Some legacy rows carry old dates |
| `likes`, `views`, `downloads`, `rating`, `reviewCount` | number | Mostly 0 today; do not present as social proof |
| `prerequisites` | object? | 56/81: `requiresPaidApiKey`, `requiresSubscription`, `requiredModelOrService`, `estimatedExternalCost`, `requiredMcpOrTools`, `environmentNotice` — mostly empty/false; today 1 listing sets `requiresPaidApiKey` true (「성격까지 설계된 비서 — 맞춤형 에이전트 설계 키트」, CellMath-linked) and 1 sets `requiresSubscription` true (「시니어 코딩 하네스 v2」, external coding-agent subscription) |
| `requiresOwnApiKey` | bool | **`false` on 80/81** — the platform engine runs it; the one `true` row is the CellMath-linked assistant kit (「성격까지 설계된 비서 — 맞춤형 에이전트 설계 키트」) that asks for its own CellMath account and API key or OAuth 2.1 |
| `isSkillSetType` | bool | 19/81 are multi-step skill packs |
| `isBlackbox` | bool | 1/81; body never exposed |
| `exposeApi` | bool | `true` on 81/81 |
| `kUnit` | object? | 58/81 — `mode` creative 29, strict 23, none 6. Modern shape `{mode, rules:{model,license}, availability:{hasJob,hasInputs,...}}` on 43 rows (creative 29, strict 14); 9 legacy rows carry the flat `{job,in,out,rules,steps,demo,done,fail,usage}` alongside `mode: strict` (7 with all nine keys — 4 of those also `autoEvalStatus` — 1 without `fail`, 1 sparse stub `{rules,job,in,out,version,demo}`); 6 rows have no `mode`, only `{demo: {before: "", after: ""}}` |
| `imageUrl` | string? | 29/81. In the **list** it is a relative path `/api/v1/prompts/{id}/image` (28 rows) or an absolute Unsplash URL (1 row) — prepend `https://k-prompt.ai.studio` to relative values to get the JPEG. Thumbnails are not embedded in the list or in a detail response; the base64 found in today's payload is `authorAvatar` (next row) |
| `authorAvatar` | string? | A value on 78/81 rows: an absolute Unsplash URL on 75 rows, a base64 `data:` URI on 3 rows (47,575 chars each, ~143 KB in total — the three `갑오징어` free listings); absent on 3 rows. This is what roughly doubled the list payload |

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

## Categories seen today (raw values, 81 rows)

`System Prompt` 40 · `Skill Set` 18 · `Harness` 4 · `Lifestyle` 4 · `Other` 2 ·
`라이프스타일` 2 · `IT/개발`, `마케팅/크리에이터`, `기타`, `회계/세무`, `영업/마케팅`, `사무/행정`,
`서비스업`, `소매업`, `개발`, `아트 & 디자인`, `음식점` 1 each (17 categories).

A category-filtered human page is `https://k-prompt.ai.studio/?view=prompts&cat={category}`
(URL-encode spaces, e.g. `cat=Skill%20Set`).
