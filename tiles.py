# Ріже набори областей (out/<id>_roads.txt.gz, out/<id>_places.txt.gz) на шматки 0,25° × 0,25°.
# Шматок tiles/<la>_<lo>.txt.gz, де la = floor(lat*4), lo = floor(lon*4).
# Усередині: рядки доріг «id|тип|lat,lon;…» (дорога, що перетинає межу, лежить в обох шматках)
# і рядки назв «P|lat|lon|place|name:uk|name».
# tiles/index.json: {"date":…, "step":0.25, "tiles": {"la_lo": [байти, "хеш"]}} — хеш для перевірки оновлень у додатку.
import gzip, hashlib, json, math, os, sys, datetime, collections

K = 4  # шматків на градус
ids = sys.argv[1:]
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
for k in sorted(set(roads) | set(places)):
    body = "\n".join(sorted(roads[k].values()) + sorted(places[k])) + "\n"
    name = f"{k[0]}_{k[1]}"
    data = gzip.compress(body.encode("utf-8"), 9, mtime=0)
    open(f"tiles/{name}.txt.gz", "wb").write(data)
    idx[name] = [len(data), hashlib.md5(body.encode("utf-8")).hexdigest()[:10]]
json.dump({"date": datetime.date.today().isoformat(), "step": 1 / K, "tiles": idx},
          open("tiles/index.json", "w"), separators=(",", ":"))
print(f"tiles: {len(idx)}, MB {sum(v[0] for v in idx.values()) / 2**20:.1f}")
