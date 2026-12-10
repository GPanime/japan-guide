"""Change card or page text in English and Chinese together.

    python3 source/tools/replace_text.py changes.json

changes.json is a list of [old English, new English, new Chinese]. Each old English text is replaced in data.py
(as a Python string, in any quoting), and the zh.py line whose key is the old English becomes the new pair, so the two
languages never drift. If zh.py has no line for it, the new pair is added at the end. Stops without writing anything
if an old text isn't found in data.py (a text split over two lines in data.py must be joined first).
Used for v2.0 (trip guide to general guide), 49 texts at once.
"""
import json, os, re, sys

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lits(s):
    return [repr(s), '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"', "'" + s.replace("'", "\\'") + "'"]


def main(path):
    changes = json.load(open(path, encoding="utf-8"))
    data = open(f"{S}/data.py", encoding="utf-8").read()
    zh = open(f"{S}/zh.py", encoding="utf-8").read()
    missing = []
    for old, new, z in changes:
        hit = [l for l in lits(old) if l in data]
        if not hit:
            missing.append(old); continue
        for l in hit: data = data.replace(l, repr(new))
        done = False
        for l in lits(old):
            zh, n = re.subn(r"^(\s*)" + re.escape(l) + r"\s*:.*$", lambda m: f"{m[1]}{new!r}: {z!r},", zh, count=1, flags=re.M)
            if n: done = True; break
        if not done:
            zh = zh.rstrip()[:-1].rstrip() + f"\n    {new!r}: {z!r},\n}}\n"
    if missing:
        sys.exit("not found in data.py (nothing written):\n" + "\n".join(missing))
    open(f"{S}/data.py", "w", encoding="utf-8").write(data)
    open(f"{S}/zh.py", "w", encoding="utf-8").write(zh)
    print(f"{len(changes)} texts replaced")


if __name__ == "__main__":
    main(sys.argv[1])
