"""Catch charts that build successfully but would be served with the wrong MIME type."""
from pathlib import Path
import tomllib

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHARTS = tomllib.loads((ROOT / "chartbook.toml").read_text())["charts"]


@pytest.mark.parametrize("name,spec", CHARTS.items())
def test_registered_chart_is_html(name, spec):
    path = ROOT / spec["path"]
    assert path.suffix == ".html", f"{name}: ChartBook serves chart assets as HTML"
    if not path.exists():
        pytest.skip(f"Build {name} before checking its rendered asset")
    content = path.read_text(encoding="utf-8").lower()
    assert "<!doctype html>" in content
    assert "<svg" in content or "plotly" in content
    assert not content.startswith("%pdf")
