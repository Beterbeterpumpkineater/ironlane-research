# Blood Browser navigation: published aggregate summary
**Published aggregate summary — Creative Commons Attribution 4.0 International (CC BY 4.0).**

Source: [A guarded Blood Browser route was 5.38× faster in a narrow navigation test](https://ironlane-systems.pages.dev/reports/guarded-blood-browser-vs-chromium), Ironlane Systems. This CSV transcribes the four rows of the public Results table. No individual timing samples, raw logs, fixtures, private metadata, or additional measurements are included. This is an aggregate summary of a single experiment, not a replication package.

## Columns

| Field | Definition |
|---|---|
| metric_id | Stable identifier for the article's reported measurement |
| article_measurement | Exact published row label |
| unit | `ms` = milliseconds per complete 16-navigation sweep; `ratio` = dimensionless Chromium elapsed time divided by guarded Blood elapsed time |
| median | Exact published median (six decimal places) |
| observed_min / observed_max | Endpoints of the observed range, not a confidence interval |
| iqr_lower / iqr_upper | Endpoints of the interquartile range exactly as reported; empty when not reported |
| iqr_status | `reported` or `not_reported`; a missing IQR is not zero |

CSV is UTF-8, comma-delimited with header and four rows. Values are written as decimal strings at the article's reported precision; readers should not infer additional accuracy. No individual-pair values are reconstructed from reported aggregates.

## Methods and scope

The experiment used 20 matched warm serial synthetic loopback sweep pairs, with 16 navigations per sweep: 40 timed sweeps, 640 timed navigation operations total. There were ten guarded-first pairs and ten Chromium-first pairs. The independent comparison unit is the pair, not each navigation operation.

Both paths used the same literal workload and test oracle, single-CPU affinity and a 1 GiB capped child resource scope on one workstation. The separate controller was capped at 256 MiB. The guarded route timing includes its guard and the complete measured sweep. The results do not measure unrestricted or whole-machine browser performance.

The guarded route won all 20 matched pairs. The paired elapsed-time ratio median is 5.377678×. Dividing the two separate route medians gives 5.329577×; these are different statistics. The order-stratum medians were descriptively 5.528960× guarded-first and 5.160455× Chromium-first, not proof of why the orders differ. A prior single-pair canary was not pooled.

Forty-seven result rows matched expected evidence: 40 timed sweeps and seven separate functional probes. Unsupported jobs endpoint fallback used one request; deliberately corrupted list and filter acquisition results each fell back exactly with two requests, with corruption introduced after acquisition (not network-wire corruption). Four refusal probes refused with zero requests. The probes are not treated as timed sweeps or included in the aggregate timing table.

## Limitations

One controlled local workload, warm serial navigations only. No generalized website compatibility, browser security, startup/cold-cache, live-network, rendering, interactive desktop, GPU or parallel browsing measurements. Whole-scope resource sampling does not support reliable per-browser CPU or peak-memory claims, and no energy or production cost savings are claimed. Exact measured browser versions, OS and hardware configuration are not disclosed; upstream references are not proof of measured versions. No independent second-host replication, raw timing dataset, fixture implementation or execution harness was released with the article.

## Rights, provenance and release

Copyright 2026 Ironlane Systems. This aggregate CSV and its accompanying data dictionary are licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). You may share and adapt these two files, including commercially, with appropriate attribution, a link to the license, and an indication of changes. Suggested attribution: “Ironlane Systems, Blood Browser navigation: published aggregate summary, CC BY 4.0,” with a link to the source article above. This license applies only to the aggregate CSV and this dictionary; it does not license the report, other repository contents, raw observations, fixtures, harness, upstream software, or third-party material. No raw-data or replication rights are implied.

Verification: exact four live HTTP 200 table rows matched the independently pinned approved V2 Markdown record and CSV reconstruction reproduced each published cell, including six-decimal precision and the explicitly missing IQR.
