#!/usr/bin/env python3
"""
sineclave_store.py - post-quantum encryption of your files, on a server that keeps no key.

Your file is encrypted on your computer before it leaves it. The server receives ciphertext only and
never sees your keys or your file name. You can download the file again until it expires.

    python sineclave_store.py keygen                 create your keys (once)
    python sineclave_store.py put FILE               encrypt FILE locally and store it
    python sineclave_store.py get ID [-o OUTPUT]     download, verify, decrypt - then remove it from the server
    python sineclave_store.py get ID --raw           download the ciphertext as stored, without decrypting it
    python sineclave_store.py list                   what you have stored, and when it expires
    python sineclave_store.py delete ID              delete it from the server now
    python sineclave_store.py export-key             print your ML-KEM-768 private key (to decrypt with other tools)
    python sineclave_store.py status                 server availability and limits
    python sineclave_store.py verify ID              check the server's signed receipt

The script needs four public Python packages (cryptography, kyber-py, dilithium-py, certifi). If one is
missing it offers to install it with pip.

Cryptography used (all standard, nothing proprietary):
  * ML-KEM-768 (NIST FIPS 203) - a fresh secret for every file, sealed to your public key
  * AES-256-GCM - the file itself, with that secret as the key
  * ML-DSA-65 (NIST FIPS 204) - every request is signed with your key; the server signs a receipt
  * scrypt + AES-256-GCM - your private keys on disk, under your password
No password, token or other lasting secret is ever sent to the server: requests are authorised by a
signature, so recorded network traffic gives nobody access later.

A stored file can be downloaded once: after "get" it is removed from the server.
Limits of the test server: see "status". Objects are deleted automatically when they expire.
The same in your browser, with nothing to install: https://sineclave.com/try/
Privacy notice: https://sineclave.com/privacy/
This is a test service. Do not store anything you cannot afford to lose.
"""
import argparse
import getpass
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SERVER = os.environ.get("SINECLAVE_STORE_URL", "https://store.sineclave.com").rstrip("/")
HOME = Path(os.environ.get("SINECLAVE_STORE_HOME") or (Path.home() / ".sineclave-store"))
MAGIC = b"SCS1"
KEM_CT = 1088          # ML-KEM-768 ciphertext length
PACKAGES = {"cryptography": "cryptography", "kyber_py": "kyber-py", "dilithium_py": "dilithium-py", "certifi": "certifi"}


def die(msg):
    sys.exit("error: " + msg)


def ensure_packages():
    """Offer to install the public packages this script needs (asks first, uses pip of this Python)."""
    missing = []
    for module, pip_name in PACKAGES.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    if not missing:
        return
    line = f"{sys.executable} -m pip install " + " ".join(missing)
    print("This script needs: " + ", ".join(missing))
    if os.environ.get("SINECLAVE_STORE_YES") != "1":
        try:
            answer = input(f"Install now?  ({line})  [y/N]: ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            die("install them yourself and run again:  " + line)
    if subprocess.call([sys.executable, "-m", "pip", "install", *missing]) != 0:
        die("pip failed - install manually:  " + line)


def kem():
    from kyber_py.ml_kem import ML_KEM_768
    return ML_KEM_768


def dsa():
    from dilithium_py.ml_dsa import ML_DSA_65
    return ML_DSA_65


def aesgcm(key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key)


def password(confirm=False):
    p = os.environ.get("SINECLAVE_STORE_PASSWORD")
    if p:
        return p
    p = getpass.getpass("Password for your private keys: ")
    if confirm:
        if len(p) < 10:
            die("use at least 10 characters")
        if getpass.getpass("Repeat password: ") != p:
            die("passwords do not match")
    return p


def kdf(pw, salt):
    return hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 15, r=8, p=1, maxmem=2 ** 26, dklen=32)


def key_file():
    return HOME / "key.json"


def load_public():
    if not key_file().exists():
        die("no keys yet - run:  python sineclave_store.py keygen")
    return json.loads(key_file().read_text())


def load_private(k):
    """Returns (ML-KEM decapsulation key, ML-DSA signing key)."""
    salt, nonce, ct = (bytes.fromhex(k["private"][x]) for x in ("salt", "nonce", "ct"))
    try:
        j = json.loads(aesgcm(kdf(password(), salt)).decrypt(nonce, ct, b"SCS1-private"))
    except Exception:
        die("wrong password")
    return bytes.fromhex(j["kem"]), bytes.fromhex(j["sign"])


