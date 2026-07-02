"""Assemble the self-contained map: inline D3, topojson-client, world topology and flow data."""

from pathlib import Path

root = Path(__file__).parent
html = (root / "web" / "template.html").read_text()

html = html.replace("__D3__", (root / "data" / "d3.v7.min.js").read_text())
html = html.replace("__TOPOJSON__", (root / "data" / "topojson-client.min.js").read_text())
html = html.replace("__WORLD__", (root / "data" / "countries-110m.json").read_text())
html = html.replace("__DATA__", (root / "web" / "flows.json").read_text())

# same content twice: ulab_trade_map.html for local use, index.html for GitHub Pages
for name in ("ulab_trade_map.html", "index.html"):
    out = root / name
    out.write_text(html)
    print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
