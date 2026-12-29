# Three small components, three implementations: a controlled Linux workstation efficiency study

**29 December 2026 UTC · Controlled synthetic replay · Same-host study; not externally replicated.**  
Ironlane Research · controlled synthetic replay · Python incumbent, native Blood, C++ compiled with FTLC.

## Executive summary

We isolated three existing workstation components and compared their incumbent Python behavior with independently written Blood and C++/FTLC alternatives. The purpose was to see where native processes provide measurable benefit without changing observed semantics. All three passed their scoped synthetic correctness gates: 81 Steam detector observations, 126 report-links HTTP responses and 51 orphan-planner semantic observations (one retrospective digest-only acceptance; see below). The speedups are real within those tests, not proven savings for the live workstation. Neither native implementation universally wins: FTLC has the lower matched median wall time for the smallest orphan-planner fixture; Blood has the lower median on its medium and large fixtures. The report server showed the clearest short-idle process-memory contrast.

## Hardware, design and provenance

One workstation: AMD Ryzen 5 9600X, 6 cores/12 threads, 1 socket, CachyOS Linux x86-64, kernel 7.4.0-2-cachyos, 31,934,572 KiB visible RAM (≈30.46 GiB; recorded Steam host provenance); candidate pinned to logical CPU0, guard/monitor pinned to logical CPU8, single active candidate, no GPU or swap, bounded private scratch, specific toolchain and fixture hashes, exclusive resource admission. Python 3.14.10; Blood 0.0.22; FTLC 0.4.24 (C++23). Exact compiler distribution pins for Blood and FTLC: 00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88 and 7244508f1d3121e284c6c90a952976ba20c1e3168bf7337dc977af154bb9aa7c. Native builds target Haswell where specified, optimized (-O3 / opt3), no LTO on Blood; source and binary provenance retained. LLVM/link/runtime, current host deps, language-specific implementation differences and Python interpreter startup mean these are **workload/implementation** comparisons, not causal language-only or compiler-only results. No cross-host pooling; measurement boundaries differ by component, so do not combine speedup ratios.

All timings are raw observed wall intervals. Tables give median [min–max] in milliseconds unless otherwise indicated. Paired ratios use the median of each matched round's numerator / denominator, not the ratio of pooled medians; n is matched repeated rounds, not independent machines. No significance inference; ranges and every recorded row retained. No extrapolation to time/day, energy or hardware savings.

## 1. Synthetic Steam launch detector

Exact extracted original Python predicates/selection logic replayed against 27 synthetic process-table fixtures. Blood and C++ implementations consume the same data and emit exact status/stdout/stderr. 81/81 untimed observations, 25 success + 2 expected error cases per arm. No real process table, game launch, signal, pause/resume or timer execution. 15 matched rounds/size, each arm occurs five times in every order position; total 135 primary, 9 excluded warmups, 15 separate true launch controls (5/size); all 159 exact, none dropped or retried. Fresh process wall includes spawn/setup, loader, pipe and wait4, excludes persistent collector setup and pre/post fixture hash. Launch controls near small native runtimes, medians 0.616/0.595/0.623 ms for small/typical/large, reported separately and not subtracted. Guarded-child maximum RSS includes pre-exec Python; not application-only RSS.

**Wall time per replay (ms)**

| Fixture | Python incumbent | Blood | C++/FTLC | n/arm |
|---|---:|---:|---:|---:|
| scale-small | 13.648 [13.249–18.131] | 0.765 [0.674–1.321] | 0.700 [0.581–1.179] | 15 |
| scale-typical | 14.493 [13.793–15.440] | 0.889 [0.768–1.242] | 0.904 [0.654–1.034] | 15 |
| scale-large | 22.705 [21.906–28.327] | 2.000 [1.793–2.407] | 2.083 [1.672–2.948] | 15 |

Scale: small 65 records; typical 1,002; large 10,002.

| Fixture | Numerator / denominator | Median paired ratio [min–max] | n |
|---|---|---:|---:|
| scale-small | Python / Blood | 17.829 [12.557–19.659] | 15 |
| scale-small | Python / FTLC | 19.077 [11.691–23.816] | 15 |
| scale-small | FTLC / Blood | 0.955 [0.577–1.163] | 15 |
| scale-typical | Python / Blood | 16.462 [11.612–18.594] | 15 |
| scale-typical | Python / FTLC | 15.960 [14.068–21.845] | 15 |
| scale-typical | FTLC / Blood | 0.857 [0.728–1.163] | 15 |
| scale-large | Python / Blood | 11.237 [10.461–12.983] | 15 |
| scale-large | Python / FTLC | 10.949 [7.701–13.637] | 15 |
| scale-large | FTLC / Blood | 1.042 [0.866–1.624] | 15 |