def signed_headers(k, sign_key, method, what):
    """Authorise one request: sign 'SCS-AUTH/1|METHOD|what|time' with ML-DSA-65. Nothing reusable is sent."""
    ts = int(time.time() * 1000)
    sig = dsa().sign(sign_key, f"SCS-AUTH/1|{method}|{what}|{ts}".encode())
    return {"X-Pk": k["sign_public"], "X-Ts": str(ts), "X-Potpis": sig.hex()}


_TLS = None


def tls_context():
    """Verify the server against the certifi root list (same on every system).

    The operating system's own list can hold expired entries that make verification fail."""
    global _TLS
    if _TLS is None:
        import ssl
        try:
            import certifi
            _TLS = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            _TLS = ssl.create_default_context()
    return _TLS


def http(method, path, body=None, headers=None, timeout=120, fatal=True):
    req = urllib.request.Request(SERVER + path, data=body, method=method, headers=headers or {})
    if body is not None:
        req.add_header("Content-Type", "application/octet-stream")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except urllib.error.URLError as e:
        if not fatal:
            return 0, b""
        die(f"cannot reach {SERVER}: {e.reason}")


def explain(code, raw):
    try:
        j = json.loads(raw)
        text, code_name = j.get("poruka") or j.get("greska") or "", j.get("greska") or ""
    except Exception:
        text, code_name = "", ""
    hints = {401: "the server rejected the signature (check your computer's clock)", 403: "an access code is required (--code)",
             404: "no such object (wrong ID, expired, deleted, or stored with another key)", 413: "file too large for this server",
             415: "the server accepts only files encrypted by this script", 503: "the server is NOT AVAILABLE right now - try again later",
             429: "too many requests from your address - try again later", 507: "the server is full - try again later"}
    if code == 429 and text:      # the server says which limit was reached
        die(f"{text} - try again later (HTTP 429)")
    if code == 503 and code_name in ("opterecen", "zauzeto") and text:
        die(f"{text} (HTTP 503)")
    die(f"{hints.get(code, text or 'request failed')} (HTTP {code})")


def receipts_dir():
    d = HOME / "receipts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_receipt(obj_id):
    p = receipts_dir() / f"{obj_id}.json"
    if not p.exists():
        cand = [x for x in list(receipts_dir().glob("*.json")) + list(receipts_dir().glob("retrieved/*.json")) if x.stem.startswith(obj_id)]
        if len(cand) != 1:
            die("unknown ID - see:  python sineclave_store.py list")
        p = cand[0]
    return json.loads(p.read_text())


def cmd_keygen(_):
    if key_file().exists():
        die(f"keys already exist: {key_file()}")
    HOME.mkdir(parents=True, exist_ok=True)
    ek, dk = kem().keygen()
    vk, sk = dsa().keygen()
    salt, nonce = os.urandom(16), os.urandom(12)
    secret = json.dumps({"kem": dk.hex(), "sign": sk.hex()}).encode()
    ct = aesgcm(kdf(password(confirm=True), salt)).encrypt(nonce, secret, b"SCS1-private")
    key_file().write_text(json.dumps({"v": 2, "public": ek.hex(), "sign_public": vk.hex(),
                                      "private": {"kdf": "scrypt-32768-8-1", "salt": salt.hex(), "nonce": nonce.hex(), "ct": ct.hex()}}, indent=1))
    try:
        os.chmod(key_file(), 0o600)
    except OSError:
        pass
    print(f"Keys created: {key_file()}")
    print("Keep this file and remember the password. Without them your stored files cannot be decrypted by anyone.")


