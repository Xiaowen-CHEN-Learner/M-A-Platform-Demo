"""Optional: redraw the base map (outlines, water, labels) on Reputation & geography.

Only needed to change the map's area or outlines. Day-to-day, update_charts.py redraws
the markers from the "Competitors by region" table and needs nothing extra.

Needs shapely (pip install shapely) and two public-domain Natural Earth files in GEO_DIR:
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_1_states_provinces.geojson  -> admin1_50m.geojson
  .../ne_50m_lakes.geojson -> lakes_50m.geojson

    python tools/charts/make_basemap.py GEO_DIR OUT_FILE

Paste OUT_FILE over the <svg> on Reputation & geography, then run update_charts.py to
fill in the description and markers. If you change LON0/LON1/LAT0/LAT1 here, change them
in update_charts.py too.
"""
import json, math, sys
from shapely.geometry import shape, box, Polygon, LineString

geo, out = sys.argv[1], sys.argv[2]
LON0, LON1, LAT0, LAT1 = -126.0, -100.0, 45.2, 60.2
W = 900
COS = math.cos(math.radians(52.7))
K = W / ((LON1 - LON0) * COS)
H = round((LAT1 - LAT0) * K)
CLIP = box(LON0 - 0.3, LAT0 - 0.3, LON1 + 0.3, LAT1 + 0.3)
TOL = 0.02
HOME = "Alberta"
NEIGH = ["British Columbia", "Saskatchewan", "Manitoba", "Washington", "Oregon", "Idaho", "Montana", "North Dakota", "South Dakota", "Wyoming"]


def xy(lon, lat):
    return (lon - LON0) * COS * K, (LAT1 - lat) * K


def ring_d(coords):
    pts = [xy(*c[:2]) for c in coords]
    out, last = [], None
    for x, y in pts:
        p = (round(x), round(y))
        if p != last:
            out.append(p); last = p
    if len(out) < 3:
        return ""
    return "M" + " ".join(f"{x} {y}" for x, y in out) + "Z"


def poly_d(g):
    polys = [g] if isinstance(g, Polygon) else list(getattr(g, "geoms", []))
    parts = []
    for p in polys:
        if not isinstance(p, Polygon) or p.area < 0.004:
            continue
        parts.append(ring_d(p.exterior.coords))
        parts += [ring_d(i.coords) for i in p.interiors if Polygon(i).area > 0.02]
    return "".join(parts)


admin = json.load(open(f"{geo}/admin1_50m.geojson"))
shapes = {}
for f in admin["features"]:
    n = f["properties"].get("name")
    if n in NEIGH + [HOME]:
        g = shape(f["geometry"]).buffer(0).intersection(CLIP).simplify(TOL, preserve_topology=True)
        shapes[n] = poly_d(g)

lakes = []
for f in json.load(open(f"{geo}/lakes_50m.geojson"))["features"]:
    g = shape(f["geometry"]).buffer(0)
    if g.intersects(CLIP) and g.area > 0.05:
        lakes.append(poly_d(g.intersection(CLIP).simplify(TOL, preserve_topology=True)))

S = []
a = S.append
a(f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="map-t map-d" style="display: block; box-sizing: border-box; width: 100%; height: auto; background: #FFFFFF; border: 1px solid #EEF0F3; border-radius: 8px; font-family: Inter, system-ui, sans-serif">')
a('<title id="map-t">Alberta and the neighbouring US states: claimed territory, client base and competitors by region</title>')
a('<desc id="map-d"></desc>')
for n in NEIGH:
    if shapes.get(n):
        a(f'<path d="{shapes[n]}" style="fill: #F2F4F7; stroke: #D0D5DD; stroke-width: 1"></path>')
a(f'<path d="{shapes[HOME]}" style="fill: #E8EEFC; stroke: #1D4ED8; stroke-width: 1.5"></path>')
for d in lakes:
    if d:
        a(f'<path d="{d}" style="fill: #E0F2FE; stroke: #BAE0F7; stroke-width: 1"></path>')

for t, lon, lat in [("ALBERTA", -114.7, 58.4), ("BRITISH COLUMBIA", -122.6, 55.6), ("SASKATCHEWAN", -105.9, 56.2),
                    ("MONTANA", -106.2, 46.9), ("IDAHO", -115.45, 45.85), ("WASHINGTON", -120.9, 46.25), ("MANITOBA", -100.25, 52.0)]:
    x, y = xy(lon, lat)
    col = "fill: #1D4ED8; opacity: 0.55" if t == "ALBERTA" else "fill: #98A2B3"
    size = 18 if t == "ALBERTA" else 12
    anchor = "end" if t == "MANITOBA" else "middle"
    a(f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" style="font-size: {size}px; font-weight: 600; letter-spacing: 0.08em; {col}">{t}</text>')

a('<g id="map-markers">\n</g>')

# Scale bar: 200 km
km = 200 / 111.2 * K
x0, y0 = 24, H - 22
a(f'<path d="M{x0} {y0}h{km:.0f}" style="stroke: #475467; stroke-width: 2"></path>')
a(f'<path d="M{x0} {y0-5}v10M{x0+km:.0f} {y0-5}v10" style="stroke: #475467; stroke-width: 2"></path>')
a(f'<text x="{x0}" y="{y0-9}" style="font-size: 12px; fill: #475467">200 km</text>')
a('</svg>')
open(out, "w").write("\n".join(S))
print("bytes", sum(len(s) for s in S), "size", W, H)