Both native arms beat the incumbent across every paired size round. Native-v-native paired ranges cross 1 at every size, so no decisive general winner. The same exact function behavior is not proof of actual live Gaming Time service or race safety.

## 2. Synthetic report-links HTTP service

The exact 38-line Python static report-links handler was copied byte-for-byte, compared with Blood and C++/FTLC policy implementations and a common narrow POSIX transport/file I/O ABI. Two native candidates compiled, then separately passed 34 normal/negative responses plus 8 concurrent responses while one incomplete peer existed, for each arm (102 normal + 24 burst = **126/126**). Response status/reason, header order/values, body length/hash and fixture bytes exact; dynamic Date format validated and actual Server identity checked independently. This exercises HTML/ZIP GET/HEAD, host allowlist, missing/traversal/symlink/nonregular refusal, conditional 304, unsupported methods and other declared fixtures—not full HTTP production parity.

Private network namespace, same loopback only, synthetic RO fixtures, no access to live port/private reports. Six matched rounds including every permutation of 3 arms once; 18 fresh server lifecycles, 120 sequential GET/HEAD HTML/ZIP requests each (30 per case), 2,160 measured requests plus 18 startup responses, all exact. Startup includes readiness polling and first completed response, not bare executable load. Batch includes client/harness work; per-request wall connect→send→read EOF→close. No dedicated warmup rounds besides startup, no cold-cache claim. Idle PSS/RSS = per-run median of three observations spaced 0.2 s apart after first response, then median across six rounds. This is only short-idle process memory, not whole daemon/system RAM. CPU tick resolution 10 ms; 0 native observed ticks means below granularity, not zero CPU or an infinite ratio. Process-only batch CPU was Python 1–3 ticks per run; native 0. Both implementations emit logs, but Python access/error logging was 7,986 B per lifecycle vs each native 2,057 B, genuine architecture/logging confound. Native peer/parser bounds differ; no security certificate, no live deployment.

**Per-arm metrics: 6 matched lifecycles each (median [min–max])**

| Metric | Python | Blood | FTLC |
|---|---:|---:|---:|
| Startup first response (ms) | 27.093 [27.064–27.389] | 0.643 [0.527–1.166] | 0.608 [0.546–0.702] |
| Short idle PSS (KiB) | 10553.500 [10530.000–10590.000] | 388.000 [384.000–392.000] | 4286.000 [4280.000–4288.000] |
| Short idle RSS (KiB) | 20024.000 [19860.000–20092.000] | 2172.000 [2168.000–2176.000] | 4298.000 [4292.000–4300.000] |
| 120-request batch (ms) | 31.459 [30.500–33.680] | 5.099 [4.799–6.268] | 5.112 [4.743–5.377] |
| Per-run median request (ms) | 0.216 [0.209–0.223] | 0.025 [0.025–0.030] | 0.025 [0.024–0.029] |

**Matched ratios** (n=6; numerator/denominator)

| Metric | Python/Blood | Python/FTLC | FTLC/Blood |
|---|---:|---:|---:|
| Startup first response (ms) | 42.196 [23.233–51.386] | 44.531 [38.636–49.584] | 0.963 [0.469–1.141] |
| Short idle PSS (KiB) | 27.189 [26.862–27.477] | 2.463 [2.456–2.470] | 11.046 [10.918–11.146] |
| Short idle RSS (KiB) | 9.219 [9.127–9.250] | 4.661 [4.627–4.673] | 1.980 [1.972–1.982] |
| 120-request batch (ms) | 6.283 [4.866–6.767] | 6.286 [5.888–6.644] | 1.020 [0.757–1.111] |
| Per-run median request (ms) | 8.582 [6.983–8.954] | 8.406 [7.579–9.146] | 1.007 [0.811–1.137] |

The 27.19× / 2.46× short-idle PSS ratios compare process memory only. Both alternatives complete the 120-request batch around 6.3× faster by paired ratio; their own paired range crosses 1. FTLC has slightly lower startup median in this cohort, Blood materially lower observed process PSS. The difference does not establish language-only causation or whole-service savings.

## 3. Synthetic orphan-process snapshot planner

