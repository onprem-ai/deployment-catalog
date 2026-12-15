# Expert pruning for the legal card

The method, the keep-set builder and the tests are in the coder card:
`../../../deepseek-v4-1-flash-1017-prune210-coder/runtime/expert-pruning/`. This folder holds only what
the legal ranking added.

- `profiling-card/`: the profiling card's `ai-deploy.yaml` and `compose.yaml`, named `.example` so that no
  catalog lists them as a profile. It also needs `container-files/abl41.py` and `sitecustomize.py` from
  `deepseek-v4-1-flash-1017-abl/runtime/abliteration/container-files/` on the branch
  `chore/abliteration-sources`.
- `scripts/profile_gateway.py`: `profile_routing.py` of the coder card through the platform's gateway (arm
  a suite, send a corpus, save rank 0's file).
- `scripts/office_profile.py`: one armed suite per office benchmark run of the model-benchmarks bench-app;
  retries failed tasks once, pauses the run when the counters are no longer armed.
- `scripts/compare_keep_sets.py`: kept share of each suite's routing mass per keep set, and the overlap.

Keys and addresses come from the environment; no file here holds one.
