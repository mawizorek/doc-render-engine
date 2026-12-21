#!/usr/bin/env python3
"""One-shot migration (2026-12-21): stamp `binder: [..]` into uritp-docs page
frontmatter from a TSV map (path, id, binder).

Touches exactly one line per page: inserts `binder:` right after `id:`, or
merges into an existing inline `binder: [..]`. Nothing else is rewritten, and
line endings are preserved. A row whose frontmatter id does not match the map
is SKIPPED, never guessed. Idempotent: a rerun stamps nothing new.

stdout is the commit message, so the skip report lives in git history.
"""
import csv
import re
import sys
from pathlib import Path

ID_RE = re.compile(r"""^id:\s*["']?([^"'#\s]+)["']?\s*(#.*)?$""")
BINDER_RE = re.compile(r"^binder:\s*(.*)$")


def main(tsv, root):
    root = Path(root)
    stamped, current, skipped = [], [], []
    with open(tsv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        path, want_id = r["path"].strip(), r["id"].strip()
        want = [b.strip() for b in r["binder"].split(",") if b.strip()]
        p = root / path
        if not p.is_file():
            skipped.append(f"{path}: file not found")
            continue
        raw = p.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.split(nl)
        if lines[0].lstrip("\ufeff").strip() != "---":
            skipped.append(f"{path}: no frontmatter")
            continue
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is None:
            skipped.append(f"{path}: frontmatter never closes")
            continue
        id_idx = got_id = b_idx = None
        for i in range(1, end):
            m = ID_RE.match(lines[i])
            if m and id_idx is None:
                id_idx, got_id = i, m.group(1)
            if b_idx is None and BINDER_RE.match(lines[i]):
                b_idx = i
        if id_idx is None:
            skipped.append(f"{path}: no id line")
            continue
        if got_id != want_id:
            skipped.append(f"{path}: id is {got_id}, map says {want_id}")
            continue
        if b_idx is not None:
            val = BINDER_RE.match(lines[b_idx]).group(1).strip()
            if not (val.startswith("[") and val.endswith("]")):
                skipped.append(f"{path}: existing binder: is not an inline list")
                continue
            have = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
            merged = have + [b for b in want if b not in have]
            if merged == have:
                current.append(path)
                continue
            lines[b_idx] = f"binder: [{', '.join(merged)}]"
        else:
            lines.insert(id_idx + 1, f"binder: [{', '.join(want)}]")
        p.write_bytes(nl.join(lines).encode("utf-8"))
        stamped.append(path)

    out = [
        f"binders: stamp binder: on {len(stamped)} pages (engine migration 2026-12-21)",
        "",
        f"rows {len(rows)} · stamped {len(stamped)} · already current {len(current)} · skipped {len(skipped)}",
    ]
    if skipped:
        out += ["", "skipped:"] + [f"- {s}" for s in skipped]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
