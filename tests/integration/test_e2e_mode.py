"""The --e2e mode, run from source. The release workflow runs the same mode on the downloaded program."""

import pytest

from kam_map.__main__ import main
from tests.e2e.verify import check

pytestmark = pytest.mark.integration


def test_e2e_mode_from_source(tmp_path, example_file, qapp):
    code = main(["kam", "--e2e", str(example_file), str(tmp_path)])
    assert code == 0, (tmp_path / "e2e.log").read_text(encoding="utf-8")
    assert check(tmp_path) == []


def test_verify_catches_a_wrong_colour(tmp_path, example_file, qapp):
    from PIL import Image

    assert main(["kam", "--e2e", str(example_file), str(tmp_path)]) == 0
    probe = tmp_path / "probe_budapest.png"
    img = Image.open(probe).convert("RGB")
    import json

    p = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["maps"]["budapest"]["probes"][0]
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            img.putpixel((p["x"] + dx, p["y"] + dy), (1, 2, 3))
    img.save(probe)
    errors = check(tmp_path)
    assert len(errors) == 1 and p["name"] in errors[0]