Pure original Python classification logic, adapted only to normalized invented snapshots, compared with separately implemented Blood and C++/FTLC planners. Synthetic IDs only; 17 fixed inputs ×3 = 51 accepted semantic observations. **15 initially accepted + 35 additional freshly accepted observations and one retrospective digest-only acceptance**: initial run stopped on an incorrect expected golden; 15 accepted rows retained, original HOLD retained unchanged, independently derived corrected eligible subset by manual examination of exact predicate and enumeration of 16 candidate subsets, matched original actual 54-byte stdout digest/exit0/empty stderr (raw stdout bytes not retained). No rerun of that row; 35 remaining rows freshly passed. The frozen corrected corpus then gated the timing cohort. Not 51 fresh byte-retained executions.

No real process scan, actual PID/command/profile paths, cleanup, file deletion, signalling, Chrome or live service actions. Missing parents/cycles and raw substring/prefix quirks are inherited semantics, not safe-termination proof; normalization, filesystem/real proc ingestion and live races not tested. 16/256/2048 synthetic rows, 15 position-balanced matched triples per fixture, 135 primary and 9 excluded warmups; 45 triples. Wall from direct posix_spawn to wait4, includes interpreter/native startup, input/decode, planner/output/exit and excludes preparation before spawn, outer namespace/controller setup and validation. CPU user+system is process-level only. wait4 maxRSS inherited observer floor (median 18,824 KiB all arms), not app RSS evidence; no memory comparison or total RSS claim. Original live service already runs Python once and separate subprocess could add integration overhead. 

**Wall time per synthetic planner process (ms)**

| Fixture | Python incumbent | Blood | C++/FTLC | n/arm |
|---|---:|---:|---:|---:|
| S | 9.264 [8.989–10.681] | 0.277 [0.237–0.439] | 0.183 [0.155–0.514] | 15 |
| M | 10.941 [10.149–14.689] | 0.401 [0.349–0.787] | 0.596 [0.343–0.741] | 15 |
| L | 18.939 [18.706–29.135] | 1.160 [1.105–1.635] | 1.761 [1.687–3.026] | 15 |

| Fixture | Numerator / denominator | Median paired ratio [min–max] | n |
|---|---|---:|---:|
| S | incumbent / Blood | 33.090 [22.580–38.210] | 15 |
| S | incumbent / FTLC | 52.151 [19.252–58.353] | 15 |
| S | Blood / FTLC | 1.511 [0.760–1.761] | 15 |
| M | incumbent / Blood | 26.177 [15.072–33.573] | 15 |
| M | incumbent / FTLC | 20.441 [16.063–29.811] | 15 |
| M | Blood / FTLC | 0.849 [0.673–1.188] | 15 |
| L | incumbent / Blood | 16.576 [11.781–20.070] | 15 |
| L | incumbent / FTLC | 10.725 [9.247–11.577] | 15 |
| L | Blood / FTLC | 0.647 [0.480–0.834] | 15 |

**Observed process CPU time (ms), same 15 matched rounds/arm**

| Fixture | Python incumbent | Blood | C++/FTLC | n/arm |
|---|---:|---:|---:|---:|
| S | 9.160 [8.885–10.467] | 0.218 [0.188–0.348] | 0.137 [0.110–0.448] | 15 |
| M | 10.734 [10.029–14.466] | 0.344 [0.300–0.671] | 0.535 [0.297–0.656] | 15 |
| L | 18.775 [18.546–28.750] | 1.092 [1.050–1.513] | 1.687 [1.623–2.912] | 15 |

FTLC wins the smallest fixture by matched median (Blood/FTLC 1.511×, range 0.760–1.761; not every round); Blood wins medium and large by median, with large Blood/FTLC paired range entirely below 1. Both beat incumbent in this synthetic stratum.

## Decisions and limitations

- Keep all three incumbent services installed and unchanged. Native alternatives are isolated research candidates; real integration, service-level correctness, security/race/failure handling and sustained workload/resource measurements are separate gates.
- Do not add ratios across different workloads; no whole-service, total workstation RAM, time/day, energy, cost or adoption claim. Measurements are from this host and workload, not general language rankings. No statistical significance inference.
- Reproducibility: the accompanying dataset provides per-observation timing/correctness records, synthetic fixtures, corrected expected output and data dictionary. Operational controls, local identifiers, compiler distributions and uncleared source are not distributed. Full executable reproduction will be separately scoped.

Next work: measure integration and end-to-end real workload under a separately authorized safe protocol, and continue comprehensive Blood/FTLC benchmarking including negative results. Support does not control conclusions.

Report, generated synthetic data and derived observations: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), attribute Ironlane Systems.
