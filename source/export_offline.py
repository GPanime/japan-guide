"""Make keepsake copies of the guide: one self-contained HTML file per language, unlocked, that opens offline.

    python3 source/export_offline.py [out_dir]

Uses the unlocked builds (index-plain.html, zh-plain.html), so run build_site.py first.
Photos, YouTube thumbnails, icons and Google Fonts are put inside the file. Photos are re-encoded smaller
(cards up to 720 px, the full-size view up to 1200 px); a photo used twice is stored once. Links to Google Maps and other sites still need the internet.
"""
import base64, io, os, re, sys, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "source", "out", "offline")
FILES = {"en": ("index-plain.html", "Japan trip guide 2026.html"),
         "zh": ("zh-plain.html", "Japan trip guide 2026 (Chinese).html")}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
_cache = {}


def get(url):
    if url not in _cache:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            _cache[url] = r.read()
    return _cache[url]


def data_uri(mime, raw):
    return f"data:{mime};base64," + base64.b64encode(raw).decode()


def photo(path):
    key = ("photo", path)
    if key not in _cache:
        im = Image.open(os.path.join(ROOT, path))
        big = path.endswith("-1600.webp")
        im.thumbnail((1200, 1200) if big else (720, 720))
        b = io.BytesIO()
        im.save(b, "WEBP", quality=60 if big else 62, method=6)
        raw = b.getvalue()
        orig = open(os.path.join(ROOT, path), "rb").read()
        _cache[key] = data_uri("image/webp", raw if len(raw) < len(orig) else orig)
    return _cache[key]


def fonts_css(url):
    css = get(url).decode()
    return re.sub(r"url\((https://fonts\.gstatic\.com/[^)]+)\)",
                  lambda m: f"url({data_uri('font/woff2', get(m[1]))})", css)


def local_file(path, mime):
    return data_uri(mime, open(os.path.join(ROOT, path), "rb").read())


def export(lang):
    src, name = FILES[lang]
    page = open(os.path.join(ROOT, src), encoding="utf-8").read()
    seen = {}

    def img(m):   # first use of a photo carries the data, later uses copy it with a line of script
        k = seen.setdefault(m[2], str(len(seen)))
        if m[2] in done: return f'{m[1]}" data-same="{k}"'
        done.add(m[2])
        return f'{m[1]}{photo(m[2])}" data-k="{k}"'
    done = set()
    page = re.sub(r'(<img[^>]+src=")(photos/[^"]+)"', img, page)
    page = page.replace("</body>", "<script>document.querySelectorAll('img[data-same]').forEach(function(i){"
                        "var o=document.querySelector('img[data-k=\"'+i.dataset.same+'\"]');if(o)i.src=o.src;});</script></body>")
    page = re.sub(r'(<img[^>]+src=")(https://i\.ytimg\.com/[^"]+)"',
                  lambda m: m[1] + data_uri("image/jpeg", get(m[2])) + '"', page)
    page = re.sub(r'@import url\("(https://fonts\.googleapis\.com/[^"]+)"\);', lambda m: fonts_css(m[1]), page)
    for path, mime in (("favicon.svg", "image/svg+xml"), ("favicon-32.png", "image/png"), ("apple-touch-icon.png", "image/png")):
        page = page.replace(f'href="{path}"', f'href="{local_file(path, mime)}"')
    other = FILES["zh" if lang == "en" else "en"][1]
    page = re.sub(r'(<a class="langbtn" href=")[^"]*"', lambda m: m[1] + other.replace(" ", "%20") + '"', page)
    left = re.findall(r'(?:src|href)="(photos/[^"]+|https://fonts\.googleapis[^"]+)"', page)
    assert not left, f"still external: {left[:3]}"
    os.makedirs(OUT, exist_ok=True)
    dest = os.path.join(OUT, name)
    open(dest, "w", encoding="utf-8").write(page)
    print(f"{dest}  {os.path.getsize(dest) / 1e6:.1f} MB")


if __name__ == "__main__":
    for lang in FILES:
        export(lang)
