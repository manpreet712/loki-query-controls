# Matched Loki query controls

Independent synthetic experiment for [grafana/loki#27308](https://github.com/grafana/loki/issues/27308) by Manpreet Singh Sachdeva. No employer systems or production data were used. AI assistance (OpenAI ChatGPT/Codex) was used for the workflow adaptation, execution, analysis and writing.

## Question

How does push latency change when historical or recent queries run during catch-up, compared with an equally preloaded, restarted, query-free control on the same runner?

This adapts [ZipZipa's multi-host benchmark](https://github.com/ZipZipa/loki-ha-bench/tree/6cff1f079b8ceb37c78d6c7b99c8feb9959d794c/multi-host). Credit to ZipZipa for the design, generator, collection and verification tools, and suggestion of the matched controls. The workflow downloads the upstream files at that revision.

## Design

Each of six private Ubuntu 24.04 GitHub-hosted jobs runs a single topology and seed, sequentially testing all three conditions. Each condition starts a fresh Moto 5.1.17 S3 server on loopback and new Loki 3.7.11 containers. The generator, storage and Loki share one runner. m3 runs three monolithic replicas. d3 runs three ingesters, two distributors, two queriers, a frontend, scheduler and compactor. Replication factor is three. No Kafka. The two topologies use separate runners. Each seed rotates order to distribute first, middle and last positions.

| Seed | First | Second | Third |
|---|---|---|---|
| 2 | UP | UH15 | UR15 |
| 3 | UH15 | UR15 | UP |
| 4 | UR15 | UP | UH15 |

- All cases preload about 200 MB offset by five hours (seed 77), stop and restart Loki, await readiness, and use 400 uneven streams with one hot stream carrying half the backlog load. Steady rate 0.4 MB/s, catch-up 270 MB at 1.5 MB/s, retries on.
- UP has no queries during measurement. UH15 schedules 15 queries/minute over data 5h50m to 4h50m ago. UR15 uses the last 55 minutes. Each query condition schedules 30 requests. The read paths, ranges and data volumes differ.
- The 120 s window starts 60 s after the burst begins. Include pushes started in that half-open interval. Sort latency in milliseconds and take zero-based index floor(p × count), capped at count minus one, following upstream. Peak RSS is the maximum sampled sum across Loki processes in that window, decimal MB.
- Verification reads back the measured IDs after collection, with query-serving memory limits raised per upstream. The check excludes the older preload. HTTP success alone does not validate query result values.
- Compare query minus UP per seed within topology. Report medians of run percentiles and paired differences separately. Three blocks cannot establish general sizing guidance. Host contention, local emulation, run order and synthetic traffic restrict interpretation. No comparison with absolute latencies from other hardware is intended. The earlier seed 1 feasibility pilot is excluded.

## Reproduction

Copy [matched-loki.yml](reproduction/matched-loki.yml) into `.github/workflows/` on a branch named `validation/loki-27308-control` in a clean test repository and push that file. Review the workflow first. It starts six Linux jobs capped at 60 minutes each, which can incur charges. Runner capacity varies by GitHub plan. Use only disposable runners with Docker and no external storage credentials. Synthetic object data lives in a temporary local process. No cloud bucket is required. The workflow removes upstream remote Docker and bucket deletion operations. Node exporter is absent and loopback ping is not a network baseline.

The workflow is stored outside the active workflows directory here. The Ubuntu image, Go toolchain and transitive packages can change. Source version, Loki image digest, resource limits and benchmark arguments are recorded in the workflow or pinned upstream files.
