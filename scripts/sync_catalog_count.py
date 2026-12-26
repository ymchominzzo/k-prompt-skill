#!/usr/bin/env python3
"""Sync the K-Prompt catalog snapshot in README.md, SKILL.md and references/prompt-index.md.

Run by .github/workflows/sync-catalog-count.yml (daily at 03:00 KST / 18:00 UTC and
on workflow_dispatch). Stdlib only, read-only against the API, no credentials.

    python3 scripts/sync_catalog_count.py
    python3 scripts/sync_catalog_count.py --api https://k-prompt.ai.studio/api/v1/prompts
    python3 scripts/sync_catalog_count.py --dry-run      # print the block, write nothing
    python3 scripts/sync_catalog_count.py --api file:///path/to/prompts.json
    python3 scripts/sync_catalog_count.py --date 2027-01-05   # pin the snapshot date (tests)

What it rewrites (only when the text actually changes)
  1. README.md — everything between <!-- kprompt-count-start --> and
     <!-- kprompt-count-end -->: total, free / paid split, paid price range, the
     executionSpec output-type breakdown, the snapshot date and payload size, plus a
     hidden <!-- kprompt-snapshot:<fingerprint>;<date> --> marker.  Also the
     <!-- kprompt-size-start --> ... <!-- kprompt-size-end --> phrase ("about 325 KB for
     the whole catalog (324,601 bytes for 81 listings on 2026-12-26)").
  2. SKILL.md — the frontmatter description phrase "(N live listings, Korean-first)",
     the <!-- kprompt-date-start --> ... <!-- kprompt-date-end --> date ("verified
     YYYY-MM-DD"), the <!-- kprompt-size-start --> ... <!-- kprompt-size-end --> phrase,
     and the "~NNN KB, the whole catalog" comment in the web_fetch example.
  3. references/prompt-index.md — regenerated with `scripts/kprompt.py index` (the same
     renderer, run as a subprocess; it does its own GET of the same public API).

Snapshot date and fingerprint
  The fingerprint is a short SHA-256 over the regenerated index plus the derived counts.
  If it equals the <!-- kprompt-snapshot:... --> marker already in README.md, the stored
  date is kept, so an unchanged catalog produces no diff (and no commit).  When anything
  changes, the date becomes today (KST, or --date), README.md changes together with the
  index, and the workflow commits.  The workflow's commit step only `git add`s README.md
  and SKILL.md, so when GITHUB_ACTIONS=true and the index changed this script also runs
  `git add references/prompt-index.md` to stage it for that same commit.

  Not automated: references/catalog-fields.md, the worked-example ids/date, and the
  single-listing size sample in SKILL.md — re-check those by hand before a release.

Safety
  The API response must be a JSON object with an integer `total` > 0, a non-empty
  `prompts` list, and len(prompts) == total. HTTP/timeout/JSON errors, a falsy or null
  `total`, a mismatch, or a failed `kprompt.py index` run abort the run with exit code 2
  and nothing is written.
  A missing/duplicated marker or a missing SKILL.md phrase aborts with exit code 1,
  also before anything is written.

Exit codes: 0 ok (updated or unchanged) · 1 local file/marker error · 2 API/data error
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_API = "https://k-prompt.ai.studio/api/v1/prompts"
UA = "k-prompt-skill-sync (+https://github.com/ymchominzzo/k-prompt-skill)"
START = "<!-- kprompt-count-start -->"
END = "<!-- kprompt-count-end -->"
SIZE_START = "<!-- kprompt-size-start -->"
SIZE_END = "<!-- kprompt-size-end -->"
DATE_START = "<!-- kprompt-date-start -->"
DATE_END = "<!-- kprompt-date-end -->"
SNAPSHOT_RE = re.compile(r"<!-- kprompt-snapshot:([0-9a-f]{8});(\d{4}-\d{2}-\d{2}) -->")
SKILL_COUNT = re.compile(r"\(\d[\d,]* live listings, Korean-first\)")
SKILL_KB = re.compile(r"(#\s*)~?\d+(?:\.\d+)? KB, the whole catalog")
OUTPUT_TYPES = ("text", "image", "text_and_image")
KST = timezone(timedelta(hours=9))
DEFAULT_INDEX = str(Path(__file__).resolve().parent.parent / "references" / "prompt-index.md")


def fetch(api, attempts=3, retry_delay=5.0):
    """Fetch and parse the catalog JSON -> (parsed payload, payload size in bytes).

    file:// URLs are allowed for offline tests.
    """
    if api.startswith("file://"):
        raw = Path(api[len("file://"):]).read_bytes()
        return json.loads(raw.decode("utf-8")), len(raw)
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(api, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read()
            return json.loads(raw.decode("utf-8")), len(raw)
        except Exception as e:  # HTTPError, URLError, timeout, bad JSON, bad encoding
            last = e
            if i + 1 < attempts:
                time.sleep(retry_delay)
    raise RuntimeError(f"catalog API request failed after {attempts} attempt(s): {last}")


def compute(data, nbytes):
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
        "bytes": nbytes,
    }


def won(n):
    return f"{n:,}원"


def kb(nbytes):
    """Payload size in decimal KB as the docs quote it (324,601 bytes -> 325)."""
    return max(1, round(nbytes / 1000))


def render_block(s, date, fp):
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
    lines.append(f"Snapshot {date} · {s['bytes']:,} bytes. <!-- kprompt-snapshot:{fp};{date} -->")
    lines.append(END)
    return "\n".join(lines)


def readme_size(s, date):
    return (
        f"about {kb(s['bytes'])} KB for the whole catalog "
        f"({s['bytes']:,} bytes for {s['total']} listings on {date})"
    )


def skill_size(s, date):
    return (
        f"**~{kb(s['bytes'])} KB for the whole catalog** "
        f"({s['bytes']:,} bytes for {s['total']} listings, measured {date})"
    )


def replace_block(text, block):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("README.md must contain the kprompt-count-start/end markers exactly once")
    i, j = text.index(START), text.index(END)
    if j < i:
        raise ValueError("README.md kprompt-count-end appears before kprompt-count-start")
    return text[:i] + block + text[j + len(END):]


def replace_between(text, start, end, inner, name):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"{name} must contain {start} / {end} markers exactly once each")
    i, j = text.index(start), text.index(end)
    if j < i:
        raise ValueError(f"{name}: {end} appears before {start}")
    return text[:i + len(start)] + inner + text[j:]


def replace_skill_count(text, total):
    new, n = SKILL_COUNT.subn(f"({total} live listings, Korean-first)", text)
    if n == 0:
        raise ValueError("SKILL.md description phrase '(N live listings, Korean-first)' not found")
    return new


def replace_skill_kb(text, n):
    new, hits = SKILL_KB.subn(lambda m: f"{m.group(1)}~{n} KB, the whole catalog", text)
    if hits != 1:
        raise ValueError(
            f"SKILL.md needs exactly one '# ~NNN KB, the whole catalog' comment, found {hits}"
        )
    return new


def generate_index(kprompt_py, api, attempts=3, retry_delay=5.0):
    """Run `scripts/kprompt.py index` (the same renderer) and return its markdown stdout."""
    cmd = [sys.executable, str(kprompt_py), "index"]
    if api != DEFAULT_API:
        cmd += ["--api", api]
    last = ""
    for i in range(attempts):
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout.decode("utf-8")
        last = p.stderr.decode("utf-8", "replace").strip() or f"exit code {p.returncode}"
        if i + 1 < attempts:
            time.sleep(retry_delay)
    raise RuntimeError(f"scripts/kprompt.py index failed after {attempts} attempt(s): {last}")


def fingerprint(index_text, stats):
    payload = index_text + "\n" + json.dumps(stats, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]


def stage_index(index_path):
    """In GitHub Actions, stage the regenerated index for the workflow's commit step.

    The workflow only runs `git add README.md SKILL.md` before `git commit`, so anything
    else it should carry has to be in the git index already.
    """
    repo = index_path.resolve().parent.parent
    subprocess.run(["git", "-C", str(repo), "add", "--", str(index_path.resolve())], check=True)


def main():
    ap = argparse.ArgumentParser(description="Sync the K-Prompt catalog snapshot from the public API")
    ap.add_argument("--api", default=DEFAULT_API, help="catalog JSON URL (or file:// for tests)")
    ap.add_argument("--readme", default="README.md")
    ap.add_argument("--skill", default="SKILL.md")
    ap.add_argument("--index", default=DEFAULT_INDEX, help="path of references/prompt-index.md")
    ap.add_argument("--date", help="snapshot date YYYY-MM-DD (default: today KST when the snapshot changes)")
    ap.add_argument("--dry-run", action="store_true", help="print the computed block; write nothing")
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--retry-delay", type=float, default=5.0)
    a = ap.parse_args()

    try:
        stats = compute(*fetch(a.api, a.attempts, a.retry_delay))
    except Exception as e:
        print(f"sync-catalog-count: ABORT — {e}", file=sys.stderr)
        return 2

    print("catalog stats: " + json.dumps(stats, ensure_ascii=False))

    kprompt_py = Path(__file__).resolve().with_name("kprompt.py")
    if not kprompt_py.is_file():
        print(f"sync-catalog-count: ABORT — helper not found: {kprompt_py}", file=sys.stderr)
        return 1
    try:
        index_new = generate_index(kprompt_py, a.api, a.attempts, a.retry_delay)
    except Exception as e:
        print(f"sync-catalog-count: ABORT — {e}", file=sys.stderr)
        return 2

    fp = fingerprint(index_new, stats)
    readme_path, skill_path, index_path = Path(a.readme), Path(a.skill), Path(a.index)

    # Validate every target before writing any of them.
    try:
        readme_old = readme_path.read_text(encoding="utf-8")
        skill_old = skill_path.read_text(encoding="utf-8")
        try:
            index_old = index_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            index_old = None

        m = SNAPSHOT_RE.search(readme_old)
        prev_fp, prev_date = (m.group(1), m.group(2)) if m else (None, None)
        if prev_fp == fp and prev_date and not a.date:
            date = prev_date
        else:
            date = a.date or datetime.now(KST).date().isoformat()

        block = render_block(stats, date, fp)
        readme_new = replace_between(
            replace_block(readme_old, block),
            SIZE_START, SIZE_END, readme_size(stats, date), "README.md",
        )
        skill_new = replace_skill_count(skill_old, stats["total"])
        skill_new = replace_between(skill_new, DATE_START, DATE_END, f"verified {date}", "SKILL.md")
        skill_new = replace_between(skill_new, SIZE_START, SIZE_END, skill_size(stats, date), "SKILL.md")
        skill_new = replace_skill_kb(skill_new, kb(stats["bytes"]))
    except Exception as e:
        print(f"sync-catalog-count: ABORT — {e}", file=sys.stderr)
        return 1

    updates = [
        (readme_path, readme_old, readme_new),
        (skill_path, skill_old, skill_new),
        (index_path, index_old, index_new),
    ]

    if a.dry_run:
        print(block)
        print(f"dry-run: snapshot {date}, fingerprint {fp}")
        for path, old, new in updates:
            print(f"dry-run: {path} would {'update' if new != old else 'stay unchanged'}")
        return 0

    index_changed = False
    for path, old, new in updates:
        if new == old:
            print(f"unchanged: {path}")
        else:
            path.write_text(new, encoding="utf-8")
            print(f"updated: {path}")
            if path == index_path:
                index_changed = True

    if index_changed and os.environ.get("GITHUB_ACTIONS") == "true":
        try:
            stage_index(index_path)
        except Exception as e:
            print(f"sync-catalog-count: ABORT — could not stage {index_path}: {e}", file=sys.stderr)
            return 1
        print(f"staged for the workflow commit: {index_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
