# Збирає дороги й назви населених пунктів з OpenStreetMap для програми «Рейси» (режим штурмана).
# Вхід: відфільтрований .osm.pbf регіону. Вихід: <id>_roads.txt.gz, <id>_places.txt.gz
# Формати (як у додатку): roads — id|тип|lat,lon;lat,lon;…  (0 траса, 1 місцева, 2 польова); places — lat|lon|place|name:uk|name
# Дані: © OpenStreetMap contributors, ODbL.
import gzip, sys, osmium

MAJOR = {"motorway", "trunk", "primary", "secondary", "motorway_link", "trunk_link", "primary_link", "secondary_link"}
LOCAL = {"tertiary", "tertiary_link", "unclassified", "residential", "living_street"}
PLACES = {"city", "town", "village", "hamlet"}

class H(osmium.SimpleHandler):
    def __init__(self, rw, pw):
        super().__init__(); self.rw, self.pw = rw, pw; self.nr = self.np = 0
    def node(self, n):
        p = n.tags.get("place")
        if p in PLACES and n.location.valid():
            name = n.tags.get("name", "").replace("|", " "); uk = n.tags.get("name:uk", "").replace("|", " ")
            if name or uk:
                self.pw.write(f"{n.location.lat:.5f}|{n.location.lon:.5f}|{p}|{uk}|{name}\n"); self.np += 1
    def way(self, w):
        hw = w.tags.get("highway")
        t = 0 if hw in MAJOR else 1 if hw in LOCAL else 2 if hw == "track" else -1
        if t < 0: return
        pts = [f"{nd.lat:.5f},{nd.lon:.5f}" for nd in w.nodes if nd.location.valid()]
        if len(pts) >= 2:
            self.rw.write(f"{w.id}|{t}|{';'.join(pts)}\n"); self.nr += 1

src, rid = sys.argv[1], sys.argv[2]
with gzip.open(f"out/{rid}_roads.txt.gz", "wt", encoding="utf-8") as rw, gzip.open(f"out/{rid}_places.txt.gz", "wt", encoding="utf-8") as pw:
    h = H(rw, pw); h.apply_file(src, locations=True)
print(f"{rid}: roads {h.nr}, places {h.np}")
