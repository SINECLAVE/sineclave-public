# The public log: check it yourself

Every time-stamp and every signature issued by Sineclave Trust Node is written to a public log. The log is
append-only: each new state is signed, and a later state can be checked against an earlier one, so an entry cannot
be altered or removed without that showing.

There are two ways to check it. Both do the same thing, and both run on your side.

**In your browser**, with nothing to install: <https://sineclave.com/verify/>

**With one script**, without relying on our website:

```sh
python sineclave_verify_log.py                 # check the log
python sineclave_verify_log.py contract.pdf    # check the log, then look the file up in it
python sineclave_verify_log.py --list          # check the log and print every entry
```

You need Python 3.8 or newer. The script uses three public packages (`cryptography`, `dilithium-py`, `certifi`) and
offers to install any that are missing.

## What is checked

1. The current state of the log carries a valid classical signature (ECDSA P-384) and a valid post-quantum
   signature (ML-DSA-65, NIST FIPS 204).
2. Both signatures come from the Trust Node keys whose fingerprints are listed below.
3. Every entry matches the signed state. The log is a Merkle tree hashed as in RFC 9162 (Certificate
   Transparency): leaf = SHA-256(0x00 ‖ entry), node = SHA-256(0x01 ‖ left ‖ right).
4. Nothing your computer saw on an earlier run has been changed or removed. The script remembers the last state it
   verified in `~/.sineclave-verify-log.json`.

For a file, the script computes its fingerprints on your computer and looks them up in the log. The file is never
sent. A file changed by a single byte has a different fingerprint and is not found. Give it the file itself, not the
`.tsr` saved next to it; if you do give it a time-stamp token, the script says so, looks the token up and prints the
fingerprint of the file the token covers.

Example output:

```
Log https://trustnode.sineclave.com (trustnode1), signed state: 1 entry at 2026-12-04 10:41:14 UTC
  [OK  ] signed with the Trust Node keys named in this script
  [OK  ] classical signature (ECDSA P-384)
  [OK  ] post-quantum signature (ML-DSA-65)
  [OK  ] every entry matches the signed state (root 2ec317949e39cfd1...)
  Note in the first entry (2026-12-04 10:38:05 UTC): Demo log restarted on 4 December 2026. The earlier demo log held internal test entries only. The earlier log had 3 entries.
```

Exit code: `0` the log verified and every file given was found, `1` a file was not found, `2` the log did not verify
or could not be read.

## Key fingerprints

SHA-256 of the two public keys that sign the log of `trustnode1`:

    ECDSA P-384   a33186f057d9d39ce9b7ac4410df6569e712a3bf9b998555b5254a962aee85f0
    ML-DSA-65     af44ec23f4aadecf6fdb1dc4c5d010c509bce97ef6c32de1042aa91e5f5290f1

The same fingerprints are written into the script and into the page at sineclave.com/verify. If you rely on a
result, compare them here and there.

## What an entry holds

The time, the kind of entry and a fingerprint of the file. A file name appears only when the signer chose to
publish it. The file itself is never in the log.

## Limits

- The script looks a file up in the log. A signature file (`.p7s`) or time-stamp token (`.tsr`) you hold is a
  standard format and is checked with OpenSSL; see [`../verify-timestamp/`](../verify-timestamp/).
- This is a public demonstration service. Its log was restarted on 4 December 2026, and its first entry says so.
- The log server limits the number of requests per network address.
