# Try it: Sineclave Store Node

**Post-quantum encryption of your files, on a server that keeps no key.**

A small public test server and one script. Your file is protected with post-quantum cryptography **on your
computer**, before it leaves it. No account, no registration.

- The file is encrypted with ML-KEM-768 (NIST FIPS 203) and AES-256-GCM. The server receives ciphertext only and
  never sees your keys, your file or its name.
- Every request is signed with your ML-DSA-65 key (NIST FIPS 204). No password or token is ever sent, so recorded
  network traffic gives nobody access later.
- The server signs a receipt for every stored object with ML-DSA-65.

## Use it

The quickest way is in your browser, with nothing to install: <https://sineclave.com/try/>. The script below does
the same from the command line, with the same keys and file format.

You need Python 3 and the file `sineclave_store.py` from this folder.

```
python sineclave_store.py keygen
python sineclave_store.py put report.pdf
python sineclave_store.py list
python sineclave_store.py get <ID>
```

The script needs four public Python packages (`cryptography`, `kyber-py`, `dilithium-py`, `certifi`). If one is
missing, it offers to install it with pip.

A stored file is downloaded once: after `get`, it is removed from the server.

Server state and limits: `python sineclave_store.py status`, or <https://store.sineclave.com/>.

## Check the receipt

```
python sineclave_store.py verify <ID>
```

`verify` checks the server's signature on your object's ID, checksum, size and times, using an independent
implementation of the standard.

## Check the encryption with other tools

You do not have to trust this script. Download the ciphertext exactly as the server stored it, and decrypt it with
any implementation of NIST FIPS 203:

```
python sineclave_store.py get <ID> --raw            # saves <ID>.scs1, removes it from the server
python sineclave_store.py export-key > my-key.hex   # your ML-KEM-768 private key; keep it secret
```

Layout of the file: `SCS1` (4 bytes) | ML-KEM-768 ciphertext (1088 bytes) | nonce (12 bytes) | AES-256-GCM
ciphertext with tag. The first 1092 bytes are the associated data. A complete, independent decryption:

```python
import json, sys
from kyber_py.ml_kem import ML_KEM_768
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

blob = open(sys.argv[1], "rb").read()                       # the .scs1 file
private_key = bytes.fromhex(open(sys.argv[2]).read().strip())  # my-key.hex
assert blob[:4] == b"SCS1"
kem_ct, nonce, ct = blob[4:1092], blob[1092:1104], blob[1104:]
secret = ML_KEM_768.decaps(private_key, kem_ct)             # post-quantum step
plain = AESGCM(secret).decrypt(nonce, ct, blob[:1092])
n = int.from_bytes(plain[:2], "big")
info = json.loads(plain[2:2 + n])                           # original file name and size
open("decrypted-" + info["name"], "wb").write(plain[2 + n:])
print("decrypted", info)
```

Without the ML-KEM private key the file cannot be opened: there is no other key anywhere.

## Limits

This is a test service, open to everyone and limited on purpose:

- up to 10 MB per file; every file is deleted after you download it, and after 24 hours at the latest
- a limited number of uploads and a limited amount of data per network address
- under heavy load the server pauses new uploads for a short time and says so; downloads keep working
- no guarantee of availability; the service can be unavailable or closed at any time

Do not store anything you cannot afford to lose. Keep `~/.sineclave-store/key.json` and your password; without them
nobody can decrypt your files, including us.

## Fair use

Use the test server for lawful content only. We cannot read what you store, so we cannot review it; an object
reported to us by its ID can be removed. Report misuse, or a security issue, to info@marant.hr.

The server uses your network address only to apply the limits above and to protect the service. It asks for no name,
e-mail or account. Privacy notice: <https://sineclave.com/privacy/>.

## On your own servers

This page uses our test server. In a deployment, the storage server is yours:

- Your data stays on your own servers. Sineclave holds no data, so capacity is whatever storage you provide.
- Run as many storage servers as you need; each one is admitted and can be shut off on its own.

## Scope

The script uses standard algorithms from public libraries and talks to the test server only. It is a demonstration
of post-quantum protection of data at rest; how the server works without keeping a key is not part of this repository.
