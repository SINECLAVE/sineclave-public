# Stress tests: faults injected while the system runs

What a buyer should ask of a "keyless" system is not only whether it is fast, but whether it ever returns a
wrong answer when parts of it fail or lie. These are the results of the fault and saturation tests run on
the release that went to production on 21 November 2026. Protected data is read back and compared, byte
for byte, with what was stored.

**Environment.** A full test cluster — the same node roles, node count and software as production at the
time — on test machines, not on the production cluster. Results below are **measured**.

## Faulty and malicious nodes

Five separate tests. In each, a continuous stream of protected reads runs while one node is made to fail
in one of these ways:

1. it returns **altered content**;
2. it **withholds acknowledgements**;
3. it goes **silent**;
4. it **crashes**;
5. a **key-service node crashes**.

| Across all five tests | Result |
|---|---|
| Protected reads per test | 2,956 – 3,084 |
| Errors | 0 |
| Incorrect results | 0 |
| Latency, 95th percentile | 0.41 s |

## Saturation and volume

| Test | Result |
|---|---|
| 10 minutes at saturation with **malformed input** mixed into the load | 0 errors, 0 incorrect results |
| **60,000 protected objects** stored, with node failures and injected faults | 0 incorrect results |
| Node restart with 60,000 objects | objects reloaded in 1.0 s, using 51 MB of memory |
| Node replaced with an **empty disk** | re-synchronised 60,000 objects from its peers in 14 s |

## Implementation cross-checks

| Check | Result |
|---|---|
| Differential fuzzing of the record format between two independent implementations | 42,000 cases + 36,000 cases + 4,000 mutated records: 0 differences |
| Regression suite, both implementations of the key-service node | 63 / 63 and 53 / 53 passing |

These cross-checks compare two independently written implementations of the same node. The server programs in
production are built against the FIPS 140-3 validated module only. An algorithm can be replaced, or a new one added, as a planned upgrade rather than a redesign.

## Added in December 2026

Run on the release that went to production on 28 December 2026.

### Replacing the software of a running cluster

| Test | Result |
|---|---|
| **Production cluster:** every node replaced with the new release, one node at a time, while the cluster stayed in service (28 December 2026) | the cluster stayed in its normal state throughout; no node was excluded; every node rejoined by itself |
| The same sequence rehearsed beforehand on a test cluster, with a protected read checked after every step | every read correct |
| Rehearsal for the next release (January 2027, test cluster on one machine, not production): nodes replaced one at a time, so that the old and the new release worked side by side | every protected read correct; new data stored after the last step; every node rejoined by itself; no node was excluded |

### Losing key-service nodes

A test cluster with the same settings as production. A node is stopped without warning at a random moment.

| Test | Result |
|---|---|
| One node stopped (ten runs) | the cluster excluded it after about one minute |
| Spare node taking its place (four runs) | in service about one minute after the stop, about one second after the exclusion; protected reads kept working |
| Nodes stopped one after another | protected reads kept working down to the smallest number of nodes the configuration allows |
| More nodes stopped at the same moment than the configuration tolerates | the cluster stopped releasing data, as designed; nothing was lost |

### Regression suites on this release

| Check | Result |
|---|---|
| Hand-over and replacement of key-service nodes | 29 / 29 passing |
| Chained operations across restarts | 13 / 13 passing |
| Start, approval and locking of machines under Sineclave Lock and Sineclave Guard | 7 / 7 passing |

## What stress testing found and changed

Stress testing is only useful if it finds things. One example from this release: a single, valid but very
large request could make a node assemble its whole history in memory. Responses are now capped and paged,
total in-flight memory is bounded, and slow clients that stop reading are disconnected. The fault tests were
then repeated on the fixed release.

## What is not claimed here

- **Capacity.** More than 300,000 users per cluster is still a **model** built from measured costs, not a load-test
  result; a production load test is the next step (see [MEASUREMENTS.md](MEASUREMENTS.md)).
- **Sineclave Pay Node** runs on our own server and has been tested against simulated bank and processor endpoints, not with a real bank or processor; its throughput figure is in [MEASUREMENTS.md](MEASUREMENTS.md) and is not a fault-injection result.
- **Network delay and scale in the December tests.** The node-loss tests ran on one machine with a small number of protected objects; on production, with real network delay, we expect a few seconds more.
- The test harness and full reports are available to qualified buyers under NDA.

For the cost of the underlying post-quantum primitives, see [`benchmarks/`](../benchmarks/), which anyone
can reproduce with the open-source [`tools/pq-bench`](../tools/pq-bench).
