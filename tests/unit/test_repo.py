"""Guards for the repository itself."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_lockfile_only_uses_public_pypi():
    """A developer's private package mirror must never end up in uv.lock (CI could not install)."""
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    hosts = set(re.findall(r'https?://([^/"\s]+)/', lock))
    assert hosts <= {"pypi.org", "files.pythonhosted.org"}, hosts


def test_readme_download_links_match_release_files():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    workflow = (ROOT / ".github" / "workflows" / "package.yml").read_text(encoding="utf-8")
    files = set(re.findall(r"file: (KAM-Territory-Map-[\w.-]+)", workflow))
    assert len(files) == 3
    for f in files:
        assert f"releases/latest/download/{f}" in readme, f


def test_example_file_is_present_and_invented():
    import pandas as pd

    df = pd.read_excel(ROOT / "examples" / "example_territories.xlsx", engine="openpyxl")
    assert set(df["KAM"].dropna()) <= {"Anna", "Bence", "Csilla", "Dávid"}


def test_version_comes_from_pyproject():
    import tomllib

    import kam_map

    want = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert kam_map.__version__ == want
    assert re.fullmatch(r"\d+\.\d+\.\d+", want)
    assert kam_map.version_label().startswith(want)


def test_build_info_is_written_and_read(tmp_path, monkeypatch):
    import importlib.util
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import write_build_info
    finally:
        sys.path.pop(0)
    out = write_build_info.main(["--build", "57", "--commit", "abcdef1234567890", "--date", "2027-01-02"],
                                out=tmp_path / "_build.py")
    spec = importlib.util.spec_from_file_location("b", out)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert (mod.BUILD, mod.COMMIT, mod.DATE) == ("57", "abcdef123456", "2027-01-02")

    import kam_map

    monkeypatch.setattr(kam_map, "BUILD", "57")
    monkeypatch.setattr(kam_map, "DATE", "2027-01-02")
    assert kam_map.version_label("en") == f"{kam_map.VERSION} (build 57, 2027-01-02)"


def test_build_info_is_not_committed():
    assert "src/kam_map/_build.py" in (ROOT / ".gitignore").read_text(encoding="utf-8")
