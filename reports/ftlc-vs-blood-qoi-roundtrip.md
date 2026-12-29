# Lossless QOI: why pixel patterns change the winner

*Ironlane independent FTLC vs Blood research, follow-up G2.*

FTLC had the lowest median elapsed time in five of six synthetic CPU lossless QOI roundtrip conditions. Blood had the lowest median in the 384×384 coherent-image condition, while FTLC led the corresponding scattered-image condition. These results describe four tested implementations and toolchains, not a general image codec, GPU, or language ranking.

## Method

The test implements the public [QOI v1.0 specification](https://qoiformat.org/qoi-specification.pdf) (CC0 specification, no reference source copied) using fresh independent Blood and C++ implementations, plus a distinct Python reference oracle. One immutable stdin request uses synthetic RGBA input. Encode (E) emits canonical QOI bytes; strict decode (D) emits canonical RGBA bytes; roundtrip (R) encodes, decodes, checks full byte-for-byte RGBA equality internally, then emits the encoded QOI. Qualification covers E/D/R, valid and malformed inputs; all timed observations use R only. Bounds, header/pixel counts, run overshoot and end marker are checked. This is an experimental RGBA envelope, not a general image-file importer. Malformed semantic inputs refuse without successful output; OS read/write faults require separate qualification. Patterns are coherent (runs, modular ramps, alpha changes) and scatter (deterministic pseudorandom RGBA with some index reuse), at dimensions 32×32, 128×128 and 384×384. Not a photo corpus or independent vendor benchmark reproduction.

Host: AMD Ryzen 5 9600X Linux workstation, 6 cores/12 threads, 30.46 GiB visible RAM, x86-64, CachyOS kernel 7.4.0-2-cachyos, SMT active, one guarded logical CPU, performance governor. Toolchains: Blood 0.0.22 optimized level 3, Haswell target, LTO off; FTLC 0.4.24, GCC 16.2.1, Clang 23.1.7, C++23 -O3 -march=haswell (FTLC build one job). All three C++ arms use identical source; Blood independently implements the same tested contract. Whole fresh-process timing uses posix_spawn through exact wait4, including launch, loader, input, encode, strict decode, full internal equality and compressed temporary-file output; excludes pre-run setup/hash and post-output verification. Repeated warm files, not controlled cold cache; no launch subtraction.

Each arm passed 59 untimed fixtures (35 valid, 24 expected refusals), totaling 236 independently reviewed correctness observations. Every timed observation also checked exact expected output and exit. Six cells × 15 matched four-arm rounds = 360 primary observations, plus 24 separate excluded warmups. Frozen order, arm positions 3/4 and pair orientation 7/8 balanced as closely as possible within 15 rounds. No primary exclusions.

## Whole-process median elapsed time, milliseconds (lower is better)

| Dimensions / pattern | Blood | FTLC | GCC | Clang | Median paired FTLC/Blood | Range | Blood / FTLC pair wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| 32² coherent | .220 | .147 | .478 | .485 | .658 | .445–.973 | 0/15 |
| 32² scatter | .223 | .149 | .488 | .491 | .667 | .547–.953 | 0/15 |
| 128² coherent | .313 | .262 | .601 | .601 | .838 | .785–.942 | 0/15 |
| 128² scatter | .366 | .288 | .630 | .646 | .785 | .576–1.251 | 2/13 |
| 384² coherent | 1.071 | 1.136 | 1.547 | 1.564 | 1.057 | .982–1.197 | 14/1 |
| 384² scatter | 1.555 | 1.432 | 1.924 | 2.131 | .949 | .848–1.044 | 2/13 |

Exact full-precision medians, ranges and all toolchain pair summaries are included in the data. A paired ratio is FTLC elapsed time divided by Blood elapsed time within each matched round; the summary is the median of those ratios, not the quotient of separate group medians. Above one favors Blood. Pair wins sum to 15; no ties. The 384² coherent and scatter ranges both cross one, so these observations are descriptive, not significance or generalized causal claims.

## Limitations

This measures full CPU QOI roundtrip execution under a synthetic contract, including internal equality and output, not isolated encode/decode throughput, GPU rendering, an image/video renderer, image quality preference, cross-codec compression superiority, real editor performance, energy or filesystem durability. No application-only RSS claim (wait4 peak includes inherited process effects). Code generation, runtime and I/O differ despite matched semantics. No universal language ranking, CPU-only causal attribution or end-to-end service gains. Independent review is not external replication. We welcome replication and negative results.

Earlier series: https://ironlane-systems.pages.dev/reports/ftlc-vs-blood

Earlier reproduction: https://github.com/Beterbeterpumpkineater/ironlane-research/tree/main/datasets/ftlc-vs-blood/reproduction-v1

Support future open testing: https://github.com/sponsors/Beterbeterpumpkineater

This installment is data-only; source and fixture payloads are not released with it.

Report and generated synthetic measurement data: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Attribution: Ironlane Systems / Peter Fotis. Source code, executable binaries and fixture payloads are not licensed or released in this installment.
