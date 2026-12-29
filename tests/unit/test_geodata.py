"""The bundled map data is complete and consistent."""


def _ring_bbox(polygons):
    xs = [x for p in polygons for x, _ in p[0]]
    ys = [y for p in polygons for _, y in p[0]]
    return min(xs), min(ys), max(xs), max(ys)


def test_budapest_has_23_districts(geo):
    assert [d.district for d in geo.districts] == list(range(1, 24))
    assert [d.id for d in geo.districts] == [d.id for d in geo.districts_coarse]
    assert geo.districts[10].short == "XI."


def test_scheme_sizes(geo):
    # KSH 2012: 175 kistérség including Budapest. KSH 2018: 174 járás plus the 23 Budapest districts.
    assert len(geo.schemes["kisterseg"].areas) == 174
    assert len(geo.schemes["jaras"].areas) == 174


def test_ids_unique_and_every_area_drawable(geo):
    ids = [a.id for s in geo.schemes.values() for a in s.areas] + [d.id for d in geo.districts]
    assert len(ids) == len(set(ids))
    for s in geo.schemes.values():
        for a in s.areas:
            assert a.polygons and len(a.polygons[0][0]) >= 4, a.name
            x0, y0, x1, y1 = _ring_bbox(a.polygons)
            assert x0 <= a.label[0] <= x1 and y0 <= a.label[1] <= y1, a.name
            assert a.seat and a.county and a.keys


def test_everything_lies_in_hungary(geo):
    # projected: x = lon * cos(47.17°), y = lat
    for a in geo.schemes["kisterseg"].areas:
        x0, y0, x1, y1 = _ring_bbox(a.polygons)
        assert 10.8 < x0 and x1 < 15.7 and 45.6 < y0 and y1 < 48.7, a.name


def test_neighbours_are_symmetric(geo):
    for s in geo.schemes.values():
        by_id = {a.id: a for a in s.areas}
        for a in s.areas:
            assert a.neighbours, a.name
            for n in a.neighbours:
                assert a.id in by_id[n].neighbours


def test_counties_and_water(geo):
    names = {c["name"] for c in geo.counties}
    assert len(names) == 20 and "Budapest" in names and "Pest" in names
    assert {r["name"] for r in geo.rivers} >= {"Duna", "Tisza"}
    assert geo.lakes and geo.lakes[0]["name"] == "Balaton"
    assert any(r["main"] for r in geo.budapest_rivers)
    assert "OpenStreetMap" in geo.attribution


def test_area_lookup(geo):
    a = geo.area("bp:11")
    assert a.name == "XI. kerület"
    baja = next(a for a in geo.schemes["kisterseg"].areas if a.seat == "Baja")
    assert geo.area(baja.id) is baja