def cmd_put(a):
    k = load_public()
    src = Path(a.file)
    if not src.is_file():
        die(f"not a file: {src}")
    _, sign_key = load_private(k)
    data = src.read_bytes()
    shared, kem_ct = kem().encaps(bytes.fromhex(k["public"]))
    # the file name travels inside the ciphertext, so the server never sees it
    inner = json.dumps({"name": src.name, "size": len(data)}).encode()
    plain = len(inner).to_bytes(2, "big") + inner + data
    nonce = os.urandom(12)
    blob = MAGIC + kem_ct + nonce + aesgcm(shared).encrypt(nonce, plain, MAGIC + kem_ct)
    digest = hashlib.sha256(blob).hexdigest()
    headers = signed_headers(k, sign_key, "POST", digest)
    if a.code:
        headers["X-Kod"] = a.code
    code, raw = http("POST", "/spremi", blob, headers)
    if code != 201:
        explain(code, raw)
    r = json.loads(raw)
    if r["sha256"] != digest:
        die("the server stored something else than was sent (checksum mismatch)")
    r["name"], r["server"] = src.name, SERVER
    (receipts_dir() / f"{r['id']}.json").write_text(json.dumps(r, indent=1))
    print(f"Stored. ID: {r['id']}")
    print(f"Expires: {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['istjece_ms'] / 1000))}")
    print(f"Download again with:  python sineclave_store.py get {r['id'][:8]}")


def remove_after_get(r, k, sign_key):
    """A stored file is downloaded once: ask the server to delete it now. If that fails, the server removes it shortly anyway."""
    code, _ = http("DELETE", "/obrisi/" + r["id"], headers=signed_headers(k, sign_key, "DELETE", r["id"]), fatal=False)
    src = receipts_dir() / f"{r['id']}.json"
    if src.exists():      # keep the receipt (for "verify"), but out of "list"
        (receipts_dir() / "retrieved").mkdir(exist_ok=True)
        src.replace(receipts_dir() / "retrieved" / src.name)
    print("Removed from the server." if code in (200, 404) else "The server will remove it within a few minutes.")


def cmd_get(a):
    r = load_receipt(a.id)
    k = load_public()
    kem_key, sign_key = load_private(k)
    code, blob = http("GET", "/preuzmi/" + r["id"], headers=signed_headers(k, sign_key, "GET", r["id"]))
    if code != 200:
        explain(code, blob)
    if hashlib.sha256(blob).hexdigest() != r["sha256"]:
        die("downloaded data does not match the receipt (checksum mismatch)")
    if blob[:4] != MAGIC or len(blob) < 4 + KEM_CT + 12 + 16:
        die("not a file created by this script")
    if a.raw:
        out = Path(a.output) if a.output else Path(r["id"][:8] + ".scs1")
        out.write_bytes(blob)
        print(f"Ciphertext saved to: {out}  ({len(blob)} bytes, exactly as stored on the server)")
        print("Layout: 'SCS1' | ML-KEM-768 ciphertext (1088 bytes) | nonce (12) | AES-256-GCM. See the README to decrypt it with other tools.")
        remove_after_get(r, k, sign_key)
        return
    kem_ct, nonce, ct = blob[4:4 + KEM_CT], blob[4 + KEM_CT:16 + KEM_CT], blob[16 + KEM_CT:]
    shared = kem().decaps(kem_key, kem_ct)
    try:
        plain = aesgcm(shared).decrypt(nonce, ct, MAGIC + kem_ct)
    except Exception:
        die("decryption failed (different key, or the data was changed)")
    n = int.from_bytes(plain[:2], "big")
    inner, data = json.loads(plain[2:2 + n]), plain[2 + n:]
    out = Path(a.output) if a.output else Path(Path(inner["name"]).name)
    if out.exists() and not a.output:
        out = out.with_name(out.stem + ".downloaded" + out.suffix)
    out.write_bytes(data)
    print(f"Decrypted to: {out}  ({len(data)} bytes)")
    remove_after_get(r, k, sign_key)


def cmd_export_key(_):
    k = load_public()
    print("This prints your ML-KEM-768 private (decapsulation) key. Anyone who has it can decrypt your stored files.", file=sys.stderr)
    if os.environ.get("SINECLAVE_STORE_YES") != "1":
        try:
            if input("Print it? [y/N]: ").strip().lower() not in ("y", "yes"):
                die("cancelled")
        except EOFError:
            die("cancelled")
    kem_key, _ = load_private(k)
    print(kem_key.hex())


