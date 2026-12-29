"""Everything the app knows about the current job, without any GUI code.

The GUI only calls these methods, so the whole workflow can be tested
without opening a window.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import names
from .geodata import Area, GeoData
from .geodata import load as load_geo
from .matching import Issue, IssueKind, Matcher, MatchResult, apply_decisions, detect_scheme, match_rows
from .reader import Sheet, Workbook, best_sheet, guess_columns, read_workbook
from .render import LegendEntry, MapSpec, legend_body
from .settings import Settings

PALETTE = [
    "#0B5CB5",  # blue
    "#12821F",  # green
    "#F26B0F",  # orange
    "#7B3FA0",  # purple
    "#D7263D",  # red
    "#0E9AA7",  # teal
    "#C99A06",  # mustard
    "#D63384",  # pink
    "#8B5A2B",  # brown
    "#1F3A93",  # navy
    "#6A9F1A",  # olive green
    "#5C7080",  # slate
]

GREY = None  # override value meaning "no KAM"
LEAVE_GREY = ""  # area link value meaning "do not fill this area from a neighbour"


@dataclass
class Change:
    area: Area
    before: str | None
    after: str | None


class AppState:
    def __init__(self, settings: Settings, geo: GeoData | None = None):
        self.settings = settings
        self.geo = geo or load_geo()
        self.book: Workbook | None = None
        self.sheet: Sheet | None = None
        self.region_col: str | None = None
        self.kam_col: str | None = None
        self.auto_columns: tuple[str | None, str | None] = (None, None)
        self.result: MatchResult | None = None
        self.overrides: dict[str, str | None] = {}

    # ------------------------------------------------------------------ loading
    @property
    def lang(self) -> str:
        return self.settings.language

    def _lookup(self):
        matchers = [Matcher(self.geo, k, self.settings.aliases) for k in self.geo.schemes]

        def lookup(v: str):
            return next((hit for m in matchers if (hit := m.lookup(v))), None)

        return lookup

    def load_file(self, path: str | Path) -> None:
        book = read_workbook(path)  # raises ReadError
        self.book = book
        self.overrides = {}
        lookup = self._lookup()
        pref_r = [self.settings.region_column] if self.settings.region_column else []
        pref_k = [self.settings.kam_column] if self.settings.kam_column else []
        self.sheet = best_sheet(book, lookup, pref_r, pref_k)
        self._guess(pref_r, pref_k)
        self.settings.add_recent(str(Path(path)))
        self.settings.last_dir = str(Path(path).parent)

    def _guess(self, pref_r=None, pref_k=None) -> None:
        assert self.sheet is not None
        if pref_r is None:
            pref_r = [self.settings.region_column] if self.settings.region_column else []
            pref_k = [self.settings.kam_column] if self.settings.kam_column else []
        r, k = guess_columns(self.sheet, self._lookup(), pref_r, pref_k)
        self.auto_columns = (r, k)
        self.region_col, self.kam_col = r, k
        self.rematch()

    def choose_sheet(self, name: str) -> None:
        assert self.book is not None
        self.sheet = self.book.sheet(name)
        self.overrides = {}
        self._guess()

    def choose_columns(self, region: str | None, kam: str | None) -> None:
        self.region_col, self.kam_col = region, kam
        if region:
            self.settings.region_column = region
        if kam:
            self.settings.kam_column = kam
        self.overrides = {}
        self.rematch()

    def choose_scheme(self, scheme: str) -> None:
        self.settings.scheme = scheme
        self.overrides = {}
        self.rematch()

    def rematch(self) -> None:
        if not (self.sheet and self.region_col and self.kam_col) or self.region_col == self.kam_col:
            self.result = None
            return
        rows = self.sheet.rows(self.region_col, self.kam_col)
        scheme = None if self.settings.scheme == "auto" else self.settings.scheme
        self.result = match_rows(self.geo, rows, scheme, self.settings.aliases)

    @property
    def scheme(self) -> str:
        if self.result:
            return self.result.scheme
        return "kisterseg" if self.settings.scheme == "auto" else self.settings.scheme

    def detected_scheme(self) -> str:
        if not (self.sheet and self.region_col):
            return "kisterseg"
        return detect_scheme(self.geo, list(self.sheet.data[self.region_col]), self.settings.aliases)

    # ------------------------------------------------------------------ decisions on the check page
    def decide(self, issue: Issue, area: str | None = None, kam: str | None = None) -> None:
        issue.choose_area, issue.choose_kam = area, kam
        if issue.kind in (IssueKind.UNKNOWN_REGION, IssueKind.NO_SUCH_DISTRICT):
            key = names.fold(issue.row.region)
            if area:
                self.settings.aliases[key] = area
            else:
                self.settings.aliases.pop(key, None)

    def link_area(self, grey_area: str, follow: str | None) -> None:
        """What an area that is not in the file shows.

        ``follow`` = an area id: same KAM as that area. ``LEAVE_GREY``: stays grey.
        ``None``: back to the automatic choice (see :meth:`fill_suggestion`).
        """
        if follow is None:
            self.settings.area_links.pop(grey_area, None)
        else:
            self.settings.area_links[grey_area] = follow

    # ------------------------------------------------------------------ areas and assignments
    def national_areas(self) -> list[Area]:
        return list(self.geo.schemes[self.scheme].areas)

    def areas_for(self, which: str) -> list[Area]:
        if which == "budapest":
            return list(self.geo.districts)
        return self.national_areas() + list(self.geo.districts_coarse)

    def file_assignment(self) -> dict[str, str]:
        """Only what the file says (after the check page decisions)."""
        return apply_decisions(self.result) if self.result else {}

    def base_assignment(self) -> dict[str, str]:
        """What the file says, plus the areas that are not in the file filled from a neighbour."""
        file = self.file_assignment()
        out = dict(file)
        if not out:
            return out
        for area in self.grey_areas():
            # only areas that ARE in the file are copied, so the result never depends on the order
            follow = self.fill_target(area, file)
            if follow and follow.id in file:
                out[area.id] = file[follow.id]
        return out

    def fill_target(self, area: Area, file_assignment: dict[str, str] | None = None) -> Area | None:
        """The area whose KAM a not-in-file area shows (user choice first, else automatic)."""
        assigned = self.file_assignment() if file_assignment is None else file_assignment
        link = self.settings.area_links.get(area.id)
        if link == LEAVE_GREY:
            return None
        if link and link in assigned:
            return self.geo.area(link)
        if self.settings.fill_mode != "neighbour":
            return None  # official boundaries: an area that is not in the file stays grey
        suggestion = self.fill_suggestion(area, assigned)
        return suggestion[0] if suggestion else None

    def fill_suggestion(self, area: Area, file_assignment: dict[str, str] | None = None):
        """Automatic choice for an area that is not in the file: (neighbour, kam, unsure) or None.

        Newer divisions split old regions, so an area missing from the file almost always belongs to
        the region it was split from, which is a neighbour in the same county. The neighbour with the
        longest shared border is used. ``unsure`` is True when neighbours in the county have different
        KAMs: then the user should check it.
        """
        assigned = self.file_assignment() if file_assignment is None else file_assignment
        cands = [self.geo.area(n) for n in area.neighbours if n in assigned]  # longest border first
        same_county = [c for c in cands if c.county == area.county]
        pool = same_county or cands
        if not pool:
            return None
        kams = {assigned[c.id] for c in pool}
        return pool[0], assigned[pool[0].id], len(kams) > 1

    def unsure_fills(self) -> list[Area]:
        if self.settings.fill_mode != "neighbour":
            return []
        assigned = self.file_assignment()
        out = []
        for a in self.grey_areas():
            if a.id in self.settings.area_links:
                continue  # the user decided
            sug = self.fill_suggestion(a, assigned)
            if sug and sug[2]:
                out.append(a)
        return out

    def set_fill_mode(self, mode: str) -> None:
        self.settings.fill_mode = mode

    def list_status(self) -> dict:
        """How complete the file's list is compared with the official list of the chosen division.

        ``outdated`` is True when a clear majority of the official areas is in the file but several are
        missing: the typical sign of a list from before the 2004/2007 reforms (or before a future one).
        """
        total = len(self.national_areas())
        missing = len(self.grey_areas())
        in_file = total - missing
        outdated = bool(self.result) and missing >= 5 and in_file >= 0.6 * total
        return {"total": total, "in_file": in_file, "missing": missing, "outdated": outdated,
                "scheme": self.scheme}

    def updated_list(self) -> list[dict]:
        """The file's list brought up to the official one, for 'Save an updated list'.

        Every row of the file keeps its KAM; names become the official names; every official area that
        is missing is added with the KAM of its neighbour and a note to check it. Opening the saved file
        again gives a complete map with no grey areas and nothing to fix.
        """
        assigned = self.file_assignment()
        out = []
        for a in sorted(self.national_areas(), key=lambda a: (a.county, a.name)):
            if a.id in assigned:
                out.append({"area": a, "kam": assigned[a.id], "added": False})
            else:
                target = self.fill_target(a, assigned)
                sug = self.fill_suggestion(a, assigned)
                kam = assigned[target.id] if target else (sug[1] if sug else "")
                out.append({"area": a, "kam": kam, "added": True})
        for d in self.geo.districts:  # Budapest districts only as far as the file has them
            if d.id in assigned:
                out.append({"area": d, "kam": assigned[d.id], "added": False})
        return out

    def filled_areas(self) -> set[str]:
        """Areas that show a KAM although the file has no row for them."""
        base = self.base_assignment()
        return {a.id for a in self.grey_areas() if a.id in base}

    def assignment(self) -> dict[str, str]:
        out = self.base_assignment()
        for area, kam in self.overrides.items():
            if kam is GREY:
                out.pop(area, None)
            else:
                out[area] = kam
        return out

    def grey_areas(self) -> list[Area]:
        """National areas that no row in the file covers (before filling and manual edits)."""
        if not self.result:
            return []
        assigned = self.file_assignment()
        return [a for a in self.national_areas() if a.id not in assigned]

    def link_choices(self, area: Area) -> list[Area]:
        """Neighbours that are in the file, same county first, longest shared border first."""
        assigned = self.file_assignment()
        cands = [self.geo.area(n) for n in area.neighbours if n in assigned]
        return [c for c in cands if c.county == area.county] + [c for c in cands if c.county != area.county]

    def set_override(self, area_id: str, kam: str | None) -> None:
        base = self.base_assignment().get(area_id)
        if kam == base:
            self.overrides.pop(area_id, None)
        else:
            self.overrides[area_id] = kam

    def undo_override(self, area_id: str) -> None:
        self.overrides.pop(area_id, None)

    def changes(self) -> list[Change]:
        base = self.base_assignment()
        out = [Change(self.geo.area(a), base.get(a), k) for a, k in self.overrides.items()]
        return sorted(out, key=lambda c: (not c.area.is_district, c.area.district or 0, c.area.name))

    # ------------------------------------------------------------------ people, colours, legend
    def kams(self) -> list[str]:
        out = list(self.result.kams) if self.result else []
        for issue in self.result.issues if self.result else []:
            if issue.choose_kam and issue.choose_kam not in out:
                out.append(issue.choose_kam)
        for kam in self.overrides.values():
            if kam is not GREY and kam not in out:
                out.append(kam)
        return out

    def color(self, kam: str) -> str:
        key = names.fold(kam)
        if key not in self.settings.colors:
            used = set(self.settings.colors.values())
            kams = self.kams()
            idx = kams.index(kam) if kam in kams else len(used)
            free = [c for c in PALETTE if c not in used]
            self.settings.colors[key] = free[0] if free else PALETTE[idx % len(PALETTE)]
        return self.settings.colors[key]

    def set_color(self, kam: str, color: str) -> None:
        self.settings.colors[names.fold(kam)] = color

    def display_name(self, kam: str) -> str:
        return self.settings.display_names.get(names.fold(kam)) or kam

    def set_display_name(self, kam: str, name: str) -> None:
        key = names.fold(kam)
        if name.strip() and name.strip() != kam:
            self.settings.display_names[key] = name.strip()
        else:
            self.settings.display_names.pop(key, None)

    def legend_text(self, which: str, kam: str) -> str:
        return self.settings.legend_texts.get(f"{which}|{names.fold(kam)}", "")

    def set_legend_text(self, which: str, kam: str, text: str) -> None:
        key = f"{which}|{names.fold(kam)}"
        if text.strip():
            self.settings.legend_texts[key] = text.strip()
        else:
            self.settings.legend_texts.pop(key, None)

    def spec(self, which: str, preview: bool = True, selected: str | None = None) -> MapSpec:
        assignment = self.assignment()
        districts = list(self.geo.districts if which == "budapest" else self.geo.districts_coarse)
        areas = self.areas_for(which)
        ids = {a.id for a in areas}
        present = [k for k in self.kams() if any(assignment.get(i) == k for i in ids)]
        legend = [
            LegendEntry(k, self.display_name(k), self.color(k),
                        self.legend_text(which, k)
                        or legend_body(which, k, assignment, areas, districts, self.lang))
            for k in present
        ]
        return MapSpec(which=which, areas=areas, districts=districts, assignment=assignment, legend=legend,
                       style=self.settings.style(which), language=self.lang,
                       changed=set(self.overrides) if preview else set(),
                       filled=(self.filled_areas() - set(self.overrides)) if preview else set(),
                       selected=selected if preview else None)
