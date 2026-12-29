# Benchmarks of the post-quantum primitives

These are timings of the **standard** primitives Sineclave builds on — ML-KEM (FIPS 203), ML-DSA (FIPS 204),
AES-256-GCM, SHA-256 / SHA3-256 and a hybrid post-quantum TLS 1.3 handshake. They are produced by
[`tools/pq-bench`](../tools/pq-bench), an open-source program anyone can build and run, so the numbers can be
reproduced on any machine.

They are **not** Sineclave throughput figures: they contain no Sineclave protocol code. They show what the
building blocks cost, which is the input to the capacity figures in [`docs/MEASUREMENTS.md`](../docs/MEASUREMENTS.md).

## Processors side by side

Operations per second, FIPS build, from the all-cores runs below. The first processor is the slowest for
post-quantum work and the one our headline figures come from. The figure in brackets is the ratio to it.

| Operation | Older processor (Intel Skylake), 1 core | same, 4 cores | Newer processor (AMD EPYC), 1 core | same, 4 cores | ARM server, 1 core | same, 2 cores |
|---|---:|---:|---:|---:|---:|---:|
| ML-KEM-768 encaps (AWS-LC) | 21,484 | 80,271 | 43,807 (×2.0) | 169,909 (×2.1) | 47,031 (×2.2) | 90,482 |
| ML-KEM-768 decaps (AWS-LC) | 17,033 | 69,639 | 37,749 (×2.2) | 147,447 (×2.1) | 39,246 (×2.3) | 78,723 |
| ML-DSA-65 sign, 64 B (fips204) | 998 | 3,773 | 2,089 (×2.1) | 8,270 (×2.2) | 1,255 (×1.3) | 2,469 |
| ML-DSA-65 verify (fips204) | 3,667 | 14,040 | 7,877 (×2.1) | 31,181 (×2.2) | 5,326 (×1.5) | 10,631 |
| AES-256-GCM seal 64 KiB (AWS-LC) | 38,877 | 148,936 | 257,312 (×6.6) | 979,291 (×6.6) | 34,236 (×0.9) | 68,496 |
| SHA-256, 1 MiB (AWS-LC) | 262 | 1,013 | 1,527 (×5.8) | 6,032 (×6.0) | 1,774 (×6.8) | 3,475 |
| TLS 1.3 full handshake, X25519MLKEM768 (hybrid PQ) | 1,438 | 5,240 | 3,388 (×2.4) | 13,494 (×2.6) | 2,432 (×1.7) | 4,758 |

The first two processors are Sineclave production nodes with four cores each. A fourth machine, measured on one
core only, is in the last result section.

## Result: a Sineclave production node (4 vCPU / 8 GB virtual machine)

