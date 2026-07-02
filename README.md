# ULAB Trade Map

**Live map: https://micaellarogers.github.io/ulab-trade-map/**

Interactive world map of trade in used lead-acid batteries / battery scrap
(HS 854810 — waste and scrap of primary cells, primary batteries and electric
accumulators), built from CEPII BACI bilateral trade data.

**Open [`ulab_trade_map.html`](ulab_trade_map.html) in a browser** — it is fully
self-contained (D3, world topology and trade data are inlined), no server needed.
`index.html` is an identical copy served by GitHub Pages.

## Map features

- Choropleth: blue = net exporter, orange = net importer; darkness scales with
  the magnitude of net trade (exports − imports) on a log scale.
- Hover a country to highlight its trading partners (green outline = countries
  buying from it, red = countries selling to it, purple = both) and see a
  tooltip with totals and top-5 partners in each direction.
- Year selector (2017–2024), tonnes/USD toggle, scroll to zoom, drag to pan.

## Data

- Source: [CEPII BACI](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37),
  HS17 nomenclature, release V202601, years 2017–2024.
- HS 854810 exists only in pre-2022 HS revisions (HS2022 moved battery waste to
  heading 8549), hence the HS17 dataset.
- BACI values are FOB in thousands of current USD; quantities in metric tonnes.
  Flows with missing quantity count toward partner links and USD totals but not
  tonnage.

If you use this, please cite the BACI source: Gaulier, G. and Zignago, S. (2010),
*BACI: International Trade Database at the Product-Level*, CEPII Working Paper 2010-23.

## Rebuilding

```sh
# data/BACI_HS17_V202601.zip must be present (795 MB):
# curl -L -o data/BACI_HS17_V202601.zip https://www.cepii.fr/DATA_DOWNLOAD/baci/data/BACI_HS17_V202601.zip
uv run process.py   # extract HS 854810 flows -> web/flows.json
uv run build.py     # inline everything -> ulab_trade_map.html
```

The BACI zip can be deleted after processing to reclaim ~800 MB; `web/flows.json`
(193 KB) holds everything the map needs.
