# sineclave-pq-bench

A small, self-contained benchmark of the standard primitives Sineclave builds on:

| Group | What is measured | Library |
|---|---|---|
| ML-KEM (FIPS 203) | ML-KEM-768 keygen, encapsulation, decapsulation | `fips203` (pure Rust) and AWS-LC |
| ML-DSA (FIPS 204) | ML-DSA-44 and ML-DSA-65 keygen, sign, verify | `fips204` (pure Rust) |
| AEAD | AES-256-GCM, 1 KiB and 64 KiB | AWS-LC |
| Hash | SHA-256 and SHA3-256 over 1 MiB | AWS-LC, `sha3` |
| TLS 1.3 | full handshake with X25519MLKEM768, SECP256R1MLKEM768 (hybrid post-quantum) and classical groups | `rustls` on AWS-LC |

It contains no Sineclave protocol code — only calls to public libraries — so anyone can check what it does.

```
cargo run --release                          # table on screen
cargo run --release -- --json result.json    # also save JSON
cargo run --release -- --quick               # fewer repetitions
cargo run --release -- --all-cores           # also: one thread against all logical CPUs
cargo run --release --features fips          # FIPS 140-3 validated AWS-LC module, in FIPS mode
```

## NIST test vectors

Speed says nothing if the answer is wrong. With `--vectors` the program runs the official test vectors NIST publishes
for FIPS 203 and FIPS 204 on the same libraries, instead of timing them. The vectors are not copied here; take them
from NIST, at the version we used (Linux, macOS or Git Bash):

```sh
mkdir -p nist
for f in ML-KEM-keyGen-FIPS203 ML-KEM-encapDecap-FIPS203 ML-DSA-keyGen-FIPS204 ML-DSA-sigGen-FIPS204 ML-DSA-sigVer-FIPS204; do
  curl -fsS -o nist/$f.json https://raw.githubusercontent.com/usnistgov/ACVP-Server/3adf0837732eab0f801b387692b2db2166687208/gen-val/json-files/$f/internalProjection.json
done
cargo run --release -- --vectors nist                   # also with: --features fips
```

The program compares the SHA-256 of each file with the version it was tested with and says if it is another one.

| ML-KEM-768, ML-DSA-44 and ML-DSA-65, 2 January 2027 | Result |
|---|---|
| Ordinary build | 380 of 380 passed |
| Build on the FIPS 140-3 validated AWS-LC module | 380 of 380 passed |

Covered: key generation, encapsulation, decapsulation with altered ciphertexts, refusal of malformed public keys,
signing, and verification with forged signatures. 330 of the tests have the answer given by NIST; in the other 50,
two independently written libraries check each other's signatures. Not covered: the pre-hash and internal variants of
ML-DSA and the check of malformed private keys of ML-KEM. ML-DSA signing and verification in AWS-LC are checked only
against the other library, because its interface takes no context string.

This shows that the public libraries compute what the standards prescribe. It is not a validation by NIST, and it says
nothing about the rest of Sineclave.

## Method

Each operation is run in batches after a warm-up; the reported value is the median time per
operation over the batches, on a single thread. The TLS handshake runs both client and server in one thread,
in memory (no network), with a self-signed ECDSA P-256 certificate.

Licence: Apache-2.0 (this tool only; see [LICENSE](LICENSE)).
