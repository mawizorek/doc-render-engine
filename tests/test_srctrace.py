import re, shutil, subprocess, sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docrender import srctrace, state


def _page(src):
    return types.SimpleNamespace(file=types.SimpleNamespace(src_uri=src))


def _setup(**inst):
    state.INSTANCE = {"content_repo": "o/r", "content_branch": "main", **inst}
    state.BY_SRC = {"p/a.md": {"id": "a"}, "p/app.md": {"id": "app", "chrome": "app"}}


def test_off_without_codes():
    _setup()
    assert srctrace.on_page_content("<p>x</p>", _page("p/a.md"), {}, None) == "<p>x</p>"


def test_app_pages_skip_and_url():
    _setup(source_trace=["MAW"])
    assert srctrace.on_page_content("<p>x</p>", _page("p/app.md"), {}, None) == "<p>x</p>"
    out = srctrace.on_page_content("<p>x</p>", _page("p/a.md"), {}, None)
    assert 'class="dr-src"' in out and "o/r" not in out and "p/a.md" not in out   # sealed, not printed
    assert srctrace.blob_url("p/a.md") == "https://github.com/o/r/blob/main/p/a.md"


def test_one_derivation_per_build_fresh_nonce():
    _setup(source_trace="MAW")
    a, b = srctrace.sealed("MAW", "x"), srctrace.sealed("MAW", "x")
    assert a["s"] == b["s"] and a["n"] != b["n"] and a["w"] != b["w"]
    _setup(source_trace="MAW")                       # new build -> new salt
    assert srctrace.sealed("MAW", "x")["s"] != a["s"]


def test_js_client_opens_it():
    if shutil.which("node") is None:
        return  # the browser half needs a JS runtime; CI without node skips it
    _setup(source_trace=["MAW", "OTHER"])
    out = srctrace.on_page_content("", _page("p/a.md"), {}, None)
    data = re.search(r'data-src="([^"]+)"', out).group(1)
    js = r"""
const wraps = JSON.parse(Buffer.from(process.argv[1], 'base64').toString());
const by = s => Uint8Array.from(Buffer.from(s, 'base64'));
async function open(code, e) {
  const m = await crypto.subtle.importKey('raw', new TextEncoder().encode(code), 'PBKDF2', false, ['deriveKey']);
  const k = await crypto.subtle.deriveKey({name:'PBKDF2', salt:by(e.s), iterations:120000, hash:'SHA-256'}, m,
                                          {name:'AES-GCM', length:256}, false, ['decrypt']);
  return new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM', iv:by(e.n)}, k, by(e.w)));
}
(async () => {
  let got = null;
  for (const w of wraps) { try { got = await open('MAW', w); break; } catch (e) {} }
  let bad = 'opened';
  for (const w of wraps) { try { await open('nope', w); } catch (e) { bad = 'refused'; } }
  console.log(got + ' ' + bad);
})();
"""
    res = subprocess.run(["node", "-e", js, data], capture_output=True, text=True, timeout=60)
    assert res.stdout.strip() == "https://github.com/o/r/blob/main/p/a.md refused", res.stdout + res.stderr


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
