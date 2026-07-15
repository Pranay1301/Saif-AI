# Local resource safety

- This Mac has 8 GiB RAM. Do not run Chatterbox or XTTS benchmarks locally when less than 12 GiB of disk space is free; model loading can force several GiB into macOS swap and crash Codex.
- Never add `--allow-low-disk` unless the user explicitly approves the risk for that run.
- For a local smoke test, prefer a lightweight model or one case with `--trials 1 --warmups 0`. Run heavyweight model/language pairs sequentially, never in parallel.
- Preserve completed files under `results/` and `outputs/` when stopping or retrying a benchmark.
