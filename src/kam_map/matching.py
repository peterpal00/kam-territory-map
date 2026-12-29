"""Match the region names in a file to areas on the maps.

Nothing is guessed silently. A row is placed on the map only when its name
matches one area exactly (after removing accents, '-i' endings and words such
as 'kistérség'). Everything else becomes an :class:`Issue` the user can see,
with the closest names offered as suggestions.
"""

from __future__ import annotations

import difflib
from collections import defaultdict
from dataclasses import dataclass, field
from enum import StrEnum

from . import names
from .geodata import GeoData


class IssueKind(StrEnum):
    UNKNOWN_REGION = "unknown_region"  # name not found; suggestions offered
    NO_SUCH_DISTRICT = "no_such_district"  # e.g. "Budapest XXIV-i"
    EMPTY_KAM = "empty_kam"
    EMPTY_REGION = "empty_region"  # a KAM without a region name
    CONFLICT = "conflict"  # same area listed twice with different KAMs
    SUMMARY_ROW = "summary_row"  # "Total Result", "(empty)", ...


@dataclass(frozen=True)
class Row:
    number: int  # row number as shown in Excel (1-based, header included)
    region: str
    kam: str


@dataclass
class Issue:
    row: Row
    kind: IssueKind
    suggestions: list[str] = field(default_factory=list)  # area ids, best first
    other_kam: str = ""  # for CONFLICT: the KAM that was kept
    # What the user decided on the "Check data" page. None = skip the row.
    choose_area: str | None = None
    choose_kam: str | None = None


@dataclass
class MatchResult:
    scheme: str
    assignments: dict[str, str]  # area id -> KAM (as first written in the file)
    rows_for_area: dict[str, int]  # area id -> row number it came from
    issues: list[Issue]
    total_rows: int
    kams: list[str]  # in order of first appearance

    @property
    def matched_rows(self) -> int:
        return len(self.rows_for_area)

    def unassigned(self, area_ids: list[str]) -> list[str]:
        return [a for a in area_ids if a not in self.assignments]


def clean_kam(value: object) -> str:
    s = "" if value is None else str(value).strip()
    return "" if s.lower() in ("nan", "none", "(empty)", "(blank)") else " ".join(s.split())


class Matcher:
    """Looks up region names for one scheme (kistérség or járás) plus Budapest."""

    def __init__(self, geo: GeoData, scheme: str, aliases: dict[str, str] | None = None):
        self.geo = geo
        self.scheme = scheme
        self.aliases = {names.fold(k): v for k, v in (aliases or {}).items()}
        self.index: dict[str, set[str]] = defaultdict(set)
        for area in geo.schemes[scheme].areas:
            for k in area.keys:
                self.index[k].add(area.id)
        self.all_keys = sorted(self.index)
        self.district_ids = [a.id for a in geo.districts]

    def lookup(self, raw: str) -> str | None:
        """Area id for a value, or None. Budapest returns 'bp:<n>'."""
        folded = names.fold(raw)
        if not folded:
            return None
        if folded in self.aliases:
            alias = self.aliases[folded]
            if alias.startswith("bp:") or alias.split(":")[0] == self.scheme:
                return alias
        d = names.budapest_district(raw)
        if d:
            return f"bp:{d}"
        exact = names.region_key(raw)
        for key in [exact, *sorted(names.input_keys(raw) - {exact})]:
            hits = self.index.get(key, set())
            if len(hits) == 1:
                return next(iter(hits))
        return None

    def suggest(self, raw: str, n: int = 3) -> list[str]:
        key = names.region_key(raw)
        if not key:
            return []
        if names.mentions_budapest_or_number(raw):
            return []
        scored: dict[str, float] = {}
        for k in difflib.get_close_matches(key, self.all_keys, n=12, cutoff=0.6):
            ratio = difflib.SequenceMatcher(None, key, k).ratio()
            for area_id in self.index[k]:
                scored[area_id] = max(scored.get(area_id, 0), ratio)
        return [a for a, _ in sorted(scored.items(), key=lambda kv: -kv[1])][:n]


def detect_scheme(geo: GeoData, regions: list[str], aliases: dict[str, str] | None = None) -> str:
    """Pick the division (kistérség / járás) that explains most of the names."""
    best, best_score = "kisterseg", -1
    for key in geo.schemes:  # dict order: kisterseg first, so it wins ties
        m = Matcher(geo, key, aliases)
        score = sum(1 for r in regions if (hit := m.lookup(r)) and not hit.startswith("bp:"))
        if score > best_score:
            best, best_score = key, score
    return best


def match_rows(geo: GeoData, rows: list[Row], scheme: str | None = None,
               aliases: dict[str, str] | None = None) -> MatchResult:
    if scheme is None:
        scheme = detect_scheme(geo, [r.region for r in rows], aliases)
    m = Matcher(geo, scheme, aliases)
    assignments: dict[str, str] = {}
    rows_for_area: dict[str, int] = {}
    issues: list[Issue] = []
    kam_spelling: dict[str, str] = {}
    whole_budapest: tuple[Row, str] | None = None
    counted = 0

    def canonical(kam: str) -> str:
        return kam_spelling.setdefault(names.fold(kam), kam)

    for row in rows:
        region, kam = row.region.strip(), clean_kam(row.kam)
        if not region and not kam:
            continue  # blank line
        if names.looks_like_summary(region) or (not region and names.looks_like_summary(kam)):
            issues.append(Issue(row, IssueKind.SUMMARY_ROW))
            continue
        counted += 1
        if not region:
            issues.append(Issue(row, IssueKind.EMPTY_REGION))
            continue
        area = m.lookup(region)
        if area is None and names.is_whole_budapest(region):
            if kam:
                whole_budapest = (row, canonical(kam))
            else:
                issues.append(Issue(row, IssueKind.EMPTY_KAM))
            continue
        if area is None:
            kind = (IssueKind.NO_SUCH_DISTRICT if names.mentions_budapest_or_number(region)
                    else IssueKind.UNKNOWN_REGION)
            issues.append(Issue(row, kind, suggestions=m.suggest(region)))
            continue
        if not kam:
            issues.append(Issue(row, IssueKind.EMPTY_KAM, suggestions=[area]))
            continue
        kam = canonical(kam)
        if area in assignments:
            if names.fold(assignments[area]) != names.fold(kam):
                issues.append(Issue(row, IssueKind.CONFLICT, suggestions=[area], other_kam=assignments[area]))
            continue
        assignments[area] = kam
        rows_for_area[area] = row.number

    if whole_budapest:
        row, kam = whole_budapest
        for d in m.district_ids:
            if d not in assignments:
                assignments[d] = kam
                rows_for_area[d] = row.number

    kams = list(dict.fromkeys(kam_spelling.values()))
    return MatchResult(scheme, assignments, rows_for_area, issues, counted, kams)


def apply_decisions(result: MatchResult) -> dict[str, str]:
    """Assignments after the user's choices on the 'Check data' page."""
    out = dict(result.assignments)
    for issue in result.issues:
        if issue.kind in (IssueKind.SUMMARY_ROW, IssueKind.CONFLICT):
            if issue.kind == IssueKind.CONFLICT and issue.choose_kam:
                out[issue.suggestions[0]] = issue.choose_kam
            continue
        area = issue.choose_area
        kam = issue.choose_kam or clean_kam(issue.row.kam)
        if issue.kind == IssueKind.EMPTY_KAM and area is None and issue.suggestions:
            area = issue.suggestions[0] if issue.choose_kam else None
        if area and kam and area not in out:
            out[area] = kam
    return out