Intel Xeon Processor (Skylake), 4 logical CPUs, Linux x86-64 · 29 December 2026 · measured on a node of the
production cluster while it was in service. The FIPS columns are the same program built against the FIPS 140-3
validated AWS-LC module (AWS-LC 3 Cryptographic Module, NIST CMVP certificate #5314) running in FIPS mode; "—" means
the row does not use that module.

For post-quantum work this is the slowest processor we measured, and the headline figures are taken from it on
purpose. A second production node with the same four cores and a newer processor did 2.1 to 2.6 times the
post-quantum work (ML-KEM, ML-DSA, the hybrid TLS handshake): 110 to 160 percent more operations per second. Its
result is the next section. Per core, the ARM server ran the same operations about 1.4 to 2.2 times faster.

### All cores

The same operation on one thread and on all four logical CPUs at once, three seconds each; total operations per
second. Each thread builds its own keys before the clock starts.

| Operation | ops / s, 1 thread | ops / s, 4 threads | Scaling | ops / s, 4 threads, FIPS module | Scaling, FIPS |
|---|---:|---:|---:|---:|---:|
| ML-KEM-768 encaps (AWS-LC) | 28,657 | 116,133 | ×4.05 | 80,271 | ×3.74 |
| ML-KEM-768 decaps (AWS-LC) | 27,321 | 106,813 | ×3.91 | 69,639 | ×4.09 |
| ML-DSA-65 sign, 64 B (fips204) | 937 | 3,805 | ×4.06 | 3,773 | ×3.78 |
| ML-DSA-65 verify (fips204) | 3,474 | 13,462 | ×3.87 | 14,040 | ×3.83 |
| AES-256-GCM seal 64 KiB (AWS-LC) | 42,602 | 151,496 | ×3.56 | 148,936 | ×3.83 |
| SHA-256, 1 MiB (AWS-LC) | 260 | 1,024 | ×3.93 | 1,013 | ×3.87 |
| TLS 1.3 full handshake, X25519MLKEM768 (hybrid PQ) | 1,902 | 7,023 | ×3.69 | 5,240 | ×3.64 |

With four cores the node does between about 3.6 and 4.1 times the work of one; values slightly above 4 are
measurement noise. More cores give proportionally more post-quantum operations per second.

### One core

Median of batches on a single thread, after a warm-up.

| Operation | µs per op | ops / s (one core) | µs, FIPS module | Note |
|---|---:|---:|---:|---|
| ML-KEM-768 keygen (fips203, pure Rust) | 104.0 | 9,612 | 101.7 | FIPS 203 |
| ML-KEM-768 encaps (fips203) | 102.5 | 9,755 | 115.4 |  |
| ML-KEM-768 decaps (fips203) | 144.7 | 6,911 | 143.6 |  |
| ML-KEM-768 keygen (AWS-LC) | 33.0 | 30,294 | 140.5 |  |
| ML-KEM-768 encaps (AWS-LC) | 29.5 | 33,894 | 39.0 |  |
| ML-KEM-768 decaps (AWS-LC) | 36.8 | 27,160 | 49.8 |  |
| ML-DSA-44 keygen (fips204) | 245.1 | 4,079 | 238.9 | FIPS 204 |
| ML-DSA-44 sign, 64 B (fips204) | 784.8 | 1,274 | 766.5 | hedged |
| ML-DSA-44 verify (fips204) | 171.5 | 5,830 | 166.7 |  |
| ML-DSA-65 keygen (fips204) | 400.4 | 2,497 | 396.7 | FIPS 204 |
| ML-DSA-65 sign, 64 B (fips204) | 1,119 | 894 | 1,149 | hedged |
| ML-DSA-65 verify (fips204) | 276.6 | 3,615 | 262.9 |  |
| AES-256-GCM seal 1 KiB (AWS-LC) | 0.54 | 1,863,412 | 0.71 | 1908 MB/s |
| AES-256-GCM seal 64 KiB (AWS-LC) | 21.9 | 45,704 | 22.6 | 2995 MB/s |
| SHA-256, 1 MiB (AWS-LC) | 4,019 | 249 | 3,678 | 261 MB/s |
| SHA3-256, 1 MiB (sha3, pure Rust) | 6,114 | 164 | 5,299 | 172 MB/s |
| full handshake, X25519MLKEM768 (hybrid PQ) | 542.9 | 1,842 | 692.6 | post-quantum; 3072 B on the wire, both sides on one core |
| full handshake, SECP256R1MLKEM768 (hybrid PQ) | 710.5 | 1,407 | 830.4 | post-quantum; 3138 B on the wire, both sides on one core |
| full handshake, SECP256R1 (classical) | 505.3 | 1,979 | 465.4 | not post-quantum; 866 B on the wire, both sides on one core |
| full handshake, X25519 (classical) | 390.8 | 2,559 | — | not post-quantum; 800 B on the wire, both sides on one core |

## Result: a production node with a newer processor (4 vCPU virtual machine)

A second Sineclave production node, same four cores, newer processor generation · AMD EPYC-Genoa Processor,
4 logical CPUs, Linux x86-64 · 29 December 2026 · the FIPS build only (FIPS 140-3 validated AWS-LC module, in FIPS
mode), which is the build the servers run.

### All cores

| Operation | ops / s, 1 thread | ops / s, 4 threads | Scaling |
|---|---:|---:|---:|
| ML-KEM-768 encaps (AWS-LC) | 43,807 | 169,909 | ×3.88 |
| ML-KEM-768 decaps (AWS-LC) | 37,749 | 147,447 | ×3.91 |
| ML-DSA-65 sign, 64 B (fips204) | 2,089 | 8,270 | ×3.96 |
| ML-DSA-65 verify (fips204) | 7,877 | 31,181 | ×3.96 |
| AES-256-GCM seal 64 KiB (AWS-LC) | 257,312 | 979,291 | ×3.81 |
| SHA-256, 1 MiB (AWS-LC) | 1,527 | 6,032 | ×3.95 |
| TLS 1.3 full handshake, X25519MLKEM768 (hybrid PQ) | 3,388 | 13,494 | ×3.98 |

With the same four cores this node did 2.1 to 2.6 times the post-quantum work of the node above (110 to 160 percent
more operations per second), and four cores again did 3.8 to 4.0 times the work of one.

Raw output: [`results/2026-12-29_epyc-genoa-4vcpu_fips.txt`](results/2026-12-29_epyc-genoa-4vcpu_fips.txt).

### One core

| Operation | µs per op | ops / s (one core) | Note |
|---|---:|---:|---|
| ML-KEM-768 keygen (fips203, pure Rust) | 48.2 | 20,747 | FIPS 203 |
| ML-KEM-768 encaps (fips203) | 45.7 | 21,873 |  |
| ML-KEM-768 decaps (fips203) | 58.2 | 17,177 |  |
| ML-KEM-768 keygen (AWS-LC) | 67.5 | 14,825 |  |
| ML-KEM-768 encaps (AWS-LC) | 23.1 | 43,193 |  |
| ML-KEM-768 decaps (AWS-LC) | 26.6 | 37,637 |  |
| ML-DSA-44 keygen (fips204) | 133.7 | 7,479 | FIPS 204 |
| ML-DSA-44 sign, 64 B (fips204) | 515.6 | 1,939 | hedged |
| ML-DSA-44 verify (fips204) | 91.4 | 10,942 |  |
| ML-DSA-65 keygen (fips204) | 229.3 | 4,361 | FIPS 204 |
| ML-DSA-65 sign, 64 B (fips204) | 708.8 | 1,411 | hedged |
| ML-DSA-65 verify (fips204) | 142.8 | 7,001 |  |
| AES-256-GCM seal 1 KiB (AWS-LC) | 0.21 | 4,777,831 | 4892 MB/s |
| AES-256-GCM seal 64 KiB (AWS-LC) | 3.62 | 276,434 | 18116 MB/s |
| SHA-256, 1 MiB (AWS-LC) | 649.4 | 1,540 | 1615 MB/s |
| SHA3-256, 1 MiB (sha3, pure Rust) | 2,475 | 404 | 424 MB/s |
| full handshake, X25519MLKEM768 (hybrid PQ) | 283.1 | 3,532 | post-quantum; 3070 B on the wire, both sides on one core |
| full handshake, SECP256R1MLKEM768 (hybrid PQ) | 336.6 | 2,970 | post-quantum; 3136 B on the wire, both sides on one core |
| full handshake, SECP256R1 (classical) | 208.7 | 4,792 | not post-quantum; 864 B on the wire, both sides on one core |

## Result: ARM server (2 vCPU, aarch64)

The server that runs Sineclave Satcom · 2 logical CPUs, Linux aarch64 · 29 December 2026 · built from source on the
machine. FIPS columns as above.

### All cores

| Operation | ops / s, 1 thread | ops / s, 2 threads | Scaling | ops / s, 2 threads, FIPS module | Scaling, FIPS |
|---|---:|---:|---:|---:|---:|
| ML-KEM-768 encaps (AWS-LC) | 48,037 | 95,004 | ×1.98 | 90,482 | ×1.92 |
| ML-KEM-768 decaps (AWS-LC) | 40,302 | 80,378 | ×1.99 | 78,723 | ×2.01 |
| ML-DSA-65 sign, 64 B (fips204) | 1,247 | 2,488 | ×2.00 | 2,469 | ×1.97 |
| ML-DSA-65 verify (fips204) | 5,328 | 10,677 | ×2.00 | 10,631 | ×2.00 |
| AES-256-GCM seal 64 KiB (AWS-LC) | 34,351 | 68,188 | ×1.99 | 68,496 | ×2.00 |
| SHA-256, 1 MiB (AWS-LC) | 1,777 | 3,511 | ×1.98 | 3,475 | ×1.96 |
| TLS 1.3 full handshake, X25519MLKEM768 (hybrid PQ) | 2,895 | 5,728 | ×1.98 | 4,758 | ×1.96 |

With two cores the server does 1.9 to 2.0 times the work of one, on ARM as on x86-64.

### One core

| Operation | µs per op | ops / s (one core) | µs, FIPS module | Note |
|---|---:|---:|---:|---|
| ML-KEM-768 keygen (fips203, pure Rust) | 71.8 | 13,934 | 70.8 | FIPS 203 |
| ML-KEM-768 encaps (fips203) | 74.9 | 13,346 | 73.2 |  |
| ML-KEM-768 decaps (fips203) | 95.2 | 10,505 | 92.8 |  |
| ML-KEM-768 keygen (AWS-LC) | 18.1 | 55,151 | 64.2 |  |
| ML-KEM-768 encaps (AWS-LC) | 20.7 | 48,290 | 20.9 |  |
| ML-KEM-768 decaps (AWS-LC) | 24.6 | 40,650 | 25.0 |  |
| ML-DSA-44 keygen (fips204) | 174.3 | 5,737 | 175.1 | FIPS 204 |
| ML-DSA-44 sign, 64 B (fips204) | 472.5 | 2,116 | 459.0 | hedged |
| ML-DSA-44 verify (fips204) | 113.8 | 8,791 | 114.0 |  |
| ML-DSA-65 keygen (fips204) | 289.6 | 3,453 | 293.0 | FIPS 204 |
| ML-DSA-65 sign, 64 B (fips204) | 766.5 | 1,305 | 791.0 | hedged |
| ML-DSA-65 verify (fips204) | 186.2 | 5,371 | 187.1 |  |
| AES-256-GCM seal 1 KiB (AWS-LC) | 0.55 | 1,831,502 | 0.55 | 1875 MB/s |
| AES-256-GCM seal 64 KiB (AWS-LC) | 28.9 | 34,595 | 29.2 | 2267 MB/s |
| SHA-256, 1 MiB (AWS-LC) | 559.5 | 1,787 | 563.3 | 1874 MB/s |
| SHA3-256, 1 MiB (sha3, pure Rust) | 3,180 | 314 | 3,192 | 330 MB/s |
| full handshake, X25519MLKEM768 (hybrid PQ) | 339.4 | 2,947 | 404.4 | post-quantum; 3072 B on the wire, both sides on one core |
| full handshake, SECP256R1MLKEM768 (hybrid PQ) | 461.9 | 2,165 | 569.6 | post-quantum; 3138 B on the wire, both sides on one core |
| full handshake, SECP256R1 (classical) | 366.5 | 2,728 | 422.7 | not post-quantum; 866 B on the wire, both sides on one core |
| full handshake, X25519 (classical) | 250.0 | 4,000 | — | not post-quantum; 800 B on the wire, both sides on one core |

## Result: a newer-generation processor (2 vCPU virtual machine)

The same program on a newer processor generation, for comparison. Per core it runs about two and a half times
faster than the first production node above (the older processor), and SHA-256 and AES-GCM faster still, because that processor has
instructions for them that the older one lacks. The cost of the primitives depends on the processor generation far
more than on the number of cores.

Intel(R) Xeon(R) Processor @ 2.30GHz, 2 logical CPUs, Linux x86-64 · 25 November 2026 · median of 101 batches, single thread.
The FIPS column is the same program built against the FIPS 140-3 validated AWS-LC module
(AWS-LC 3 Cryptographic Module, NIST CMVP certificate #5314) running in FIPS mode; "—" means the row does not use that module.

| Operation | µs per op | ops / s (one core) | µs, FIPS module | Note |
|---|---:|---:|---:|---|
| ML-KEM-768 keygen (fips203, pure Rust) | 42.8 | 23,354 | 44.0 | FIPS 203 |
| ML-KEM-768 encaps (fips203) | 43.5 | 22,972 | 43.9 |  |
| ML-KEM-768 decaps (fips203) | 55.5 | 18,013 | 61.2 |  |
| ML-KEM-768 keygen (AWS-LC) | 9.89 | 101,156 | 48.2 |  |
| ML-KEM-768 encaps (AWS-LC) | 11.0 | 90,823 | 15.6 |  |
| ML-KEM-768 decaps (AWS-LC) | 13.6 | 73,595 | 18.4 |  |
| ML-DSA-44 keygen (fips204) | 97.0 | 10,305 | 96.7 | FIPS 204 |
| ML-DSA-44 sign, 64 B (fips204) | 259.4 | 3,855 | 289.3 | hedged |
| ML-DSA-44 verify (fips204) | 63.8 | 15,678 | 65.4 |  |
| ML-DSA-65 keygen (fips204) | 167.1 | 5,986 | 169.0 | FIPS 204 |
| ML-DSA-65 sign, 64 B (fips204) | 408.9 | 2,446 | 433.1 | hedged |
| ML-DSA-65 verify (fips204) | 108.1 | 9,251 | 103.0 |  |
| AES-256-GCM seal 1 KiB (AWS-LC) | 0.14 | 7,350,239 | 0.13 | 7527 MB/s |
| AES-256-GCM seal 64 KiB (AWS-LC) | 3.86 | 259,380 | 3.79 | 16999 MB/s |
| SHA-256, 1 MiB (AWS-LC) | 545.5 | 1,833 | 534.0 | 1922 MB/s |
| SHA3-256, 1 MiB (sha3, pure Rust) | 2,139 | 468 | 2,132 | 490 MB/s |
| full handshake, X25519MLKEM768 (hybrid PQ) | 191.9 | 5,211 | 250.1 | post-quantum; 3072 B on the wire, both sides on one core |
| full handshake, SECP256R1MLKEM768 (hybrid PQ) | 235.0 | 4,255 | 310.4 | post-quantum; 3138 B on the wire, both sides on one core |
| full handshake, SECP256R1 (classical) | 184.4 | 5,424 | 210.9 | not post-quantum; 866 B on the wire, both sides on one core |
| full handshake, X25519 (classical) | 143.7 | 6,960 | — | not post-quantum; 800 B on the wire, both sides on one core |

Raw output: [`results/`](results/).

## Reading the numbers

- A post-quantum key exchange (ML-KEM-768) costs tens of microseconds; a post-quantum signature (ML-DSA-65)
  about a millisecond on the slowest node and under half a millisecond on the fastest processor measured. On one core
  that is about a thousand to tens of thousands of operations per second — post-quantum cryptography is not the
  bottleneck of a protected operation.
- A full hybrid TLS 1.3 handshake (X25519MLKEM768) costs between about the same CPU as a classical one and one
  and a half times as much, depending on the machine and the build; the visible difference is size on the wire (~3 KB instead of ~0.8 KB), because ML-KEM keys and ciphertexts are larger.
- In FIPS mode, key generation runs an additional self-check (pairwise consistency test), so ML-KEM key
  generation is slower there; other operations are close to the default build.
- Classical X25519 alone is not an approved FIPS key exchange, so the FIPS build does not offer it.

## Reproduce

```
cd tools/pq-bench
cargo run --release -- --json my-result.json
# one thread and all cores side by side:
cargo run --release -- --all-cores --json my-result.json
# FIPS 140-3 validated module (needs CMake, Go and Clang):
cargo run --release --features fips -- --json my-result-fips.json
```

Results from other machines are welcome as pull requests to `benchmarks/results/`.
