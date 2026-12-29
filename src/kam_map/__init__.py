"""KAM Territory Map: colourful KAM territory maps of Budapest and Hungary from an Excel file.

The version comes from pyproject.toml. Release builds also carry a build number, the commit
and the date, written into ``_build.py`` by ``tools/write_build_info.py`` in GitHub Actions.
"""


def _source_version() -> str:
    try:
        from importlib.metadata import version

        return version("kam-territory-map")
    except Exception:  # noqa: BLE001 - not installed (e.g. a bare checkout)
        return "0.0.0"


try:
    from ._build import BUILD, COMMIT, DATE, VERSION
except ImportError:  # a development run from the source tree
    VERSION, BUILD, COMMIT, DATE = _source_version(), "", "", ""

__version__ = VERSION


def version_label(lang: str = "en") -> str:
    """'1.1.0 (build 57, 2026-12-30)' for releases, '1.1.0 (development)' otherwise."""
    if BUILD:
        word = "build" if lang == "en" else "build"
        return f"{VERSION} ({word} {BUILD}, {DATE})"
    return f"{VERSION} ({'development' if lang == 'en' else 'fejlesztői'})"
