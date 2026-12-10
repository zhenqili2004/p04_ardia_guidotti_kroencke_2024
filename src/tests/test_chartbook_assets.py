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


def test_chart_html_is_reproducible_and_preserves_global_settings(tmp_path):
    import matplotlib
    from matplotlib.figure import Figure
    from report_io import write_chart_html

    path = tmp_path / "clipped_chart.html"
    original_salt = matplotlib.rcParams["svg.hashsalt"]
    outputs = []
    for _ in range(2):
        fig = Figure()
        ax = fig.subplots()
        ax.plot([0, 1, 2], [0, 2, 1], marker="o")
        ax.set_ylim(0, 1.5)  # Exercise clip-path identifiers, not just text.
        write_chart_html(fig, path)
        outputs.append(path.read_bytes())
        assert matplotlib.rcParams["svg.hashsalt"] == original_salt
    assert outputs[0] == outputs[1]
