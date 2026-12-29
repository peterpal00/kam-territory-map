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
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    files = set(re.findall(r"file: (KAM-Territory-Map-[\w.-]+)", workflow))
    assert len(files) == 3
    for f in files:
        assert f"releases/latest/download/{f}" in readme, f


def test_example_file_is_present_and_invented():
    import pandas as pd

    df = pd.read_excel(ROOT / "examples" / "example_territories.xlsx", engine="openpyxl")
    assert set(df["KAM"].dropna()) <= {"Anna", "Bence", "Csilla", "Dávid"}
