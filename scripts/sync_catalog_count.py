#!/usr/bin/env python3
"""Sync the K-Prompt catalog counts in README.md and SKILL.md from the public API.

Run by .github/workflows/sync-catalog-count.yml (daily at 03:00 KST / 18:00 UTC and
on workflow_dispatch). Stdlib only, read-only against the API, no credentials.

    python3 scripts/sync_catalog_count.py
    python3 scripts/sync_catalog_count.py --api https://k-prompt.ai.studio/api/v1/prompts
    python3 scripts/sync_catalog_count.py --dry-run      # print the block, write nothing
    python3 scripts/sync_catalog_count.py --api file:///path/to/prompts.json

What it rewrites (only when the text actually changes)
  1. README.md — everything between <!-- kprompt-count-start --> and
     <!-- kprompt-count-end -->: total, free / paid split, paid price range and the
     executionSpec output-type breakdown.
  2. SKILL.md — the frontmatter description phrase "(N live listings, Korean-first)"
     is renumbered to the current total.

Safety
  The API response must be a JSON object with an integer `total` > 0, a non-empty
  `prompts` list, and len(prompts) == total. HTTP/timeout/JSON errors, a falsy or null
  `total`, or a mismatch abort the run with exit code 2 and nothing is written.
  A missing/duplicated marker or a missing SKILL.md phrase aborts with exit code 1,
  also before anything is written.

Exit codes: 0 ok (updated or unchanged) · 1 local file/marker error · 2 API/data error
"""

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

DEFAULT_API = "https://k-prompt.ai.studio/api/v1/prompts"
UA = "k-prompt-skill-sync (+https://github.com/ymchominzzo/k-prompt-skill)"
START = "<!-- kprompt-count-start -->"
END = "<!-- kprompt-count-end -->"
SKILL_COUNT = re.compile(r"\(\d[\d,]* live listings, Korean-first\)")
OUTPUT_TYPES = ("text", "image", "text_and_image")


