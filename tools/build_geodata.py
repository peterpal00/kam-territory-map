"""Build the bundled map data (src/kam_map/data/geo.json).

This script is for maintainers only. The app never downloads anything: it
reads the JSON file this script writes.

Sources (all downloaded into .cache/geodata/, which is git-ignored):

* OpenStreetMap settlement (admin_level=8) and Budapest district
  (admin_level=9) boundaries, via the Overpass API.            License: ODbL 1.0
* OpenStreetMap rivers (Duna, Tisza and Danube branches) and Lake Balaton.
* Wikidata property P939 (KSH settlement code) to join OSM to KSH.  CC0
* KSH Helységnévkönyv 2012 (settlement -> kistérség, the 2007-2013
  small-region system) and 2018 (settlement -> járás, the 2013- district
  system), via the Internet Archive because ksh.hu blocks scripted downloads.

Borders line up exactly because every polygon is assembled from the same
simplified OSM ways: a border shared by two settlements is simplified once.

Usage:  uv run --group geo python tools/build_geodata.py [--refresh]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from shapely import make_valid
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import linemerge, polygonize, polylabel, unary_union

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "geodata"
OUT = ROOT / "src" / "kam_map" / "data" / "geo.json"

# Display projection: equirectangular, scaled at Hungary's mean latitude.
PHI0 = 47.17
KX = math.cos(math.radians(PHI0))

TOL_COUNTRY = 0.0012  # ~130 m, for the national map
TOL_BUDAPEST = 0.00012  # ~13 m, for the Budapest map

OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "kam-territory-map-geodata-builder/1.0 (+https://github.com/peterpal00/kam-territory-map)"
SOURCES = {
    "osm_admin.json": (
        "overpass",
        '[out:json][timeout:500];area["ISO3166-1"="HU"][admin_level=2]->.hu;'
        "(rel(area.hu)[boundary=administrative][admin_level=8];"
        'rel(area.hu)[boundary=administrative][admin_level=9]["name"~"kerület$"];);'
        "out body;>;out skel qt;",
    ),
    "osm_water.json": (
        "overpass",
        '[out:json][timeout:300];area["ISO3166-1"="HU"][admin_level=2]->.hu;'
        '(way(area.hu)[waterway=river][name~"^(Duna|Tisza|Ráckevei \\\\(Soroksári\\\\)-Duna|Szentendrei-Duna|'
        'Mosoni-Duna)$"];'
        'rel(area.hu)[natural=water][name="Balaton"];);out body;>;out skel qt;',
    ),
    "wd_ksh.csv": ("wikidata", "SELECT ?item ?ksh WHERE { ?item wdt:P939 ?ksh }"),
    "hnk_2012.xls": ("url", "https://web.archive.org/web/20261003152252id_/https://www.ksh.hu/docs/hun/hnk/hnk_2012.xls"),
    "hnk_2018.xlsx": ("url", "https://web.archive.org/web/2019id_/http://www.ksh.hu/docs/hun/hnk/hnk_2018.xlsx"),
}


def fetch(name: str, refresh: bool) -> Path:
    path = CACHE / name
    if path.exists() and not refresh:
        return path
    CACHE.mkdir(parents=True, exist_ok=True)
    kind, what = SOURCES[name]
    if kind == "overpass":
        data = urllib.parse.urlencode({"data": what}).encode()
        req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
    elif kind == "wikidata":
        url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": what})
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv"})
    else:
        req = urllib.request.Request(what, headers={"User-Agent": "Mozilla/5.0 " + UA})
    print(f"downloading {name} ...", file=sys.stderr)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                path.write_bytes(r.read())
            return path
        except Exception as exc:  # noqa: BLE001 - retry any network error
            print(f"  retry {attempt + 1}: {exc}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"could not download {name}")


def proj(lon: float, lat: float) -> tuple[float, float]:
    return (lon * KX, lat)


# --------------------------------------------------------------------------- OSM topology


class Topology:
    """OSM ways split at junction nodes, each piece simplified exactly once."""

    def __init__(self, elements: list[dict]):
        self.nodes = {e["id"]: proj(e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
        self.ways = {e["id"]: e["nodes"] for e in elements if e["type"] == "way"}
        self.rels = [e for e in elements if e["type"] == "relation"]
        use = Counter()
        for nodes in self.ways.values():
            for n in set(nodes):
                use[n] += 1
            use[nodes[0]] += 1
            use[nodes[-1]] += 1
        self.junction = {n for n, c in use.items() if c > 1}
        self.pieces: dict[int, list[tuple[int, ...]]] = {}
        for wid, nodes in self.ways.items():
            parts, cur = [], [nodes[0]]
            for n in nodes[1:]:
                cur.append(n)
                if n in self.junction and n != nodes[-1]:
                    parts.append(tuple(cur))
                    cur = [n]
            parts.append(tuple(cur))
            self.pieces[wid] = parts
        self._cache: dict[tuple[tuple[int, ...], float], LineString] = {}

    def piece_line(self, piece: tuple[int, ...], tol: float) -> LineString:
        key = (piece, tol)
        if key not in self._cache:
            line = LineString([self.nodes[n] for n in piece])
            if tol:
                closed = piece[0] == piece[-1]
                s = line.simplify(tol, preserve_topology=False)
                if closed and len(s.coords) < 4:
                    s = line.simplify(tol / 4, preserve_topology=False)
                    if len(s.coords) < 4:
                        s = line
                line = s
            self._cache[key] = line
        return self._cache[key]

    def polygon(self, rel: dict, tol: float):
        outer, inner = [], []
        for m in rel["members"]:
            if m["type"] != "way" or m["ref"] not in self.pieces:
                continue
            target = inner if m.get("role") == "inner" else outer
            for p in self.pieces[m["ref"]]:
                target.append(self.piece_line(p, tol))
        shell = unary_union(list(polygonize(unary_union(outer))))
        if inner:
            holes = unary_union(list(polygonize(unary_union(inner))))
            shell = shell.difference(holes)
        shell = make_valid(shell)
        polys = [g for g in getattr(shell, "geoms", [shell]) if isinstance(g, Polygon) and g.area > 0]
        return MultiPolygon(polys) if len(polys) != 1 else polys[0]


# --------------------------------------------------------------------------- helpers


def rnd(geom, nd=5):
    def r(coords):
        return [[round(x, nd), round(y, nd)] for x, y in coords]

    polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    out = []
    for p in polys:
        if p.is_empty or p.area < 1e-9:
            continue
        out.append([r(p.exterior.coords)] + [r(i.coords) for i in p.interiors])
    return out


def label_point(geom, tol):
    biggest = max(getattr(geom, "geoms", [geom]), key=lambda g: g.area)
    p = polylabel(biggest, tol)
    return [round(p.x, 5), round(p.y, 5)]


def clean(geom):
    geom = make_valid(geom).buffer(0)
    polys = [g for g in getattr(geom, "geoms", [geom]) if isinstance(g, Polygon) and g.area > 1e-9]
    return MultiPolygon(polys) if len(polys) != 1 else polys[0]


def read_hnk(path: Path, unit_word: str) -> dict[str, dict]:
    """KSH code -> {name, county, unit_code, unit_name, unit_seat}."""
    xl = pd.ExcelFile(path)
    raw = pd.read_excel(xl, xl.sheet_names[0], header=None, dtype=str)
    start = next(i for i in range(10) if str(raw.iat[i, 0]).strip().lower() == "megnevezése") + 1
    head = next(i for i in range(10) if str(raw.iat[i, 4]).strip() == unit_word)
    assert head < start
    out = {}
    for _, row in raw.iloc[start:].iterrows():
        name, code = row[0], row[1]
        if not isinstance(code, str) or not code.strip().isdigit():
            continue
        out[code.strip().zfill(5)] = {
            "name": str(name).strip(),
            "county": str(row[3]).strip(),
            "unit_code": str(row[4]).strip().split(" ")[0],
            "unit_name": str(row[5]).strip(),
            "unit_seat": str(row[6]).strip(),
        }
    return out


def lines_of(elements, names):
    nodes = {e["id"]: proj(e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    res = defaultdict(list)
    for e in elements:
        if e["type"] == "way" and e.get("tags", {}).get("name") in names:
            res[e["tags"]["name"]].append(LineString([nodes[n] for n in e["nodes"]]))
    return res


def coords_of_lines(geom, tol, nd=5):
    geom = geom.simplify(tol)
    out = []
    for g in getattr(geom, "geoms", [geom]):
        if isinstance(g, LineString) and len(g.coords) > 1:
            out.append([[round(x, nd), round(y, nd)] for x, y in g.coords])
    return out


BUDAPEST_KSH = "13578"

# Settlements created after 2012 inherit the small region of the settlement they split from.
SPLIT_FROM = {
    "Balatonakarattya": "Balatonkenese",  # separated in 2014
}

ROMAN = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII".split()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="download the sources again")
    args = ap.parse_args()
    paths = {name: fetch(name, args.refresh) for name in SOURCES}

    osm = json.loads(paths["osm_admin.json"].read_text(encoding="utf-8"))["elements"]
    topo = Topology(osm)
    qid_to_ksh = {}
    with paths["wd_ksh.csv"].open() as f:
        for row in csv.DictReader(f):
            qid_to_ksh[row["item"].rsplit("/", 1)[-1]] = row["ksh"].strip().zfill(5)
    kst = read_hnk(paths["hnk_2012.xls"], "Kistérség")
    jar = read_hnk(paths["hnk_2018.xlsx"], "Járás")
    name_county_2012 = defaultdict(list)
    for code, v in kst.items():
        name_county_2012[v["name"]].append(code)

    settlements, districts = [], []
    problems = []
    for rel in topo.rels:
        tags = rel.get("tags", {})
        lvl = tags.get("admin_level")
        if lvl == "9":
            districts.append(rel)
            continue
        code = qid_to_ksh.get(tags.get("wikidata", ""))
        if code not in kst and code not in jar:
            cands = name_county_2012.get(tags.get("name", ""), [])
            code = cands[0] if len(cands) == 1 else None
        if code is None:
            problems.append(f"no KSH code for {tags.get('name')} ({tags.get('wikidata')})")
            continue
        settlements.append((code, rel))

    print(f"settlements: {len(settlements)}  districts: {len(districts)}", file=sys.stderr)
    for p in problems:
        print("  WARN", p, file=sys.stderr)

    coarse = {}
    for code, rel in settlements:
        if code == BUDAPEST_KSH:
            continue  # Budapest is drawn from its 23 districts
        coarse[code] = topo.polygon(rel, TOL_COUNTRY)

    # ------------------------------------------------------------------ Budapest districts
    bp_coarse, bp_fine = {}, {}
    for rel in districts:
        num = ROMAN.index(rel["tags"]["name"].split(".")[0].strip()) + 1
        bp_coarse[num] = topo.polygon(rel, TOL_COUNTRY)
        bp_fine[num] = topo.polygon(rel, TOL_BUDAPEST)
    assert sorted(bp_fine) == list(range(1, 24)), sorted(bp_fine)

    # ------------------------------------------------------------------ schemes
    by_name_2012 = {v["name"]: c for c, v in kst.items()}
    for child, parent in SPLIT_FROM.items():
        child_code = next((c for c, v in jar.items() if v["name"] == child), None)
        if child_code and child_code not in kst:
            kst[child_code] = dict(kst[by_name_2012[parent]], name=child)

    def build_scheme(table: dict[str, dict], kind: str):
        groups: dict[str, list] = defaultdict(list)
        meta: dict[str, dict] = {}
        missing = []
        for code, geom in coarse.items():
            info = table.get(code)
            if info is None:
                missing.append(code)
                continue
            if info["county"] in ("főváros", "Budapest") or info["unit_seat"] == "Budapest":
                continue  # Budapest is drawn from its 23 districts
            groups[info["unit_code"]].append(geom)
            meta[info["unit_code"]] = info
        if missing:
            raise SystemExit(f"{kind}: {len(missing)} settlements without a unit: {missing[:10]}")
        units = []
        merged = {u: clean(unary_union(g)) for u, g in groups.items()}
        neighbours = defaultdict(list)  # code -> [(shared border length, neighbour id)]
        codes = sorted(merged)
        for i, a in enumerate(codes):
            for b in codes[i + 1:]:
                if merged[a].distance(merged[b]) < 1e-6:
                    shared = merged[a].boundary.intersection(merged[b].boundary).length
                    neighbours[a].append((shared, f"{kind}:{b}"))
                    neighbours[b].append((shared, f"{kind}:{a}"))
        for ucode in codes:
            g = merged[ucode]
            info = meta[ucode]
            units.append(
                {
                    "id": f"{kind}:{ucode}",
                    "name": info["unit_name"],
                    "seat": info["unit_seat"],
                    "county": info["county"],
                    "label": label_point(g, 0.002),
                    # longest shared border first
                    "neighbours": [n for _, n in sorted(neighbours[ucode], key=lambda t: (-t[0], t[1]))],
                    "borders": [round(w, 5) for w, _ in sorted(neighbours[ucode], key=lambda t: (-t[0], t[1]))],
                    "polygons": rnd(g),
                }
            )
        return units

    kisterseg = build_scheme(kst, "kisterseg")
    jaras = build_scheme(jar, "jaras")
    print(f"kistérség units: {len(kisterseg)}  járás units: {len(jaras)}", file=sys.stderr)

    # ------------------------------------------------------------------ counties & country
    county_geoms = defaultdict(list)
    for code, geom in coarse.items():
        info = kst.get(code) or jar.get(code)
        county = info["county"]
        if county in ("főváros", "Budapest"):
            continue
        county_geoms[county].append(geom)
    county_geoms["Budapest"] = list(bp_coarse.values())
    counties = {c: clean(unary_union(g)) for c, g in county_geoms.items()}
    country = clean(unary_union(list(counties.values())))
    bp_outline = clean(unary_union(list(bp_fine.values())))

    # ------------------------------------------------------------------ water
    water = json.loads(paths["osm_water.json"].read_text(encoding="utf-8"))["elements"]
    river_names = {"Duna", "Tisza", "Ráckevei (Soroksári)-Duna", "Szentendrei-Duna", "Mosoni-Duna"}
    rivers = lines_of(water, river_names)
    country_buf = country.buffer(0.01)
    hu_rivers, bp_rivers = [], []
    for name, ls in sorted(rivers.items()):
        merged = linemerge(unary_union(ls))
        main_river = name in ("Duna", "Tisza")
        hu_rivers.append(
            {"name": name, "main": main_river,
             "lines": coords_of_lines(merged.intersection(country_buf), TOL_COUNTRY)}
        )
        bp_part = merged.intersection(bp_outline.buffer(0.004))
        if not bp_part.is_empty:
            bp_rivers.append(
                {"name": name, "main": name == "Duna", "lines": coords_of_lines(bp_part, TOL_BUDAPEST)}
            )
    wnodes = {e["id"]: proj(e["lon"], e["lat"]) for e in water if e["type"] == "node"}
    lake_lines = [LineString([wnodes[n] for n in e["nodes"]]) for e in water if e["type"] == "way"
                  and not e.get("tags", {}).get("waterway")]
    lakes = clean(unary_union(list(polygonize(unary_union(lake_lines)))))
    lakes = lakes.simplify(TOL_COUNTRY)

    out = {
        "version": 1,
        "projection": {"type": "equirectangular", "lat0": PHI0, "x": "lon*cos(lat0)", "y": "lat"},
        "attribution": "© OpenStreetMap contributors (ODbL); KSH Helységnévkönyv 2012, 2018",
        "schemes": {
            "kisterseg": {"label_en": "Small regions 2007–13",
                          "label_hu": "Kistérségek 2007–13", "units": kisterseg},
            "jaras": {"label_en": "Districts (járás) 2013–",
                      "label_hu": "Járások 2013–", "units": jaras},
        },
        "budapest": {
            "districts": [
                {"id": f"bp:{n}", "number": n, "roman": ROMAN[n - 1], "name": f"{ROMAN[n - 1]}. kerület",
                 "label": label_point(bp_fine[n], 0.0002), "label_coarse": label_point(bp_coarse[n], 0.002),
                 "polygons": rnd(bp_fine[n]), "polygons_coarse": rnd(bp_coarse[n])}
                for n in range(1, 24)
            ],
            "outline": rnd(bp_outline),
            "rivers": bp_rivers,
        },
        "counties": [{"name": c, "polygons": rnd(g)} for c, g in sorted(counties.items())],
        "country": rnd(country),
        "rivers": hu_rivers,
        "lakes": [{"name": "Balaton", "polygons": rnd(lakes)}],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.2f} MB)", file=sys.stderr)


if __name__ == "__main__":
    main()
