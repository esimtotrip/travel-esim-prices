# Travel eSIM retail prices by destination from eSIMtoTrip

[Русский](README.md) · [Current data](https://esimtotrip.com/data) · [Destinations](https://esimtotrip.com/countries) · [Research](https://esimtotrip.com/research)

[30 December 2026 snapshot on Zenodo](https://zenodo.org/records/25793458) · [DOI 10.5281/zenodo.25793458](https://doi.org/10.5281/zenodo.25793458)

30 December 2026 prices · [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-esim-prices) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/travel-esim-retail-prices-by-destination)

Each row describes one available travel eSIM sold by eSIMtoTrip. Prices are in Russian rubles before coupons and personal discounts. This is a single retailer’s catalogue. It does not measure the wider market. The dataset excludes orders, customer records and wholesale costs.

| Format | This release | Current feed |
|---|---|---|
| Excel with filters | [XLSX](data/esim-prices.xlsx) | [Download XLSX](https://esimtotrip.com/feeds/esim-prices.xlsx) |
| UTF-8 table | [CSV](data/esim-prices.csv) | [Download CSV](https://esimtotrip.com/feeds/esim-prices.csv) |
| Machine-readable data | [JSON](data/esim-prices.json) | [Open JSON](https://esimtotrip.com/feeds/esim-prices.json) |

Read the [release summary](SNAPSHOT.md) for the timestamp and version and the [field dictionary](FIELDS.md) for units and null handling. All formats represent the same records.

## Comparing prices

For all plans covering Thailand, split `coverage_codes` on spaces and select rows containing TH. Add `scope = country` to keep local plans. Each regional or global product occurs only once, even if offered on many country pages.

To compare 5 GB plans valid for 30 days, filter for `data_type = fixed`, `data_gb = 5`, `days = 30` and `billing_unit = plan`. Compare `total_rub` and check the product URLs. Network availability and other conditions may differ for plans with the same allowance and duration.

For daily billing, multiply `price_rub` by a valid number of days. The total in the table uses the default duration. Unlimited plans have no per-GB price.

## Related datasets

To check whether a plan covers a trip, use the [mobile data consumption scenarios](https://doi.org/10.5281/zenodo.25793377). Compare the scenario’s `required_mb` with the plan’s `data_mb` in megabytes.

[Order and top-up statistics](https://doi.org/10.5281/zenodo.25804935) show which plans customers chose and how long eSIM delivery took. [Tables and code on GitHub](https://github.com/esimtotrip/travel-esim-orders) · [Live statistics](https://esimtotrip.com/data#statistics).

## Citation and reuse

> eSIMtoTrip (2026). [Travel eSIM retail prices by destination from eSIMtoTrip](https://esimtotrip.com/data) (Version 2026.12.30-083102) [Data set]. Zenodo. <https://doi.org/10.5281/zenodo.25793458>

This DOI identifies the 7,343 plans archived on 30 December 2026. For another snapshot, cite its own `checked_at` date and version. [Citation metadata](CITATION.cff) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Indicate changes and retain the release version and plan IDs for reproducible comparisons. [Terms](LICENSE.md) · [Report an error](https://esimtotrip.com/contact).

## Verify and refresh

Run from the repository root using Python 3.9+ and the standard library.

- `python3 scripts/release.py check` verifies checksums, prices, product links and all rows offline.
- `python3 scripts/release.py build` verifies the saved files and creates a data-only archive for Zenodo and a separate metadata file under dist.
- `python3 scripts/release.py refresh` downloads matching live files, verifies them, replaces the local snapshot and prepares a new release. Requires the live data page.

The website refreshes on catalogue changes. This repository contains snapshots. GitHub Actions prepares a review artifact monthly or on manual dispatch. Publication is manual.
