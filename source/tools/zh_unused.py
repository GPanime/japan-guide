"""List (or remove) zh.py entries for English text that's no longer on the page.

    python3 source/tools/zh_unused.py            list them
    python3 source/tools/zh_unused.py --remove   delete those lines from zh.py

Build first: it reads index-plain.html. An entry is unused when its English key doesn't appear anywhere in the built
English page. Only one-line entries are removed. v2.0 removed 84 this way.
"""
import ast, html, os, re, sys

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, S)
import zh  # noqa: E402

page = html.unescape(open(os.path.join(os.path.dirname(S), "index-plain.html"), encoding="utf-8").read())
unused = {k for k in zh.ZH if k not in page}
for k in sorted(unused): print(" ", k[:120])
print(len(unused), "unused of", len(zh.ZH))
if "--remove" in sys.argv:
    out, n = [], 0
    for l in open(f"{S}/zh.py", encoding="utf-8").read().split("\n"):
        m = re.match(r"""^\s*('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*:""", l)
        if m and l.rstrip().endswith(",") and ast.literal_eval(m[1]) in unused:
            n += 1; continue
        out.append(l)
    open(f"{S}/zh.py", "w", encoding="utf-8").write("\n".join(out))
    print(n, "removed")
