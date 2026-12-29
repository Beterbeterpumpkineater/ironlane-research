# 32 × 32 RGBA compositing on one Ohio CloudShell host

Ironlane Systems · 29 December 2026 · Exploratory end-to-end comparison

**FTLC-built C++ took less time in all 24 pairs.** Its median elapsed time was 32.1% lower than Blood’s. All 48 timed outputs matched the reference byte for byte.

| Program | Median | Range | Exact outputs |
|---|---:|---:|---:|
| C++ built with FTLC 0.4.24 | 537 µs | 516–777 µs | 24/24 |
| Blood 0.0.22 | 791 µs | 775–999 µs | 24/24 |

The ratio of medians was 791 / 537 = **1.473×** (Blood / FTLC). The reduction relative to Blood was 100 × (1 − 537 / 791) = **32.1%**.

[Download the Ohio CSV](Ironlane_Ohio_RGBA_32x32_2026-12-29.csv) for all 24 pairs in sequence, with launch order, elapsed microseconds and each program’s byte-match result.

## What the clock measured

Each fresh process read the same 8,204-byte [G1 size S input](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/G1/expected/MANIFEST.json) from standard input, composited two RGBA images using source-over and wrote 4,096 bytes to a separate file. After one untimed check per program, we ran **FTLC → Blood → Blood → FTLC** 12 times. Each block gave two adjacent pairs in opposite orders.

Bash 5.2 recorded `EPOCHREALTIME` before the first launch and after each successful exit. We subtracted consecutive readings in seconds and multiplied by 1,000,000. These intervals include process startup, redirection, file I/O and shell overhead.

AWS CloudShell in Ohio reported Amazon Linux 2023, an x86-64 Xeon Platinum 8275CL and 3,888,772 KiB of visible memory. We pinned the shell and its children to CPU 0 of two available logical CPUs. The wall clock was adjustable. Load, scheduling and cache state were uncontrolled. Per-program memory use, energy and any billing or credit changes remain unknown.

## How the result compares with earlier G1 measurements

On the [original workstation](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/G1/historical/runtime-rows.jsonl), FTLC led all 15 matched rounds at 1,024 pixels. It ran before Blood eight times and after it seven times. Medians were 264 µs for FTLC and 333 µs for Blood, with a median absolute gap of 67.3 µs within rounds. At 524,288 pixels, FTLC led 6 of 15 rounds. Its median was 3.853 ms versus 3.733 ms for Blood.

The small input and expected output matched their historical hashes. The [original timer](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/G1/harness/timing.py) used a monotonic clock, a pre-opened input and output pipes in a four-program schedule. Ohio confirmed the direction on one small input under different conditions. It did not replicate the preregistered G1 protocol or test D1. These timings cannot isolate compositing speed or establish a general winner.

## Builds and checksums

Both programs used the [published G1 sources](https://github.com/Beterbeterpumpkineater/ironlane-research/tree/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/G1) and [build settings](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/REPLAY-GUIDE.md). FTLC used `-j 1 -O3 -march=haswell -std=c++23`. Blood targeted Haswell with `--opt 3 --lto off`, one job and one thread. The Ohio Blood build used temporary Amazon Linux tools including Clang/LLVM 22.1.8, GNU ld 2.41, GCC 14.2.1 startup objects and glibc 2.34.

The FTLC executable matched its [published SHA-256](https://github.com/Beterbeterpumpkineater/ironlane-research/blob/aae0991cfe7ba3bb7632cc39c6a5644bd4f14937/datasets/ftlc-vs-blood/reproduction-v1/package/G1/expected/APPS.sha256). The Blood executable differed. The timestamp digest covers the 49 original readings, one per line with a final line feed. The CSV has its own digest.

```text
Ohio CSV       5983a335b4e9f10a56ff59958cbb6a08f629f025adc8e7ca1c700e46661322ef
49 timestamps  394f7cf7d1b1619cdce6ebe2b84d92abb8499beeb854bdee266efc5dc84fdd3e
Public ZIP v1  96bdebddca277167f274c31b212d9278de7b9c702e4c76583b14c36854e8e80b
S input        d68e1af14f9beb4581d2465a6dcd91451c87f76061a6e90d4cf721ecb1fbe005
S output       db3f5e87a16dc3dab874cb2e270635db3d819fc1881a2b0f6b0340a3be629164
Ohio FTLC app  1ee0972bc73e759b882274df647ec1961ddd49dcaf3b9dbf3a9c724a1a33743d
Ohio Blood app 77f9ae39aae586bd1150af9383e9bc464485b34b29fb7944cff403cb328231e1
Prior Blood    080a864c9d2fa3834b7eeae9a0b23c50e83400cb1db75f5ab98be8602874a285
```

AI assistance was used to check the recorded timings and prepare this report and CSV.
