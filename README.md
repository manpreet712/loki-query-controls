# Loki 3.7.11 • What did queries add to push latency?

Independent single-host experiment for [Grafana Loki #27308](https://github.com/grafana/loki/issues/27308), 29 December 2026. Manpreet Singh Sachdeva. Based on [ZipZipa's benchmark](https://github.com/ZipZipa/loki-ha-bench/tree/6cff1f079b8ceb37c78d6c7b99c8feb9959d794c/multi-host). ChatGPT/Codex assisted with design adaptation, execution, analysis and writing.

**Push p99 increased in all 11 successful query runs compared with their own matched controls.** One additional distributed recent-query run failed. Both queriers were OOM-killed. This small experiment cannot rank architectures or establish a migration threshold.

## Results

Medians across successful runs. Push timings in ms. Peak RSS in decimal MB, summed across Loki processes. Delta is the median of each seed's push p99 minus its own no-query control. Each run contributed 292 pushes in the 120 s window.

| Mode | Workload | Passed / attempted | Push p95 | Push p99 | Paired p99 delta | Peak RSS |
|---|---|---:|---:|---:|---:|---:|
| Monolithic ×3 | None | 3/3 | 67.2 | 92.5 | — | 1727 |
| Monolithic ×3 | Historical | 3/3 | 125.6 | 163.5 | +71.0 | 2205 |
| Monolithic ×3 | Recent | 3/3 | 217.6 | 325.1 | +242.8 | 2282 |
| Distributed | None | 3/3 | 52.4 | 72.4 | — | 2585 |
| Distributed | Historical | 3/3 | 82.0 | 113.0 | +29.6 | 2920 |
| Distributed | Recent | 2/3 | 119.15 | 205.55 | +137.55 | 3175 |

**Failure retained.** [UR15-d3-4](data/matched-d3-4.json) had push p99 757.0 ms versus 92.4 ms for its control. Both 300 MiB queriers were recorded as OOM-killed before read-back. One query returned 200 and 29 had no HTTP status (generator code 0). The records do not establish the individual cause of every request failure. All three cases completed collection, then the original job failed its strict assertion. Five of six jobs passed. The failed run remains in the data and is excluded from the successful-run medians. Successful recent d3 pairs were +122.1 and +153.0 ms. The missing third success limits comparison.

Across all 18 runs, 8,408 measured push attempts returned HTTP 204 and all 23,682,200 measured line IDs were found during subsequent verification, with zero read errors. Verification followed the upstream memory increase and restart procedure for query-serving containers. This does not demonstrate uninterrupted query availability or verify the historical preload contents.

## Reproduce and check

Read the [protocol and limitations](PROTOCOL.md). Each seed and topology used one private GitHub-hosted runner for all three conditions with fresh local Moto storage each time. Deployment components shared CPU with storage and load generation. These results cannot be subtracted from the original multi-host timings. The same nominal settings do not guarantee identical realized loads.

Run `python3 audit.py` from this directory with assertions enabled. This post-run analysis checks the recorded failure explicitly and prints per-run values, including the failed case. The [original workflow](reproduction/matched-loki.yml) retains its failure criteria.

[Data](data/) contain synthetic per-request records (t in epoch seconds, ms latency, code), preload and measurement counters, and collected summaries. Non-finite summary values are null. Host diagnostics, environment files and Prometheus archives are omitted. Latencies can be recomputed from requests. RSS is supplied as a sampled aggregate. UP = no queries, UH15 = historical and UR15 = recent, both at 15 queries/minute. No production logs or employer information are included.
