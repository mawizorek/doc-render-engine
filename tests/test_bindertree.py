"""binder-nav: bindertree.build(), shadow(), the unlisted scrub.

Spec: specs/binder-nav.md. No MkDocs needed.

Run: `python -m pytest tests/test_bindertree.py` (or `python tests/test_bindertree.py`).
"""

import gzip
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from docrender import bindertree, state, unlistedout  # noqa: E402

PAGES = {
    "BINDER/root.md": {"id": "binder-root", "title": "Home", "type": "binder", "status": "public",
                       "chain": ["binder-shop", "binder-foh"]},
    "BINDER/shop.md": {"id": "binder-shop", "title": "Shop", "type": "binder", "status": "public",
                       "chain": [{"section": "Safety"}, "policy-fire", "binder-tools"]},
    "BINDER/tools.md": {"id": "binder-tools", "title": "Tools", "type": "binder", "status": "public",
                        "binder": "binder-shop", "chain": ["policy-saw"]},
    "BINDER/foh.md": {"id": "binder-foh", "title": "FOH", "type": "binder", "status": "public",
                      "chain": ["policy-fire", "policy-old"]},
    "p/old.md": {"id": "policy-old", "title": "Old", "status": "public"},   # listed, names nothing: stale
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


def test_membership_unordered_stale_unfiled():
    _setup()
    got = bindertree.build(strict=False)
    t = got["binders"]
    assert t["binder-shop"]["unordered"] == ["policy-ladders"]
    assert t["binder-foh"]["unordered"] == ["secret"]
    assert t["binder-foh"]["stale"] == ["policy-old"]
    assert got["unfiled"] == ["stray"]
    assert got["failures"] == []
    notes = "\n".join(state.REPORT["notes"])
    assert "UNORDERED in `binder-shop`" in notes and "STALE in `binder-foh`" in notes
    assert "UNFILED: 1" in notes


def test_drawn_first_appearance_is_real_and_unordered_at_end():
    _setup()
    t = bindertree.build(strict=False)["binders"]
    rows = bindertree.drawn(t, "binder-root")
    assert rows[0] == (0, "binder", "Shop") and (1, "section", "Safety") in rows
    assert (2, "page", "Saw") in rows                      # nested binder branch
    shop_rows = rows[:rows.index((0, "binder", "FOH"))]
    assert shop_rows[-1] == (1, "page", "Ladders")         # unordered: end, no header
    assert not any(label == "Unsorted" for _, _, label in rows)
    assert (1, "link", "Fire") in rows                     # second appearance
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
    assert "fails under `nav_strict`" in "\n".join(state.REPORT["missing_required"])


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
    assert "shadow sidebar" in out and "+ Shop" in out and "~ Fire" in out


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
