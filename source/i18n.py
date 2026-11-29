"""Languages for the guide: English (the source) and Simplified Chinese.

The page is written in English in data.py, common.py, leaves.py and build_site.py. build_site.py builds it twice:
  index.html   English
  zh.html      Simplified Chinese (same layout, same password, an EN / 中文 button switches between them)

How the Chinese page gets its text:
  * Code that puts words together (counts, dates, "Hotel 1 · Nov 23-27") calls L(english, chinese) or T(text), so both
    languages are written side by side in build_site.py.
  * Everything else (descriptions, area names, intros, notes, buttons) is looked up in zh.ZH, a plain table from the
    exact English text to its Chinese text. translate_html() swaps every text node and alt/aria-label/title/value/
    placeholder attribute it finds there. Dates like "Nov 23" left over are turned into "11月23日".
  * Any text node with English words that has no translation makes the build stop with a list (written to
    source/out/zh-missing.txt), so a new or changed English sentence can't go out untranslated. Add the missing lines
    to zh.py (English on the left, Chinese on the right) and build again.
  * Place names stay as they are (romaji / English), unless zh.ZH has an entry for the name.
No long dashes in Chinese either: no —— or ─; use a comma, a colon or a plain hyphen.
"""
import html as _html
import re as _re

LANG = "en"
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
_MON = "|".join(MONTHS)

try:
    from zh import ZH, ALLOW, RULES   # ALLOW: names that stay in English; RULES: (regex, replacement) for patterns
except ImportError:   # first run, before any translation exists
    ZH, ALLOW, RULES = {}, (), []


def set_lang(lang):
    global LANG
    LANG = lang


def zh():
    return LANG == "zh"


def L(en, zh_text):
    """Pick the text for the language being built."""
    return zh_text if LANG == "zh" else en


def zdate(s):
    """'Nov 16-20' -> '11月16日-20日', 'Nov 29-Dec 2' -> '11月29日-12月2日', 'Nov 23, 2026' -> '2026年11月23日'."""
    s = _re.sub(rf"\b({_MON}) (\d{{1,2}}), (\d{{4}})\b", lambda m: f"{m[3]}年{MONTHS[m[1]]}月{int(m[2])}日", s)
    s = _re.sub(rf"\b({_MON}) (\d{{1,2}})-(\d{{1,2}})\b(?! ?[A-Za-z])", lambda m: f"{MONTHS[m[1]]}月{int(m[2])}日-{int(m[3])}日", s)
    s = _re.sub(rf"\b({_MON}) (\d{{1,2}})\b", lambda m: f"{MONTHS[m[1]]}月{int(m[2])}日", s)
    return s


def T(s):
    """Translate one piece of text from data (a name, a date, a note) for the Chinese page; unchanged in English."""
    if LANG != "zh" or not s: return s
    if s in ZH: return ZH[s]
    z = zdate(s)   # a bare date ("Nov 16-20") is converted here; anything else is left in English for translate_html to list
    return z if not _re.search(r"[A-Za-z]{2,}", z) else s


# ---------- translating a finished page ----------
_SKIP = _re.compile(r"(<style\b.*?</style>|<script\b.*?</script>)", _re.S)
_TEXT = _re.compile(r">([^<]+)<")
_ATTR = _re.compile(r'\b(alt|aria-label|title|value|placeholder)="([^"]*)"')


def convert(key):
    """A text with no exact translation: dates, then the pattern rules in zh.RULES (distances, nights, photo credits)."""
    out = zdate(key)
    for rx, rep in RULES:
        out = _re.sub(rx, rep, out)
    return out


def leftover(out, allow):
    """English words still in a text once the allowed names are taken out (empty when nothing is left to translate)."""
    rest = out
    for name in sorted((a for a in allow if a and a in rest), key=len, reverse=True):
        rest = rest.replace(name, " ")
    rest = _re.sub(r"\b(km|m|min)\b", " ", rest)
    return " ".join(_re.findall(r"[A-Za-z][A-Za-z'.&-]+", rest))


def _tr(text, missing, allow):
    raw = _html.unescape(text)
    key = raw.strip()
    if not key: return text
    lead, trail = raw[:len(raw) - len(raw.lstrip())], raw[len(raw.rstrip()):]
    if key in ZH:
        return _html.escape(lead + ZH[key] + trail, quote=False)
    if key in _DONE: return text   # already Chinese (put together in build_site.py with T())
    out = convert(key)
    if leftover(out, allow) and not out.startswith("照片："):   # photo credits keep the source's own name
        missing.add(key)
    return _html.escape(lead + out + trail, quote=False) if out != key else text


_DONE = set(ZH.values())


def translate_html(page, allow=()):
    """Swap the English text of a built page for Chinese. Returns (page, set of English texts with no translation)."""
    missing = set()
    allow = set(allow)
    parts = _SKIP.split(page)
    for i in range(0, len(parts), 2):   # odd parts are <style>/<script> blocks, left alone
        seg = _TEXT.sub(lambda m: ">" + _tr(m[1], missing, allow) + "<", parts[i])
        def attr(m):
            v = _html.unescape(m[2]).strip()
            if v in ZH: return f'{m[1]}="{_html.escape(ZH[v], quote=True)}"'
            z = convert(v)
            return f'{m[1]}="{_html.escape(z, quote=True)}"' if z != v else m[0]
        parts[i] = _ATTR.sub(attr, seg)
    return "".join(parts), missing
