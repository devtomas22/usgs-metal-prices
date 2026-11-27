# usgs-metal-prices

Annual U.S. Gold & Silver statistics from USGS Data Series 140 ("Historical
Statistics for Mineral and Material Commodities in the United States"),
covering 1900 to the latest file revision (silver: 2021 update, gold: 2022 update).

- Source pages:
  https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140
  https://www.usgs.gov/media/files/silver-historical-statistics-data-series-140
- Files: `data/gold.csv`, `data/silver.csv` - columns
  `year,unit_value_nominal_usd_per_t,unit_value_1998_usd_per_t,usd_per_troy_oz`
- License: **public domain / CC0 1.0** (see LICENSE) - USGS is a U.S. federal agency.
- Dedication: USGS works are U.S. Government public domain; this repo is dedicated
  worldwide via CC0 1.0 (full text in LICENSE)
- Caveat: DS140 "unit value" = value of U.S. apparent consumption per metric ton -
  an annual price *proxy*, not a quoted market fix. The `usd_per_troy_oz` column is
  the constant-unit conversion nominal $/t / 32150.746575 (troy oz per tonne).

## Update

    python3 fetch.py [--push]

The script scrapes both USGS source pages for the current `ds140-*.xlsx` URLs,
extracts the annual table (stdlib-only XLSX parsing), rewrites the CSVs and commits
`data/`. A weekly GitHub Action runs the same script: `.github/workflows/fetch.yml`.
