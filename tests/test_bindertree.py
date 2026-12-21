"""binder-nav: bindertree.build(), shadow(), the reconcile bot, the unlisted scrub.

Spec: specs/binder-nav.md. No MkDocs needed.

Run: `python -m pytest tests/test_bindertree.py` (or `python tests/test_bindertree.py`).
"""

import gzip
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "bin"))

from docrender import bindertree, state, unlistedout  # noqa: E402
import reconcile_binders as bot  # noqa: E402

PAGES = {
    "BINDER/root.md": {"id": "binder-root", "title": "Home", "type": "binder", "status": "public",
                       "chain": ["binder-shop", "binder-foh"]},
    "BINDER/unfiled.md": {"id": "binder-unfiled", "title": "Unfiled", "type": "binder",
                          "status": "unlisted", "chain": []},
    "BINDER/shop.md": {"id": "binder-shop", "title": "Shop", "type": "binder", "status": "public",
                       "chain": [{"section": "Safety"}, "policy-fire", "binder-tools"]},
    "BINDER/tools.md": {"id": "binder-tools", "title": "Tools", "type": "binder", "status": "public",
                        "binder": "binder-shop", "chain": ["policy-saw"]},
    "BINDER/foh.md": {"id": "binder-foh", "title": "FOH", "type": "binder", "status": "public",
                      "chain": ["policy-fire"]},
    "p/fire.md": {"id": "policy-fire", "title": "Fire", "status": "public",
                  "binder": ["binder-shop", "binder-foh"]},
    "p/saw.md": {"id": "policy-saw", "title": "Saw", "status": "public", "binder": "binder-tools"},
    "p/ladders.md": {"id": "policy-ladders", "title": "Ladders", "status": "public",
                     "binder": "binder-shop"},          # claim the chain lacks
    "p/stray.md": {"id": "stray", "title": "Stray", "status": "public"},   # no claim, no chain
    "p/secret.md": {"id": "secret", "title": "Secret", "status": "unlisted",
                    "binder": "binder-foh"},             # member, never drawn
}


def _setup(extra=None):
    state.BY_SRC = {k: dict(v) for k, v in PAGES.items()}
    state.BY_SRC.update(extra or {})
    state.REPORT = {}
    state.INSTANCE = {}


def test_membership_union_and_home():
    _setup()
    got = bindertree.build(strict=False)
    t = got["binders"]
    assert t["binder-shop"]["unsorted"] == ["policy-ladders"]
    assert t["binder-foh"]["unsorted"] == ["secret"]
    assert t["binder-unfiled"]["unsorted"] == ["stray"]
    assert got["home"]["policy-fire"] == "binder-shop"
    assert got["home"]["binder-tools"] == "binder-shop"
    assert got["home"]["binder-shop"] == "binder-root"   # listed, unclaimed: chain is the claim
    assert got["failures"] == []


def test_drawn_nests_and_hides_unlisted():
    _setup()
    t = bindertree.build(strict=False)["binders"]
    rows = bindertree.drawn(t, "binder-root")
    assert (0, "binder", "Shop") in rows and (1, "section", "Safety") in rows
    assert (2, "page", "Saw") in rows                      # nested binder branch
    assert (1, "section", "Unsorted") in rows and (1, "page", "Ladders") in rows
    assert not any(label == "Secret" for _, _, label in rows)


def test_dead_id_missing_binder_flag_and_cycle_fail():
    _setup({
        "BINDER/a.md": {"id": "binder-a", "type": "binder", "status": "public",
                        "chain": ["binder-b", "nope"]},
        "BINDER/b.md": {"id": "binder-b", "type": "binder", "status": "public",
                        "chain": ["binder-a"]},
        "p/old.md": {"id": "old", "status": "public", "binder": True},
        "p/lost.md": {"id": "lost", "status": "public", "binder": "binder-ghost"},
    })
    f = "\n".join(bindertree.build(strict=False)["failures"])
    assert "`nope`" in f and "RETIRED flag" in f and "binder-ghost" in f
    assert "binder cycle" in f and f.count("binder cycle") == 1
    assert "WILL FAIL" in "\n".join(state.REPORT["missing_required"])


