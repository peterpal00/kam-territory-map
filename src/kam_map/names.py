"""Turn the many ways people write a region name into comparable keys.

Examples that must all work:

* ``Budapest XI-i``, ``XI. kerület``, ``Budapest 11``, ``Bp. XI. ker.`` -> district 11
* ``Bajai``, ``Bajai kistérség``, ``Baja``, ``BAJAI KISTERSEG`` -> the Baja small region
* ``Janoshalmi`` (seat Jánoshalma), ``Szeghalmi`` (seat Szeghalom)
"""

from __future__ import annotations

import re
import unicodedata

ROMAN = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII".split()

# Words that describe the kind of area, not which one it is.
NOISE_WORDS = {
    "kisterseg", "kistersegi", "jaras", "jarasi", "kerulet", "ker", "district", "subregion", "small",
    "region", "statisztikai", "megye", "county",
}
BUDAPEST_WORDS = {"budapest", "budapesti", "bp", "bpest", "fovaros"}
SUMMARY_WORDS = {"total", "osszesen", "osszes", "grand", "sum", "vegosszeg", "empty", "ures", "result"}


def fold(text: object) -> str:
    """Lower case, no accents, single spaces. ``None`` and NaN become ''."""
    if text is None:
        return ""
    s = str(text)
    if s.lower() == "nan":
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("ő", "o").replace("ű", "u")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def compact(text: object) -> str:
    return fold(text).replace(" ", "")


def budapest_district(text: object) -> int | None:
    """Return 1..23 if the text names a Budapest district, else None.

    A bare Roman numeral with a 'kerület' word also counts (``XI. kerület``).
    """
    f = fold(text)
    if not f:
        return None
    tokens = f.split()
    has_bp = any(t in BUDAPEST_WORDS for t in tokens)
    has_ker = any(t.startswith("ker") or t == "district" for t in tokens)
    if not (has_bp or has_ker):
        return None
    rest = [t for t in tokens if not (t in BUDAPEST_WORDS or t.startswith("ker") or t == "district")]
    # "Budapest XI-i" folds to "budapest xi i": the last "i" is the Hungarian suffix, not district I.
    if len(rest) > 1 and rest[-1] == "i":
        rest = rest[:-1]
    if len(rest) != 1:
        return None
    t = rest[0]
    if t.upper() in ROMAN:
        return ROMAN.index(t.upper()) + 1
    m = re.fullmatch(r"0*(\d{1,2})(?:i|ik|edik|odik|adik)?", t)
    if m and 1 <= int(m.group(1)) <= 23:
        return int(m.group(1))
    return None


def mentions_budapest_or_number(text: object) -> bool:
    """True if the text looks like a Budapest district that does not exist (e.g. 'Budapest XXIV-i')."""
    f = fold(text)
    tokens = f.split()
    if not any(t in BUDAPEST_WORDS for t in tokens):
        return False
    return any(re.fullmatch(r"[ivxl]+|\d+", t) for t in tokens if t not in BUDAPEST_WORDS and t != "i")


def is_whole_budapest(text: object) -> bool:
    tokens = [t for t in fold(text).split() if t not in NOISE_WORDS]
    return bool(tokens) and all(t in BUDAPEST_WORDS for t in tokens)


def looks_like_summary(text: object) -> bool:
    tokens = fold(text).split()
    return bool(tokens) and all(t in SUMMARY_WORDS for t in tokens)


def region_key(text: object) -> str:
    """Comparable key: no accents, no spaces/dashes, no 'kistérség'-type words."""
    tokens = [t for t in fold(text).split() if t not in NOISE_WORDS]
    return "".join(tokens)


def _drop_adjective_suffix(key: str) -> set[str]:
    """'bajai' -> {'bajai', 'baja', 'baj'}; 'gyori' -> {'gyori', 'gyor'}."""
    out = {key}
    if key.endswith("i") and len(key) > 3:
        out.add(key[:-1])
    return out


def seat_variants(seat: str) -> set[str]:
    """Adjective forms people derive from a seat town name.

    Hungarian adds '-i' to the town: Baja -> Bajai, Győr -> Győri. A data
    source may also apply the rule loosely: Jánoshalma -> Janoshalmi (drop the
    final vowel) or Szeghalom -> Szeghalmi (drop the vowel of the last syllable).
    """
    k = region_key(seat)
    if not k:
        return set()
    out = {k, k + "i"}
    if k[-1] in "aeiou":
        out.add(k[:-1] + "i")
    m = re.fullmatch(r"(.*[^aeiou])([aeiou])([^aeiou])", k)
    if m:  # syncope: szeghalom -> szeghalm-i, morahalom -> morahalm-i
        out.add(m.group(1) + m.group(3) + "i")
    return out


def name_variants(name: str, seat: str | None = None) -> set[str]:
    """All exact-match keys for an official unit name (and its seat)."""
    out = set()
    k = region_key(name)
    if k:
        out |= _drop_adjective_suffix(k)
    # Hyphenated official names: 'Sopron–Fertődi' -> also 'soproni', 'fertodi'.
    parts = [p for p in re.split(r"[-–—\s]+", str(name)) if p]
    if len(parts) > 1:
        for p in parts:
            pk = region_key(p)
            if len(pk) > 3:
                out.add(pk if pk.endswith("i") else pk + "i")
    if seat:
        out |= seat_variants(seat)
    return out


def input_keys(text: object) -> set[str]:
    """Keys to look up for a value found in the user's file."""
    k = region_key(text)
    return _drop_adjective_suffix(k) if k else set()
