"""Password lock for the published page.

build_site.py builds the full page, then lock() turns it into a small password screen holding the page encrypted
(AES-GCM, key from the password with PBKDF2-SHA256, page gzip-compressed first). Typing the password decrypts it in
the browser. After MAX_TRIES wrong passwords in a row the form locks for LOCKOUT_MINUTES (a speed bump for guessing on the
screen; the ciphertext itself is public, so the real protection is the password and the slow PBKDF2 key).
"Remember this device" keeps the derived key in the browser's localStorage for 30 days, so the page opens
straight away on that device until then. The password itself is never stored in the page or in the repo.

The password comes from the GUIDE_PASSWORD environment variable, or from source/.guide_password (git-ignored).
This is a casual lock: it keeps the page private from anyone without the password, but the source in the public
GitHub repo (data.py, photos) is still readable there.
"""
import base64, gzip, hashlib, os

HERE = os.path.dirname(os.path.abspath(__file__))
SALT = b"japan.zhunior.com guide v1"   # fixed, so a remembered device stays unlocked across updates
ITER = 250_000
REMEMBER_DAYS = 30
MAX_TRIES = 7          # wrong passwords in a row before the screen locks
LOCKOUT_MINUTES = 15   # how long it stays locked (kept in localStorage, so it survives a reload)


def password():
    pw = os.environ.get("GUIDE_PASSWORD")
    f = os.path.join(HERE, ".guide_password")
    if not pw and os.path.exists(f):
        pw = open(f).read().strip()
    return pw or None


def _b64(b):
    return base64.b64encode(b).decode()


ZH_SHELL = [   # the lock screen in Chinese, for zh.html
    ('<html lang="en">', '<html lang="zh-Hans">'),
    ("<h1>Japan Trip Guide</h1>", "<h1>日本旅行指南</h1>"),
    ("This guide is private. Enter the password to open it.", "这份指南是私人的。输入密码打开。"),
    ('placeholder="Password" aria-label="Password"', 'placeholder="密码" aria-label="密码"'),
    ("Remember this device for __DAYS__ days", "在这台设备上记住__DAYS__天"),
    ("Open the guide", "打开指南"),
    ("This guide needs JavaScript turned on to open.", "需要开启JavaScript才能打开这份指南。"),
    ('"This browser is too old to open the guide. Please update it, or try Chrome or Safari."', '"这个浏览器太旧，打不开指南。请更新，或换用Chrome或Safari。"'),
    ('"Too many wrong passwords. Try again in " + (m ? m + " min " : "") + sec + " s."', '"密码错误次数太多。请在" + (m ? m + "分" : "") + sec + "秒后再试。"'),
    ('"That password didn\'t work." + (left <= 3 ? " " + left + (left == 1 ? " try" : " tries") + " left." : " Try again.")',
     '"密码不对。" + (left <= 3 ? "还可以试" + left + "次。" : "请再试一次。")'),
]


def lock(html, pw, head_meta, lang="en"):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = hashlib.pbkdf2_hmac("sha256", pw.encode(), SALT, ITER, dklen=32)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(html.encode(), 9), None)
    shell = SHELL
    if lang == "zh":
        for a, b in ZH_SHELL:
            assert a in shell, f"lock screen text changed, update ZH_SHELL: {a}"
            shell = shell.replace(a, b)
    return shell.replace("__META__", head_meta).replace("__SALT__", _b64(SALT)).replace("__ITER__", str(ITER)) \
        .replace("__IV__", _b64(iv)).replace("__CT__", _b64(ct)).replace("__DAYS__", str(REMEMBER_DAYS)) \
        .replace("__TRIES__", str(MAX_TRIES)).replace("__LOCKMIN__", str(LOCKOUT_MINUTES))


