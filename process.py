"""Extract lead-supply-chain product flows from BACI and build map data.

Reads the BACI HS17 zip directly (no full extraction), filters each yearly CSV
to the products below, joins country codes to ISO3, and writes:
  web/flows.json       - HS 854810 only (ULAB-only page)
  web/flows_multi.json - all products, grouped by category (multi-product page)
"""

import json
import re
import zipfile
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "web"
OUT.mkdir(exist_ok=True)

ZIP = DATA / "BACI_HS17_V202601.zip"

CATEGORIES = [
    ("New Lead", [
        (780110, "Refined lead — unwrought"),
        (780191, "Other unwrought lead, with antimony"),
        (780199, "Other unrefined lead"),
    ]),
    ("New Batteries", [
        (850710, "New lead-acid batteries for starting engines"),
        (850720, "Other new lead-acid batteries"),
    ]),
    ("Used Batteries & Scrap", [
        (854810, "Waste batteries (used lead-acid batteries)"),
    ]),
    ("Lead Waste & Scrap", [
        (780200, "Lead waste and scrap"),
    ]),
]
PRODUCTS = {code: name for _, items in CATEGORIES for code, name in items}

zf = zipfile.ZipFile(ZIP)
names = zf.namelist()

country_file = next(n for n in names if "country_codes" in n)
cc = pd.read_csv(zf.open(country_file))
# columns: country_code, country_name, country_iso2, country_iso3
code_to_iso3 = dict(zip(cc["country_code"], cc["country_iso3"]))
code_to_name = dict(zip(cc["country_code"], cc["country_name"]))

year_files = sorted(n for n in names if re.search(r"BACI_HS17_Y\d{4}", n))
years_found = [re.search(r"Y(\d{4})", n).group(1) for n in year_files]
print(f"Year files: {years_found}")

wanted = set(PRODUCTS)
frames = []
for name in year_files:
    chunks = []
    for chunk in pd.read_csv(
        zf.open(name),
        usecols=["t", "i", "j", "k", "v", "q"],
        dtype={"t": int, "i": int, "j": int, "k": int},
        na_values=["NA", "           NA"],
        chunksize=2_000_000,
    ):
        chunks.append(chunk[chunk["k"].isin(wanted)])
    df = pd.concat(chunks)
    frames.append(df)
    print(f"{name}: {len(df)} flows, {df['q'].sum():,.0f} tons, {df['v'].sum():,.0f} kUSD")

flows = pd.concat(frames, ignore_index=True)
flows["exp"] = flows["i"].map(code_to_iso3)
flows["imp"] = flows["j"].map(code_to_iso3)

unmapped = flows[flows["exp"].isna() | flows["imp"].isna()]
if len(unmapped):
    print(f"WARNING: {len(unmapped)} flows with unmapped country codes dropped")
    flows = flows.dropna(subset=["exp", "imp"])

flows["v"] = flows["v"].round(1)
flows["q"] = flows["q"].fillna(0).round(1)

# ISO numeric (topojson id) -> iso3, for joining to the world map
iso = json.load(open(DATA / "iso3166.json"))
num_to_iso3 = {c["country-code"]: c["alpha-3"] for c in iso}

names_by_iso3 = {}
for code, iso3 in code_to_iso3.items():
    if isinstance(iso3, str):
        names_by_iso3[iso3] = code_to_name[code]

years = sorted(flows["t"].unique().tolist())
common = {
    "source": "CEPII BACI HS17 V202601",
    "years": years,
    "country_names": names_by_iso3,
    "num_to_iso3": num_to_iso3,
}

def year_flows(df):
    # per-year list of [exporter_iso3, importer_iso3, tons, thousand_usd]
    return {
        str(year): grp[["exp", "imp", "q", "v"]].values.tolist()
        for year, grp in df.groupby("t")
    }

ulab = flows[flows["k"] == 854810]
out = common | {
    "product": "854810",
    "product_name": "Waste and scrap of primary cells, primary batteries and electric accumulators (ULABs)",
    "flows": year_flows(ulab),
}
with open(OUT / "flows.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))

out_multi = common | {
    "categories": [
        {"name": cat, "codes": [str(code) for code, _ in items]}
        for cat, items in CATEGORIES
    ],
    "products": {str(code): name for code, name in PRODUCTS.items()},
    "flows": {
        str(code): year_flows(flows[flows["k"] == code])
        for code in PRODUCTS
    },
}
with open(OUT / "flows_multi.json", "w") as f:
    json.dump(out_multi, f, separators=(",", ":"))

for fn in ("flows.json", "flows_multi.json"):
    print(f"Wrote {OUT / fn} ({(OUT / fn).stat().st_size / 1024:.0f} KB)")
for code in PRODUCTS:
    n = (flows["k"] == code).sum()
    print(f"  {code}: {n} flow records")
