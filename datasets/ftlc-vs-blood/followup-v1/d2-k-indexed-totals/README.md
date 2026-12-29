# Indexed totals in Blood: two-cell NDJSON A/B data

[Report](../../../../reports/blood-indexed-totals-ndjson-ab.md) · [Earlier four-arm strict typed NDJSON report](../../../../reports/ftlc-vs-blood-typed-ndjson.md) · [Download the exact data archive](ironlane-d2-k-indexed-totals-data.zip)

This is a scoped two-variant Blood comparison, not an FTLC head-to-head or general language ranking. Four correctness-only warmups and 64 elapsed-time primary observations (32 matched pairs) are retained exactly, with the prespecified schedule, independent actual reconciliation, output-digest checks, resource summary, and provenance. The prior 98 untimed parity checks are separately referenced and excluded from timing. No historical measurements pooled.

Archive SHA-256: 6a39db55a237b602e644a734b5ba209570a5817bc3c7c2bcd2b5b05a689827f7; 21,436 bytes. Inner MANIFEST.sha256: 5d9af5144223531b5cb00905de96a762147ce30db6086f31842273ce9c3fa096. Run python3 verify-data.py after extraction to reproduce measurement statistics and metadata checks; it does not replay workload execution.

Report and generated synthetic measurement data are licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), attribution Ironlane Systems / Peter Fotis. The original generated data-only verifier is separately MIT, with its full notice in the archive. Original application source, compiler/toolchain executables, workload binaries, fixture payloads and private host/guard records are excluded and not licensed. No repository-wide license change.
