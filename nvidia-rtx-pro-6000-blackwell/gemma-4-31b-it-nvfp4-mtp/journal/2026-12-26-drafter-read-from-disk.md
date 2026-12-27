# 2026-12-26 Drafter path corrected

**Hardware:** one NVIDIA RTX PRO 6000 Blackwell Server Edition, Rocky Linux 10.3, Docker.

**Why:** `--speculative-config` named `/drafter`; the drafter is mounted at `/models/draft`.

**Test:** the profile's own command from `compose.yaml` in a container with no network
(`docker run --network none`); requests sent from inside the container.

- Ready after 107 s. Two questions with known answers and one tool call: all correct.
- Speed was not measured again.
