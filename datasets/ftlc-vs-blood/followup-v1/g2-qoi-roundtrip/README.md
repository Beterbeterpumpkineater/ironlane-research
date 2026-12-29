# Ironlane G2 lossless QOI — historical measurement data

REPORT.md gives the contract, host/toolchain details, results, methods and limitations.

- timing.jsonl: byte-identical historical 384 observation rows, of which 360 primary include measured wall nanoseconds, user/system CPU seconds and wait4 peak RSS (inherited effects, not app-only); 24 warmups lack timing metrics. All expected exit/output checks passed.
- Four *-qualify.jsonl files: byte-identical 59-row untimed qualification evidence per arm, exact return codes, output/input digests and sizes, and empty stderr; 236 total.
- SCHEDULE.json: byte-identical historical ordering and matched blocks. FIXTURES.json: byte-identical input/output metadata including exact digests and sizes, not fixture payloads.
- SUMMARY-CELLS.csv and SUMMARY-PAIRED.csv: derived by independently reaggregating primary raw rows; all 24 cells and 36 pairs agree exactly with the existing independent review. n=15 per cell/arm; nearest-rank p95 is maximum. Numerator/denominator paired elapsed-time ratio; denominator_wins counts ratios >1. No pooling.
- APP-HASHES.json: sanitized derivative binary identity table, exact byte counts and SHA-256 with internal paths removed. No executables supplied.
- MANIFEST.sha256: content hashes for all other files; historical observation hashes preserved; report, README, app identities and derived summaries are separately generated. No toolchain binaries, candidate source, fixture payload, private guard/host/owner/terminal receipts, or live data in this package.

The QOI v1.0 specification is CC0 (https://qoiformat.org/qoi-specification.pdf); the tested implementations were independently written and their publication rights remain separate. This package supports independent reanalysis, not standalone replay. The results are bounded synthetic whole-process CPU observations, not GPU, rendering or general codec claims. No energy measurement.

Report and generated synthetic measurement data: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Attribution: Ironlane Systems / Peter Fotis. Source code, executable binaries and fixture payloads are not licensed or released in this installment.
