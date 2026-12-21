"""Stage 06 add-on: the sealed source icon (Michael, 2026-12-21).

A small `</>` at the foot of every page. Tap it, type a code, and it opens THIS
page's file on GitHub. The GitHub link is sealed under the code (AES-256-GCM,
PBKDF2 at seal.ITERATIONS), so view-source shows ciphertext, not a repo path.
It replaces the visible "Edit on GitHub" line (`edit_links: false` since
08-21) for the one reader who knows to tap it.

Off unless site.yml lists codes:

    source_trace: [MAW]

WHAT IT PROTECTS: nosy readers. A short code can be brute-forced offline from
the ciphertext, and the repo is public anyway. Each page seals only its OWN
link, so there is no site-wide directory to dig up.

ONE DERIVATION PER CODE PER BUILD, FRESH NONCE PER PAGE. `seal.wrap()` mints a
fresh salt per call, which costs a full PBKDF2 per page (~400 per build). Here
the key is derived once per build per code (random salt) and every page gets
its own random 96-bit nonce. AES-GCM's requirement is a unique nonce per
message under a key. A shared key is fine at ~400 messages a build, far below
the 2^32 limit for random nonces. The wire format is seal.wrap's {s, n, w}, so
router.js and the inline client below read it the same way.

Skipped on `chrome: app` pages (the one-off "app windows") and in print.
The client reuses the router's held codes (sessionStorage `docrender.keys`). A
reader who already typed the code into a router goes straight through.
"""

from __future__ import annotations

import base64
import html
import json
import secrets

from . import seal, state

_KEYS: dict = {}     # (build token, code) -> (salt, key)


def codes() -> list:
    raw = state.INSTANCE.get("source_trace")
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    return [str(c).strip() for c in raw if str(c).strip()]


def _key(code: str):
    token = id(state.INSTANCE)       # a fresh INSTANCE per build: keys never outlive it
    hit = _KEYS.get((token, code))
    if hit is None:
        for k in [k for k in _KEYS if k[0] != token]:
            _KEYS.pop(k)
        salt = secrets.token_bytes(16)
        hit = (salt, seal.derive(code, salt))
        _KEYS[(token, code)] = hit
    return hit


def sealed(code: str, plaintext: str):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        return None
    salt, key = _key(code)
    nonce = secrets.token_bytes(12)
    box = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return {"s": seal.b64(salt), "n": seal.b64(nonce), "w": seal.b64(box)}


def blob_url(src: str) -> str:
    repo = str(state.INSTANCE.get("content_repo") or "").strip()
    if not repo or not src:
        return ""
    branch = str(state.INSTANCE.get("content_branch") or "main").strip()
    return "https://github.com/" + repo + "/blob/" + branch + "/" + src


_STYLE = (
    "<style>.dr-src{display:block;margin:2.5rem auto 0;padding:.15rem .4rem;"
    "border:0;background:none;color:var(--md-default-fg-color--lightest,#999);"
    "font:600 .65rem/1 var(--md-code-font-family,monospace);opacity:.45;"
    "cursor:pointer}.dr-src:hover,.dr-src:focus-visible{opacity:1}"
    "@media print{.dr-src{display:none}}</style>"
)

#: Mirrors router.js open()/held(). Same KDF, same iteration source (data-iter).
CLIENT = r"""<script>(function(){var b=document.querySelector('.dr-src');
if(!b||!window.crypto||!crypto.subtle)return;var it=parseInt(b.dataset.iter,10),S='docrender.keys';
function by(s){return Uint8Array.from(atob(s),function(c){return c.charCodeAt(0)})}
function open(code,e){return crypto.subtle.importKey('raw',new TextEncoder().encode(code),'PBKDF2',false,['deriveKey'])
.then(function(m){return crypto.subtle.deriveKey({name:'PBKDF2',salt:by(e.s),iterations:it,hash:'SHA-256'},m,{name:'AES-GCM',length:256},false,['decrypt'])})
.then(function(k){return crypto.subtle.decrypt({name:'AES-GCM',iv:by(e.n)},k,by(e.w))})
.then(function(p){return new TextDecoder().decode(p)})}
function keys(){try{var r=JSON.parse(sessionStorage.getItem(S));return Array.isArray(r)?r:[]}catch(e){return[]}}
function held(){return keys().map(function(e){return typeof e==='string'?e:e&&e.k}).filter(Boolean)}
function keep(c){try{var r=keys().filter(function(e){return(typeof e==='string'?e:e&&e.k)!==c});
r.unshift({k:c});sessionStorage.setItem(S,JSON.stringify(r.slice(0,8)))}catch(e){}}
var w=[];try{w=JSON.parse(atob(b.dataset.src))}catch(e){}
function tryCode(c){var i=0;function next(){if(i>=w.length)return Promise.reject(0);return open(c,w[i++]).catch(next)}return next()}
function go(c){return tryCode(c).then(function(u){keep(c);window.location.href=u})}
b.addEventListener('click',function(){var p=Promise.reject(0);held().forEach(function(c){p=p.catch(function(){return go(c)})});
p.catch(function(){var c=window.prompt('Code');if(c&&c.trim())go(c.trim()).catch(function(){b.title='No'})})});
})();</script>"""


def markup(src: str) -> str:
    """The icon for one page, or '' when off or unsealable."""
    want = codes()
    url = blob_url(src)
    if not want or not url:
        return ""
    wraps = [w for w in (sealed(c, url) for c in want) if w]
    if not wraps:
        return ""
    data = base64.b64encode(json.dumps(wraps, separators=(",", ":")).encode()).decode()
    return ('<button type="button" class="dr-src" aria-label="Source" data-iter="'
            + str(seal.ITERATIONS) + '" data-src="' + html.escape(data) + '">&lt;/&gt;</button>'
            + _STYLE + CLIENT)


def on_page_content(html_out, page, config, files):
    src = getattr(getattr(page, "file", None), "src_uri", "") or ""
    meta = state.BY_SRC.get(src, {}) or {}
    if str(meta.get("chrome") or "").strip().lower() == "app":
        return html_out
    return html_out + markup(src)
