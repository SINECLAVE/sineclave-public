# Sineclave — public material

Sineclave is a post-quantum data platform **without a stored key**: no server, backup, administrator
or vendor holds a usable decryption key. It is developed by MARANT, d.o.o., Zagreb, and offered for
strategic acquisition or exclusive licensing — see [sineclave.com](https://sineclave.com).

▶ **[Watch Sineclave in under five minutes](https://sineclave.com/video/)**

This repository holds what can be read and checked in public. The core of Sineclave is not open source;
**the full source code is available to qualified buyers and their reviewers under a mutual NDA**
(read-only access, protocol specification, test reports and a live session on the production cluster).

## One platform, nine pillars

| | Pillar | What it does |
|---|---|---|
| 01 | Keyless storage | Data is encrypted so that no single server, vault or administrator ever holds a usable key |
| 02 | Mobile vault | The same protection on Android, with the vault opened only on the owner's devices |
| 03 | End-to-end chat | Messages and files side by side, between contacts verified by the directory |
| 04 | Sineclave Send | File sharing that stays under the sender's control after it leaves their hands |
| 05 | **Sineclave Trust Node** | Keys, signatures and post-quantum time-stamps for the systems you already run, through KMIP and PKCS#11 |
| 06 | **Sineclave Pay Node** | A post-quantum link between two sites, for systems that cannot be changed; measured on payment traffic — in internal pilot |
| 07 | **Sineclave Store Node** | Storage servers that keep no key: taken away or copied, their disks hold only ciphertext — public test server open |
| 08 | **Sineclave Lock** | A server that cannot be read unless you allow it: every start waits for approval, and one command locks it — prototype |
| 09 | **Sineclave Satcom** | A post-quantum link for satellites in low orbit: it starts with nobody on board and carries on through the silence between passes — prototype |

## Try it

Public services, open to everyone. The quickest way is in your browser, with nothing to install:
**[sineclave.com/try](https://sineclave.com/try/)**.

- **Post-quantum encryption of your files, on a server that keeps no key.** Your file is encrypted on your device and
  stored on a public test server: [`examples/store-node/`](examples/store-node/).
- **Four things to try on the production cluster**, in your browser, with a short text of your own:
  - **Post-quantum time lock.** Nobody opens it before the time you set.
  - **Post-quantum send with revoke.** A link that expires, counts its openings, and that you can take back.
  - **Post-quantum provable erasure.** The key is destroyed and you get a receipt signed with ML-DSA-65, which your
    browser checks in front of you.
  - **Post-quantum remote lock.** A test server that can no longer open its own data once you lock it, and can again
    once you unlock it.

  The text is sealed with AES-256, the key travels only under ML-KEM (NIST FIPS 203), and every rule, order and receipt
  is signed with ML-DSA (NIST FIPS 204). In this demonstration the test server encrypts for you and your browser reaches
  it over ordinary HTTPS; in the Sineclave applications the text is sealed on your device. Text only, with limits on
  size, lifetime and number, set by us for the public demonstration.
- **Post-quantum time-stamps.** Time-stamp any file with Sineclave Trust Node and verify the result with nothing but
  OpenSSL: [`examples/verify-timestamp/`](examples/verify-timestamp/).
- **The public log.** Every time-stamp and signature issued by Sineclave Trust Node is written to a public log. Check
  the log, post-quantum signature included, and look a file up in it: in your browser at
  **[sineclave.com/verify](https://sineclave.com/verify/)**, or with one script in
  [`examples/verify-log/`](examples/verify-log/).

## Sineclave Lock (prototype)

Lock keeps a server's disk encrypted (AES-256) with a key that is not stored on the server. When a start is approved,
the key reaches the server under post-quantum encryption (ML-KEM-768) and post-quantum signatures (ML-DSA). The server waits for its
administrator's approval at every start; withdrawing the approval locks it within about half a minute, and a new
approval brings the same data back. Lock protects data on a server that is off or locked, and lets you lock a running
one; it does not protect against someone who already controls a running, unlocked server.

The software is not published here. A guided trial is available on request: info@marant.hr

## Sineclave Satcom (prototype)

A satellite in low orbit is in reach of a ground station for only minutes at a time, and what it sends can be
recorded today and read on the day a quantum computer arrives. Satcom protects that link with post-quantum key
agreement (ML-KEM-768) and post-quantum signatures (ML-DSA), with no hardware security module to fly. The node
starts by itself, with nobody on board to unlock it, and carries on through the silence between passes; the keys
for each pass are agreed fresh, so nothing that could open an earlier pass stays on board.

Measured by us in December 2026: an unattended start in 3.4 to 4.5 seconds on an ARM server; a signed audit trail
of 1,040,002 records verified end to end with a size limit in place; a node left out of reach for more than an
hour and a half reported as expected and resuming by itself. On a Raspberry Pi 3 (Cortex-A53, 1.2 GHz, 1 GB RAM)
a single core carried about 3,700 messages per second of 300 bytes with a median round trip of 4 ms, with key
agreement at 0.13 to 0.40 ms and a signature at 2.4 ms, the cryptography running in FIPS mode.

What has not been done: a real satellite link, radiation-tolerant flight hardware, and any independent review.
The links were simulated and the figures come from small ARM computers on the ground. **Satcom has not flown.**

The software is not published here. The measurement report is available on request: info@marant.hr

## Contents

| Path | What it is |
|---|---|
| [`docs/Sineclave_Security_Model_Whitepaper.pdf`](docs/Sineclave_Security_Model_Whitepaper.pdf) | Security model: threat model, what each kind of compromise yields, standards, operations, measurements and limitations (13 pages) |
| [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md) | How each published figure was obtained, and which figures are models rather than measurements |
| [`docs/STRESS_TESTS.md`](docs/STRESS_TESTS.md) | Fault and saturation tests: nodes made to crash, lie or go silent during operation, and what came back |
| [`benchmarks/`](benchmarks/) | Timings of the post-quantum primitives (ML-KEM, ML-DSA, hybrid TLS 1.3), including the FIPS 140-3 validated module |
| [`tools/pq-bench/`](tools/pq-bench/) | Open-source (Apache-2.0) benchmark program that produced them — build and run it yourself |
| [`examples/verify-timestamp/`](examples/verify-timestamp/) | Get and verify a post-quantum RFC 3161 time-stamp from the public Trust Node, using OpenSSL only |
| [`examples/verify-log/`](examples/verify-log/) | Check the public log of Sineclave Trust Node (ECDSA P-384 and ML-DSA-65 signatures, every entry) and look a file up in it, with one script |
| [`examples/store-node/`](examples/store-node/) | Encrypt a file with post-quantum cryptography on your own computer and store it on the public test server, with one script |
| [`SECURITY.md`](SECURITY.md) | How to report a security issue |

More open-source verification tools will be added here as they are released.

## Status

| Area | Status |
|---|---|
| Production cluster | live — Rust core on all nodes, post-quantum signatures enabled |
| Sineclave Trust Node | live — KMIP and PKCS#11, post-quantum time-stamps, code signing approved on a phone, public transparency log that anyone can check at [sineclave.com/verify](https://sineclave.com/verify/) or with [`examples/verify-log/`](examples/verify-log/) |
| Sineclave Pay Node | internal pilot against simulated bank and processor endpoints — measured there: more than 50,000 payment messages per second on one 4 vCPU server; endpoints limited to TLS 1.2 and RSA certificates unchanged; redundant pair tested (see [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md)); not yet tested with a real bank or processor; details under NDA |
| Sineclave Store Node | public test server live — try it in your browser at [sineclave.com/try](https://sineclave.com/try/) or with the script in [`examples/store-node/`](examples/store-node/) |
| Public demonstrations on the production cluster | live — time lock, send with revoke, provable erasure and remote lock, in your browser at [sineclave.com/try](https://sineclave.com/try/); text only, limited on purpose |
| Sineclave Lock | prototype — tested by us on one cloud server (Ubuntu 24.04, December 2026) for a data disk and for the system disk, including a server that already held data, converted in place without reinstalling it; not yet tested on Windows; no independent review |
| Sineclave Satcom | prototype — unattended start in 3.4 to 4.5 s on an ARM server, a signed audit trail of 1,040,002 records verified end to end, and a node out of reach for more than an hour and a half resuming by itself; measured by us on small ARM computers over simulated links; it has not flown, and there is no independent review |
| Independent cryptographic audit | next step; the auditor's summary will be published here |
| Capacity | more than 300,000 users per cluster on 4 vCPU / 8 GB servers — a model from measured costs; a production load test is the next step |
| Scaling with cores | each server spreads its cryptographic work across all CPU cores, so per-cluster capacity grows with core count |
| FIPS 140-3 | server cryptography, including Sineclave Trust Node, runs on a FIPS 140-3 validated module (AWS-LC, CMVP #5314) in FIPS mode; validation of Sineclave itself as a module: not started |

Contact: info@marant.hr · [sineclave.com/trust](https://sineclave.com/trust/)
