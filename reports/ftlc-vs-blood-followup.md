# Journal recovery: why workload size can change the winner

*Ironlane independent FTLC vs Blood research, follow-up S2.*

In a synthetic fixed-record append-journal workload, FTLC had the lowest median whole-process time at 64 committed records; Blood had the lowest median at 4,096 and 65,535 records. The crossover appeared in both complete and torn-tail conditions. The comparison describes four tested implementations and toolchains, not an overall language ranking or a storage durability test.

## Method

The inputs are synthetic immutable byte streams. Each 32-byte record contains a consecutive sequence number, one of 4,096 state slots, a set/delete operation and an IEEE CRC-32 checksum. Each implementation validates records and emits the same canonical reconstructed state. A full malformed record is rejected; an incomplete trailing record is ignored under the declared format policy. Each torn-tail condition appends 17 incomplete bytes to the corresponding complete committed stream. All arms use a scalar reflected CRC bit loop and dense state vectors. Three C++ arms share the same source; Blood implements the same tested contract separately. No live storage or service is changed.

Host: AMD Ryzen 5 9600X Linux workstation (6 cores/12 threads, 30.46 GiB visible RAM, x86-64, CachyOS kernel 7.4.0-2-cachyos, SMT active). One guarded logical CPU; performance governor. Toolchains: Blood 0.0.22 optimized level 3, Haswell target, LTO off; FTLC 0.4.24, GCC 16.2.1, Clang 23.1.7 with C++23, `-O3`, `-march=haswell`; FTLC build uses one job. Each timed exposure is a fresh process, from `posix_spawn` to exact `wait4`, including launch, loader, input, recovery and temporary output. Pre-run setup/hash checks and post-run output verification are excluded. The test uses ordinary repeated warm files, not controlled cold cache, and subtracts no overhead.

Each arm passed 63 untimed fixtures (47 valid, 16 expected refusals), totaling 252 correctness observations. All accepted timed observations were checked for exact expected output and exit status. Six cells, sixteen matched four-arm rounds per cell, 384 primary observations and 24 excluded warmups; balanced arm positions, fixed ascending condition order. No primary exclusions. Four arms: Blood, C++ FTLC, C++ GCC, C++ Clang.

## Whole-process elapsed medians (ms; lower is better)

| Committed records / tail | Blood | FTLC | GCC | Clang | Paired FTLC/Blood median | Range | Blood / FTLC pair wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| 64 complete | 0.219 | 0.151 | 0.475 | 0.477 | 0.693 | 0.520–0.913 | 0 / 16 |
| 64 torn | 0.221 | 0.148 | 0.479 | 0.475 | 0.682 | 0.612–1.083 | 1 / 15 |
| 4,096 complete | 0.353 | 0.736 | 1.038 | 0.669 | 2.077 | 1.512–2.371 | 16 / 0 |
| 4,096 torn | 0.352 | 0.746 | 1.046 | 0.665 | 2.103 | 1.908–2.215 | 16 / 0 |
| 65,535 complete | 2.202 | 9.280 | 8.924 | 3.106 | 4.236 | 3.926–4.337 | 16 / 0 |
| 65,535 torn | 2.210 | 9.403 | 9.018 | 3.216 | 4.237 | 3.766–4.414 | 16 / 0 |

A paired ratio divides FTLC's elapsed time by Blood's elapsed time within each matched round; the summary is the median of those 16 ratios, not the quotient of the two group medians. Values above one favor Blood; there were no ties. At the largest complete condition, Blood won all 16 matched comparisons against FTLC. The table is descriptive; other C++ compiler comparisons, exact precision, ranges, CPU time and inherited peak RSS are provided separately in the observation data.

## Data and reproducibility scope

This installment releases historical observations and the frozen schedule, with a SHA-256 file manifest. The data includes 408 observation rows (384 primary, 24 warmups), 252 separate untimed qualification rows, 24 cell summaries and 36 paired summaries. Source and fixture-generation materials are retained separately; they are not included in this data-only installment. Analysis is reproducible from these rows, but this is not a self-contained executable reproduction package.

## Limits and next work

This is checksum validation and recovery processing, not a filesystem durability experiment. There are no actual append/fsync/rename/crash/power-loss tests; CRC is not cryptographic authentication. The incomplete-tail policy does not distinguish all garbage from a genuinely torn write. The measured arms may differ in language runtime and I/O implementation despite matching the tested contract. No physical energy measurements, application-only RSS, isolated CPU causation, end-to-end service savings or universal winner are claimed. CPU time and RSS are per fresh-process observer receipts; RSS includes inherited process effects. Independent evidence review is not independent external replication. A future separate experiment can test physical storage and OS fault behavior. We welcome replication and negative results.

Earlier series: https://ironlane-systems.pages.dev/reports/ftlc-vs-blood

Earlier reproduction: https://github.com/Beterbeterpumpkineater/ironlane-research/tree/main/datasets/ftlc-vs-blood/reproduction-v1

Support continued open testing: https://github.com/sponsors/Beterbeterpumpkineater
