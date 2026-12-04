#!/usr/bin/env python3
"""
sineclave_verify_log.py - check the public log of Sineclave Trust Node, and look files up in it.

Every time-stamp and every signature issued by Sineclave Trust Node is written to a public log. This script
downloads the log and checks it on your computer:

  1. both signatures on the current state of the log: ECDSA P-384 and ML-DSA-65 (NIST FIPS 204);
  2. that they come from the Trust Node keys whose fingerprints are written in this file (and in the README);
  3. that every entry matches the signed state (a Merkle tree, hashed as in RFC 9162 / Certificate Transparency);
  4. that nothing this computer saw on an earlier run has been changed or removed.

Give it files and it also tells you whether each one was time-stamped or signed. Only fingerprints are compared;
the files are read on your computer and never sent. Give it the file itself; if you give it a time-stamp token
(.tsr) instead, it looks the token up and tells you which file fingerprint the token covers.

    python sineclave_verify_log.py                   check the log
    python sineclave_verify_log.py contract.pdf      check the log, then look the file up in it

The same checks run in your browser at https://sineclave.com/verify/

Needs Python 3.8+ and three public packages (cryptography, dilithium-py, certifi); if one is missing the script
offers to install it with pip. Exit code: 0 = log verified (and every file given was found), 1 = a file was not
found, 2 = the log did NOT verify or could not be read.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

LOG = os.environ.get("SINECLAVE_LOG_URL", "https://trustnode.sineclave.com").rstrip("/")
NAME = os.environ.get("SINECLAVE_LOG_NAME", "trustnode1")
# SHA-256 fingerprints of the two public keys that sign the log
KEY_EC = os.environ.get("SINECLAVE_LOG_KEY_EC", "a33186f057d9d39ce9b7ac4410df6569e712a3bf9b998555b5254a962aee85f0")
KEY_PQ = os.environ.get("SINECLAVE_LOG_KEY_PQ", "af44ec23f4aadecf6fdb1dc4c5d010c509bce97ef6c32de1042aa91e5f5290f1")
SEEN = Path(os.environ.get("SINECLAVE_LOG_SEEN") or (Path.home() / ".sineclave-verify-log.json"))
PACKAGES = {"cryptography": "cryptography", "dilithium_py": "dilithium-py", "certifi": "certifi"}
PAGE = 1000
KIND = {"zig": "Time-stamp", "potpis": "Signature", "novi_pocetak": "Log restarted", "novi_kljuc": "Signing key added",
        "custody": "Custody signature"}


class Failed(Exception):
    pass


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
    if os.environ.get("SINECLAVE_YES") != "1":
        try:
            answer = input(f"Install now?  ({line})  [y/N]: ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            sys.exit("error: install them yourself and run again:  " + line)
    if subprocess.call([sys.executable, "-m", "pip", "install", *missing]) != 0:
        sys.exit("error: pip failed - install manually:  " + line)


def get(path):
    import ssl
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(urllib.request.Request(LOG + path), timeout=60, context=ctx) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Failed("the log server is limiting requests from your network address; try again in a minute")
        raise Failed(f"the log server answered {e.code}")
    except urllib.error.URLError as e:
        raise Failed(f"cannot reach {LOG}: {e.reason}")


def sha256(b):
    return hashlib.sha256(b).digest()


def merkle_root(leaves, n):
    """Root of the tree over the first n leaf hashes (RFC 9162, section 2.1.1)."""
    if n == 0:
        return sha256(b"")
    stack = []                                        # complete subtrees, left to right: (hash, size)
    for i in range(n):
        h, size = leaves[i], 1
        while stack and stack[-1][1] == size:
            h, size = sha256(b"\x01" + stack.pop()[0] + h), size * 2
        stack.append((h, size))
    r = stack.pop()[0]
    while stack:
        r = sha256(b"\x01" + stack.pop()[0] + r)
    return r


def check_head(head):
    """-> (keys_ok, ecdsa_ok, mldsa_ok)"""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from dilithium_py.ml_dsa import ML_DSA_65
    msg = f"SINECLAVE-LOG/1|{head['ime']}|{head['n']}|{head['t']}|{head['korijen']}".encode()
    pk_ec, pk_pq = bytes.fromhex(head["pk_ec"]), bytes.fromhex(head["pk_pq"])
    keys = head["ime"] == NAME and sha256(pk_ec).hex() == KEY_EC and sha256(pk_pq).hex() == KEY_PQ
    try:
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP384R1(), pk_ec).verify(
            bytes.fromhex(head["pot_ec"]), msg, ec.ECDSA(hashes.SHA384()))
        ecdsa = True
    except (InvalidSignature, ValueError):
        ecdsa = False
    try:
        mldsa = ML_DSA_65.verify(pk_pq, msg, bytes.fromhex(head["pot_pq"])) is True
    except Exception:
        mldsa = False
    return keys, ecdsa, mldsa


def when(ms):
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(ms / 1000))


def plural(n):
    return f"{n} entry" if n == 1 else f"{n} entries"


def load(head_file=None, entries_file=None):
    """Download (or read) the head and the entries, check everything. -> (head, entries); raises Failed."""
    head = json.loads(Path(head_file).read_text(encoding="utf-8") if head_file else get("/log/glava"))
    n = head["n"]
    if entries_file:
        lines = [x for x in Path(entries_file).read_text(encoding="utf-8").split("\n") if x][:n]
    else:
        lines = []
        while len(lines) < n:
            part = [x for x in get(f"/log/zapisi?od={len(lines)}&koliko={min(PAGE, n - len(lines))}").split("\n") if x]
            if not part:
                break
            lines += part[:n - len(lines)]
    entries = [json.loads(x) for x in lines]
    leaves = [sha256(b"\x00" + x.encode("utf-8")) for x in lines]
    ordered = len(lines) == n and all(e.get("i") == i for i, e in enumerate(entries))
    root_ok = ordered and merkle_root(leaves, n).hex() == head["korijen"]
    keys, ecdsa, mldsa = check_head(head)
    mark = lambda ok: "OK  " if ok else "FAIL"
    print(f"Log {LOG} ({head['ime']}), signed state: {plural(n)} at {when(head['t'])}")
    print(f"  [{mark(keys)}] signed with the Trust Node keys named in this script")
    print(f"  [{mark(ecdsa)}] classical signature (ECDSA P-384)")
    print(f"  [{mark(mldsa)}] post-quantum signature (ML-DSA-65)")
    print(f"  [{mark(root_ok)}] every entry matches the signed state (root {head['korijen'][:16]}...)")
    good = keys and ecdsa and mldsa and root_ok
    seen = None
    try:
        seen = json.loads(SEEN.read_text(encoding="utf-8")).get(LOG + "|" + NAME)
    except Exception:
        pass
    if good and seen:
        if seen["n"] <= n and merkle_root(leaves, seen["n"]).hex() == seen["root"]:
            print(f"  [OK  ] nothing this computer saw on {when(seen['t'])} ({plural(seen['n'])}) has been changed or removed")
        elif entries and entries[0].get("vrsta") == "novi_pocetak" and entries[0]["t"] > seen["t"]:
            print(f"  [NOTE] the log was restarted after your last run on {when(seen['t'])}; its first entry says so")
        else:
            print(f"  [FAIL] the log does NOT contain what this computer saw on {when(seen['t'])}: history has been changed")
            good = False
    if entries and entries[0].get("vrsta") == "novi_pocetak":
        e = entries[0]
        print(f"  Note in the first entry ({when(e['t'])}): {e.get('napomena', '')} The earlier log had {plural(e.get('prethodni_n', 0))}.")
    if not good:
        raise Failed("the log did NOT verify")
    try:
        all_seen = {}
        try:
            all_seen = json.loads(SEEN.read_text(encoding="utf-8"))
        except Exception:
            pass
        all_seen[LOG + "|" + NAME] = {"n": n, "root": head["korijen"], "t": head["t"]}
        SEEN.write_text(json.dumps(all_seen), encoding="utf-8")
    except OSError:
        pass
    return head, entries


def _tlv(b, o):
    tag, l, s = b[o], b[o + 1], o + 2
    if l & 0x80:
        n = l & 0x7F
        l, s = int.from_bytes(b[s:s + n], "big"), s + n
    if s + l > len(b):
        raise ValueError("not DER")
    return tag, s, s + l


def _children(b, start, end):
    out, o = [], start
    while o < end:
        t = _tlv(b, o)
        out.append(t)
        o = t[2]
    return out


def token_of(b):
    """If the bytes are an RFC 3161 time-stamp reply or token: (signed statement, hash of the file it covers); else None."""
    try:
        if not 200 <= len(b) <= 65536 or b[0] != 0x30:
            return None
        top = _tlv(b, 0)
        kids = _children(b, top[1], top[2])
        token = top
        if len(kids) > 1 and kids[0][0] == 0x30 and b[kids[0][1]] == 0x02:      # a full reply: status first
            token = kids[1]
        signed = _children(b, *_children(b, token[1], token[2])[1][1:])[0]       # ContentInfo -> [0] -> SignedData
        encap = _children(b, signed[1], signed[2])[2]
        octets = _children(b, *_children(b, encap[1], encap[2])[1][1:])[0]       # OCTET STRING holding TSTInfo
        info = b[octets[1]:octets[2]]
        f = _children(info, *_tlv(info, 0)[1:])
        imp = _children(info, f[2][1], f[2][2])
        if f[1][0] != 0x06 or imp[1][0] != 0x04:
            return None
        return info, info[imp[1][1]:imp[1][2]].hex()
    except (ValueError, IndexError):
        return None


def look_up(path, entries):
    """Print what the log holds for this file. -> True if found."""
    if os.path.getsize(path) <= 65536:
        tok = token_of(Path(path).read_bytes())
        if tok:
            tst = hashlib.sha256(tok[0]).hexdigest()
            hit = [e for e in entries if e.get("vrsta") == "zig" and e.get("tst_sha256") == tst]
            print(f"{path}\n  [NOTE] this is a time-stamp token, not the file it was made for")
            if hit:
                print(f"  [OK  ] the token is in the log: issued on {when(hit[0]['t'])}, entry #{hit[0]['i']}")
            else:
                print("  [NONE] the log has no entry for this token")
            print(f"  It covers a file with the fingerprint {tok[1]}")
            return bool(hit)
    h = {a: hashlib.new(a) for a in ("sha256", "sha384", "sha512")}
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            for x in h.values():
                x.update(block)
    d = {a: x.hexdigest() for a, x in h.items()}
    found = [e for e in entries if (e.get("vrsta") == "potpis" and e.get("sha384") == d["sha384"])
             or (e.get("vrsta") == "zig" and e.get("sazetak") in d.values())]
    print(f"{path}\n  SHA-384: {d['sha384']}")
    for e in found:
        name = f", recorded name: {e['naziv']}" if e.get("vrsta") == "potpis" and e.get("naziv") else ""
        print(f"  [OK  ] {'time-stamped' if e['vrsta'] == 'zig' else 'signed'} on {when(e['t'])}, entry #{e['i']}{name}")
    if not found:
        print("  [NONE] no time-stamp and no signature for this exact file in the log")
    return bool(found)


def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    ensure_packages()
    list_all = "--list" in argv
    files = [a for a in argv if a != "--list"]
    try:
        _, entries = load(os.environ.get("SINECLAVE_LOG_HEAD_FILE"), os.environ.get("SINECLAVE_LOG_ENTRIES_FILE"))
    except Failed as e:
        print("error: " + str(e), file=sys.stderr)
        return 2
    except (ValueError, KeyError, TypeError) as e:
        print(f"error: the log server sent something that is not a log ({type(e).__name__})", file=sys.stderr)
        return 2
    if list_all:
        for e in entries:
            fp = e.get("sha384") or e.get("sazetak") or e.get("napomena") or ""
            name = f" · {e['naziv']}" if e.get("vrsta") == "potpis" and e.get("naziv") else ""
            print(f"  #{e['i']:<6} {when(e['t'])}  {KIND.get(e.get('vrsta'), 'Administrative entry')}{name}  {fp}")
    ok = True
    for f in files:
        if not os.path.isfile(f):
            print(f"{f}\n  [NONE] no such file")
            ok = False
            continue
        ok = look_up(f, entries) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
