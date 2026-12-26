# 2026-12-26 Drafter read from disk, no internet needed

**Hardware:** one NVIDIA RTX PRO 6000 Blackwell Server Edition, Rocky Linux 10.3, Docker.

**Why:** the engine takes the drafter only by its Hugging Face name, so the command builds a
local Hugging Face cache from the drafter on disk. That cache was never used: the engine went to
Hugging Face for the drafter, and without internet it did not start.

- The command linked `/drafter/*`; the drafter is mounted at `/models/draft`.
- `refs/main` of the cache was written with `echo`, which ends it with a line break. The library
  looks for exactly that text as the revision, so it never found the local copy. `printf` writes
  it without one. Checked in the engine's image: not found with `echo`, found with `printf`.
- The engine asks Hugging Face first, also when the file is in the cache. `HF_HUB_OFFLINE: "1"`
  makes it read the cache only.

**Test:** the profile's own command from `compose.yaml` in a container with no network
(`docker run --network none`); requests sent from inside the container.

- Ready after 63 s. Two questions with known answers and one tool call: all correct.
- Speed was not measured again.
