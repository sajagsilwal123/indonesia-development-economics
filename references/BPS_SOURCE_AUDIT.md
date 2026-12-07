# Primary-source audit for national poverty survey timing

Verified through official BPS pages on 7 December 2026. WDI is the numerical source for regression; the BPS values identify the matching March series. Values below are source observations, not interpolated or substituted WDI data. WDI rounds to one decimal. The machine-readable comparison is `data/metadata/poverty_reference_audit.csv`.

| Reference years | March headcount (%) | Primary evidence |
| --- | --- | --- |
| 2006; 2007 | 17.75; 16.58 | [BPS 2 July 2007 release](https://www.bps.go.id/assets/pressrelease/2007/07/02/622/bulan-maret-2007-jumlah-penduduk-miskin-indonesia-37-17-juta.html), explicitly comparing March 2006 and March 2007. |
| 2008; 2009; 2010 | 15.42; 14.15; 13.33 | [BPS historical national table, 1970–2017](https://www.bps.go.id/en/statistics-table/1/MTQ5NCMx/jumlah%20penduduk-miskin-persentase-penduduk-miskin-dan-garis-kemiskinan-1970-2017.%20html). March timing is corroborated by the [World Bank's Indonesia Urban Poverty Analysis](https://documents.worldbank.org/curated/en/263151468275080963/pdf/932820WP0Box3800Program0Review02012.pdf), Table II.4.1. |
| 2011–2017 | 12.49; 11.96; 11.37; 11.25; 11.22; 10.86; 10.64 | [BPS historical national table](https://www.bps.go.id/en/statistics-table/1/MTQ5NCMx/jumlah%20penduduk-miskin-persentase-penduduk-miskin-dan-garis-kemiskinan-1970-2017.%20html), using its March rows and excluding its September rows. |
| 2018 | 9.82 | [BPS March 2018 release](https://www.bps.go.id/en/pressrelease/2018/07/16/1483/persentase-penduduk-miskin-maret2018-turun-menjadi-9-82-persen.html). |
| 2019 | 9.41 | [BPS March 2019 release](https://www.bps.go.id/en/pressrelease/2019/07/15/1629/persentase-penduduk-miskinmaret-2019-sebesar-9-41-persen.html). |
| 2020 | 9.78 | [BPS historical explanation, 2 May 2025](https://www.bps.go.id/en/news/2025/05/02/702/memahami-perbedaan-); also the annual March national series in WDI. See the [2020 official poverty release](https://www.bps.go.id/en/pressrelease/2020/07/15/1744/persentase-penduduk-miskin-maret-2020-naik-menjadi-9-78-persen.html). |
| 2021; 2022 | 10.14; 9.54 | [BPS March 2022 release](https://www.bps.go.id/en/pressrelease/2022/07/15/1930/presentase-penduduk-miskin-maret-2022-turun-menjadi-9-54-persen.html), which compares March 2022 with March 2021 (a decline of 0.60 pp). |
| 2023 | 9.36 | [BPS March 2023 profile](https://www.bps.go.id/en/pressrelease/2023/07/17/2016/indonesia-poverty-profile-in-march-2023.html). |
| 2024 | 9.03 | [BPS 2024 provincial/national table](https://www.bps.go.id/en/statistics-table/3/UkVkWGJVZFNWakl6VWxKVFQwWjVWeTlSZDNabVFUMDkjMw%3D%3D/jumlah-dan-persentase-penduduk-miskin-menurut-provinsi--2024.html?year=2024), distinguishing March 9.03 from September 8.57. |
| 2025 | 8.47 | [BPS March 2025 release](https://www.bps.go.id/en/news/2025/07/25/731/tingkat-kemiskinan-kembali-), explicitly identifying Susenas March 2025. |

Pre-2006 observations are retained in the descriptive history but excluded from the baseline March-consistent level window. The 2005 round was February; the 2005→2006 change would span different survey months. We do not retroactively label every earlier observation as March. A common poverty concept/reference month does not certify identical sampling frames or welfare measurement over two decades. These limitations and the mismatch between March surveys and full-year GDP remain part of the substantive interpretation.

WDI observations for 2026 are absent in the included vintage, and a completed 2026 GDP-per-capita observation is unavailable. The baseline therefore ends in 2025 even if newer BPS survey releases exist. The international poverty check is a different WDI/PIP measure; this national reference audit does not establish its survey-round comparability.
