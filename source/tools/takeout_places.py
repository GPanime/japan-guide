"""Read Google Takeout "Maps (your places)" files and list the places near a point, ready to turn into cards.

How to run:
    python3 source/tools/takeout_places.py <lat> <lon> <km> Saved_Places.json [Labeled_places.json] [Reviews.json] > near.json

- Saved Places.json  = the Starred list (GeoJSON; each place has a cid link in google_maps_url, and a note in Comment if one was written).
- Labeled places.json = our own private labels on the map ("Blue bridge", "Photo street"): name and point only, no cid.
- Reviews.json       = our reviews: text, stars, and answers such as "Price per person".
Any file can be left out; the kind of file is read from its name.
Prints a JSON list sorted by distance: name, lat, lon, km, maps (cid link or a coordinates search link), address, note, src.

Lists shared by link (like "Travel plans") are not in Takeout as places with notes; read those with
source/read_gmaps_list.py, or in the browser pane (docs/GUIDE.md section 12).
Takeout points are [lon, lat]; this prints lat and lon separately so they can go straight into a place tuple.
"""
import json, math, sys


def km(a, b, c, d):
    p = math.pi / 180
    h = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def main():
    lat0, lon0, rad = map(float, sys.argv[1:4])
    out = {}
    for path in sys.argv[4:]:
        kind = "labeled" if "abel" in path else "reviews" if "eview" in path else "starred"
        for f in json.load(open(path, encoding="utf-8")).get("features", []):
            lon, lat = f["geometry"]["coordinates"][:2]
            pr = f.get("properties", {})
            loc = pr.get("location", {})
            name = loc.get("name") or pr.get("name") or pr.get("address") or ""
            if not name or (lat == 0 and lon == 0):
                continue
            d = km(lat0, lon0, lat, lon)
            if d > rad:
                continue
            maps = pr.get("google_maps_url") or f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"
            key = maps if "cid=" in maps else f"{name}@{lat:.4f},{lon:.4f}"
            r = out.setdefault(key, dict(name=name, lat=lat, lon=lon, km=round(d, 1), maps=maps,
                                         address=loc.get("address") or pr.get("address", ""), note="", src=[]))
            r["src"].append(kind)
            if pr.get("Comment"):
                r["note"] = pr["Comment"]
            if kind == "reviews":
                bits = [pr.get("review_text_published", "")]
                bits += [f'{q["question"]}: {q["selected_option"]}' for q in pr.get("questions", []) if q.get("selected_option")]
                if pr.get("five_star_rating_published"):
                    bits.append(f'{pr["five_star_rating_published"]} stars')
                r["note"] = " | ".join(b for b in bits if b)
    json.dump(sorted(out.values(), key=lambda r: r["km"]), sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
