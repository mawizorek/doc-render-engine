"""Stage 09 support: `created` and `updated` on every page in /doc-index.json.

Milo, 2026-12-20: the newest-pages feed (binder-nav section 3, step 5) needs
dates, and git already has them. ONE `git log` over the content checkout,
newest first: the first commit seen for a file is its `updated`, the last is
its `created`. Renames are followed by name only, so a moved file restarts its
`created` date. Good enough for "what's new", wrong for an audit.

Adding keys to the index is allowed (docindex.py: renaming or removing one is
what breaks peers). A shallow clone gives wrong `created` dates, so this
refuses to write any when the checkout is shallow; publish.yml checks out with
`fetch-depth: 0`.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import state


def _git(content: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(content), *args], capture_output=True,
                         text=True, timeout=60)
    return out.stdout if out.returncode == 0 else ""


def dates(content: Path) -> dict:
    """{src_uri: (created, updated)} as ISO strings, or {} when git can't say."""
    if _git(content, "rev-parse", "--is-shallow-repository").strip() != "false":
        return {}
    log = _git(content, "log", "--format=@%cI", "--name-only", "--", "*.md")
    seen: dict = {}
    stamp = ""
    for line in log.splitlines():
        if line.startswith("@"):
            stamp = line[1:].strip()
        elif line.strip() and stamp:
            src = line.strip()
            if src in seen:
                seen[src] = (stamp, seen[src][1])
            else:
                seen[src] = (stamp, stamp)
    return seen


def stamp_pages() -> int:
    """Add created/updated to state.PAGES entries. Returns how many got dates."""
    root = os.environ.get("DOCRENDER_CONTENT", "")
    if not root:
        return 0
    got = dates(Path(root))
    if not got:
        return 0
    by_id = {str((m or {}).get("id") or "").strip(): src for src, m in state.BY_SRC.items()}
    n = 0
    for pid, entry in state.PAGES.items():
        src = by_id.get(pid)
        if src and src in got and isinstance(entry, dict):
            entry["created"], entry["updated"] = got[src]
            n += 1
    return n
