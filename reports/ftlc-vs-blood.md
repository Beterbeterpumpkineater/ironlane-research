# Blood, FTLC, GCC and Clang: four reproducible workloads

Ironlane Systems compared four contract-equivalent programs on one pinned Linux x86-64 workstation. The C++ arms use the same C++ source, Blood a separate contract-equivalent implementation. These are workload-specific observations, not a universal language ranking.

## What the evidence supports

| Workload | Fresh untimed correctness | Historical timed observations |
|---|---:|---:|
| C1 bounded independent jobs | 252/252 | 240 |
| D1 CSV aggregation | 476/476 | 180 |
| G1 RGBA source-over | 132/132 | 180 |
| N1b restricted loopback TCP/storage | 176/176 | 240 |
| Accounting only | 1,036/1,036 | 840 |

Historical n=15 per arm/cell; 160 separate historical warmup receipts excluded. D1 historical within-pair median FTLC/Blood wall ratios 2.320×, 2.311×, 2.327× at 100, 10,000 and 100,000 rows. C1 was close; G1 and N1b include FTLC-favored cells. Do not pool ratios, equate per-workload endpoints or infer production throughput/energy.

The exact source, fixture, test and historical data package is [here](../datasets/ftlc-vs-blood/reproduction-v1/README.md); [full historical report](../datasets/ftlc-vs-blood/reproduction-v1/package/REPORT.md), [14 median cells](../datasets/ftlc-vs-blood/reproduction-v1/HISTORICAL-AGGREGATE.csv), [actual extracted ZIP smoke](../datasets/ftlc-vs-blood/reproduction-v1/EXTRACTED-SMOKE.json). The independently accepted selected same-host extracted ZIP smoke rebuilt 16 applications and checked 36 original-case observations across four cohorts. It does not repeat 1,036 observations or any historical timing. Source/fixture checks and actual binary identity are recorded in the package. No cross-host, universal speed, security, energy or agent productivity claim.

N1b strict timeout and unchanged-binary race HOLD are retained. Formal prospective agent study #6 remains source-only/HOLD with no scored candidates. Other historical build/runtime/resource/security studies have their own denominators and limitations, described in the original report; no pooled experiment.

Copyright 2026 Ironlane Systems, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original source code, fixtures and third-party notices are separately licensed in the package's per-member manifest. Not an upstream endorsement.

## Continuing research and support

We intend to continue independent tests, including cross-machine replay, controlled repeat timing, the unresolved strict timeout/race boundary and prospective agent evaluation only after its independent oracle isolation is established. New results, including failures and negative findings, will be reported separately. Support through [GitHub Sponsors](https://github.com/sponsors/Beterbeterpumpkineater) helps fund this research; sponsorship cannot purchase or predetermine conclusions.
