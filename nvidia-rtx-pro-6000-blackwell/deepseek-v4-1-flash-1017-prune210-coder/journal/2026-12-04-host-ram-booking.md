# 2026-12-04 Host RAM booking: 20 GiB, not the 32G limit

**Trigger:** the control plane refused to place a replica of this card on a node with 61.6 GiB of
host RAM and 48 GiB booked by other replicas: "replica allocates 32 GiB ... overbooked by 18.4 GiB".

**Finding:** `hardware.memory.host_bytes` was 32 GiB, a copy of the container memory limit, not of
what a replica uses. The only measurement is in `2026-11-27-1415-context-limit.md`: the SGLang
processes' RSS goes from 6.7 GB idle to at most 15.2 GB (14.2 GiB) on long prompts, with the 8 GiB
Engram cache (`DSV41_CACHE_GIB`) inside that figure; the control plane's container metric read
14.4 GB. That entry also states the aim of two cards side by side on one 61 GB node, which a booking
of 32 GiB each (64 GiB) never allowed.

**Change:** `host_bytes` 32 GiB -> 20 GiB (21474836480). Two replicas now book 40 GiB.
`deploy.resources.limits.memory` stays 32G, so nothing changes for a running replica.

**Why 20 and not less:** the 15.2 GB is process RSS from `rss_sampler.sh`, not the container's
cgroup (`memory.stat` anon + shmem + kernel), and the startup peak was not sampled on its own. The
margin of about 40% covers that until it is measured the way
`qwen38-flash-next-nvidia-fp4-1m-disk/journal/2026-12-01-ram-per-replica.md` did.

**Not solved by this:** on the node of the trigger, 13.6 GiB are free. That is less than this card's
measured peak, so the replica does not fit there at any honest booking; one of the other replicas
has to go, or their bookings have to come down.

## Open

- Measure startup and serving peaks from the cgroup, then set the booking (and perhaps a lower
  limit) from that.
