"""Extract HS 854810 (ULAB - waste/scrap batteries) flows from BACI and build map data.

Reads the BACI HS17 zip directly (no full extraction), filters each yearly CSV
to product 854810, joins country codes to ISO3, and writes web/flows.json.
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
PRODUCT = 854810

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
        chunks.append(chunk[chunk["k"] == PRODUCT])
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

out = {
    "product": "854810",
    "product_name": "Waste and scrap of primary cells, primary batteries and electric accumulators (ULABs)",
    "source": "CEPII BACI HS17 V202601",
    "years": sorted(flows["t"].unique().tolist()),
    "country_names": names_by_iso3,
    "num_to_iso3": num_to_iso3,
    # per-year list of [exporter_iso3, importer_iso3, tons, thousand_usd]
    "flows": {
        str(year): grp[["exp", "imp", "q", "v"]].values.tolist()
        for year, grp in flows.groupby("t")
    },
}

with open(OUT / "flows.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))

print(f"\nWrote {OUT / 'flows.json'} ({(OUT / 'flows.json').stat().st_size / 1024:.0f} KB)")
print(f"Total: {len(flows)} bilateral flow records across {flows['t'].nunique()} years")
