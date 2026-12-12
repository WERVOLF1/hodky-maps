# Split region packs (out/<id>_roads.txt.gz, out/<id>_places.txt.gz) into 0.25 deg tiles tiles/<la>_<lo>.txt.gz
# (la=floor(lat*4), lo=floor(lon*4)); lines: roads 'id|type|lat,lon;...' and places 'P|lat|lon|place|name:uk|name'.
# tiles/index.json: {date, step, tiles: {name: [bytes, hash]}}
import gzip, hashlib, json, math, os, sys, datetime, collections

K = 4
ids = sys.argv[1:]
# Only tiles fully inside the (grid-expanded) region boxes: edge tiles outside would be incomplete.
allowed = set()
for r in json.load(open("regions.json")):
    w, so, e, n = r["bbox"]
    for a in range(math.floor(so * K), math.ceil(n * K)):
        for b in range(math.floor(w * K), math.ceil(e * K)):
            allowed.add((a, b))
roads = collections.defaultdict(dict)   # tile -> {id: line}
places = collections.defaultdict(set)

def tk(lat, lon): return (math.floor(lat * K), math.floor(lon * K))

for rid in ids:
    for line in gzip.open(f"out/{rid}_roads.txt.gz", "rt", encoding="utf-8"):
        line = line.rstrip("\n")
        wid, t, c = line.split("|", 2)
        pts = [tuple(map(float, p.split(","))) for p in c.split(";")]
        ks = set()
        for i, (la, lo) in enumerate(pts):
            ks.add(tk(la, lo))
            if i:
                a, b = tk(*pts[i - 1]), tk(la, lo)
                if a != b:
                    for x in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
                        for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
                            ks.add((x, y))
        for k in ks: roads[k][wid] = line
    for line in gzip.open(f"out/{rid}_places.txt.gz", "rt", encoding="utf-8"):
        line = line.rstrip("\n")
        la, lo = map(float, line.split("|")[:2])
        places[tk(la, lo)].add("P|" + line)

os.makedirs("tiles", exist_ok=True)
idx = {}
for k in sorted((set(roads) | set(places)) & allowed):
    body = "\n".join(sorted(roads[k].values()) + sorted(places[k])) + "\n"
    name = f"{k[0]}_{k[1]}"
    data = gzip.compress(body.encode("utf-8"), 9, mtime=0)
    open(f"tiles/{name}.txt.gz", "wb").write(data)
    idx[name] = [len(data), hashlib.md5(body.encode("utf-8")).hexdigest()[:10]]
json.dump({"date": datetime.date.today().isoformat(), "step": 1 / K, "tiles": idx},
          open("tiles/index.json", "w"), separators=(",", ":"))
print(f"tiles: {len(idx)}, MB {sum(v[0] for v in idx.values()) / 2**20:.1f}")