def cmd_list(_):
    rows = sorted((json.loads(p.read_text()) for p in receipts_dir().glob("*.json")), key=lambda r: r["spremljeno_ms"])
    now = time.time() * 1000
    if not rows:
        print("Nothing stored yet.")
    for r in rows:
        left = (r["istjece_ms"] - now) / 3600000
        state = f"expires in {left:.1f} h" if left > 0 else "expired"
        print(f"{r['id'][:8]}  {r.get('name', '?'):30.30}  {r['velicina']:>9} B  {state}")


def cmd_delete(a):
    r = load_receipt(a.id)
    k = load_public()
    _, sign_key = load_private(k)
    code, raw = http("DELETE", "/obrisi/" + r["id"], headers=signed_headers(k, sign_key, "DELETE", r["id"]))
    if code not in (200, 404):
        explain(code, raw)
    (receipts_dir() / f"{r['id']}.json").unlink(missing_ok=True)
    print("Deleted." if code == 200 else "Already gone from the server (expired or deleted).")


def server_status():
    code, raw = http("GET", "/stanje", timeout=20)
    if code != 200:
        explain(code, raw)
    return json.loads(raw)


def cmd_status(_):
    s = server_status()
    label = "AVAILABLE" if s["stanje"] == "dostupan" else "NOT AVAILABLE - try again later; stored objects are kept"
    if s["stanje"] == "dostupan" and s.get("opterecenje") == "visoko":
        label = "UNDER HEAVY LOAD - new uploads are paused for a short time, downloads work"
    print(f"Server:   {SERVER}  ({s['ime']}, version {s['verzija']})")
    print(f"State:    {label}")
    g = s["granice"]
    print(f"Limits:   {g['max_bajtova'] // (1024 * 1024)} MB per object, deleted after {g['rok_s'] // 3600} h, access: "
          f"{'open' if s['pristup'] == 'javno' else 'code required'}")
    ras = s.get("raspored") or {}
    if ras.get("trajanje_min"):
        print(f"Schedule: not available every day at {ras['nedostupan_utc']} UTC for {ras['trajanje_min']} minutes")


def cmd_verify(a):
    r = load_receipt(a.id)
    pinned = HOME / "server_receipt_key.json"
    pk = server_status()["potvrda"]["pk"]
    if not pk:
        die("the server has not published its receipt key yet")
    known = json.loads(pinned.read_text()) if pinned.exists() else {}
    if SERVER in known and known[SERVER] != pk:
        print("WARNING: the server's receipt key changed since you first used it.")
    known.setdefault(SERVER, pk)
    HOME.mkdir(parents=True, exist_ok=True)
    pinned.write_text(json.dumps(known, indent=1))
    msg, sig = r["potvrda"]["poruka"].encode(), bytes.fromhex(r["potvrda"]["potpis"])
    ok = any(dsa().verify(bytes.fromhex(key), msg, sig) for key in {pk, known[SERVER]})
    covers = r["id"] in r["potvrda"]["poruka"] and r["sha256"] in r["potvrda"]["poruka"]
    if ok and covers:
        print("Receipt is valid: the server signed this object's ID, checksum, size and times (ML-DSA-65).")
    else:
        die("receipt does NOT verify")


def main():
    p = argparse.ArgumentParser(description="Store a file with post-quantum protection on the Sineclave test server.",
                                epilog=f"Server: {SERVER}")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("keygen").set_defaults(f=cmd_keygen)
    x = s.add_parser("put"); x.add_argument("file"); x.add_argument("--code", default=os.environ.get("SINECLAVE_STORE_CODE", "")); x.set_defaults(f=cmd_put)
    x = s.add_parser("get"); x.add_argument("id"); x.add_argument("-o", "--output"); x.add_argument("--raw", action="store_true", help="save the ciphertext as stored, do not decrypt"); x.set_defaults(f=cmd_get)
    s.add_parser("export-key").set_defaults(f=cmd_export_key)
    s.add_parser("list").set_defaults(f=cmd_list)
    x = s.add_parser("delete"); x.add_argument("id"); x.set_defaults(f=cmd_delete)
    s.add_parser("status").set_defaults(f=cmd_status)
    x = s.add_parser("verify"); x.add_argument("id"); x.set_defaults(f=cmd_verify)
    a = p.parse_args()
    if a.cmd not in ("list", "status"):
        ensure_packages()
    a.f(a)


if __name__ == "__main__":
    main()
