# How the published figures were obtained

Every figure Sineclave publishes is labelled as **measured** or **model**.

| Figure | Value | Label | How it was obtained |
|---|---|---|---|
| Correctness under faults | 60,000 vaults, 0 incorrect results | measured | Stress test on a full cluster with nodes crashed, restarted and made to send wrong or conflicting data during operation; every vault was read back and compared with what was stored. Details: [STRESS_TESTS.md](STRESS_TESTS.md). |
| Send | ≈2.6 s to send, ≈1.5 s to open | measured | Desktop client against the production cluster, end to end, including encryption, upload and key release. |
| Infrastructure cost | ≈ €300 per month per cluster | measured | Current production hosting: one virtual server per node, 4 vCPU / 8 GB. |
| Sineclave Pay Node | more than 50,000 payment messages per second through a single 4 vCPU server; at 10,000 messages per second a full round trip inside one data centre took 0.35 ms (median) and 0.73 ms (99th percentile); 2.65 million messages, 0 errors | measured | Internal pilot against a simulated bank endpoint, 1 December 2026, load sent from a second server in the same data centre. Post-quantum protection, every message recorded for audit, cryptography in FIPS mode. Our own measurement; the server was not saturated, so its limit is not claimed. The simulated endpoint answers immediately, which a real processor does not. |
| Sineclave Pay Node, pair of gateways | endpoints limited to TLS 1.2 and RSA certificates worked unchanged; the pair added about 0.2 ms per message (median); between the gateways TLS 1.3 with X25519MLKEM768, and a client without ML-KEM was refused; with traffic shaped like real links (long-lived connections, interleaved messages, requests in both directions) every request was answered; when one gateway of a redundant pair was stopped under load, connections were back in under a second and only requests in flight were lost (2 of about 2,300); HTTPS carried unchanged as a plain TCP stream | measured | Internal test, 4 December 2026, with simulated bank and processor endpoints built on stock OpenSSL, all on a single test machine, so no real network between the sites. Not yet tested with a real bank or processor. |
| Capacity | more than 300,000 users per cluster | **model** | Per-operation costs (CPU, network, storage) measured on the real system, multiplied out for an assumed usage profile on 4 vCPU / 8 GB nodes. **Not yet a load-test result**; a production load test is the next step and its result will replace this model. |
| Scaling with cores | capacity grows with CPU cores | measured + **model** | Since release 2.28 each node spreads its cryptographic work across all CPU cores. Measured on a test cluster: CPU time on the part of each request that must run in order fell by about 60 %, with 0 errors. Capacity on larger servers is a model from these measurements; a load test on the buyer's hardware confirms it. |

Timings of the underlying post-quantum primitives, reproducible with an open-source tool: [benchmarks](../benchmarks/).

The full test reports and the test harness are available under NDA.