SHELL = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
__META__
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<style>
:root { --bg: #FFF8EE; --card: #FFFFFF; --ink: #2B211C; --muted: #7A6A60; --line: #EADBCB; --accent: #D9483B; --field: #FFFDF8; }
@media (prefers-color-scheme: dark) { :root { --bg: #1C1613; --card: #28201C; --ink: #F4E8DA; --muted: #B9A595; --line: #3E3330; --accent: #E8604E; --field: #1F1916; } }
* { box-sizing: border-box; }
html, body { margin: 0; min-height: 100%; background: var(--bg); color: var(--ink); font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
main { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px 16px; }
form { width: 100%; max-width: 360px; background: var(--card); border: 1.5px solid var(--line); border-radius: 20px; padding: 28px 24px; text-align: center; }
.mark { width: 64px; height: 64px; margin: 0 auto 10px; }
h1 { font-size: 22px; margin: 0 0 4px; }
p { margin: 0 0 18px; color: var(--muted); font-size: 14.5px; }
input[type=password] { width: 100%; font-size: 17px; padding: 12px 14px; border-radius: 12px; border: 1.5px solid var(--line); background: var(--field); color: var(--ink); }
input[type=password]:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
label.rem { display: flex; gap: 8px; align-items: center; justify-content: center; margin: 12px 0 16px; font-size: 14px; color: var(--muted); }
button { width: 100%; font-size: 16px; font-weight: 700; padding: 12px; border: 0; border-radius: 12px; background: var(--accent); color: #fff; cursor: pointer; }
button:disabled { opacity: .6; cursor: wait; }
.err { color: var(--accent); font-size: 14px; min-height: 20px; margin: 10px 0 0; }
</style>
</head><body>
<main>
<form id="lock" autocomplete="on">
  <img class="mark" src="favicon.svg" alt="">
  <h1>Japan Trip Guide</h1>
  <p>This guide is private. Enter the password to open it.</p>
  <input type="text" name="username" value="guide" autocomplete="username" hidden>
  <input id="pw" type="password" autocomplete="current-password" placeholder="Password" aria-label="Password" required autofocus>
  <label class="rem"><input id="rem" type="checkbox" checked> Remember this device for __DAYS__ days</label>
  <button id="go" type="submit">Open the guide</button>
  <div class="err" id="err" role="alert"></div>
  <noscript><p class="err">This guide needs JavaScript turned on to open.</p></noscript>
</form>
</main>
<script>
(function () {
  var SALT = "__SALT__", ITER = __ITER__, IV = "__IV__", CT = "__CT__", DAYS = __DAYS__, STORE = "jpguide-key";
  var TRIES = __TRIES__, LOCKMS = __LOCKMIN__ * 60e3, TSTORE = "jpguide-tries", mem = { n: 0, until: 0 }, timer;
  function bytes(b64) { var s = atob(b64), a = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; }
  function b64(a) { var s = ""; for (var i = 0; i < a.length; i++) s += String.fromCharCode(a[i]); return btoa(s); }
  function saved() { try { var v = JSON.parse(localStorage.getItem(STORE) || "null"); return v && v.until > Date.now() ? v.key : null; } catch (e) { return null; } }
  function save(key) { try { localStorage.setItem(STORE, JSON.stringify({ key: key, until: Date.now() + DAYS * 864e5 })); } catch (e) {} }
  function forget() { try { localStorage.removeItem(STORE); } catch (e) {} }
  // Wrong-password counter: after TRIES misses in a row the form locks for LOCKMS (falls back to memory without storage).
  function tries() { try { return JSON.parse(localStorage.getItem(TSTORE) || "null") || mem; } catch (e) { return mem; } }
  function setTries(t) { mem = t; try { localStorage.setItem(TSTORE, JSON.stringify(t)); } catch (e) {} }
  function clearTries() { mem = { n: 0, until: 0 }; try { localStorage.removeItem(TSTORE); } catch (e) {} }
  async function derive(pw) {
    var base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveBits"]);
    var bits = await crypto.subtle.deriveBits({ name: "PBKDF2", salt: bytes(SALT), iterations: ITER, hash: "SHA-256" }, base, 256);
    return new Uint8Array(bits);
  }
  async function unlock(raw) {
    var key = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
    var zipped = await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytes(IV) }, key, bytes(CT));
    var html = await new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    document.open(); document.write(html); document.close();
  }
  var form = document.getElementById("lock"), err = document.getElementById("err"), go = document.getElementById("go"),
      pwin = document.getElementById("pw"), rem = document.getElementById("rem");
  if (!window.crypto || !crypto.subtle || typeof DecompressionStream === "undefined") {
    err.textContent = "This browser is too old to open the guide. Please update it, or try Chrome or Safari.";
    go.disabled = true; return;
  }
  function lockedOut() {
    var left = tries().until - Date.now();
    if (left <= 0) { clearInterval(timer); timer = null; pwin.disabled = go.disabled = false; return false; }
    var m = Math.floor(left / 60e3), sec = Math.ceil(left / 1e3) % 60;
    pwin.disabled = go.disabled = true;
    err.textContent = "Too many wrong passwords. Try again in " + (m ? m + " min " : "") + sec + " s.";
    return true;
  }
  function startLockout() {
    if (!lockedOut()) return;
    timer = timer || setInterval(function () { if (!lockedOut()) { err.textContent = ""; pwin.focus(); } }, 1000);
  }
  var k = saved();
  if (k) { form.hidden = true; unlock(bytes(k)).catch(function () { forget(); form.hidden = false; }); }
  startLockout();
  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    if (lockedOut()) return;
    err.textContent = ""; go.disabled = true;
    var keep = rem.checked, raw;
    try { raw = await derive(pwin.value); await unlock(raw); }
    catch (x) {
      var t = tries(), n = (t.n || 0) + 1;
      if (n >= TRIES) { setTries({ n: 0, until: Date.now() + LOCKMS }); pwin.value = ""; startLockout(); return; }
      setTries({ n: n, until: 0 });
      var left = TRIES - n;
      err.textContent = "That password didn't work." + (left <= 3 ? " " + left + (left == 1 ? " try" : " tries") + " left." : " Try again.");
      go.disabled = false; return;
    }
    clearTries();
    if (keep) save(b64(raw)); else forget();
  });
})();
</script>
</body></html>
"""
