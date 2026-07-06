"""Assemble the self-contained maps: inline D3, topojson-client, world topology and flow data."""

from pathlib import Path

root = Path(__file__).parent


def build(template, data_file, out_names):
    html = (root / "web" / template).read_text()
    html = html.replace("__D3__", (root / "data" / "d3.v7.min.js").read_text())
    html = html.replace("__TOPOJSON__", (root / "data" / "topojson-client.min.js").read_text())
    html = html.replace("__WORLD__", (root / "data" / "countries-110m.json").read_text())
    html = html.replace("__DATA__", (root / "web" / data_file).read_text())
    for name in out_names:
        out = root / name
        out.write_text(html)
        print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


# ULAB-only page: ulab_trade_map.html for local use, index.html for GitHub Pages
build("template.html", "flows.json", ["ulab_trade_map.html", "index.html"])
# multi-product lead supply chain page
build("template_multi.html", "flows_multi.json", ["lead-trade.html"])
