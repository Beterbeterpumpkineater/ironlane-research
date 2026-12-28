# Blood / FTLC / GCC / Clang reproducibility package v1

The original 236-member source and fixture package is preserved byte for byte under [package/](package/) and as the [exact ZIP](Ironlane-Blood-FTLC-Reproduction-Review-v1.zip). SHA-256: `96bdebddca277167f274c31b212d9278de7b9c702e4c76583b14c36854e8e80b`. Original internal README/report wording (“private release candidate”, “not executed as extracted package”) is preserved as an historical snapshot; this outer addendum supersedes only that status after publication and selected smoke qualification.

- [Standalone replay guide](package/REPLAY-GUIDE.md), [data dictionary](package/DATA-DICTIONARY.md), [historical report](package/REPORT.md), [checksums](package/SHA256SUMS)
- Four source/fixture/run/expected-output cohorts C1, D1, G1, N1b. 1,036/1,036 earlier fresh **untimed** correctness observations; 840 historical primary timing observations, not rerun as fresh timings.
- [Actual clean-extracted ZIP smoke](EXTRACTED-SMOKE.json): 16 rebuilt application binaries and 36 selected untimed correctness observations (8/8/8/12), ten guarded phases, same host. Not a repeat of all 1,036 from extracted ZIP; not cross-host qualification or performance validation.
- [Historical median aggregate CSV](HISTORICAL-AGGREGATE.csv): 14 distinct timing cells, n=15 per arm/cell; no pooled winners or reconstructed paired observations. Original per-cohort data included under package.
- N1b strict stall/timeout and unchanged-binary race remain HOLD, excluded diagnostic derivatives not distributed. Formal agent study #6 remains source-only/HOLD; no candidate dispatch or score. Independent-machine replay remains unverified.

Obtain exact official compiler/runtime releases under their own licenses. No compiler binaries included; no unpinned substitution, no network exposure; N1b only its reviewed local synthetic loopback whitelist. Check toolchain and fixture hashes before interpreting results.

**Rights:** per-file [LICENSE-MANIFEST.tsv](package/LICENSE-MANIFEST.tsv) and [LICENSE-SCOPE.md](package/LICENSE-SCOPE.md) govern the original package; original code MIT, original data/report/instructions CC BY 4.0, upstream notices retained. This outer README, exact derived aggregate CSV and digest-only smoke summary are original Ironlane Systems material CC BY 4.0, attribution Ironlane Systems, license https://creativecommons.org/licenses/by/4.0/. No repository-wide or upstream rights expansion.

Additional [56 historical chart cell rows](HISTORICAL-CHART-CELLS.tsv) (14 conditions ×4 arms, observed min/max and paired median ratios; referenced historical member paths relative to package/) and [four-group correctness scope](CORRECTNESS-SCOPE.tsv) are separately derived original data licensed CC BY 4.0 with Ironlane Systems attribution. Min/max are observed ranges, not confidence intervals. These rows are not new timed measurements.

## Continuing research and support

We intend to continue independent tests, including cross-machine replay, controlled repeat timing, the unresolved strict timeout/race boundary and prospective agent evaluation only after its independent oracle isolation is established. New results, including failures and negative findings, will be reported separately. Support through [GitHub Sponsors](https://github.com/sponsors/Beterbeterpumpkineater) helps fund this research; sponsorship cannot purchase or predetermine conclusions.
