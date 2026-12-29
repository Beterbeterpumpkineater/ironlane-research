# Indexed totals in Blood: a bounded NDJSON A/B follow-up

**Independent actual evidence review passed for this bounded experiment.** Independent review is not external replication.

Report and generated synthetic measurement data: Creative Commons Attribution 4.0 International (CC BY 4.0), [license](https://creativecommons.org/licenses/by/4.0/). Attribution: Ironlane Systems / Peter Fotis. The included original data-verification script is separately licensed under MIT; see LICENSING.md and LICENSE-VERIFIER.txt. Original application source, executable binaries and fixture payloads are not licensed or released in this installment.

## Result
An indexed totals representation (B) was faster in 29 of 32 matched pairs against the retained Blood baseline (A). Median paired B/A elapsed-time ratios were 0.951 on plain input and 0.942 on escape-heavy input. Both are within the predefined ±10% descriptive band, so the observed advantage is modest, not a claim of statistical significance, isolated allocator improvement, or an overall language ranking.

This is a **Blood-to-Blood** follow-up to [the previously published strict typed NDJSON study](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/2d8e8458da71eb5fc8d213ae89f51d98a495d323/reports/ftlc-vs-blood-typed-ndjson.md), which found FTLC ahead of Blood for its tested workloads. The prior measurements are context only and are not pooled with this A/B result. The original canonical website link is https://ironlane-systems.pages.dev/reports/ftlc-vs-blood-typed-ndjson (live site could not be checked through the web tool in this review; pinned GitHub report was accessible).

## What changed
A updates map values using copied totals and repeated insertion of cloned keys; B stores integer slot indices in a group map and updates totals directly in an owned vector. New groups allocate an index and add one vector slot. Parser, framing, strict validation, overflow checks, canonical key ordering and output/FNV trace are unchanged at source level. This is a composite change to representation and update strategy, not an isolated measurement of allocation, copying or energy.

Across either 16,384-record fixture, independent oracle reconstruction confirms 74 distinct groups. From the exact source update contract, successful map insertion calls therefore change from 16,384 to 74, and row-key clone calls (including canonical key-list clones) from 16,458 to 148. These are deduced code-level operation counts, not measured physical copies, allocator calls, memory traffic or isolated causal effect.

Both retained binaries were built from the pinned Blood 0.0.22 toolchain, offline opt3/Haswell/LTO off. Original A was not rebuilt for this experiment. Exact source/fixture/ELF/compiler and dependency digests are in provenance.json; A 340,312 B and B 340,952 B. Full program/fixture replay is not included in this data-only release.

## Method and results
One AMD Ryzen 5 9600X (6 cores / 12 logical CPUs, SMT enabled), CachyOS Linux x86-64 kernel 7.4.0-2-cachyos, amd-pstate-epp with performance governor. One logical CPU (CPU0), monitor CPU8, same host and guarded isolated runtime. Warm-file intent; not controlled cold cache, no overhead subtraction.

A separate 98 untimed qualification checks across 49 fixtures (36 valid / 62 expected rc2 refusals) preceded timing. Four correctness-only warmups were followed by 64 primaries: two 16,384-row conditions × 16 paired rounds × two arms. Arm and cell order balanced; no exclusions. Every observation matched input/output identity, expected rc0 and empty stderr; both conditions emit the same 4,697-byte canonical output. Elapsed measurement is fresh posix_spawn through exact wait4, including startup/loader/input/parser/reduction/output; excludes prior file/hash/custody/output setup and subsequent correctness checking. User/system CPU and wait4 peak RSS reported separately; not app-only RSS or power.

Each elapsed cell is median (min–max; nearest-rank p95) in milliseconds. With n=16, nearest-rank p95=max. Ratios are B elapsed/A elapsed within the same paired round; below 1 favors B. Reported range and medians are not built from cross-round absolute minima. Paired-ratio p95 by nearest rank is the displayed maximum for each cell (n=16).

| Condition | Input bytes | A elapsed ms | B elapsed ms | Paired B/A median (range) | A/B/tie wins |
|---|---:|---:|---:|---:|---:|
| n16384-plain | 1,527,277 | 5.3559 (5.1967–5.9315; 5.9315) | 5.0858 (4.8975–5.4277; 5.4277) | 0.950632 (0.850994–1.023379) | 2/14/0 |
| n16384-escaped | 4,232,682 | 9.6704 (9.3077–11.3174; 11.3174) | 9.2250 (8.9974–9.7546; 9.7546) | 0.942497 (0.798201–1.048021) | 1/15/0 |

Raw CPU and RSS values live in primary-measurements.jsonl and the exact summary; wait4 median RSS was 27,904 KiB across all four cells. Guard cgroup peaks were 43,307,008 B (workload) and 22,855,680 B (monitor); recorded cgroup hard-memory, swap, task-limit and GPU-memory fault counters were zero. These are scope observations, not app allocation or energy. See host-and-resource-summary.json for CPU frequency and temperature snapshots, raw digests and caps.

The V003 attempt remains a recorded, zero-row HOLD: memfd file-size limit (errno 27) before warmup. V004 used only sufficient custody file limits for both exact sealed copies, then irreversibly returned to the original per-candidate limit before timed work. The accepted V004 terminal confirms exact released scope/locks; no retry or compiler rebuild occurred during the run. Independent review rehashed all 20 actual run files, rederived the two exact fixture output oracles, and reconciled every raw row, exact paired ratio and terminal receipt. The data-only reconciliation is included separately.

## Reproducibility and release boundaries
This release includes exact 68 row data and independent non-overlapping warmup/primary slices, exact prespecified schedule and condition metadata, original computed summary, a data-only verifier and provenance hashes. Run the verifier to independently reproduce sample counts, output/rc metadata and elapsed statistics. It does **not** recreate original programs, input payloads or executables. The raw guard and private host records are not included; a redacted derivative retains attributable hashes, scope peaks and relevant environment metadata without boot IDs, process IDs or paths.

The report and generated synthetic data are distinct from original application source, binaries, and fixture payloads, which are not included or licensed by this installment. The included data-only verification script checks the released records, not a replay of the original programs. Attribution and licensing are limited to the listed report/data and generated verifier; see LICENSING.md.
