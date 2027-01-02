# Sineclave — public material

Sineclave is a post-quantum data platform **without a stored key**. There is no key to steal: not on a
server, not in a database, not in a backup, not with an administrator, not with the client, not in the cloud,
and not with the vendor. It is developed by MARANT, d.o.o., Zagreb, and offered for
strategic acquisition or exclusive licensing — see [sineclave.com](https://sineclave.com).

▶ **[Watch Sineclave videos](https://sineclave.com/video/)**

This repository holds what can be read and checked in public. The core of Sineclave is not open source;
**the full source code is available to qualified buyers and their reviewers under a mutual NDA**
(read-only access, protocol specification, test reports and a live session on the production cluster).

## One platform, ten pillars

| | Pillar | What it does |
|---|---|---|
| 01 | Keyless storage | Post-quantum storage you can rent, for organisations with no post-quantum protection of their own: files are encrypted on your own computers and stored where no server, backup or administrator, ours included, ever holds a usable key — in production |
| 02 | Mobile vault | The same protection on Android, with the vault opened only on the owner's devices — in production |
| 03 | End-to-end chat | Messages and files side by side, between contacts verified by the directory — in production |
| 04 | Sineclave Send | File sharing that stays under the sender's control after it leaves their hands, with built-in rules such as a time lock for court files, state and military records or sealed bids — in production |
| 05 | Sineclave Trust Node | Keys, signatures and post-quantum time-stamps for the systems you already run, through KMIP and PKCS#11; change a single character in a stamped file and the check fails — in production |
| 06 | Sineclave Pay Node | A post-quantum link between two sites, for systems that cannot be changed; measured on payment traffic — live on our own server, tested against simulated endpoints |
| 07 | Sineclave Store Node | The same keyless protection on storage servers you run yourself, under your own roof: taken away or copied, their disks hold only ciphertext, and each server can be shut off on its own — in production, public server open |
| 08 | Sineclave Lock | A server that cannot be read unless you allow it: every start waits for approval, and one command locks it — in production |
| 09 | Sineclave Satcom | A post-quantum link for satellites in low orbit: it starts with nobody on board and carries on through the silence between passes — live on our own ARM server, tested over simulated links; has not flown |
| 10 | Sineclave Guard | A Windows or Linux laptop that cannot be started or read unless you allow it: the whole system disk stays locked until the start is approved, over Wi-Fi as well — in production; MacBook support in progress |

## Try it

Public services, open to everyone. The quickest way is in your browser, with nothing to install:
**[sineclave.com/try](https://sineclave.com/try/)**.

- **Post-quantum encryption of your files, on a server that keeps no key.** Your file is encrypted on your device and
  stored on a public test server: [`examples/store-node/`](examples/store-node/).
- **Four things to try on the production cluster**, in your browser, with a short text of your own:
  - **Post-quantum time lock.** Nobody opens it before the time you set. For court files, state and military records,
    sealed bids, or anything that must stay closed until a set date.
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
  OpenSSL: [`examples/verify-timestamp/`](examples/verify-timestamp/). Change a single character in a stamped file,
  and the check fails; the original record stays in the log and proves what the file said, and when.
- **The public log.** Every time-stamp and signature issued by Sineclave Trust Node is written to a public log. The log holds
  a fingerprint of each file, never its content, and a file name only if the signer chooses to publish it. Check
  the log, post-quantum signature included, and look a file up in it: in your browser at
  **[sineclave.com/verify](https://sineclave.com/verify/)**, or with one script in
  [`examples/verify-log/`](examples/verify-log/).

## Sineclave Lock (in production)

Lock keeps a server's disk encrypted (AES-256) with a key that is not stored on the server. When a start is approved,
the key reaches the server under post-quantum encryption (ML-KEM-768) and post-quantum signatures (ML-DSA). The server waits for its
administrator's approval at every start; withdrawing the approval locks it within about half a minute, and a new
approval brings the same data back. Lock protects data on a server that is off or locked, and lets you lock a running
one; it does not protect against someone who already controls a running, unlocked server.

Lock runs on our own servers (Ubuntu) and has been tested by us on Windows Server 2022, for the system disk and for
data disks. The key delivery and the signatures run on a FIPS 140-3 validated module (AWS-LC, CMVP #5314) in FIPS mode.

The software is not published here. A guided trial is available on request: info@marant.hr

## Sineclave Guard (in production)

Guard does for a laptop what Lock does for a server. The whole system disk is encrypted (AES-256) and no usable key
is kept on it: a disk taken out of the laptop holds only ciphertext. Every start waits for approval, which can be
given from the administrator's computer or phone, and the laptop can ask for it over Wi-Fi. When a start is approved, the key reaches the laptop under post-quantum encryption (ML-KEM-768) and
post-quantum signatures (ML-DSA), on a FIPS 140-3 validated module (AWS-LC, CMVP #5314) in FIPS mode. A lost or
stolen laptop can be locked remotely, and closing the lid or signing out shuts it down, so the next start asks again.

Guard protects a laptop that is off or locked; it does not protect against someone who already controls a running,
unlocked one. It runs on our own laptops (Windows 11 with Secure Boot enabled, and Ubuntu; December 2026). MacBook
support is in progress.

The software is not published here. A guided trial is available on request: info@marant.hr

## Sineclave Satcom (tested over simulated links)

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

What has not been done: a real satellite link and radiation-tolerant flight hardware.
The links were simulated and the figures come from small ARM computers on the ground. **Satcom has not flown.**

The software is not published here. The measurement report is available on request: info@marant.hr

## Contents

| Path | What it is |
|---|---|
| [`docs/Sineclave_Security_Model_Whitepaper.pdf`](docs/Sineclave_Security_Model_Whitepaper.pdf) | Security model: threat model, what each kind of compromise yields, standards, operations, measurements and limitations (13 pages) |
| [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md) | How each published figure was obtained, and which figures are models rather than measurements |
| [`docs/STRESS_TESTS.md`](docs/STRESS_TESTS.md) | Fault and saturation tests: nodes made to crash, lie or go silent during operation, and what came back |
| [`benchmarks/`](benchmarks/) | Timings of the post-quantum primitives (ML-KEM, ML-DSA, hybrid TLS 1.3), including the FIPS 140-3 validated module |
| [`tools/pq-bench/`](tools/pq-bench/) | Open-source (Apache-2.0) benchmark program that produced them — build and run it yourself; it also runs the official NIST test vectors for ML-KEM and ML-DSA on the same libraries |
| [`examples/verify-timestamp/`](examples/verify-timestamp/) | Get and verify a post-quantum RFC 3161 time-stamp from the public Trust Node, using OpenSSL only, and a test that tries to get a changed file past it |
| [`examples/verify-log/`](examples/verify-log/) | Check the public log of Sineclave Trust Node (ECDSA P-384 and ML-DSA-65 signatures, every entry) and look a file up in it, with one script, and a test that tries to fool that script |
| [`examples/store-node/`](examples/store-node/) | Encrypt a file with post-quantum cryptography on your own computer and store it on the public test server, with one script |
| [`SECURITY.md`](SECURITY.md) | How to report a security issue |

More open-source verification tools will be added here as they are released.

## Scalability

- **Per cluster.** More than 300,000 users per cluster on 4 vCPU / 8 GB servers. This is a model built from costs
  measured on the real system, not yet a load-test result; a production load test is the next step.
- **Larger servers.** Each node spreads its cryptographic work across all CPU cores, so the capacity of a cluster
  grows with core count. Measured on a test cluster: the CPU time per request that cannot be shared between cores
  fell by about 60 %, with 0 errors.
- **One core against four.** On a production node (4 vCPU, FIPS mode) four cores did 3.6 to 4.1 times the
  post-quantum work of one: 80,271 instead of 21,484 ML-KEM-768 key encapsulations per second, 3,773 instead of 998
  ML-DSA-65 signatures, 5,240 instead of 1,438 hybrid post-quantum TLS 1.3 handshakes. These are the standard
  primitives, measured with the open tool in [`benchmarks/`](benchmarks/); anyone can repeat it. These figures are
  deliberately taken from the slowest processor we measured for this work, an older generation (Intel Skylake). A
  second production node with the same four cores and a newer-generation processor did 2.1 to 2.6 times the
  post-quantum work: 110 to 160 percent more operations per second (169,909 ML-KEM-768 key encapsulations, 8,270
  ML-DSA-65 signatures, 13,494 hybrid post-quantum TLS 1.3 handshakes).
- **Many protected objects.** A cluster node was tested with 100,000 to one million protected objects. Storing
  took 85 ms at 100,000, 0.15 s at 250,000 and 0.7 s at one million; reading back took 4 ms, 23 ms and 35 ms.
  At one million, memory stayed steady at about 1.2 GB and nothing was refused (our own test,
  December 2026, two nodes on one machine). A whole cluster has not yet been run at that size.
- **Upper limit today.** With the current release one cluster carries about two million protected objects.
  Raising that limit is planned. The code sets no limit on the number of clusters, so capacity beyond one
  cluster comes from adding clusters, up to cluster farms.
- **More clusters.** Growing by adding clusters is supported in the code. It has not been tested yet; the test
  is planned.
- **Cost.** About €300 per month per cluster at current production hosting, one virtual server per node.
- **Without stopping.** Nodes are replaced one at a time while the cluster stays in service; on 28 December 2026
  every node of the production cluster was moved to a new release this way. The same procedure is intended
  for future cluster farms.

Figures and how they were obtained: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).

## Status

As of 29 December 2026. In production: the cluster, keyless storage, the mobile vault, end-to-end chat, Sineclave Send,
Sineclave Trust Node, Sineclave Store Node, Sineclave Lock and Sineclave Guard. Running on our own servers and tested
against simulated counterparts: Sineclave Pay Node and Sineclave Satcom.

| Area | Status |
|---|---|
| Production cluster | in production — Rust core on all nodes, post-quantum signatures enabled |
| Keyless storage | in production — on the production cluster, with Windows desktop clients for users and operators |
| Mobile vault | in production — Android |
| End-to-end chat | in production — messages and files, between contacts verified by the directory |
| Sineclave Send | in production — relay, Google Drive and Dropbox channels; view-only mode |
| Sineclave Trust Node | in production — KMIP and PKCS#11, post-quantum time-stamps, code signing approved on a phone, public transparency log that anyone can check at [sineclave.com/verify](https://sineclave.com/verify/) or with [`examples/verify-log/`](examples/verify-log/) |
| Sineclave Pay Node | live on our own server, tested against simulated bank and processor endpoints; the cryptography runs on the FIPS 140-3 validated module — measured there: more than 50,000 payment messages per second on one 4 vCPU server; endpoints limited to TLS 1.2 and RSA certificates unchanged; redundant pair tested (see [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md)); not yet tested with a real bank or processor; details under NDA |
| Sineclave Store Node | in production — public server live: try it in your browser at [sineclave.com/try](https://sineclave.com/try/) or with the script in [`examples/store-node/`](examples/store-node/); the public server is limited on purpose |
| Public demonstrations on the production cluster | in production — time lock, send with revoke, provable erasure and remote lock, in your browser at [sineclave.com/try](https://sineclave.com/try/); text only, limited on purpose |
| Sineclave Lock | in production — running on our own servers (Ubuntu) since December 2026, for data disks and for the system disk, including a server that already held data, converted in place without reinstalling it; tested by us on Windows Server 2022 (one server, system disk and data disks) |
| Sineclave Guard | in production — running on our own laptops (Windows 11 and Ubuntu) since December 2026: whole system disk, every start approved, over Wi-Fi as well, Secure Boot enabled on Windows; MacBook support in progress |
| Sineclave Satcom | live on our own ARM server, tested over simulated links — unattended start in 3.4 to 4.5 s on an ARM server, a signed audit trail of 1,040,002 records verified end to end, and a node out of reach for more than an hour and a half resuming by itself; measured by us on small ARM computers over simulated links; it has not flown |
| Independent cryptographic audit | next step; the auditor's summary will be published here |
| Capacity | more than 300,000 users per cluster on 4 vCPU / 8 GB servers — a model from measured costs; a production load test is the next step |
| Scaling with cores | each server spreads its cryptographic work across all CPU cores, so per-cluster capacity grows with core count; on a production node four cores did 3.6 to 4.1 times the post-quantum work of one ([benchmarks](benchmarks/)) |
| FIPS 140-3 | server cryptography, including Sineclave Trust Node, runs on a FIPS 140-3 validated module (AWS-LC, CMVP #5314) in FIPS mode, and the server programs are built against that module only; validation of Sineclave itself as a module: not started |

Contact: info@marant.hr · [sineclave.com/trust](https://sineclave.com/trust/)
