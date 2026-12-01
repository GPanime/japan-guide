"""Builds the travel guide web page, in English and Simplified Chinese.

    python3 source/build_site.py

Writes:
  index.html                          the live page (GitHub Pages serves it at japan.zhunior.com)
  zh.html                             the same page in Chinese (source/i18n.py, text in source/zh.py)
  source/out/squarespace-v<VER>.html  the older Squarespace Code Block variant (no JavaScript), kept for reference

How the page works (details in docs/GUIDE.md):
  * Everything is generated from source/data.py (stops, hotels, places) and source/common.py (icons, art, maps).
  * Tabs switch stops with :target (plain anchor links); filters use hidden inputs + CSS :has(). No JS needed for these.
  * The GitHub version adds a small script for dark mode, the theme switch and the embedded Google map.
"""
import os, re, sys, itertools, urllib.parse
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import PHOTOS, BOOKED
from common import CATS, CITIES, LATER, TAGS, ICONS, ART, PIN, CAM, HEART, build_map, esc, tag_html, photos
import styles  # base stylesheet, scoped under #jp26
import leaves as LV  # autumn leaves forecast (source/leaves.py)
import i18n as I  # English and Chinese pages (source/i18n.py, translations in source/zh.py)
from i18n import L, T, zdate

R = "#jp26"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUTDIR = os.path.join(HERE, "out")
os.makedirs(OUTDIR, exist_ok=True)
EXT = 'target="_blank" rel="noopener"'
MOODS = ["Must-go", "Quick bite", "Late night", "Low energy", "Outdoors", "Photo spot", "Autumn leaves"]
CATKEYS = ["food", "sweets", "coffee", "drinks", "onsen", "sights", "shop", "trips"]
FILTER_MIN = 8  # show filters only when a city has this many places
JP_CHARS = "大阪絶対ごはん甘味珈琲乾杯温泉名所日帰り白浜京都彦根和歌山奈良紅葉買い物滋賀"
_LEAF_D = "M0 -10 L2.4 -4 L8.5 -6 L5 -1 L10 2 L4 2.6 L5 8 L0 4.4 L-5 8 L-4 2.6 L-10 2 L-5 -1 L-8.5 -6 L-2.4 -4Z M-0.9 4 h1.8 v7 h-1.8z"
LEAF_URI = "data:image/svg+xml," + urllib.parse.quote(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-11 -11 22 23'><path d='{_LEAF_D}'/></svg>", safe="/:=' ")


def card_cat(p): return "food" if p[0] == "must" else p[0]
def matches(p, c, M): return (c == "all" or card_cat(p) == c) and all(m in p[4] for m in M)


def photo_of(city, name):
    """([file bases], source label, source link) for a card's photos, or None. Our own photos have no source."""
    v = PHOTOS.get(city["key"], {}).get(name)
    if not v: return None
    slug, label, url = (v, None, None) if isinstance(v, (str, list)) else v
    bases = [f"photos/{city['key']}/{s}" for s in (slug if isinstance(slug, list) else [slug])]
    for base in bases:
        for w in (800, 1600):
            assert os.path.exists(os.path.join(REPO, f"{base}-{w}.webp")), f"missing photo {base}-{w}.webp (run source/add_photo.py)"
    return bases, label, url


def big(base):
    """The enlarged-view file: the 1600 px version, or the card's 800 px one when the original was too small to make a bigger copy."""
    from PIL import Image
    w = lambda s: Image.open(os.path.join(REPO, f"{base}-{s}.webp")).width
    return f"{base}-1600.webp" if w(1600) > w(800) else f"{base}-800.webp"


def photo_src(label, url, cls):
    if not url: return ""
    if url.startswith("#"):   # points to the videos box on the same page, so no new tab
        return f'<a class="{cls}" href="{esc(url)}">{esc(label)} ↓</a>'
    return f'<a class="{cls}" href="{esc(url)}" {EXT}>{esc(label)} ↗</a>'


def photo_box(city, i, p):
    """The enlarged photo(s): a full-screen view opened by the card's photo link (:target, no JavaScript). Tap to close.
    Several photos sit side by side and scroll sideways."""
    ph = photo_of(city, p[1])
    if not ph: return ""
    bases, label, url = ph
    k = city["key"]; back = f"#jp-{k}-p-{i}"
    src = f" · {photo_src(label, url, 'phsrc')}" if url else ""
    n = len(bases)
    imgs = "".join(f'<img src="{big(b)}" alt="{esc(T(p[1]))}{L(f", photo {j + 1} of {n}", f"，第{j + 1}张，共{n}张") if n > 1 else ""}" loading="lazy">' for j, b in enumerate(bases))
    more = L(f" · {n} photos", f" · {n}张照片") if n > 1 else ""
    return (f'<div class="phbox{" multi" if n > 1 else ""}" id="jp-{k}-ph-{i}"><a class="phclose" href="{back}" aria-label="Close photo"></a>'
            f'<div class="phstrip">{imgs}</div>'
            f'<p>{esc(T(p[1]))}{more}{src} · <a href="{back}">{L("Close", "关闭")}</a></p></div>')


def videos_box(city):
    """Links to the videos that inspired a stop's list, with their YouTube thumbnails (loaded from YouTube)."""
    vids = city.get("videos")
    if not vids: return ""
    k = city["key"]
    # Only say the card photos come from the videos when some of this stop's photos really do.
    fromvids = L(" · the photos on the cards come from them", " · 卡片上的照片也来自这些视频") if any(not isinstance(v, (str, list)) and v[2] == f"#jp-{k}-videos" for v in PHOTOS.get(k, {}).values()) else ""
    items = "".join(f'<a class="vid" href="https://www.youtube.com/watch?v={vid}" {EXT}><img src="https://i.ytimg.com/vi/{vid}/mqdefault.jpg" alt="" loading="lazy">'
                    f'<span><b>{esc(title)} ↗</b><small>{esc(note)}</small></span></a>' for title, note, vid in vids)
    return (f'<section class="vids" id="jp-{k}-videos"><div class="vidhead"><h2>Videos that inspired this list</h2>'
            f'<span>{L("handy to watch before a day out", "出门前可以先看看")}{fromvids}</span></div><div class="vidgrid">{items}</div></section>')


def reservations_box(city):
    """A short list of the reservations we've made in this stop, each linking to its card."""
    b = BOOKED.get(city["key"])
    if not b: return ""
    idx = {p[1]: i + 1 for i, p in enumerate(city["places"])}
    items = "".join(f'<li><a href="#jp-{city["key"]}-p-{idx[n]}"><span class="bi i-check"></span><b>{esc(when)}</b> {esc(n)}</a></li>' for n, when in b.items())
    return f'<section class="resv"><h2>Our reservations</h2><ul>{items}</ul></section>'


def card(city, i, p, view):
    cat, name, area, km, tags, desc, maps, pq = p[:8]
    c = CATS[cat]
    ph = photo_of(city, name)
    ph_h = ""
    if ph:
        bases = ph[0]
        count = f'<span class="phn">1 / {len(bases)}</span>' if len(bases) > 1 else ""
        ph_h = (f'<div class="ph"><a href="#jp-{city["key"]}-ph-{i}" aria-label="{L("Enlarge photo of ", "放大照片：")}{esc(T(name))}"><img src="{bases[0]}-800.webp" alt="{esc(T(name))}" loading="lazy"></a>'
                f'{count}{photo_src(ph[1], ph[2], "phsrc")}</div>')
    booked = BOOKED.get(city["key"], {}).get(name)
    shown_tags = [t for t in tags if t != "Autumn leaves" and not (booked and t == "Book ahead")]
    tags_h = "".join(tag_html(t) for t in shown_tags)
    book_h = f'<div class="bookd"><span class="bi i-check"></span><b>Reserved</b> · {esc(booked)}</div>' if booked else ""
    return f'''<article class="card{' hasph' if ph else ''}{' booked' if booked else ''}" id="jp-{city['key']}-{view}-{i}" data-n="{i}" data-cat="{cat}" data-tags="{esc('|'.join(tags))}" style="--c:{c['color']}">
  {ph_h}<div class="num" aria-hidden="true">{i}</div>
  <div class="cbody">
    <h3>{esc(name)}</h3>
    {book_h}
    <div class="meta"><span class="catlbl">{T(c['title'])} · </span>{esc(area)} <span class="dot">•</span> {esc(km)}</div>
    {f'<div class="tags">{tags_h}</div>' if tags_h else ''}
    <p>{esc(desc)}</p>
    {leaves_line(city, name)}
    <div class="btns"><a class="btn" href="{esc(maps)}" {EXT}><span class="bi i-pin"></span>Open in Maps</a>
    <a class="btn ghost" href="{esc(photos(pq))}" {EXT}><span class="bi i-cam"></span>Photos</a>
    <button type="button" class="btn ghost onmap" data-onmap="{i}" hidden><span class="bi i-map"></span>Show on map</button></div>
  </div></article>'''


# ---------- autumn leaves forecast ----------
LV_START, LV_END = LV.day(LV.START), LV.day(LV.END)
LV_DAYS = (LV_END - LV_START).days + 1


def lv_pct(d):
    return max(0.0, min(100.0, (d - LV_START).days / LV_DAYS * 100))


def lv_spot(k, name):
    return next(sp for sp in LV.SPOTS[k] if sp[0] == name)


def lv_stays(k):
    return [(lbl, LV.day(a), LV.day(b)) for lbl, a, b in LV.STAYS[k]]


def lv_text(sp, about=""):
    """'peak from Nov 22, falling from Dec 9 (Weathernews); tenki.jp: late Nov-early Dec' for one spot."""
    name, p, f, t = sp
    tr = LV.tenki_range(t)
    parts = []
    if p: parts.append(L(f"peak from {about}{LV.fmt(LV.day(p))}, falling from {about}{LV.fmt(LV.day(f))} (Weathernews)",
                         f"{LV.fmt(LV.day(p))}起最佳，{LV.fmt(LV.day(f))}起开始落叶（Weathernews）"))
    if tr: parts.append(f"tenki.jp: {tr[2]}")
    return L("; ", "；").join(parts)


def leaves_line(city, name):
    """A short forecast note on a card, only where leaves.NOTES has one (timing very different from the area)."""
    note = LV.NOTES.get(city["key"], {}).get(name)
    if not note: return ""
    return f'<div class="lvcard"><span class="bi i-leaf"></span><div><span class="lvt">{L("Leaves: ", "红叶：")}</span>{esc(note)}</div></div>'


def leaves_panel(city):
    """Per-stop panel: verdict, then a timeline with one row per forecast spot (two forecasters) and the stay days shaded."""
    k = city["key"]
    if k not in LV.SPOTS: return ""
    stays = lv_stays(k)
    one = timedelta(days=1)
    grid = "".join(f'<i class="lvgrid" style="left:{lv_pct(LV.day(t)):.2f}%"></i>' for t in ("11/10", "11/20", "11/30", "12/10"))
    bands = "".join(f'<i class="lvband" style="left:{lv_pct(a):.2f}%;width:{lv_pct(b + one) - lv_pct(a):.2f}%"></i>' for _, a, b in stays)
    blabels = "".join(f'<span class="lvbl" style="left:{(lv_pct(a) + lv_pct(b + one)) / 2:.2f}%;top:{0 if i % 2 == 0 else 14}px">{esc(T(lbl))}</span>'
                      for i, (lbl, a, b) in enumerate(stays))
    ticks = "".join(f'<span style="left:{lv_pct(LV.day(t)):.2f}%">{lbl}</span>'
                    for t, lbl in (("11/10", L("Nov 10", "11/10")), ("11/20", L("Nov 20", "11/20")), ("11/30", L("Nov 30", "11/30")), ("12/10", L("Dec 10", "12/10"))))
    rows = []
    has = {"wn": False, "tk": False}
    for name in LV.SHOW[k]:
        sp = lv_spot(k, name)
        _, p, f, t = sp
        tr = LV.tenki_range(t)
        dates = []
        if p: dates.append(LV.fmt_range(LV.day(p), LV.day(f)))
        if tr: dates.append(f"tenki.jp {tr[2]}")
        peak, fall = LV.window(sp)
        tip = (f"{T(name)}{L(': ', '：')}{lv_text(sp)}{L('. ', '。')}" + L(" ", "").join(f"{T(lbl)}{L(': ', '：')}{LV.status(peak, fall, a, b)[1]}{L('.', '。')}" for lbl, a, b in stays))
        bars = ""
        if p:
            has["wn"] = True
            bars += f'<i class="lvbar" style="left:{lv_pct(LV.day(p)):.2f}%;width:{lv_pct(LV.day(f)) - lv_pct(LV.day(p)):.2f}%"></i>'
        if tr:
            has["tk"] = True
            bars += f'<i class="lvtk" style="left:{lv_pct(tr[0]):.2f}%;width:{max(lv_pct(tr[1] + one) - lv_pct(tr[0]), 1.5):.2f}%"></i>'
        rows.append(f'<div class="lvrow" role="listitem" tabindex="0"><div class="lvname"><b>{esc(T(name))}</b><small>{esc(" · ".join(dates))}</small></div>'
                    f'<div class="lvtrack">{bars}<span class="lvtip">{esc(tip)}</span></div></div>')
    stay_txt = " · ".join(f"{T(lbl)}{L(': ', '：')}{LV.fmt_range(a, b)}" for lbl, a, b in stays)
    if k in LV.STAY_TITLE: stay_txt = f"{T(LV.STAY_TITLE[k])} {stay_txt}"
    legend = ""
    if has["wn"]: legend += '<span><i class="sw sw-bar"></i>Weathernews: peak until leaves start to fall</span>'
    if has["tk"]: legend += '<span><i class="sw sw-tk"></i>tenki.jp: peak period</span>'
    srcs = " · ".join(f'<a href="{esc(u)}" {EXT}>{esc(t)}</a>' for t, u in LV.SOURCES)
    return f'''<section class="leaves" id="jp-{k}-leaves">
    <div class="lvtxt"><div class="lvjp">紅葉</div><h2>Autumn leaves forecast</h2>
      <p class="lvverdict">{esc(T(LV.VERDICT[k]))}</p>
      <p class="lvnote">{L(f"Places that peak much earlier or later say so on their card. Checked {LV.CHECKED}.", f"最佳时间明显更早或更晚的地方，会在各自的卡片上注明。{zdate(LV.CHECKED)}查询。")}</p>
      <p class="lvsrc">{L("Sources: ", "来源：")}{srcs}</p></div>
    <div class="lvwrap"><div class="lvchart">
      <div class="lvbands" aria-hidden="true">{grid}{bands}</div>
      <div class="lvhead" aria-hidden="true"><span></span><div class="lvtrack">{blabels}</div></div>
      <div class="lvrows" role="list" aria-label="Forecast by spot">{"".join(rows)}</div>
      <div class="lvaxis" aria-hidden="true"><span></span><div class="lvtrack">{ticks}</div></div></div>
      <div class="lvlegend">{legend}
        <span><i class="sw sw-stay"></i>{esc(stay_txt)}</span></div></div>
  </section>'''


def by_type(city):
    num = {i + 1: p for i, p in enumerate(city["places"])}
    out = []
    for key, c in CATS.items():
        items = [(i, p) for i, p in num.items() if p[0] == key]
        if not items: continue
        icon = ICONS[city["icons"].get(key, c["icon"])]
        cards = "\n".join(card(city, i, p, "p") for i, p in items)
        out.append(f'''<section class="sec" data-cat-sec="{key}" style="--c:{c['color']};--t:{c['tint']}">
  <div class="sechead"><div class="secicon">{icon}</div>
    <div><div class="jp">{c['jp']}</div><h2>{T(city.get('titles', {}).get(key, c['title']))}</h2><p class="lead">{esc(city['leads'].get(key, ''))}</p></div></div>
  <div class="grid">{cards}</div>
</section>''')
    return "\n".join(out), [[p for p in city["places"] if p[0] == k] for k in CATS if any(p[0] == k for p in city["places"])]


def area_panel(city):
    num = {i + 1: p for i, p in enumerate(city["places"])}
    idx = {p[1]: i for i, p in num.items()}
    rows = []
    for name, dist, names in city["areas"]:
        chips = "".join(
            f'<a class="achip {pcls_for(num[idx[n]])}" data-pin="{idx[n]}" href="#jp-{city["key"]}-p-{idx[n]}" style="--c:{CATS[num[idx[n]][0]]["color"]}"><b>{idx[n]}</b>{esc(T(n))}</a>'
            for n in names)
        rows.append(f'<div class="arow"><div class="aname">{esc(name)}<span>{esc(dist)}</span></div><div class="achips">{chips}</div></div>')
    return (f'<details class="areas"><summary>Pick by area <span>places close together, to combine in one outing</span></summary>'
            f'<div class="arows">{"".join(rows)}</div></details>')


def pcls_for(p):
    return " ".join([f"pc-{card_cat(p)}"] + [f"pt-{MOODS.index(m)}" for m in p[4] if m in MOODS])


def by_area(city):
    num = {i + 1: p for i, p in enumerate(city["places"])}
    idx = {p[1]: i for i, p in num.items()}
    out, groups = [], []
    for name, dist, names in city["areas"]:
        cards = "\n".join(card(city, idx[n], num[idx[n]], "a") for n in names)
        groups.append([num[idx[n]] for n in names])
        out.append(f'''<section class="sec asec">
  <div class="ahead"><h2>{esc(name)}</h2><span>{L(f"{esc(dist)} from the hotel", f"距酒店{esc(dist)}")}</span></div>
  <div class="grid">{cards}</div>
</section>''')
    return "\n".join(out), groups


def minimal_failing(cards):
    out = []
    for c in ["all"] + CATKEYS:
        fails = []
        for r in range(len(MOODS) + 1):
            for M in itertools.combinations(MOODS, r):
                if any(matches(p, c, M) for p in cards): continue
                if any(set(F) <= set(M) for F in fails): continue
                fails.append(M)
        for M in fails:
            if c != "all" and any(cc == "all" and set(f) <= set(M) for cc, f in out): continue
            out.append((c, M))
    return out


def city_panel(city, nxt):
    k = city["key"]; P = city["places"]; n = len(P)
    filters = n >= FILTER_MIN
    pid = lambda s: f"{k}-{s}"
    tsec, tgroups = by_type(city)
    areas_h = area_panel(city) if city["areas"] else ""
    has_area = False
    agroups = []

    # ----- controls -----
    controls = ""
    if filters:
        seg = (f'<div class="seg"><input class="vh" type="radio" name="{pid("view")}" id="{pid("jv-type")}" checked><label for="{pid("jv-type")}">By type</label>'
               f'<input class="vh" type="radio" name="{pid("view")}" id="{pid("jv-area")}"><label for="{pid("jv-area")}">By area</label></div>') if has_area else ""
        present = [c for c in CATKEYS if any(card_cat(p) == c for p in P)]
        cats = [("all", L("Everything", "全部"), None)] + [(c, T(CATS[c]["title"]) if c != "food" else L("Food", "美食"), CATS[c]["color"]) for c in present]
        cat_h = "".join(
            f'<input class="vh jc" type="radio" name="{pid("cat")}" id="{pid("jc-" + c)}"{" checked" if c == "all" else ""}>'
            f'<label class="chip" for="{pid("jc-" + c)}">{f"<i style=background:{col}></i>" if col else ""}{label}</label>' for c, label, col in cats)
        moods = [m for m in MOODS if any(m in p[4] for p in P)]
        mood_h = "".join(
            f'<input class="vh jm" type="checkbox" id="{pid("jm-" + str(MOODS.index(m)))}"><label class="chip mood{" must" if m == "Must-go" else ""}" for="{pid("jm-" + str(MOODS.index(m)))}">'
            f'{"<span class=ti>" + HEART + "</span>" if m == "Must-go" else ""}{esc(m)}<em>{sum(1 for p in P if m in p[4])}</em></label>' for m in moods)
        controls = f'''<form class="controls" id="{pid("f")}" action="#" autocomplete="off">
        <div class="ctrlhead"><h2>{T(city["planner"])}<span>{L("pick by mood", "按心情挑选")}</span></h2>{seg}</div>
        <div class="row"><span class="rowlbl">Show</span>{cat_h}</div>
        <div class="row"><span class="rowlbl">Feeling</span>{mood_h}</div>
      </form>'''
        status = (f'<div class="status"><span class="cnt-all">{L(f"All {n} places", f"共{n}个地点")}</span><span class="cnt-some">{L("Showing ", "显示 ")}<span class="cnt"></span>{L(f" of {n}", f" / {n}")}</span>'
                  f'<input type="reset" form="{pid("f")}" class="linkbtn clr" value="{L("Clear filters", "清除筛选")}"></div>')
        empty = L('<div class="empty">Nothing matches all of those at once. Untick one, or tap <b>Clear filters</b>.</div>',
                  '<div class="empty">没有同时符合这些条件的地方。取消一个，或点<b>清除筛选</b>。</div>')
    else:
        controls = f'<div class="controls"><div class="ctrlhead"><h2>{T(city["planner"])}<span>{L(f"{n} so far", f"目前{n}个")}</span></h2></div><p class="soonnote">{T(city.get("soon") or "More places are on the way as research continues.")}</p></div>'
        status = empty = ""

    num_ = {i + 1: p for i, p in enumerate(P)}
    pcls = lambda i: pcls_for(num_[i])
    map_t = build_map(city, pin_href=lambda i: f"#jp-{k}-p-{i}", pin_class=pcls).replace('class="map"', 'class="map map-t"', 1)
    map_a = build_map(city, pin_href=lambda i: f"#jp-{k}-a-{i}", pin_class=pcls).replace('class="map"', 'class="map map-a"', 1) if has_area else ""

    day1 = ""
    if city["day1"]:
        todo = "".join(f'<p class="todo"><b>{L("To do:", "待办：")}</b> {esc(T(t))}</p><a class="btn" style="--c:#D9483B" href="{esc(u)}" {EXT}>{esc(T(lbl))} →</a>'
                       for t, lbl, u in city.get("todo", []))   # reminders with a link, e.g. a ticket to buy before a travel day
        day1 = f'<div class="box dark"><h3>{T(city["day1"][0])}</h3><p>{esc(T(city["day1"][1]))}</p>{todo}</div>'
    how = ""
    if city["stop"] == 1:
        how = L('<div class="box how"><h3>How this works</h3><p>Nothing here is planned by the hour. Each day, pick from the options by mood, '
                'energy and weather. Filter below, tap <b>Open in Maps</b> for directions, or <b>Photos</b> to see what a place looks like.</p></div>',
                '<div class="box how"><h3>怎么用</h3><p>这里没有按小时排的行程。每天根据心情、体力和天气从选项里挑。'
                '可以在下面筛选，点<b>在地图中打开</b>看路线，点<b>照片</b>看看地方长什么样。</p></div>')
    if city.get("hotel2"):
        hotel_boxes = (f'<div class="box"><h3>{L("Hotel 1", "酒店1")} · {T(city["dates"])}</h3><p>{esc(T(city["hotel_name"]))}{L(", ", "，")}{esc(T(city["hotel_note"]))}{L(".", "。")}</p>'
                       f'<a class="btn" style="--c:#3A2E2A" href="{esc(city["hotel"]["maps"])}" {EXT}><span class="bi i-pin"></span>Open in Maps</a></div>'
                       f'<div class="box"><h3>{L("Hotel 2", "酒店2")} · {T(city["hotel2_dates"])}</h3><p>{esc(T(city["hotel2_name"]))}{L(", ", "，")}{esc(T(city["hotel2_note"]))}{L(".", "。")}</p>'
                       f'<a class="btn" style="--c:#3A2E2A" href="{esc(city["hotel2"]["maps"])}" {EXT}><span class="bi i-pin"></span>Open in Maps</a></div>')
    else:
        hotel_boxes = (f'<div class="box"><h3>{T(city.get("hotel_box_title")) or L("Home base · ", "住处 · ") + T(city["nights"])}</h3><p>{esc(T(city["hotel_name"]))}{L(", ", "，")}{esc(T(city["hotel_note"]))}{L(".", "。")}</p>'
                       f'<a class="btn" style="--c:#3A2E2A" href="{esc(city["hotel"]["maps"])}" {EXT}><span class="bi i-pin"></span>Open in Maps</a></div>')
    basics_cls = "basics" if (how or city.get("hotel2")) else "basics two"
    nxt_h = ""
    if city.get("next_back"):
        b = city["next_back"]
        nxt_h = f'<a class="nextstop" href="#jp-city-{b[0]}">{L("Next stop: ", "下一站：")}<b>{T(b[1])}</b> <span>{T(b[2])} →</span></a>'
    elif nxt and nxt.get("optional"):
        after = CITIES[CITIES.index(nxt) + 1]
        nxt_h = (f'<a class="nextstop" href="#jp-city-{after["key"]}">{L("Next stop: ", "下一站：")}<b>{T(after["name"])}</b> <span>{T(after["dates"])} →</span></a>'
                 f'<a class="nextstop opt" href="#jp-city-{nxt["key"]}">{T(nxt.get("maybe_label", "Maybe on the way"))}{L(": ", "：")}<b>{T(nxt["name"])}</b> <span>{T(nxt.get("tabdates", "optional stop").lower())} →</span></a>')
    elif nxt:
        nxt_h = f'<a class="nextstop" href="#jp-city-{nxt["key"]}">{L("Next stop: ", "下一站：")}<b>{T(nxt["name"])}</b> <span>{T(nxt["dates"])} →</span></a>'
    else:
        nxt_h = L('<a class="nextstop" href="#jp-city-osaka">Back to <b>Osaka</b> <span>←</span></a>', '<a class="nextstop" href="#jp-city-osaka">回到<b>大阪</b> <span>←</span></a>')

    html = f'''<div class="city" id="jp-city-{k}">
  <section class="hero hero-{k}">
    <div class="txt">
      <div class="kicker">{T(city.get("kicker")) or L("Japan trip guide · stop ", "日本旅行指南 · 第") + str(city["stop"]) + L("", "站")}</div>
      <h1>{T(city["name"])}</h1>
      <div class="jpbig">{L(city["jp"], city["name"].upper())}</div>
      <div class="sub">{T(city["sub"])}</div>
      <div class="pill">{T(city.get("pill")) or (T(city["dates"]) + " · " + T(city["nights"]) if not city.get("hotel2") else T(city["dates"]) + L(" &amp; ", "、") + T(city["hotel2_dates"]))}</div>
    </div>
    <div class="art">{ART[city["art"]]}</div>
  </section>
  <section class="{basics_cls}">
    {how}
    {hotel_boxes}
    {day1 or '<div class="box dark"><h3>Still researching</h3><p>Only a few places so far. More food and sights will be added before the trip.</p></div>'}
  </section>
  {reservations_box(city)}
  {leaves_panel(city)}
  {videos_box(city)}
  <div class="planner">
    <div class="maincol">
      {controls}
      <div class="jp-bytype">{tsec}</div>
      {areas_h}
      {status}
      {empty}
    </div>
    <aside class="mapcol">
      <div class="mapbox"><input class="vh maptog" type="checkbox" id="{pid("maptog")}"><label class="maphead" for="{pid("maptog")}">{L(f"{city['name']} at a glance", f"{T(city['name'])}一览")} <span>{(L(f"{n} places", f"{n}个地点") if n else L("no places yet", "还没有地点"))}</span></label>
        <div class="mapbody">{map_t}{map_a}
        <p class="mapnote">{L("Tap a pin to jump to that place. Distances are straight-line from ", "点地图上的编号跳到对应地点。距离是从")}{L("hotel 1 / hotel 2", "酒店1 / 酒店2") if city.get("hotel2") else (T(city["hotel_name"]) if city.get("optional") else L("the hotel", "酒店"))}{L(" (★).", "（★）算起的直线距离。")}</p>
        <div class="gmap" data-city="{k}" hidden><div class="gmap-head"><span class="gmap-sel"></span><a class="gmap-open" href="#" {EXT}>Open in Google Maps</a></div>
          <iframe title="{L("Google map of ", "谷歌地图：")}{esc(T(city["name"]))}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
          <a class="gmap-jump" href="#" hidden>Go to this place's card ↓</a></div></div>
      </div>
    </aside>
  </div>
  {nxt_h}
  {"".join(photo_box(city, i + 1, p) for i, p in enumerate(P))}
</div>'''

    # ----- per-city CSS -----
    C = f"{R} #jp-city-{k}"
    on = lambda i: f":has(#{pid(i)}:checked)"
    css = []
    if filters:
        rules = []
        for c in CATKEYS:
            sel = f'.card:not([data-cat="{c}"])' + (':not([data-cat="must"])' if c == "food" else "")
            rules.append(f"{C}{on('jc-' + c)} {sel}")
        for m in MOODS:
            rules.append(f'{C}{on("jm-" + str(MOODS.index(m)))} .card:not([data-tags*="{m}"])')
        css.append(",\n".join(rules) + " { display: none; }")

        def state_sel(c, M):
            return C + ("" if c == "all" else on("jc-" + c)) + "".join(on("jm-" + str(MOODS.index(m))) for m in M)
        g = []
        for cont, groups in ((".jp-bytype", tgroups), (".jp-byarea", agroups)):
            for gi, cards in enumerate(groups, 1):
                for c, M in minimal_failing(cards):
                    g.append(f"{state_sel(c, M)} {cont} > div:nth-child({gi})")
        if g: css.append(",\n".join(g) + " { display: none; }")
        css.append(",\n".join(f"{state_sel(c, M)} .empty" for c, M in minimal_failing(P)) + " { display: block; }")
        pins = [f'{C}{on("jc-" + c)} a[data-pin]:not(.pc-{c})' for c in CATKEYS]
        pins += [f'{C}{on("jm-" + str(j))} a[data-pin]:not(.pt-{j})' for j in range(len(MOODS))]
        css.append(",\n".join(pins) + " { opacity: .16; }")
        filt = f"{C}:has(.jm:checked, .jc:not(#{pid('jc-all')}):checked)"
        css.append(f"{filt} .cnt-all {{ display: none; }} {filt} .cnt-some {{ display: inline; }} {filt} .clr {{ display: inline; }}")
        if has_area:
            css.append(f"{C}:has(#{pid('jv-area')}:checked) .jp-byarea, {C}:has(#{pid('jv-area')}:checked) .map-a {{ display: block; }}")
            css.append(f"{C}:has(#{pid('jv-area')}:checked) .jp-bytype, {C}:has(#{pid('jv-area')}:checked) .map-t {{ display: none; }}")
            css.append(f"{C}:has(#{pid('jv-area')}:checked) .catlbl {{ display: inline; }}")
    return html, "\n".join(css)


VERSION = "1.36"
VDATE = "Dec 1, 2026"
CHANGELOG = [
    ("1.36", "Dec 1, 2026", "Kyoto: seven more places from our list (our favorite incense store, Eikandō and Tō-ji with their light-ups, Pontochō, an oden shop, Takayasu ramen and a classical music cafe)."),
    ("1.35", "Nov 29, 2026", "Simplified Chinese version of the whole guide (zh.html), with an EN / 中文 button in the top bar. Same password; temples and sights have their Chinese names."),
    ("1.34", "Nov 23, 2026", "Autumn leaves forecast checked again on Nov 23 for Kyoto, Shiga and Nara: Kyoto is at its peak now, Tōfuku-ji included."),
    ("1.33.1", "Nov 23, 2026", "Kyoto: Kiyomizu-dera's autumn light-up dates and hours (Nov 21-30)."),
    ("1.33", "Nov 21, 2026", "Shirahama: ten more places from our updated list, with photos (two public baths, a day spa, wood-fired pizza, lobster, a bakery, a cafe, a rock arch, a clothing shop). Saki-no-Yu has no fixed closing day, and Kaishu's bath-only visits skip weekends."),
    ("1.32", "Nov 17, 2026", "Kyoto: nine more places from our second list, with photos (yakitori, a salmon breakfast, a stew izakaya, tea rice, waffles, mazemen, shabu-shabu, fugu sushi, an eel restaurant on Ninenzaka), and breakfast details for Miyakoyasai Kamo."),
    ("1.31", "Nov 17, 2026", "Kyoto: five more places from our list, with photos (Utsuwa Monotsuki, AMBER COFFEE, the Hōnen-in canal bridge, Kamogawa Delta, Rurikō-in), and a reminder to book Rurikō-in."),
    ("1.30", "Nov 17, 2026", "Osaka: nine more places from our list, with photos: Saru no Suke, Hokkyokusei, Hotaru, Ginza Kagari, Kappa Ramen, Dynamic Kitchen SUN, Hyomasa, Doguyasuji and HOLBEIN ART SPACE."),
    ("1.29", "Nov 16, 2026", "Kyoto: a reminder to buy the discounted HARUKA one-way ticket to Kansai Airport for Dec 2, with a link to buy it."),
    ("1.28", "Nov 16, 2026", "Autumn leaves forecast refreshed (Nov 16): Osaka Castle Park is at its peak now, most of Kyoto peaks from about Nov 21-24, and Genkyū-en in Hikone now peaks during our stay."),
    ("1.27.1", "Nov 9, 2026", "Leaves forecast: a second Weathernews update today moved eight spots by 1-6 days (Katsuo-ji Nov 20, Arashiyama Nov 23, Nara Park Nov 20)."),
    ("1.27", "Nov 9, 2026", "Osaka: 33 new places from our updated list, with photos and opening days checked. Chains with several branches get one card that names them."),
    ("1.26", "Nov 9, 2026", "Autumn leaves forecast refreshed (Nov 9): Weathernews moved most spots 1-4 days later. Osaka city parks now peak just after we leave, Kyoto peaks around Nov 24-26, Genkyū-en from Nov 30."),
    ("1.25", "Nov 7, 2026", "Sharper photos: 18 cards whose web photos were small now use full-size ones from the same place. Our own photos are unchanged."),
    ("1.24.1", "Nov 7, 2026", "Fixes from a code check: tapping a small photo no longer downloads a second copy of the same size, names removed from comments in the public source, dead code tidied."),
    ("1.24", "Nov 7, 2026", "Nara: the list is in, 15 places from our Google Maps list with photos from the two videos that inspired it, a map and opening days checked. Autumn leaves forecast refreshed (Nov 7): Koyasan and Mount Hiei now end a few days earlier."),
    ("1.23", "Nov 7, 2026", "Osaka: three inspiration videos (Nakatsu, hidden spots, coffee shops). Shiga: photos for the last four places, so every Shiga card has one."),
    ("1.22", "Nov 6, 2026", "Kyoto: Arashiyama Yusai-Tei reserved for Wed Nov 25, entry 12:00-12:30."),
    ("1.21", "Nov 6, 2026", "Kyoto: photos for 71 more places (all but Hanamichi), each linking its source."),
    ("1.20", "Nov 6, 2026", "Password screen: 7 wrong passwords in a row lock it for 15 minutes, with a countdown."),
    ("1.19.1", "Nov 6, 2026", "Fixes: the build now catches photo entries that match no card and unused photo files; the lock screen says so plainly on browsers too old to open the guide, and starts connecting to the font server sooner."),
    ("1.19", "Nov 6, 2026", "Wakayama: photos for all 14 places, each linking its source."),
    ("1.18", "Nov 6, 2026", "Shirahama: photos for all 16 places, each linking its source."),
    ("1.17", "Nov 6, 2026", "Osaka: a storefront photo for 2nd Street Umeda, so every Osaka card now has a photo."),
    ("1.16", "Nov 6, 2026", "Osaka: photos for all the food and coffee places (a dish, a drink or the inside), each linking its Tabelog photo page."),
    ("1.15", "Nov 6, 2026", "Osaka: photos for all the drinks and sights places, each linking its source."),
    ("1.14", "Nov 6, 2026", "Osaka: shop photos (storefront or inside) for seven of the eight shopping places, each linking its source."),
    ("1.13", "Nov 6, 2026", "Osaka: photos of the actual places for Go Go Curry Tsutenkaku, MENSTYLE TANIMOTOKE and Shubodai, found on the web, each linking its source."),
    ("1.12", "Nov 6, 2026", "Osaka: photos for three must-go places (Go Go Curry, Shubodai, LUCUA), freely licensed from Wikimedia Commons, each with its author and licence."),
    ("1.11", "Nov 6, 2026", "Password lock: the page opens with a password, and a device can be remembered for 30 days."),
    ("1.10", "Nov 2, 2026", "Kyoto: 38 food places from the Kyoto FOOD list, three new must-eats, and our three reservations marked on their cards and listed at the top of the tab."),
    ("1.9.1", "Nov 2, 2026", "Leaves forecast trimmed again: two spots per stop and one-line summaries."),
    ("1.9", "Nov 2, 2026", "Shorter leaves forecast: two or three spots per stop. A forecast note now shows only on cards whose timing stands out."),
    ("1.8", "Nov 1, 2026", "Kyoto: 17 more places (Arashiyama and Saga, Shimogamo, Ichijoji) with photos and two more videos. Leaves forecast refreshed for every stop, now with tenki.jp next to Weathernews."),
    ("1.7", "Nov 1, 2026", "Kyoto: Uji added (10 places with photos from the Uji video, linked in a new videos box) and Uji spots in the leaves forecast."),
    ("1.6.1", "Nov 1, 2026", "Shiga photos: one simple credit pointing to the two videos, instead of a link per photo."),
    ("1.6", "Nov 1, 2026", "Hikone tab renamed Shiga, with the full Shiga list (20 new places) and a photo on every place from the list. Links to the two videos that inspired it."),
    ("1.5.1", "Nov 1, 2026", "Site icon (a red torii) for browser tabs and phone home screens."),
    ("1.5", "Nov 1, 2026", "Osaka: 34 places added from the shared Osaka list (sushi, oden, yakiniku, sukiyaki, bars, breakfast spots, a museum garden, a viewpoint) and a new Shopping section."),
    ("1.4", "Oct 29, 2026", "Photos on cards: tap to enlarge, with a link to the source. First one on aoma coffee."),
    ("1.3", "Oct 27, 2026", "Autumn leaves forecast in every tab, a leaves line on matching cards and an Autumn leaves filter. New optional Nara day trip tab (placeholder). Kiyomizu-dera light-up dates corrected: 2026 not announced yet."),
    ("1.2.1", "Oct 16, 2026", "Stronger instructions telling search engines not to list, cache or preview the page."),
    ("1.2", "Oct 16, 2026", "Moved to japan.zhunior.com (GitHub Pages). Dark mode with an Auto/Dark/Light switch. Google map in every tab: tap a pin or Show on map."),
    ("1.1", "Oct 16, 2026", "New optional Wakayama stop tab (11 places from the Wakayama list plus Kishi, Awashima, Koyasan moved from Shirahama). Version numbers added."),
    ("1.0", "Oct 16, 2026", "Shirahama list added (12 places, new Hot springs section). Pick-by-area panels replace the By area view to keep the file small."),
]


def check_photos():
    """Every PHOTOS entry must name a real card (a typo would silently hide the photo), and every photo file must be used."""
    import glob
    cards = {c["key"]: {p[1] for p in c["places"]} for c in CITIES}
    used = set()
    for key, entries in PHOTOS.items():
        for name, v in entries.items():
            assert name in cards.get(key, ()), f"PHOTOS[{key!r}] has {name!r}, which matches no card"
            slug = v if isinstance(v, (str, list)) else v[0]
            used.update(f"photos/{key}/{s}" for s in (slug if isinstance(slug, list) else [slug]))
            if not isinstance(v, (str, list)):
                assert v[2] and v[2].startswith(("https://", "#")), f"photo for {name!r} needs a source link"
    files = {os.path.relpath(f, REPO).rsplit("-", 1)[0] for f in glob.glob(os.path.join(REPO, "photos", "*", "*.webp"))}
    unused = sorted(files - used)
    assert not unused, f"photo files not used by any card (delete them or add them to PHOTOS): {unused}"


def render(lang):
    """Build the page in one language. Returns (squarespace snippet, GitHub Pages page)."""
    I.set_lang(lang); LV.LANG = lang
    panels, city_css = [], []
    for i, city in enumerate(CITIES):
        nxt = CITIES[i + 1] if i + 1 < len(CITIES) else None
        h, c = city_panel(city, nxt)
        panels.append(h); city_css.append(c)

    tabs = "".join(f'<a class="tab{" opt" if c.get("optional") else ""}" href="#jp-city-{c["key"]}" data-city="{c["key"]}"><b>{T(c["name"])}</b><small>{T(c.get("tabdates", c["dates"]))}</small></a>' for c in CITIES)
    tabs += "".join(f'<span class="tab off" aria-disabled="true" title="Coming soon"><b>{n}</b><small>{d}</small></span>' for n, d, *_ in LATER)
    later = "".join(f'<div class="lat" style="--c:{c}"><div class="latjp">{jp}</div><h3>{n}</h3>'
                    f'<div class="latd">{d}</div><div class="latn">{note}</div><span class="soon">Coming soon</span></div>'
                    for n, d, jp, c, note in LATER)

    body = f'''
<header class="bar"><div class="wrap">
  <a class="brand" href="#jp-city-osaka"><i></i>{L("Japan", "日本")}<span>&nbsp;2026</span></a>
  <nav class="tabs" aria-label="Trip stops">{tabs}</nav>
</div></header>
<main class="wrap">
  {"".join(panels)}
  {"" if not LATER else '<section class="later">' + "<h2>Still to plan</h2><p>Options for the rest of the trip are on the way.</p>" + f'<div class="latgrid">{later}</div></section>'}
  <section class="later-old" hidden>
    <h2>Still to plan</h2>
    <p>Options for the rest of the trip are on the way.</p>
    <div class="latgrid">{later}</div>
  </section>
  <footer>{L(f"Japan trip guide · Version {VERSION} · updated {VDATE}", f"日本旅行指南 · 版本 {VERSION} · 更新于{zdate(VDATE)}")}</footer>
</main>'''
    body = body.replace("<footer>", '<div class="foot">').replace("</footer>", "</div>")
    body = re.sub(r"<(/?)(header|main|nav|section|aside|article)\b", r"<\1div", body)

    keys = [c["key"] for c in CITIES]
    first = keys[0]
    targeted = ", ".join(f"#jp-city-{k}:target, #jp-city-{k} :target" for k in keys)
    city_switch = [f"{R} .city {{ display: none; scroll-margin-top: 110px; }}",
                   f"{R}:not(:has({targeted})) #jp-city-{first} {{ display: block; }}",
                   f"{R}:not(:has({targeted})) .tab[data-city=\"{first}\"] {{ background: var(--dark); color: var(--onDark); }}",
                   f"{R}:not(:has({targeted})) .tab[data-city=\"{first}\"] small {{ color: color-mix(in srgb, var(--onDark) 70%, transparent); }}"]
    for k in keys:
        city_switch.append(f"{R} #jp-city-{k}:target, {R} #jp-city-{k}:has(:target) {{ display: block; }}")
        city_switch.append(f"{R}:has(#jp-city-{k}:target, #jp-city-{k} :target) .tab[data-city=\"{k}\"] {{ background: var(--dark); color: var(--onDark); }}")
        city_switch.append(f"{R}:has(#jp-city-{k}:target, #jp-city-{k} :target) .tab[data-city=\"{k}\"] small {{ color: color-mix(in srgb, var(--onDark) 70%, transparent); }}")

    EXTRA = f'''
/* ---- no-JavaScript controls ---- */
{R} .vh {{ position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none; }}
{R} label.chip {{ user-select: none; }}
{R} .vh:checked + label.chip {{ background: var(--dark); color: var(--onDark); border-color: var(--dark); }}
{R} .vh:checked + label.chip em {{ color: color-mix(in srgb, var(--onDark) 70%, transparent); }}
{R} .vh:checked + label.chip.must {{ background: #E2604A; border-color: #E2604A; color: #fff; }}
{R} .vh:checked + label.chip.must .ti svg {{ color: #fff; }}
{R} .vh:focus-visible + label {{ outline: 3px solid var(--sun); outline-offset: 2px; }}
{R} .seg label {{ padding: 7px 16px; border-radius: 99px; font-family: var(--display); font-weight: 500; font-size: 15px; cursor: pointer; }}
{R} .seg .vh:checked + label {{ background: var(--surface); box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
{R} .clr {{ font: inherit; font-weight: 800; -webkit-appearance: none; appearance: none; display: none; }}
{R} .cnt-some {{ display: none; }}
{R} .maincol {{ display: flex; flex-direction: column; counter-reset: jpshown; }}
{R} .controls {{ order: 1; }} {R} .status {{ order: 2; }} {R} .jp-bytype, {R} .jp-byarea {{ order: 4; }} {R} .empty {{ order: 5; }}
{R} .card {{ counter-increment: jpshown; scroll-margin-top: 130px; }}
{R} .status {{ order: 2; margin-top: 12px; }}
{R} .cnt::after {{ content: counter(jpshown); }}
{R} .card:target {{ animation: jp26flash 1.6s ease-out; }}
{R} .jp-byarea, {R} .map-a {{ display: none; }}
{R} .areas {{ order: 3; margin-top: 16px; background: var(--surface); border: 1.5px solid var(--line); border-radius: var(--r); padding: 14px 16px; }}
{R} .areas summary {{ font-family: var(--display); font-weight: 600; font-size: 17px; cursor: pointer; display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
{R} .areas summary span {{ font-family: var(--body); font-size: 13px; font-weight: 700; color: var(--muted); }}
{R} .areas summary::after {{ content: "{L("Show ▸", "展开 ▸")}"; margin-left: auto; font-family: var(--body); font-size: 13px; font-weight: 800; color: var(--accent); }}
{R} .areas[open] summary::after {{ content: "{L("Hide ▾", "收起 ▾")}"; }}
{R} .arows {{ display: grid; gap: 10px; margin-top: 12px; }}
{R} .arow {{ border-top: 1.5px dashed var(--line); padding-top: 10px; }}
{R} .aname {{ font-family: var(--display); font-weight: 600; font-size: 15px; display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
{R} .aname span {{ font-family: var(--body); font-weight: 700; font-size: 12.5px; color: var(--muted); }}
{R} .achips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }}
{R} .achip {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 800; padding: 3px 10px 3px 3px; border-radius: 99px;
  background: var(--chip); border: 1px solid var(--line); text-decoration: none; color: var(--ink); transition: opacity .2s; }}
{R} .achip b {{ background: var(--c); color: #fff; border-radius: 50%; width: 21px; height: 21px; display: inline-flex; align-items: center; justify-content: center;
  font-family: var(--display); font-weight: 600; font-size: 11.5px; }}
{R} .achip:hover {{ border-color: var(--muted); }}
{R} .empty {{ display: none; }}
{R} .latgrid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
@media (max-width: 680px) {{ {R} .latgrid {{ grid-template-columns: minmax(0, 1fr); }} }}
{R} .box p.todo {{ margin-top: 12px; }}
{R} .box p.todo + .btn {{ margin-top: 2px; }}
{R} .soonnote {{ color: var(--muted); font-weight: 700; font-size: 14px; margin-top: 6px; }}
{R} .basics.two {{ grid-template-columns: 1fr 1fr; }}
{R} .tab {{ color: var(--ink); }}
{R} .map .mriver {{ stroke: #A9D3E0; }}
{R} .bi {{ width: 15px; height: 15px; display: inline-block; background: currentColor; flex: none; }}
{R} .i-pin {{ -webkit-mask: url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 22s7-7.2 7-12.2A7 7 0 0 0 5 9.8C5 14.8 12 22 12 22z M12 7.2a2.6 2.6 0 1 0 0 5.2a2.6 2.6 0 1 0 0-5.2z' fill-rule='evenodd'/%3E%3C/svg%3E\") center / contain no-repeat; mask: url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 22s7-7.2 7-12.2A7 7 0 0 0 5 9.8C5 14.8 12 22 12 22z M12 7.2a2.6 2.6 0 1 0 0 5.2a2.6 2.6 0 1 0 0-5.2z' fill-rule='evenodd'/%3E%3C/svg%3E\") center / contain no-repeat; }}
{R} .i-cam {{ -webkit-mask: url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linejoin='round'%3E%3Cpath d='M4 8h3l1.6-2.4h6.8L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z'/%3E%3Ccircle cx='12' cy='13' r='3.4'/%3E%3C/svg%3E\") center / contain no-repeat; mask: url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linejoin='round'%3E%3Cpath d='M4 8h3l1.6-2.4h6.8L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z'/%3E%3Ccircle cx='12' cy='13' r='3.4'/%3E%3C/svg%3E\") center / contain no-repeat; }}
{R} .i-map {{ -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linejoin='round'%3E%3Cpath d='M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linejoin='round'%3E%3Cpath d='M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14'/%3E%3C/svg%3E") center / contain no-repeat; }}
{R} .nextstop.opt {{ margin-top: 10px; border-style: dashed; }}
{R} .tab.opt {{ border: 1.5px dashed var(--muted); padding: 4.5px 12.5px; }}
{R} .tab.opt small {{ font-style: italic; }}
{R} .hero-wakayama {{ background: linear-gradient(170deg, #FFF2DC, #FAD9B4 60%, #F5C5A0); border: 2px dashed #E0B892; }}
{R} .hero-shiga {{ background: linear-gradient(170deg, #FFF0D8, #F8D6AE 60%, #F2C096); }}
{R} .hero-kyoto {{ background: linear-gradient(170deg, #FFE6CF, #F7C7A6 60%, #F1AE8E); }}
{R} .hero-shirahama .txt {{ position: relative; z-index: 1; }}
@media (min-width: 681px) {{ {R} .hero-shirahama .art svg {{ overflow: hidden !important; }} {R} .hero-shirahama .sea-full {{ display: none; }} {R} .hero-shirahama .sea-fade {{ display: inline; }} }}
{R} .hero-shirahama {{ background: linear-gradient(170deg, #FFE7CC, #F8C9A8 60%, #F4B79A); }}
{R} .nextstop {{ display: flex; align-items: center; justify-content: center; gap: 8px; margin-top: 34px; padding: 18px; border-radius: var(--r);
  background: var(--surface); border: 1.5px solid var(--line); font-family: var(--display); font-size: 18px; color: var(--ink); }}
{R} .nextstop b {{ font-weight: 600; color: var(--accent); }}
{R} .nextstop span {{ color: var(--muted); font-size: 15px; }}
{R} .nextstop:hover {{ border-color: var(--muted); }}
{R} .maphead {{ font-family: var(--display); font-weight: 600; font-size: 19px; display: flex; justify-content: space-between; align-items: center; }}
{R} .maphead span {{ font-family: var(--body); font-size: 13px; font-weight: 700; color: var(--muted); }}
@media (max-width: 1020px) {{
  {R} .maphead {{ cursor: pointer; }}
  {R} .maphead::after {{ content: "{L("Show ▸", "展开 ▸")}"; font-family: var(--body); font-size: 13px; font-weight: 800; color: var(--accent); margin-left: 8px; }}
  {R} .maptog:checked + .maphead::after {{ content: "{L("Hide ▾", "收起 ▾")}"; }}
  {R} .mapbody {{ display: none; }}
  {R} .maptog:checked ~ .mapbody {{ display: block; }}
}}
@media (max-width: 680px) {{ {R} .basics.two {{ grid-template-columns: minmax(0, 1fr); }} {R} .maphead span {{ display: none; }} }}
/* ---- autumn leaves forecast ---- */
{R} {{ --leaf: #D9483B; --leaf2: #3F6FB0; --leaftint: #FBE1DA; --stay: rgba(247, 178, 103, .26); }}
{R} .i-leaf {{ -webkit-mask: url("{LEAF_URI}") center / contain no-repeat; mask: url("{LEAF_URI}") center / contain no-repeat; }}
{R} .leaves {{ margin-top: 14px; background: var(--surface); border: 1.5px solid var(--line); border-radius: var(--r); padding: 20px 22px;
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.75fr); gap: 16px 30px; scroll-margin-top: 110px; }}
{R} .lvjp {{ font-family: var(--jpf); font-weight: 900; font-size: 13px; color: var(--leaf); letter-spacing: .1em; }}
{R} .leaves h2 {{ font-size: 22px; margin-top: 2px; }}
{R} .lvverdict {{ margin: 8px 0 0; font-size: 15.5px; font-weight: 700; color: var(--ink); }}
{R} .lvnote, {R} .lvsrc {{ margin: 10px 0 0; font-size: 13px; color: var(--muted); }}
{R} .lvsrc a {{ color: var(--soft); text-decoration: underline; text-underline-offset: 2px; }}
{R} .lvchart {{ --lw: 190px; position: relative; }}
{R} .lvhead, {R} .lvrow, {R} .lvaxis {{ display: grid; grid-template-columns: var(--lw) minmax(0, 1fr); gap: 12px; }}
{R} .lvtrack {{ position: relative; }}
{R} .lvbands {{ position: absolute; top: 0; bottom: 0; left: calc(var(--lw) + 12px); right: 0; pointer-events: none; }}
{R} .lvgrid {{ position: absolute; top: 30px; bottom: 18px; width: 0; border-left: 1px dashed var(--line); }}
{R} .lvband {{ position: absolute; top: 0; bottom: 18px; background: var(--stay); border-radius: 6px; }}
{R} .lvhead {{ height: 30px; }}
{R} .lvbl {{ position: absolute; transform: translateX(-50%); font-size: 11.5px; font-weight: 800; color: var(--soft); white-space: nowrap; line-height: 14px; }}
{R} .lvrow {{ position: relative; padding: 5px 0; border-radius: 8px; outline: none; }}
{R} .lvrow:hover, {R} .lvrow:focus-visible {{ background: color-mix(in srgb, var(--chip) 60%, transparent); }}
{R} .lvrow:focus-visible {{ box-shadow: 0 0 0 2px var(--sun); }}
{R} .lvname {{ min-width: 0; padding-left: 4px; }}
{R} .lvname b {{ display: block; font-size: 13.5px; line-height: 1.2; color: var(--ink); }}
{R} .lvname small {{ display: block; font-size: 11.5px; font-weight: 700; color: var(--muted); line-height: 1.25; margin-top: 1px; }}
{R} .lvbar {{ position: absolute; top: 50%; height: 10px; margin-top: -9px; border-radius: 4px; background: var(--leaf); min-width: 4px; }}
{R} .lvtk {{ position: absolute; top: 50%; height: 4px; margin-top: 4px; border-radius: 2px; background: var(--leaf2); min-width: 4px; }}
{R} .lvrow:not(:has(.lvbar)) .lvtk {{ margin-top: -2px; }}
{R} .sw-tk {{ background: var(--leaf2); height: 4px; border-radius: 2px; }}
{R} .lvname .lvlink {{ font-weight: 600; font-style: italic; }}
{R} .lvbar.off, {R} .sw-off {{ background: repeating-linear-gradient(135deg, var(--leaf) 0 3px, color-mix(in srgb, var(--leaf) 30%, transparent) 3px 6px); }}
{R} .lvtip {{ display: none; position: absolute; right: 0; bottom: calc(50% + 10px); z-index: 3; width: max-content; max-width: min(280px, 100%);
  background: var(--dark); color: var(--onDark); font-size: 12.5px; font-weight: 700; line-height: 1.35; padding: 7px 10px; border-radius: 10px; box-shadow: 0 4px 14px rgba(0,0,0,.18); }}
{R} .lvrow:hover .lvtip, {R} .lvrow:focus .lvtip {{ display: block; }}
{R} .lvaxis {{ height: 18px; }}
{R} .lvaxis .lvtrack span {{ position: absolute; top: 3px; transform: translateX(-50%); font-size: 11px; font-weight: 700; color: var(--muted); white-space: nowrap; }}
{R} .lvlegend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; margin-top: 10px; font-size: 12.5px; font-weight: 700; color: var(--soft); }}
{R} .lvlegend span {{ display: inline-flex; align-items: center; gap: 6px; }}
{R} .sw {{ display: inline-block; width: 18px; height: 10px; border-radius: 4px; flex: none; }}
{R} .sw-bar {{ background: var(--leaf); }}
{R} .sw-stay {{ background: var(--stay); height: 14px; border-radius: 3px; }}
{R} .lvcard {{ display: flex; gap: 7px; align-items: flex-start; margin: 8px 0 0; font-size: 13.5px; color: var(--soft); }}
{R} .lvcard .bi {{ color: var(--leaf); margin-top: 2px; }}
{R} .lvt {{ font-weight: 700; }}
{R} .lvb {{ display: inline-flex; align-items: center; gap: 5px; font-size: 12px; font-weight: 800; padding: 1px 8px; border-radius: 99px; margin: 4px 4px 0 0;
  background: var(--chip); color: var(--soft); white-space: nowrap; }}
{R} .lvb.peak {{ background: var(--leaftint); color: var(--ink); }}
{R} .lvb.peak::before {{ content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--leaf); }}
{R} .lvb.late {{ background: transparent; border: 1px dashed var(--muted); padding: 0 7px; }}
@media (max-width: 860px) {{ {R} .leaves {{ grid-template-columns: minmax(0, 1fr); }} }}
@media (max-width: 680px) {{ {R} .leaves {{ padding: 16px 14px; }} {R} .lvchart {{ --lw: 118px; }} {R} .lvhead, {R} .lvrow, {R} .lvaxis {{ gap: 8px; }}
  {R} .lvbands {{ left: calc(var(--lw) + 8px); }} {R} .lvname b {{ font-size: 12.5px; }} {R} .lvname small {{ font-size: 11px; }} {R} .lvaxis .lvtrack span {{ font-size: 10.5px; }} }}
/* ---- reservations ---- */
{R} {{ --booked: #2F8A57; --bookedtint: #E2F3E8; }}
{R} .i-check {{ -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 12.5l5 5L20 6.5'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 12.5l5 5L20 6.5'/%3E%3C/svg%3E") center / contain no-repeat; }}
{R} .card.booked {{ border-color: var(--booked); box-shadow: 0 0 0 1.5px var(--booked) inset; }}
{R} .bookd {{ display: flex; align-items: center; gap: 6px; margin-top: 6px; padding: 6px 10px; border-radius: 10px; background: var(--bookedtint); color: var(--ink); font-size: 13.5px; font-weight: 700; }}
{R} .bookd b {{ font-weight: 800; }}
{R} .bookd .bi, {R} .resv .bi {{ color: var(--booked); }}
{R} .resv {{ margin-top: 14px; background: var(--surface); border: 1.5px solid var(--booked); border-radius: var(--r); padding: 14px 18px; }}
{R} .resv h2 {{ font-size: 19px; }}
{R} .resv ul {{ list-style: none; margin: 8px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 8px 10px; }}
{R} .resv a {{ display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 99px; background: var(--bookedtint); color: var(--ink); text-decoration: none; font-size: 14px; }}
{R} .resv a:hover {{ box-shadow: 0 0 0 1.5px var(--booked) inset; }}
/* ---- our photos ---- */
{R} .card.hasph {{ flex-wrap: wrap; align-content: flex-start; }}
{R} .card .ph {{ flex: 1 0 100%; display: block; position: relative; margin: -16px -16px 2px -14px; border-radius: calc(var(--r) - 2px) calc(var(--r) - 2px) 0 0; overflow: hidden; background: var(--chip); }}
{R} .card .ph > a {{ display: block; cursor: zoom-in; }}
{R} .card .ph img {{ display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; }}
{R} .card .phsrc {{ position: absolute; left: 10px; bottom: 9px; font-size: 11.5px; font-weight: 800; color: #fff; background: rgba(30, 22, 18, .66); padding: 2px 9px; border-radius: 99px; text-decoration: none; }}
{R} .card .phsrc:hover {{ text-decoration: underline; }}
{R} .phbox {{ display: none; position: fixed; inset: 0; z-index: 50; background: rgba(20, 15, 12, .9); align-items: center; justify-content: center; flex-direction: column; gap: 10px; padding: 16px; }}
{R} .phbox:target {{ display: flex; }}
{R} .phclose {{ position: absolute; inset: 0; cursor: zoom-out; }}
{R} .phstrip {{ position: relative; display: flex; gap: 12px; max-width: 100%; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: thin; }}
{R} .phbox:not(.multi) .phstrip {{ pointer-events: none; }}
{R} .phbox img {{ flex: none; max-width: 100%; max-height: calc(100vh - 70px); border-radius: 12px; scroll-snap-align: center; }}
{R} .phbox:not(.multi) img {{ pointer-events: none; }}
@media (min-width: 900px) {{ {R} .phbox.multi img {{ max-width: calc(50vw - 30px); }} }}
{R} .card .phn {{ position: absolute; right: 10px; top: 9px; font-size: 11.5px; font-weight: 800; color: #fff; background: rgba(30, 22, 18, .66); padding: 2px 9px; border-radius: 99px; pointer-events: none; }}
/* ---- inspiration videos ---- */
{R} .vids {{ margin-top: 14px; background: var(--surface); border: 1.5px solid var(--line); border-radius: var(--r); padding: 16px 18px; scroll-margin-top: 110px; }}
{R} .vids:target {{ animation: jp26flash 1.6s ease-out; }}
{R} .vidhead {{ display: flex; align-items: baseline; gap: 6px 12px; flex-wrap: wrap; }}
{R} .vidhead h2 {{ font-size: 19px; }}
{R} .vidhead span {{ font-size: 13px; font-weight: 700; color: var(--muted); }}
{R} .vidgrid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; margin-top: 12px; }}
{R} .vid {{ display: flex; gap: 12px; align-items: center; text-decoration: none; color: var(--ink); border-radius: 14px; padding: 6px; border: 1.5px solid var(--line); background: var(--surface2); }}
{R} .vid:hover {{ border-color: var(--muted); }}
{R} .vid img {{ width: 140px; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 10px; flex: none; background: var(--chip); }}
{R} .vid b {{ display: block; font-family: var(--display); font-weight: 600; font-size: 16px; }}
{R} .vid small {{ display: block; font-size: 13px; color: var(--soft); margin-top: 2px; line-height: 1.35; }}
@media (max-width: 680px) {{ {R} .vid img {{ width: 112px; }} }}
{R} .phbox p {{ position: relative; margin: 0; color: #F4E8DA; font-size: 13.5px; font-weight: 700; text-align: center; }}
{R} .phbox p a {{ color: #F4E8DA; text-decoration: underline; text-underline-offset: 3px; }}
{R} .hero-nara {{ background: linear-gradient(170deg, #FFF0DE, #F9D3B6 60%, #F3BC9C); border: 2px dashed #E0B892; }}
{chr(10).join(city_switch)}
{chr(10).join(city_css)}
'''
    fonts_import = ('@import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600&family=Nunito:wght@400;700;800&display=swap");\n'
                    '@import url("https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@700;900&display=swap&text=' + urllib.parse.quote(JP_CHARS) + '");\n')
    base = styles.scoped_css().replace(":where(h1,", ":where(form, h1,")
    css = fonts_import + base + EXTRA
    log = "\n".join(f"  v{v} ({dt}): {txt}" for v, dt, txt in CHANGELOG)
    snippet = f'''<!-- Japan trip guide · VERSION {VERSION} · {VDATE}
  Paste everything into a Squarespace Code Block (HTML mode). No JavaScript needed.
Changes:
{log}
-->
<style>{css}</style>
<div id="jp26">{body}</div>
'''
    assert "<script" not in snippet
    # ---------- GitHub Pages version: same page + dark mode + Google map (needs JavaScript) ----------
    import json as _json
    jpdata = {}
    for c in CITIES:
        hs = [c["hotel"]] + ([c["hotel2"]] if c.get("hotel2") else [])
        jpdata[c["key"]] = {
            "hotels": [{"name": (c["hotel_name"] if i == 0 else c["hotel2_name"]), "lat": h["lat"], "lon": h["lon"], "url": h["maps"]} for i, h in enumerate(hs)],
            "places": {str(i + 1): {"name": p[1], "lat": p[8], "lon": p[9], "url": p[6]} for i, p in enumerate(c["places"])},
        }
    DARK = ("--bg: #1C1613; --surface: #28201C; --surface2: #221B17; --ink: #F4E8DA; --soft: #E2CDB8; --muted: #B29D8D; "
            "--line: #3B302A; --chip: #362B25; --accent: #F07261; --dark: #F4E8DA; --onDark: #2A211C; --hero1: #3B2A2B; --hero2: #5E3B34; "
            "--mapgrid: #3E3330; --maplbl: #8C7869; --day: #4A3229; --leaf: #E8604E; --leaf2: #6A96DA; --leaftint: #4A2A24; --booked: #5DBB84; --bookedtint: #1F3A2A; --stay: rgba(247, 178, 103, .13); color-scheme: dark;")
    HEROES = (".hero-shirahama {{ background: linear-gradient(170deg, #3A2A30, #5B3A3A 60%, #6A4038); }} "
              ".hero-kyoto {{ background: linear-gradient(170deg, #3B2A2B, #5E3934 60%, #6E3F35); }} "
              ".hero-shiga {{ background: linear-gradient(170deg, #2F2E26, #4A3F30 60%, #5A4733); }} "
              ".hero-wakayama {{ background: linear-gradient(170deg, #3A2E2A, #5A4234 60%, #684A38); border-color: #8A6A50; }} "
              ".hero-nara {{ background: linear-gradient(170deg, #3A2B2C, #5A3D36 60%, #6A4539); border-color: #8A6A50; }}").replace("{{", "{").replace("}}", "}")
    def dark_block(pre):
        return f"{pre} #jp26 {{ {DARK} }} {pre}, {pre} body {{ background: #1C1613; }} " + " ".join(
            f"{pre} #jp26 {x.strip()}{'' if x.strip().endswith('}') else '}'}" for x in HEROES.split("} ") if x.strip())
    GH_CSS = f'''
html, body {{ margin: 0; background: #FFF8EE; }}
@media (prefers-color-scheme: dark) {{ {dark_block('html:not([data-theme="light"])')} }}
{dark_block('html[data-theme="dark"]')}
#jp26 .bar {{ position: sticky; top: 0; z-index: 20; }}
#jp26 .bar .wrap {{ gap: 12px; }}
#jp26 .themebtn {{ flex: none; border: 1.5px solid var(--line); background: var(--surface); color: var(--ink); border-radius: 99px; padding: 6px 12px;
  font-family: var(--display); font-weight: 500; font-size: 14px; cursor: pointer; }}
#jp26 .themebtn:hover, #jp26 .langbtn:hover {{ border-color: var(--muted); }}
#jp26 .langbtn {{ flex: none; border: 1.5px solid var(--line); background: var(--surface); color: var(--ink); border-radius: 99px; padding: 6px 12px;
  font-family: var(--display); font-weight: 600; font-size: 14px; text-decoration: none; }}
@media (max-width: 680px) {{ #jp26 .themebtn, #jp26 .langbtn {{ font-size: 12.5px; padding: 5px 10px; }} }}
#jp26 .basics .btn {{ background: var(--dark); border-color: var(--dark); color: var(--onDark); }}
@media (min-width: 1021px) {{ #jp26 .mapcol {{ max-height: calc(100vh - 100px); overflow: auto; scrollbar-width: thin; }}
  #jp26 .map {{ max-height: calc(100vh - 480px); min-height: 240px; }} }}
#jp26 .gmap {{ margin-top: 12px; border-radius: 16px; overflow: hidden; border: 1.5px solid var(--line); background: var(--surface2); }}
#jp26 .gmap-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 9px 12px; font-size: 13.5px; font-weight: 800; flex-wrap: wrap; }}
#jp26 .gmap-sel {{ font-family: var(--display); font-weight: 600; font-size: 15px; }}
#jp26 .gmap-open, #jp26 .gmap-jump {{ color: var(--accent); text-decoration: underline; text-underline-offset: 3px; font-weight: 800; font-size: 13px; }}
#jp26 .gmap iframe {{ display: block; width: 100%; height: 300px; border: 0; }}
#jp26 .gmap-jump {{ display: block; padding: 9px 12px; }}
#jp26 .map a.sel .mpin {{ stroke: var(--ink); stroke-width: 1.2; }}
'''
    GH_JS = """
(() => {
  const D = __DATA__;
  const root = document.getElementById("jp26"); if (!root) return;
  const html = document.documentElement;
  // theme: auto (follows the phone) / dark / light
  const KEY = "jpguide-theme";
  const get = () => { try { return localStorage.getItem(KEY) || "auto"; } catch (e) { return "auto"; } };
  const set = v => { try { localStorage.setItem(KEY, v); } catch (e) {} };
  const btn = root.querySelector(".themebtn");
  const LABEL = __LABEL__;
  const apply = v => { if (v === "auto") html.removeAttribute("data-theme"); else html.setAttribute("data-theme", v); if (btn) btn.textContent = LABEL[v]; };
  apply(get());
  if (btn) { btn.hidden = false; btn.addEventListener("click", () => { const order = ["auto", "dark", "light"]; const v = order[(order.indexOf(get()) + 1) % 3]; set(v); apply(v); }); }
  root.querySelectorAll(".onmap, .gmap").forEach(el => el.hidden = false);
  root.querySelectorAll(".mapnote").forEach(el => el.textContent = __MAPNOTE__);
  const lb = root.querySelector(".langbtn");   // the EN / 中文 switch keeps the open tab
  if (lb) lb.addEventListener("click", () => { lb.href = lb.getAttribute("href").split("#")[0] + location.hash; });
  const src = (lat, lon, z) => `https://maps.google.com/maps?q=${lat},${lon}&z=${z}&hl=__HL__&output=embed`;
  function show(city, n, scroll) {
    const box = root.querySelector(`.gmap[data-city="${city}"]`); if (!box) return;
    const d = D[city]; const p = n ? d.places[n] : d.hotels[0]; if (!p) return;
    box.querySelector("iframe").src = src(p.lat, p.lon, n ? 16 : 14);
    box.querySelector(".gmap-sel").textContent = n ? `${n} · ${p.name}` : `★ ${p.name}`;
    box.querySelector(".gmap-open").href = p.url;
    const j = box.querySelector(".gmap-jump");
    if (n) { j.hidden = false; j.href = `#jp-${city}-p-${n}`; } else j.hidden = true;
    root.querySelectorAll(`#jp-city-${city} .map a[data-pin]`).forEach(a => a.classList.toggle("sel", a.dataset.pin === String(n)));
    if (scroll) {
      const tog = root.querySelector(`#${city}-maptog`); if (tog && !tog.checked && matchMedia("(max-width: 1020px)").matches) tog.checked = true;
      const smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
      box.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "center" });
    }
  }
  function visibleCity() {
    const h = decodeURIComponent(location.hash || "");
    let m = h.match(/^#jp-city-([a-z]+)$/) || h.match(/^#jp-([a-z]+)-(p|ph)-[0-9]+$/);
    if (m && D[m[1]]) return m[1];
    const c = root.querySelector(".city"); return c ? c.id.replace("jp-city-", "") : null;
  }
  function lazy() { const c = visibleCity(); if (!c) return; const f = root.querySelector(`.gmap[data-city="${c}"] iframe`); if (f && !f.getAttribute("src")) show(c, null, false); }
  root.addEventListener("click", e => {
    const pin = e.target.closest(".map a[data-pin]");
    if (pin) { e.preventDefault(); const c = pin.closest(".city").id.replace("jp-city-", ""); show(c, pin.dataset.pin, false); return; }
    const b = e.target.closest(".onmap");
    if (b) { const c = b.closest(".city").id.replace("jp-city-", ""); show(c, b.dataset.onmap, true); }
  });
  window.addEventListener("hashchange", () => setTimeout(lazy, 50));
  lazy(); window.addEventListener("load", lazy);
})();
""".replace("__DATA__", _json.dumps(jpdata, ensure_ascii=False)).replace("__HL__", L("en", "zh-CN")) \
       .replace("__LABEL__", _json.dumps(L({"auto": "Theme · Auto", "dark": "Theme · Dark", "light": "Theme · Light"}, {"auto": "主题 · 自动", "dark": "主题 · 深色", "light": "主题 · 浅色"}), ensure_ascii=False)) \
       .replace("__MAPNOTE__", _json.dumps(L("Tap a pin to see it on the Google map below. Distances are straight-line from the starred point.", "点编号可在下面的谷歌地图上查看。距离是从★点算起的直线距离。"), ensure_ascii=False))
    switch = L('<a class="langbtn" href="zh.html" hreflang="zh-Hans" lang="zh-Hans" title="中文版">中文</a>', '<a class="langbtn" href="./" hreflang="en" lang="en" title="English version">EN</a>')
    theme = L('<button type="button" class="themebtn" hidden aria-label="Switch light or dark theme">Theme · Auto</button>', '<button type="button" class="themebtn" hidden aria-label="切换浅色或深色主题">主题 · 自动</button>')
    gh_body = re.sub(r'(<div class="tabs" aria-label="[^"]*">.*?</div>)', lambda m: m[1] + switch + theme, snippet, count=1, flags=re.S)
    gh_body = gh_body.replace("Paste everything into a Squarespace Code Block (HTML mode). No JavaScript needed.", "GitHub Pages version (japan.zhunior.com), with dark mode and Google maps.")
    gh_page = (f'''<!doctype html>
<html lang="{L("en", "zh-Hans")}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex">
<meta name="googlebot" content="noindex, nofollow, noarchive, nosnippet">
<meta name="bingbot" content="noindex, nofollow, noarchive">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark">
<title>{L("Japan Trip Guide", "日本旅行指南")}</title>
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#FFF8EE" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1C1613" media="(prefers-color-scheme: dark)">
<style>{GH_CSS}</style>
</head><body>
{gh_body}
<script>{GH_JS}</script>
</body></html>
''')
    return snippet, gh_page


def check_text(page, what):
    visible = re.sub(r"<style>.*?</style>|<script>.*?</script>", "", page, flags=re.S)
    for bad in (r"\bPhil\b", "Sicong", "Lilian", "—", "–", "─"):
        assert not re.search(bad, visible), f"{what}: {bad!r} on the page"


def build():
    check_photos()
    for f in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png"):
        assert os.path.exists(os.path.join(REPO, f)), f"missing {f} (run source/build_icons.py)"
    import lock
    pw = lock.password()
    assert pw, "No password: set GUIDE_PASSWORD or write it to source/.guide_password (see source/lock.py)"
    from data import CITIES as _C
    names = {p[1] for c in _C for p in c["places"]} | {c["hotel_name"] for c in _C} | {c.get("hotel2_name") for c in _C if c.get("hotel2_name")}
    for lang, out, plain in (("en", "index.html", "index-plain.html"), ("zh", "zh.html", "zh-plain.html")):
        snippet, gh_page = render(lang)
        if lang == "en":
            check_text(snippet, "squarespace")
            open(os.path.join(OUTDIR, f"squarespace-v{VERSION}.html"), "w").write(snippet)
        else:
            gh_page, missing = I.translate_html(gh_page, allow=names | set(I.ALLOW))
            miss = os.path.join(OUTDIR, "zh-missing.txt")
            if missing:
                open(miss, "w").write("\n".join(sorted(missing)) + "\n")
                sys.exit(f"zh.html: {len(missing)} English texts have no Chinese yet; they are listed in {miss}. Add them to source/zh.py.")
            if os.path.exists(miss): os.remove(miss)
        check_text(gh_page, out)
        # The open page goes to *-plain.html (git-ignored, for tests); the published page is the locked version.
        open(os.path.join(REPO, plain), "w").write(gh_page)
        head_meta = "\n".join(l for l in gh_page.split("</head>")[0].splitlines() if l.startswith(("<meta name=", "<meta name=\"", "<link rel=", "<title>")))
        locked = lock.lock(gh_page, pw, head_meta, lang)
        open(os.path.join(REPO, out), "w").write(locked)
        print(f"{out} v{VERSION}: {len(gh_page):,} characters, {len(locked):,} once locked")
        if lang == "en": print(f"squarespace variant: {len(snippet):,} characters (Squarespace Code Block limit is about 300,000)")
    I.set_lang("en"); LV.LANG = "en"


if __name__ == "__main__":
    build()
