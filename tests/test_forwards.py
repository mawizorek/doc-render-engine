"""forwards.tsv: extra forwarding addresses. Spec: specs/short-urls.md S12.

Run: `python -m pytest tests/test_forwards.py` (or `python tests/test_forwards.py`).
"""

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docrender import forwards, shortcode, state  # noqa: E402


class _Files(list):
    def documentation_pages(self):
        return [f for f in self if f.src_uri.endswith(".md")]


def _build(metas, tsv):
    files = _Files(SimpleNamespace(src_uri=s, url=shortcode.folder_url(s),
                                   dest_uri=shortcode.folder_url(s) + "index.html") for s in metas)
    state.BY_SRC = {k: dict(v) for k, v in metas.items()}
    state.REPORT = {}
    state.INSTANCE = {"short_urls": True, "slug": "t"}
    d = tempfile.mkdtemp()
    Path(d, "instances", "t").mkdir(parents=True)
    Path(d, "instances", "t", "forwards.tsv").write_text(tsv, encoding="utf-8")
    old = state.ENGINE_ROOT
    state.ENGINE_ROOT = Path(d)
    try:
        shortcode.assign(files, {"site_dir": "/site", "use_directory_urls": True})
        n = forwards.apply(files)
    finally:
        state.ENGINE_ROOT = old
    return n


def test_moved_and_retired_paths_forward():
    n = _build({"REPO_PAGES/doc-x.md": {"id": "doc-x"}, "REPO_PAGES/binder-a.md": {"id": "binder-a"}},
               "# c\nfrom\tto\twhy\nguides/x/\tdoc-x\tmoved\nguides\tbinder-a\tretired\n")
    assert n == 2
    assert shortcode.FORWARD["guides/x/"] == shortcode.code_for("doc-x") + "/"
    assert shortcode.FORWARD["guides/"] == shortcode.code_for("binder-a") + "/"


def test_unserved_target_reported_and_existing_forward_kept():
    n = _build({"REPO_PAGES/doc-x.md": {"id": "doc-x"}, "REPO_PAGES/doc-y.md": {"id": "doc-y"}},
               "doc-x/\tdoc-y\nold/\tgone\nbad-line\n")
    assert n == 0
    assert shortcode.FORWARD["doc-x/"] == shortcode.code_for("doc-x") + "/"
    req = "\n".join(state.REPORT["missing_required"])
    assert "old/ -> gone" in req and "line 3" in req


def test_at_row_forwards_old_id_and_its_code():
    n = _build({"REPO_PAGES/binder-a.md": {"id": "binder-a"}}, "@gone-page\tbinder-a\n")
    assert n == 2
    assert shortcode.FORWARD["gone-page/"] == shortcode.code_for("binder-a") + "/"
    assert shortcode.FORWARD[shortcode.code_for("gone-page") + "/"] == shortcode.code_for("binder-a") + "/"


def test_off_without_file_or_flag():
    files = _Files()
    state.INSTANCE = {"short_urls": False, "slug": "t"}
    assert forwards.apply(files) == 0


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
