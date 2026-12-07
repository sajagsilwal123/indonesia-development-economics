# Data availability and quality

## Verified sources and vintages

PWT **11.0**, published 7 October 2025, covers 1950–2023 across 185 countries. The exact Dataverse catalog version and workbook hash verification are saved in `data/metadata/pwt_verification.json`. [Official PWT landing page](https://www.rug.nl/ggdc/productivity/pwt/) and [dataset DOI](https://doi.org/10.34894/FABVLR).

WDI API source 2 supplies all five WDI series. `wdi_vintages.json` records its last-updated date; `download_manifest.json` and adjacent provenance files record URLs, retrieval/registration timestamps, sizes and SHA-256. Raw bytes are preserved. The annual WDI international series originates in the [Poverty and Inequality Platform](https://pip.worldbank.org/); its verified current definition is **Poverty headcount ratio at $3.00 a day (2021 PPP) (% of population)**. No series from older PPP vintages is spliced into it.

## Coverage, including missing observations

| variable | first | last | observations | missing_years |
| --- | --- | --- | --- | --- |
| rgdpna | 1970 | 2023 | 54 | 2024,2025,2026 |
| rnna | 1970 | 2023 | 54 | 2024,2025,2026 |
| emp | 1970 | 2023 | 54 | 2024,2025,2026 |
| labsh | 1970 | 2023 | 54 | 2024,2025,2026 |
| rtfpna | 1970 | 2023 | 54 | 2024,2025,2026 |
| delta | 1970 | 2023 | 54 | 2024,2025,2026 |
| hc | 1970 | 2023 | 54 | 2024,2025,2026 |
| pop | 1970 | 2023 | 54 | 2024,2025,2026 |
| savings_pct | 1981 | 2025 | 45 | 1970,1971,1972,1973,1974,1975,1976,1977,1978,1979,1980,2026 |
| investment_pct | 1970 | 2025 | 56 | 2026 |
| gdp_pc | 1970 | 2025 | 56 | 2026 |
| poverty_national | 1996 | 2025 | 28 | 1970,1971,1972,1973,1974,1975,1976,1977,1978,1979,1980,1981,1982,1983,1984,1985,1986,1987,1988,1989,1990,1991,1992,1993,1994,1995,1997,1998,2026 |
| poverty_international | 1984 | 2025 | 33 | 1970,1971,1972,1973,1974,1975,1976,1977,1978,1979,1980,1981,1982,1983,1985,1986,1988,1989,1991,1992,1994,1995,1997,2026 |

Missing years through the configured terminal year include unreleased observations; they are not estimates. `missing_data_by_year.csv` contains cell-level missingness flags. Schemas, country codes, one-to-one year keys, positive logged levels and fractional PWT shares are validated. Duplicate keys are rejected. No poverty observations are interpolated, forward-filled or extrapolated.

## Final analytical samples

- Descriptive history begins 1970; each plot uses its own observed endpoints.
- Growth accounting: 1970–2023; 54 annual end-year observations. The first growth observation uses the preceding year's raw level when available.
- Calibration: 2000–2019, 20 common complete annual observations.
- National poverty baseline: 2006–2025 level observations; growth endpoints 2007–2025, N=19. Exact retained years appear in `regression_sample.csv` and the coefficient table.

## Poverty definition and reference-period audit

National poverty uses the BPS cost-of-basic-needs approach, including a food requirement equivalent to 2,100 kcal/person/day and essential non-food needs. Lines vary geographically and are updated; a consistent method does not mean a fixed nominal line. WDI rates are rounded to one decimal, which limits precision of log changes.

The baseline starts at **2006 level data** to retain March-to-March comparisons; pre-2006 data remain in descriptive outputs. [BPS's 2007 release](https://www.bps.go.id/assets/pressrelease/2007/07/02/622/bulan-maret-2007-jumlah-penduduk-miskin-indonesia-37-17-juta.html) identifies March 2006 and March 2007 explicitly. The [BPS historical table](https://www.bps.go.id/en/statistics-table/1/MTQ5NCMx/jumlah%20penduduk-miskin-persentase-penduduk-miskin-dan-garis-kemiskinan-1970-2017.%20html) distinguishes March and September. [BPS's March 2025 release](https://www.bps.go.id/en/news/2025/07/25/731/tingkat-kemiskinan-kembali-) reports 8.47%, matching WDI's rounded 8.5 rather than September 2024's 8.57%. See `poverty_reference_audit.csv` for the explicit sample rule and per-year checks.

This timing restriction is prespecified for comparability, not selected by regression significance. Household-survey redesigns and the 2011 expansion of survey frequency can still affect comparability. GDP per capita is a full-calendar-year flow while poverty is measured in March: same-year OLS has a timing mismatch, including the pandemic observation, and cannot establish a contemporaneous causal response. The international robustness series uses a consistent 2021 PPP threshold within a single WDI/PIP vintage; WDI does not fully expose survey-round and comparability-spell metadata, so that check is exploratory rather than certified survey-harmonized.

## Acquisition limitations and manual instructions

Automatic collection uses Requests with retries and immutable local caching. If an official PWT object-storage redirect is inaccessible, the workbook may be obtained from a documented mirror **only after matching the publisher's SHA-1**. Hash mismatches stop analysis. The workbook's own Legend provides authoritative variable definitions. Optional PDFs and BPS pages may be inaccessible; see `acquisition_status.json` for actual failures.

Manual PWT: open the official landing page, choose Excel, save the complete workbook as `data/raw/pwt110.xlsx`; obtain the user guide and What is New using the official links, saving them under `data/metadata/`. Save the publisher catalog from `https://dataverse.nl/api/datasets/:persistentId/?persistentId=doi:10.34894/FABVLR` as `pwt_dataverse_catalog.json`; never edit the workbook. Manual WDI: open each exact API URL in `src/data_collection.py`, save the JSON under its specified filename, including the indicator-definition responses. For BPS, open the cited releases or historical table and retain the relevant download plus its URL and date. The baseline never mixes September observations with March observations. Run `python main.py --offline` after caching inputs.
