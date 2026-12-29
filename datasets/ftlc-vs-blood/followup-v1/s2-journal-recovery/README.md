# Ironlane S2 journal recovery — historical measurement data

The accompanying REPORT.md gives the experimental contract, host/toolchain details, six-cell results, controls and limitations.

- `timing.jsonl` — byte-identical historical observation rows. Phase `primary` has measured wall nanoseconds, user/system CPU seconds, and `wait4_ru_maxrss_KiB`; phase `warmup` has no timing metrics. Arm, cell, round and position identify matched blocks; zero-based sequence orders rows. All 408 observations passed expected exit/output checks. Wait4 RSS includes inherited pre-exec process effects and is not application-only memory.
- `SUMMARY-CELLS.csv` — historical 24 arm/cell summaries, n=16 per cell, exact medians, min/max and nearest-rank p95, CPU and RSS.
- `SUMMARY-PAIRED.csv` — historical 36 pair summaries, n=16. Ratio = numerator arm wall time / denominator arm wall time per matched round. `denominator_wins` counts ratio > 1. Counts are not pooled between cells.
- `SCHEDULE.json` — byte-identical historical arm ordering and block roster.
- Four `*-qualify.jsonl` files — byte-identical 63-row untimed qualification evidence per arm, including expected and observed output hashes, return codes, stderr and input identities. No timing claim.
- `FIXTURES.json` — byte-identical synthetic input/output metadata, sizes and digests.
- `APP-HASHES.json` — sanitized derivative of original binary identities; exact bytes and SHA-256 retained, internal description removed. No executables, toolchain binaries, source, inputs or guard logs distributed in this installment.
- `MANIFEST.sha256` — exact derivative file hashes. Original raw-data byte hashes are maintained; report, README and the simplified app-hash table are derivative files. Original source and synthetic fixture payloads remain preserved separately pending source/reproduction release review.

All results are bounded synthetic whole-process measurements; see the report. The package supports independent reanalysis, not standalone replay. No claim of physical disk durability, energy savings or isolated language causation.

Attribution: Ironlane Systems / Peter Fotis. License: Creative Commons Attribution 4.0 International (https://creativecommons.org/licenses/by/4.0/).
