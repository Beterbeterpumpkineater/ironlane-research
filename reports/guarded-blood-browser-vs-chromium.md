# A guarded Blood Browser route was 5.38× faster in a narrow navigation test

In 20 matched warm trials of a synthetic loopback workflow (16 serial navigations per sweep), the guarded Blood Browser route returned the same checked results and finished faster than Chromium in every pair. The median paired elapsed-time ratio was 5.38× in favor of the guarded route (64.15 ms versus 341.91 ms route medians). This is a narrowly scoped workflow comparison, not a general browser benchmark.

## What we tested

The question was whether a guarded route built around Blood Browser could complete one known navigation workload faster than Chromium while preserving the expected output and refusing or falling back on cases it could not safely handle.

Both routes exercised the same literal, synthetic test workload on a loopback service. The service and inputs were controlled; the experiment did not exercise arbitrary public websites. Tests were warm, serial and local. Each sweep consisted of 16 navigations. Both candidates shared a single-CPU affinity and a 1 GiB capped child resource scope on one workstation; a separate controller was capped at 256 MiB. This was not an unrestricted or whole-machine browser performance comparison.

We ran 20 matched pairs, for 40 timed sweeps and 640 timed navigation operations total. In ten pairs the guarded Blood route ran first; in the other ten Chromium ran first. The unit of comparison is the paired sweep, so there are 20 pairs, not 640 independent paired trials.

The measured Blood route includes its guard. We compared complete sweep elapsed times rather than excluding that overhead.

## Correctness before speed

Forty-seven result rows matched the expected evidence: 40 timed sweeps and seven separate functional probes. Both routes used the same literal test oracle for the primary workload.

The seven probes tested behavior outside the routine success path:

| Functional probe | Verified behavior |
|---|---|
| Unsupported jobs endpoint | Exact fallback, one request |
| Deliberately corrupted list acquisition result | Exact fallback, two requests |
| Deliberately corrupted filter acquisition result | Exact fallback, two requests |
| Four refusal probes | All four refused, with zero requests |

The acquisition-result corruptions were introduced after candidate acquisition, not as network-wire errors. The functional probes are separate from timed navigation sweeps. The verified result is correctness for this test contract, not general website compatibility or proof of browser security.

## Results

Elapsed times below are milliseconds per complete 16-navigation sweep. The ratio is Chromium elapsed time divided by guarded Blood route elapsed time.

| Measurement | Median | Observed range | Interquartile range |
|---|---:|---:|---:|
| Guarded Blood route, including guard | 64.153706 ms | 60.571593–66.325567 ms | 61.929757–65.897045 ms |
| Chromium reference | 341.912125 ms | 312.404850–382.120111 ms | 333.624005–356.600855 ms |
| Within-pair elapsed reduction | 275.936472 ms | 247.630287–320.428346 ms | Not reported |
| Within-pair elapsed ratio | 5.377678× | 4.810985–6.194021× | 5.167483–5.621608× |

The guarded route finished faster in all 20 pairs. The median of the 20 individual elapsed ratios was 5.377678×. Dividing the two route medians instead gives 5.329577×; that is a different statistic.

The paired ratio was descriptively 5.528960× in the order stratum where Blood ran first and 5.160455× in the reverse order. The direction of the result was consistent across the two order strata, but those figures do not establish the cause of the difference between orders.

The earlier single-pair canary is not pooled with the results shown here.

## What this means

The finding makes the guarded Blood Browser route worth further qualification for this particular class of controlled navigation workload. It does not establish that Blood Browser is a general replacement for Chromium. The test does not measure browser startup, cold caches, live network latency, arbitrary sites, rendering quality, interactive desktop behavior, GPU work or parallel browsing.

The test completed without a reported guard or resource-limit fault. Resource measurements were at whole-scope level and sampled processes; they do not provide a reliable per-browser CPU or peak-memory comparison. No energy or production cost savings are claimed.

For an unfamiliar site or workload, retain the incumbent until compatibility, expected outputs and fallback behavior are established. A faster local test is not enough to justify a production migration.

## Evidence and reproducibility

This is a report of independently checked observations from one bounded experiment. Exact measured browser versions, OS and hardware configuration are not reported here; no version or platform is inferred from upstream release metadata. [Blood Browser upstream source](https://github.com/context-dot-dev/blood-browser/tree/e10f75252b1e7b4317a4c102a86fdd6ffe5cbeb2) and its [MIT license](https://github.com/context-dot-dev/blood-browser/blob/e10f75252b1e7b4317a4c102a86fdd6ffe5cbeb2/LICENSE) are provided for background; [third-party notices](https://github.com/context-dot-dev/blood-browser/blob/e10f75252b1e7b4317a4c102a86fdd6ffe5cbeb2/THIRD-PARTY.md) and the [Chromium license](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/LICENSE) provide project licensing references. These links do not establish the exact versions used in the timing run. The raw timing dataset, fixture implementation and execution harness are not distributed with this article. A separately cleared replication package and independent clean replay would be needed to support a stronger public reproducibility claim. We have not established independent second-host replication.

The immediate finding is narrower and useful on its own: across these 20 matched warm serial loopback sweeps, the guarded route preserved the checked results and substantially reduced measured elapsed time. That is the scope of the reported advantage.
