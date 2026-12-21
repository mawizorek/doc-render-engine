"""binder-nav: bindernav.swap() (the live sidebar) and pagedates (feed dates).

Spec: specs/binder-nav.md. Fakes only the two MkDocs nav classes swap() imports,
so this runs without MkDocs installed.

Run: `python -m pytest tests/test_bindernav.py` (or `python tests/test_bindernav.py`).
"""

import subprocess
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class _Section:
    def __init__(self, title, children):
        self.title, self.children, self.parent = title, children, None


class _Link:
    def __init__(self, title, url):
        self.title, self.url, self.parent = title, url, None


if "mkdocs.structure.nav" not in sys.modules:
    try:
        import mkdocs.structure.nav  # noqa: F401
    except ImportError:
        fake = types.ModuleType("mkdocs.structure.nav")
        fake.Section, fake.Link = _Section, _Link
        for name in ("mkdocs", "mkdocs.structure"):
            sys.modules.setdefault(name, types.ModuleType(name))
        sys.modules["mkdocs.structure.nav"] = fake

from mkdocs.structure.nav import Link, Section  # noqa: E402

from docrender import bindernav, pagedates, state  # noqa: E402

PAGES = {
    "BINDER/root.md": {"id": "binder-root", "title": "Home", "type": "binder", "status": "public",
                       "chain": ["binder-shop", "binder-foh"]},
    "BINDER/shop.md": {"id": "binder-shop", "title": "Shop", "type": "binder", "status": "public",
                       "chain": [{"section": "Safety"}, "policy-fire", "binder-tools"]},
    "BINDER/tools.md": {"id": "binder-tools", "title": "Tools", "type": "binder", "status": "public",
                        "binder": "binder-shop", "chain": ["policy-saw"]},
    "BINDER/foh.md": {"id": "binder-foh", "title": "FOH", "type": "binder", "status": "public",
                      "chain": ["policy-fire", "secret"]},
    "p/fire.md": {"id": "policy-fire", "title": "Fire", "status": "public",
                  "binder": ["binder-shop", "binder-foh"]},
    "p/saw.md": {"id": "policy-saw", "title": "Saw", "status": "public", "binder": "binder-tools"},
    "p/secret.md": {"id": "secret", "title": "Secret", "status": "unlisted", "binder": "binder-foh"},
}


def _files():
    out = []
    for src, meta in PAGES.items():
        f = SimpleNamespace(src_uri=src, url=src[:-3] + "/")
        f.page = SimpleNamespace(is_page=True, title=meta["title"], file=f, parent="OLD")
        out.append(f)
    return out


def _setup(flag="binders"):
    state.BY_SRC = {k: dict(v) for k, v in PAGES.items()}
    state.REPORT = {}
    state.INSTANCE = {"nav_source": flag} if flag else {}
    return _files()


def test_off_by_default():
    files = _setup(flag=None)
    nav = SimpleNamespace(items=["folder tree"], pages=[])
    assert bindernav.swap(nav, files).items == ["folder tree"]


def test_tree_shape_first_appearance_vs_link():
    files = _setup()
    by = {f.src_uri: f.page for f in files}
    nav = SimpleNamespace(items=[], pages=[])
    bindernav.swap(nav, files)
    shop, foh = nav.items
    assert isinstance(shop, Section) and shop.title == "Shop" and shop.parent is None
    assert shop.children[0] is by["BINDER/shop.md"]
    safety = shop.children[1]
    assert isinstance(safety, Section) and safety.title == "Safety"
    fire, tools = safety.children
    assert fire is by["p/fire.md"] and fire.parent is safety          # first appearance: real page
    assert isinstance(tools, Section) and tools.children[1] is by["p/saw.md"]
    assert by["p/saw.md"].parent is tools                              # breadcrumb = first appearance
    assert isinstance(foh.children[1], Link) and foh.children[1].url == "p/fire/"   # elsewhere: link
    assert not any(getattr(c, "title", "") == "Secret" for c in foh.children)        # D4
    assert by["BINDER/root.md"].parent is None                          # undrawn: no old parent
    want = ["BINDER/shop.md", "p/fire.md", "BINDER/tools.md", "p/saw.md", "BINDER/foh.md"]
    assert [id(p) for p in nav.pages] == [id(by[k]) for k in want]     # sidebar order


def test_nav_hidden_binder_keeps_row_drops_members():
    files = _setup()
    state.BY_SRC["BINDER/tools.md"]["nav"] = "hide"
    by = {f.src_uri: f.page for f in files}
    nav = SimpleNamespace(items=[], pages=[])
    bindernav.swap(nav, files)
    safety = nav.items[0].children[1]
    assert safety.children[1] is by["BINDER/tools.md"]                # row only, not a Section
    assert not any(p is by["p/saw.md"] for p in nav.pages)            # member not drawn
    assert "binder nav hidden" in "\n".join(state.REPORT["notes"])


def test_strict_failure_raises_when_live():
    files = _setup()
    state.INSTANCE["nav_strict"] = True
    state.BY_SRC["BINDER/foh.md"]["chain"] = ["ghost"]
    try:
        bindernav.swap(SimpleNamespace(items=[], pages=[]), files)
    except Exception as e:
        assert "ghost" in str(e) or isinstance(e, ImportError)
    else:
        raise AssertionError("dead id did not fail a strict live build")


def test_pagedates_from_git():
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
        run("init", "-q")
        run("config", "user.email", "t@t"); run("config", "user.name", "t")
        Path(d, "a.md").write_text("one\n")
        run("add", "."); run("commit", "-qm", "1", "--date", "2026-01-01T00:00:00Z")
        Path(d, "a.md").write_text("two\n"); Path(d, "b.md").write_text("b\n")
        run("add", "."); run("commit", "-qm", "2")
        got = pagedates.dates(Path(d))
        assert set(got) == {"a.md", "b.md"}
        created, updated = got["a.md"]
        assert created <= updated and got["b.md"][0] == got["b.md"][1]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
