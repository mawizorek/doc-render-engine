"""short-urls: codes, xt_id override, clashes, forwarding stubs. Spec: specs/short-urls.md.

Run: `python -m pytest tests/test_shortcode.py` (or `python tests/test_shortcode.py`).
"""

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docrender import shortcode, state  # noqa: E402


class _Files(list):
    def documentation_pages(self):
        return [f for f in self if f.src_uri.endswith(".md")]


def _files(metas, extra=()):
    out = _Files()
    for src, meta in metas.items():
        out.append(SimpleNamespace(src_uri=src, url=shortcode.folder_url(src),
                                   dest_uri=shortcode.folder_url(src) + "index.html"))
    for src in extra:
        out.append(SimpleNamespace(src_uri=src, url=src, dest_uri=src))
    state.BY_SRC = {k: dict(v) for k, v in metas.items()}
    state.REPORT = {}
    state.INSTANCE = {"short_urls": True}
    return out


def test_code_is_stable_and_clean():
    c = shortcode.code_for("policy-fire")
    assert c == shortcode.code_for("policy-fire") and len(c) == 5
    assert not set(c) & set("01ilo")


def test_off_by_default():
    files = _files({"p/a.md": {"id": "a"}})
    state.INSTANCE = {}
    shortcode.assign(files, {"site_dir": "/x"})
    assert files[0].url == "p/a/" and not shortcode.URLS


def test_assign_xt_override_forwards_and_home():
    files = _files({
        "index.md": {"id": "home"},
        "REPO_PAGES/doc-x.md": {"id": "doc-x"},
        "REPO_PAGES/doc-y.md": {"id": "doc-y", "xt_id": "86aknxpgt"},
        "loose.md": {"title": "no id"},
    })
    shortcode.assign(files, {"site_dir": "/site", "use_directory_urls": True})
    by = {f.src_uri: f for f in files}
    assert by["index.md"].url == ""
    x = shortcode.code_for("doc-x") + "/"
    assert by["REPO_PAGES/doc-x.md"].url == x and by["REPO_PAGES/doc-x.md"].dest_uri == x + "index.html"
    assert by["REPO_PAGES/doc-y.md"].url == "86aknxpgt/"
    assert shortcode.FORWARD["REPO_PAGES/doc-x/"] == x and shortcode.FORWARD["doc-x/"] == x
    assert shortcode.FORWARD[shortcode.code_for("doc-y") + "/"] == "86aknxpgt/"
    assert by["loose.md"].url == "loose/"
    assert "1 page(s) without an id" in "\n".join(state.REPORT["notes"])


def test_clashes_are_refused_not_guessed():
    files = _files({
        "a.md": {"id": "a", "xt_id": "shared"},
        "b.md": {"id": "b", "xt_id": "shared"},
        "c.md": {"id": "c", "xt_id": "assets"},
        "d.md": {"id": "d", "xt_id": "bbb"},
        "f.md": {"id": "bbb"},
        "e.md": {"id": "e", "xt_id": "Bad Code!"},
    }, extra=["assets/x.css"])
    shortcode.assign(files, {"site_dir": "/site"})
    by = {f.src_uri: f for f in files}
    assert by["a.md"].url == "a/" and by["b.md"].url == "b/"        # both refused
    assert by["c.md"].url == "c/"                                    # top-level folder
    assert by["d.md"].url == "d/"                                    # another page's id
    assert by["e.md"].url == shortcode.code_for("e") + "/"           # invalid xt -> auto
    req = "\n".join(state.REPORT["missing_required"])
    assert req.count("is refused") == 4 and "not URL-safe" in req


def test_write_forwards():
    files = _files({"REPO_PAGES/doc-x.md": {"id": "doc-x"}})
    with tempfile.TemporaryDirectory() as d:
        shortcode.assign(files, {"site_dir": d})
        n = shortcode.write_forwards({"site_dir": d, "site_url": "https://x.test/s/"})
        assert n == 2
        stub = Path(d, "REPO_PAGES/doc-x/index.html").read_text()
        code = shortcode.code_for("doc-x")
        assert 'url=../../' + code + '/"' in stub and "https://x.test/s/" + code + "/" in stub
        assert 'url=../' + code + '/"' in Path(d, "doc-x/index.html").read_text()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