def fetch(api, attempts=3, retry_delay=5.0):
    """Fetch and parse the catalog JSON. file:// URLs are allowed for offline tests."""
    if api.startswith("file://"):
        return json.loads(Path(api[len("file://"):]).read_text(encoding="utf-8"))
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(api, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read().decode("utf-8")
            return json.loads(body)
        except Exception as e:  # HTTPError, URLError, timeout, bad JSON, bad encoding
            last = e
            if i + 1 < attempts:
                time.sleep(retry_delay)
    raise RuntimeError(f"catalog API request failed after {attempts} attempt(s): {last}")


def compute(data):
    """Validate the API payload and derive the counts the docs quote."""
    if not isinstance(data, dict):
        raise ValueError("API response is not a JSON object")
    if data.get("success") is False:
        raise ValueError("API response has success=false")
    total = data.get("total")
    prompts = data.get("prompts")
    if isinstance(total, bool) or not isinstance(total, int) or total <= 0:
        raise ValueError(f"invalid total: {total!r}")
    if not isinstance(prompts, list) or not prompts:
        raise ValueError("prompts list is missing or empty")
    if len(prompts) != total:
        raise ValueError(f"total ({total}) != len(prompts) ({len(prompts)})")

    def is_free(p):
        return p.get("distributionType") == "FREE" or (
            not p.get("isForSale") and not (p.get("price") or 0)
        )

    free = sum(1 for p in prompts if is_free(p))
    paid = total - free
    priced = sum(1 for p in prompts if not is_free(p) and (p.get("price") or 0) > 0)
    exec_only = sum(1 for p in prompts if p.get("distributionType") == "EXECUTION_ONLY")

    explicit = 0
    output_types = {t: 0 for t in OUTPUT_TYPES}
    for p in prompts:
        spec = p.get("executionSpec")
        t = spec.get("outputType") if isinstance(spec, dict) else None
        if t in output_types:
            explicit += 1
        else:
            t = "text"  # no executionSpec = plain text at 10P
        output_types[t] += 1

    prices = sorted(p["price"] for p in prompts if not is_free(p) and (p.get("price") or 0) > 0)
    common = None
    if prices:
        seen = {}
        for v in prices:
            seen[v] = seen.get(v, 0) + 1
        common = max(seen, key=lambda v: (seen[v], -v))

    return {
        "total": total,
        "free": free,
        "paid": paid,
        "priced": priced,
        "exec_only": exec_only,
        "explicit": explicit,
        "output_types": output_types,
        "price_min": prices[0] if prices else 0,
        "price_max": prices[-1] if prices else 0,
        "price_common": common or 0,
    }


def won(n):
    return f"{n:,}원"


def render_block(s):
    paid_detail = f"{s['priced']} with a KRW price"
    unpriced = s["paid"] - s["priced"]
    if unpriced:
        if unpriced == s["exec_only"]:
            paid_detail += f", {unpriced} execution-only"
        else:
            paid_detail += f", {unpriced} without a KRW price"
    lines = [
        START,
        "**Catalog snapshot (auto-synced daily from `GET https://k-prompt.ai.studio/api/v1/prompts`):**",
        f"**{s['total']} listings** — **{s['free']} free**, **{s['paid']} paid** ({paid_detail}).",
    ]
    if s["price_max"] > 0:
        lines.append(
            f"Paid originals {won(s['price_min'])}–{won(s['price_max'])} "
            f"(most common {won(s['price_common'])})."
        )
    ot = s["output_types"]
    lines.append(
        f"Output types: text {ot['text']} · image {ot['image']} · text_and_image {ot['text_and_image']} "
        f"({s['explicit']} listings carry an explicit `executionSpec`; the rest default to text at 10P)."
    )
    lines.append(END)
    return "\n".join(lines)


def replace_block(text, block):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("README.md must contain the kprompt-count-start/end markers exactly once")
    i, j = text.index(START), text.index(END)
    if j < i:
        raise ValueError("README.md kprompt-count-end appears before kprompt-count-start")
    return text[:i] + block + text[j + len(END):]


def replace_skill_count(text, total):
    new, n = SKILL_COUNT.subn(f"({total} live listings, Korean-first)", text)
    if n == 0:
        raise ValueError("SKILL.md description phrase '(N live listings, Korean-first)' not found")
    return new


def main():
    ap = argparse.ArgumentParser(description="Sync K-Prompt catalog counts from the public API")
    ap.add_argument("--api", default=DEFAULT_API, help="catalog JSON URL (or file:// for tests)")
    ap.add_argument("--readme", default="README.md")
    ap.add_argument("--skill", default="SKILL.md")
    ap.add_argument("--dry-run", action="store_true", help="print the computed block; write nothing")
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--retry-delay", type=float, default=5.0)
    a = ap.parse_args()

    try:
        stats = compute(fetch(a.api, a.attempts, a.retry_delay))
    except Exception as e:
        print(f"sync-catalog-count: ABORT — {e}", file=sys.stderr)
        return 2

    print("catalog stats: " + json.dumps(stats, ensure_ascii=False))
    block = render_block(stats)

    if a.dry_run:
        print(block)
        return 0

    # Validate every target before writing any of them.
    try:
        readme = Path(a.readme)
        skill = Path(a.skill)
        updates = [
            (readme, readme.read_text(encoding="utf-8"), replace_block(readme.read_text(encoding="utf-8"), block)),
            (skill, skill.read_text(encoding="utf-8"),
             replace_skill_count(skill.read_text(encoding="utf-8"), stats["total"])),
        ]
    except Exception as e:
        print(f"sync-catalog-count: ABORT — {e}", file=sys.stderr)
        return 1

    for path, old, new in updates:
        if new == old:
            print(f"unchanged: {path}")
        else:
            path.write_text(new, encoding="utf-8")
            print(f"updated: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
