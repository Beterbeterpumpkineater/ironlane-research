# Ironlane Systems Research

Published research reports from [Ironlane Systems](https://ironlane-systems.pages.dev/research).

- [A guarded Blood Browser route was 5.38× faster in a narrow navigation test](reports/guarded-blood-browser-vs-chromium.md) — [canonical article](https://ironlane-systems.pages.dev/reports/guarded-blood-browser-vs-chromium)

The Browser comparison publishes the report text and aggregate observations only. The separate four-workload compiler comparison includes a scoped source-and-fixture replay package (requires external host controller).

## Published aggregate data

- [Browser navigation aggregate CSV](datasets/guarded-blood-browser-vs-chromium/blood-browser-public-aggregate.csv)
- [Data dictionary and license](datasets/guarded-blood-browser-vs-chromium/blood-browser-public-aggregate-data-dictionary.md)

These two aggregate data files only are licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with attribution to Ironlane Systems. No repository-wide or report license is granted here.

## Compiler and language workload comparison

- [Blood, FTLC, GCC and Clang: four reproducible workloads](reports/ftlc-vs-blood.md)
- [Exact versioned source, data, runnable replay guide, notices and ZIP](datasets/ftlc-vs-blood/reproduction-v1/README.md)

Licenses for new compiler comparison artifacts are explicitly scoped per file; no repository-wide change.

## Continuing research and support

We intend to continue independent tests, including cross-machine replay, controlled repeat timing, the unresolved strict timeout/race boundary and prospective agent evaluation only after its independent oracle isolation is established. New results, including failures and negative findings, will be reported separately. Support through [GitHub Sponsors](https://github.com/sponsors/Beterbeterpumpkineater) helps fund this research; sponsorship cannot purchase or predetermine conclusions.
