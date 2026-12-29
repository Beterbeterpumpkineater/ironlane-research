# K1: same binary, different system, different winner

Report and generated synthetic measurement data: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Attribution: Ironlane Systems / Peter Fotis. Source code, executable binaries and fixture payloads are not licensed or released in this installment.

Four exact executable byte identities, six synthetic timed fixtures, timing observer and schedule match across two systems. The comparison is between complete execution environments, not isolated CPU architectures.

Each host has 360 primary observations (6 cells ×4 arms ×15 rounds), 24 warmups not timed or credited, and 152 prior qualification observations excluded from timing. N5030: Blood 89/90 matched Blood–FTLC pairs, fastest median all six cells; Ryzen: FTLC 82/90, fastest median all six. No cross-host pooling.

## Wall-time medians (milliseconds, exact ns in CELL-STATS.tsv)

| Host | Cell | Blood | FTLC | GCC | Clang |
|---|---|---:|---:|---:|---:|
| N5030 | C256-hot | 1.333012 | 1.710594 | 2.927705 | 2.699114 |
| N5030 | C256-spread | 1.591698 | 1.947672 | 3.009969 | 2.834280 |
| N5030 | C4096-hot | 2.700608 | 3.090302 | 5.366811 | 4.512484 |
| N5030 | C4096-spread | 3.078185 | 3.426424 | 5.789463 | 4.741598 |
| N5030 | C32768-hot | 9.375262 | 10.847166 | 17.240742 | 13.207417 |
| N5030 | C32768-spread | 10.814440 | 11.869255 | 19.531208 | 14.435465 |
| Ryzen | C256-hot | 0.332355 | 0.271520 | 0.651836 | 0.617981 |
| Ryzen | C256-spread | 0.409680 | 0.386576 | 0.762092 | 0.702030 |
| Ryzen | C4096-hot | 0.657175 | 0.554933 | 1.301146 | 1.036919 |
| Ryzen | C4096-spread | 0.857842 | 0.755972 | 1.599838 | 1.234831 |
| Ryzen | C32768-hot | 2.623341 | 2.331543 | 4.904769 | 3.151544 |
| Ryzen | C32768-spread | 3.341861 | 2.930338 | 6.071803 | 3.709713 |

## Paired ratios

Ratio is FTLC wall ns divided by Blood wall ns within the same system, cell and round. Above 1 favors Blood; below 1 favors FTLC. Exact rational values and all 15 per-cell observations are included; displayed decimals rounded.

| Host | Cell | Median FTLC/Blood | Blood wins | FTLC wins | Ties |
|---|---|---:|---:|---:|---:|
| N5030 | C256-hot | 1.282520663 | 15 | 0 | 0 |
| N5030 | C256-spread | 1.227035571 | 15 | 0 | 0 |
| N5030 | C4096-hot | 1.134748644 | 15 | 0 | 0 |
| N5030 | C4096-spread | 1.120626427 | 14 | 1 | 0 |
| N5030 | C32768-hot | 1.152288688 | 15 | 0 | 0 |
| N5030 | C32768-spread | 1.089498634 | 15 | 0 | 0 |
| Ryzen | C256-hot | 0.810542617 | 0 | 15 | 0 |
| Ryzen | C256-spread | 0.937474390 | 3 | 12 | 0 |
| Ryzen | C4096-hot | 0.850645693 | 1 | 14 | 0 |
| Ryzen | C4096-spread | 0.883002512 | 2 | 13 | 0 |
| Ryzen | C32768-hot | 0.913436754 | 0 | 15 | 0 |
| Ryzen | C32768-spread | 0.882240081 | 2 | 13 | 0 |

## Boundaries and evidence

- Whole-process fresh posix_spawn to exact wait4 includes launcher, loader, parser, data operations, serialization and I/O. Setup and validation excluded. Warm-file intent, not a cold-cache experiment. Wait4 peak RSS is process-collection scope, not application-only memory. No energy data.
- Systems differ in CPU, cache, SMT, kernel, frequency policy and 36 of 85 runtime-provider identities. No isolated CPU causation or language-wide ranking.
- Original raw rows contain output hashes, sizes and exit status (full-output equality checked by original observer), not complete per-run stdout. Exact raw rows retained after typed disclosure scan; original fixture payload and private host/process records intentionally excluded. No executable replay or source licensing claim.
- Recalculation: group primary rows by host/cell/arm; n=15 integer wall times, median sorted index 7, nearest-rank p95=max. Pair FTLC and Blood by same host/cell/round; ratio exact rational FTLC/Blood; sorted index 7 is median. All 48 median/summary rows and 12 paired distributions independently agree with original archived summaries. No significance claim.

SHA-256 provenance and licensing status are in PROVENANCE.json. Data-only release, not a source reproduction bundle or a new benchmark run.
