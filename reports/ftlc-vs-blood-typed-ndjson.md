# Strict typed NDJSON: matched four-arm canonical reduction

Report and generated synthetic measurement data: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Attribution: Ironlane Systems / Peter Fotis. Source code, executable binaries and fixture input payloads are not licensed or released in this installment.

FTLC had the lowest median elapsed time in all six synthetic strict-typed NDJSON workload conditions and won all 90 matched Blood–FTLC pairs. Blood, FTLC, GCC and Clang all met the same 49-fixture application contract. This is not a general JSON parser or language ranking.

## Contract and method

Input is strict UTF-8 newline-delimited JSON; each record has id, group, amount and meta(active,tags). The workload checks exact integer grammar and overflow, duplicate/unknown/missing decoded keys, string byte limits, physical-line and whole-input bounds; then aggregates into a group map, sorts unsigned UTF-8 group bytes via lowercase hex, emits canonical ASCII TSV, and fingerprints the ordered tag-byte trace with FNV1a64. FNV is non-cryptographic. Synthetic plain and escape-heavy equivalent decoded records at 128, 2048 and 16,384 rows. Different source byte sizes are intentional; not equal-byte throughput. This is whole canonical reduction, not parsing alone or production ingest.
Blood 0.0.22 uses std.json strict duplicate reject and max-depth 3. The identical C++23 source in FTLC 0.4.24, GCC 16.2.1 and Clang 23.1.7 uses pinned yyjson 0.13.0 NUMBER_AS_RAW, compiled in the same translation unit; no separate shared parser. C++ parser-internal depth is not independently bounded by an equivalent setting, but strict physical-line and schema bounds apply. Blood opt3 / Haswell / LTO off, C++ -O3 -march=haswell -std=c++23, FTLC one build job. Distinct library/runtime/codegen remain confounds.
AMD Ryzen 5 9600X, x86-64 Linux CachyOS kernel 7.4.0-2-cachyos, 6 cores/12 logical CPUs, SMT active, one logical CPU (CPU0), performance governor. Whole fresh process from posix_spawn to exact wait4 includes launch, loader, reading, parse, validation, aggregate, sort, serialize and temporary-file output; excludes input setup/hash and post-output checking. Warm-file intent, not controlled cold cache; no overhead subtraction. All 384 observations checked exact exit and output hashes against accepted fixture output, including 24 unmeasured warmups; 360 primary = six cells ×15 matched four-arm blocks. Separate 196 untimed qualification = 49 per arm, 18 valid/31 expected rc2 refusals per arm; all 72 valid and 124 refusal observations passed. Parser compatibility probe 132/132 is a separately accepted prerequisite not credited among these 196 or timed observations.

## Median elapsed time in milliseconds (lower is better)

| Condition | Input B | Blood | FTLC | GCC | Clang | Paired FTLC/Blood | Range | Blood/FTLC wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| n128-escaped | 33038 | 0.345 | 0.220 | 0.575 | 0.577 | 0.628 | 0.534–0.816 | 0/15 |
| n128-plain | 11953 | 0.313 | 0.199 | 0.550 | 0.545 | 0.636 | 0.550–0.810 | 0/15 |
| n2048-escaped | 529660 | 1.355 | 0.725 | 1.340 | 1.219 | 0.544 | 0.516–0.665 | 0/15 |
| n2048-plain | 191196 | 0.893 | 0.518 | 0.961 | 0.898 | 0.579 | 0.520–0.836 | 0/15 |
| n16384-escaped | 4232682 | 9.067 | 4.966 | 6.207 | 5.434 | 0.558 | 0.501–0.609 | 0/15 |
| n16384-plain | 1527277 | 5.096 | 3.060 | 3.959 | 3.338 | 0.595 | 0.549–0.626 | 0/15 |

Ratio is FTLC elapsed ns divided by Blood ns within each same round, then median over 15 pairs; below 1 favors FTLC. All 24 cell medians and 36 pair summaries independently recomputed. Full precision in data. No statistical significance or generalized ranking claimed.

## Boundaries and availability

Results are specific to these implementations, toolchains, host and workloads. Not a pure compiler/language effect, a parser throughput test in isolation, an energy measurement or a production workflow speedup. wait4 peak RSS includes inherited process effects, not app-only memory. Independent review is not external replication. No source code, executable, fixture input payloads, private host/guard/process/lock metadata or credential data in this installment. Qualification retains synthetic stdout/stderr hex (including decoded UTF-8 group keys), but not raw inputs; timing rows retain output digests/sizes, not literal per-observation output. Original private source/evidence remains intact. Report and generated synthetic data are released separately from executable source rights.

### Raw measurement clarification (V002)

The first 24 rows of timing.jsonl are unmeasured warmup correctness records, not elapsed-time samples. PRIMARY-MEASUREMENTS.jsonl contains the exact original 360 primary rows (sequence 24-383), with wall_ns, user_cpu_s, system_cpu_s, wait4_ru_maxrss_KiB, case, arm, round, position and correctness fields at original precision. This is an explicit subset, not additional observations.