def test_strict_raises():
    _setup({"BINDER/a.md": {"id": "binder-a", "type": "binder", "status": "public",
                            "chain": ["nope"]}})
    try:
        bindertree.build(strict=True)
    except Exception as e:  # mkdocs Abort, or ImportError without mkdocs installed
        assert "nope" in str(e) or isinstance(e, ImportError)
    else:
        raise AssertionError("strict build did not fail")


def test_shadow_report():
    _setup()
    bindertree.shadow()
    out = "\n".join(state.REPORT["notes"])
    assert "shadow sidebar" in out and "+ Shop" in out and "waiting for the reconcile bot" in out


BINDER_MD = """---
id: binder-shop
title: Shop
type: binder
status: public
chain:
  # keep this comment
  - section: Safety
    subtitle: Read first
  - policy-fire
summary: x
---

## Contents
"""


def test_patch_appends_under_unsorted_and_keeps_comments():
    out = bot.patch(BINDER_MD, ["policy-ladders"])
    assert "# keep this comment" in out and "summary: x" in out
    meta, _ = bot._frontmatter(out)
    assert meta["chain"][-2:] == [{"section": "Unsorted"}, "policy-ladders"]
    again = bot.patch(out, ["policy-saw"])               # Unsorted already last: no 2nd header
    meta, _ = bot._frontmatter(again)
    assert meta["chain"][-3:] == [{"section": "Unsorted"}, "policy-ladders", "policy-saw"]


def test_patch_refuses_flow_style_and_adds_missing_chain():
    assert bot.patch("---\nid: b\ntype: binder\nchain: [a]\n---\n", ["x"]) is None
    out = bot.patch("---\nid: b\ntype: binder\n---\nbody\n", ["x"])
    meta, _ = bot._frontmatter(out)
    assert meta["chain"] == [{"section": "Unsorted"}, "x"] and out.endswith("body\n")


def test_bot_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "BINDER").mkdir()
        (root / "p").mkdir()
        (root / "BINDER/shop.md").write_text(BINDER_MD)
        (root / "p/fire.md").write_text("---\nid: policy-fire\nstatus: public\nbinder: binder-shop\n---\n")
        (root / "p/lad.md").write_text("---\nid: policy-ladders\nstatus: public\nbinder: [binder-shop]\n---\n")
        assert bot.main([d, "--write"]) == 0
        meta, _ = bot._frontmatter((root / "BINDER/shop.md").read_text())
        assert meta["chain"][-1] == "policy-ladders"
        files = bot.load(root)
        assert bot.plan(files) == {}                     # idempotent


def test_unlisted_scrub():
    _setup()
    state.PAGES = {"policy-fire": {"id": "policy-fire"}, "secret": {"id": "secret"}}
    state.REFS = {"secret": {"x": {}}, "policy-fire": {}}
    assert unlistedout.strip_pages() == ["secret"]
    assert "secret" not in state.PAGES and "secret" not in state.REFS
    with tempfile.TemporaryDirectory() as d:
        base = "https://x.test/site/"
        xml = ('<?xml version="1.0"?>\n<urlset>\n'
               "    <url>\n         <loc>" + base + "p/fire/</loc>\n    </url>\n"
               "    <url>\n         <loc>" + base + "p/secret/</loc>\n    </url>\n"
               "</urlset>\n")
        (Path(d) / "sitemap.xml").write_text(xml)
        (Path(d) / "sitemap.xml.gz").write_bytes(gzip.compress(xml.encode()))
        cfg = {"site_dir": d, "site_url": base, "use_directory_urls": True}
        assert unlistedout.scrub_sitemap(cfg) == 1
        new = (Path(d) / "sitemap.xml").read_text()
        assert "p/secret/" not in new and "p/fire/" in new and new.endswith("</urlset>\n")
        assert b"p/secret/" not in gzip.decompress((Path(d) / "sitemap.xml.gz").read_bytes())


def test_page_url():
    assert unlistedout.page_url("index.md") == ""
    assert unlistedout.page_url("a/index.md") == "a/"
    assert unlistedout.page_url("a/b.md") == "a/b/"
    assert unlistedout.page_url("a/b.md", False) == "a/b.html"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
