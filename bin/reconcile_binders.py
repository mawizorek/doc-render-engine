#!/usr/bin/env python3
"""Reconcile bot: write page-side `binder:` claims into their binders' `chain:`.

Spec: `specs/binder-nav.md` N5 (2026-12-20). Runs against a CONTENT checkout:

    python bin/reconcile_binders.py <content_dir>           # dry run, prints the plan
    python bin/reconcile_binders.py <content_dir> --write   # edits the binder files

Rules:
- Appends only. Never reorders, never removes, never touches a page body.
- New ids go under a `section: Unsorted` header at the END of the chain. The
  header is added only when the chain's last section isn't already Unsorted.
- Edits the frontmatter TEXT, not a re-dump of parsed YAML, so comments and
  key order survive.
- A flow-style chain (`chain: [a, b]`) is reported and skipped: hand edit.
- Exit 0 always on a clean plan; the build, not the bot, owns failures.

Commit policy (Dexter, 2026-12-20): the publish workflow commits the result
straight to the content repo's default branch. Chain-only diffs; a PR per new
page is friction nobody clears.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docrender import bindertree, state  # noqa: E402

_FM = re.compile(r"\A---[ \t]*\n(.*?\n)---[ \t]*(\n|\Z)", re.S)


def _frontmatter(text: str):
    m = _FM.match(text)
    if not m:
        return None, None
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return None, None
    return (meta if isinstance(meta, dict) else None), m


def load(content: Path) -> dict:
    """{src_uri: (meta, text)} for every markdown file with frontmatter."""
    out = {}
    for path in sorted(content.rglob("*.md")):
        rel = path.relative_to(content).as_posix()
        if rel.startswith(".") or "/." in rel:
            continue
        text = path.read_text(encoding="utf-8")
        meta, _ = _frontmatter(text)
        if meta is not None:
            out[rel] = (meta, text)
    return out


def plan(files: dict) -> dict:
    """{binder src: [ids to append]}."""
    state.BY_SRC = {src: meta for src, (meta, _) in files.items()}
    state.REPORT = {}
    state.INSTANCE = {}
    got = bindertree.build(strict=False)
    return {b["src"]: list(b["unsorted"]) for b in got["binders"].values() if b["unsorted"]}


def _last_section(chain) -> str:
    last = ""
    for item in chain if isinstance(chain, list) else []:
        if isinstance(item, dict) and item.get("section"):
            last = str(item["section"]).strip()
    return last


def patch(text: str, ids: list) -> str | None:
    """Append ids to the frontmatter `chain:` block. None = can't patch safely."""
    meta, m = _frontmatter(text)
    if meta is None:
        return None
    fm = m.group(1)
    lines = fm.splitlines(keepends=True)
    chain = meta.get("chain")
    header = _last_section(chain) != bindertree.UNSORTED

    start = next((i for i, l in enumerate(lines) if re.match(r"chain\s*:", l)), None)
    if start is None:
        block = ["chain:\n"]
        if header:
            block.append("  - section: " + bindertree.UNSORTED + "\n")
        block += ["  - " + i + "\n" for i in ids]
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        new_fm = "".join(lines + block)
    else:
        if re.match(r"chain\s*:\s*\S", lines[start]):
            return None  # flow style or scalar: hand edit
        end = start + 1
        indent = None
        while end < len(lines):
            l = lines[end]
            if l.strip() == "" or l[0] in " \t-":
                if indent is None and l.lstrip().startswith("-"):
                    indent = l[: len(l) - len(l.lstrip())]
                end += 1
                continue
            break
        while end > start + 1 and lines[end - 1].strip() == "":
            end -= 1
        pad = indent if indent is not None else "  "
        block = []
        if header:
            block.append(pad + "- section: " + bindertree.UNSORTED + "\n")
        block += [pad + "- " + i + "\n" for i in ids]
        if not lines[end - 1].endswith("\n"):
            lines[end - 1] += "\n"
        new_fm = "".join(lines[:end] + block + lines[end:])

    out = text[: m.start(1)] + new_fm + text[m.end(1):]
    check, _ = _frontmatter(out)
    if check is None:
        return None
    flat = [str(i) for i in (check.get("chain") or []) if not isinstance(i, dict)]
    if flat[-len(ids):] != ids:
        return None  # the patch didn't land where intended; refuse
    return out


def main(argv: list) -> int:
    if not argv:
        print(__doc__)
        return 2
    content = Path(argv[0])
    write = "--write" in argv[1:]
    files = load(content)
    todo = plan(files)
    if not todo:
        print("reconcile: nothing to do.")
        return 0
    for src, ids in sorted(todo.items()):
        _, text = files[src]
        new = patch(text, ids)
        if new is None:
            print("reconcile: SKIPPED " + src + " (flow-style or unparseable chain). "
                  "Hand-add: " + ", ".join(ids))
            continue
        print("reconcile: " + src + " += " + ", ".join(ids))
        if write:
            (content / src).write_text(new, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
