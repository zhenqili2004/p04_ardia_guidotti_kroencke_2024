"""Small report writers that do not depend on database extraction modules."""

import html
import io
import json

import matplotlib


def write_json(path, value):
    """Atomically replace a JSON report after writing its complete contents."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def write_chart_html(fig, path):
    """Export an inline SVG page for ChartBook, which expects HTML chart assets."""
    buffer = io.StringIO()
    with matplotlib.rc_context({"svg.hashsalt": path.stem}):
        fig.savefig(buffer, format="svg", bbox_inches="tight", metadata={"Date": None})
    svg = buffer.getvalue()
    svg = svg[svg.index("<svg"):]
    title = html.escape(path.stem.replace("_", " "))
    page = (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f'<title>{title}</title>'
        '<style>body{margin:0}svg{max-width:100%;height:auto}</style>'
        f'</head><body>{svg}</body></html>\n'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
