#!/usr/bin/env python3
"""
tamper_test.py - does sineclave_verify_log.py really notice a changed log? Try it yourself.

The test takes a log that verifies, changes it in many ways on your computer, and runs the verification script on
every changed copy. Each copy must be refused. The log server is never touched: at most the log is read from it.

    python tamper_test.py             a made-up log of 200 entries, signed with throw-away keys (works offline)
    python tamper_test.py --live      a copy of the real public log, downloaded once

What is changed: one character at a time in the entries; whole entries removed, moved, repeated or replaced; the
number of entries, the time, the root and both signatures of the signed state; the keys; and the past, that is, a
correctly signed log that no longer contains what this computer saw before.

Needs the same packages as sineclave_verify_log.py. Exit code: 0 = every change was noticed, 1 = one was not.
"""
import contextlib
import hashlib
import io
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sineclave_verify_log as v  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="sineclave-tamper-"))
HEAD, ENTRIES, SEEN = TMP / "head.json", TMP / "entries.jsonl", TMP / "seen.json"
results = []


def verifies(head, lines, keep_seen=False):
    """Run the verification script on this copy. -> True if it accepts the log."""
    HEAD.write_text(json.dumps(head), encoding="utf-8")
    ENTRIES.write_bytes("\n".join(lines).encode("utf-8"))
    if not keep_seen and SEEN.exists():
        SEEN.unlink()
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            v.load(HEAD, ENTRIES)
            return True
        except (v.Failed, ValueError, KeyError, TypeError, IndexError, AttributeError):
            return False


def report(what, tried, noticed):
    results.append(tried == noticed)
    print(f"  [{'OK  ' if tried == noticed else 'FAIL'}] {what}: {noticed} of {tried} noticed")


def each(what, copies, **kw):
    copies = list(copies)
    report(what, len(copies), sum(not verifies(h, x, **kw) for h, x in copies))


def flip(text, at):
    """Another character in this place (a hexadecimal one stays hexadecimal)."""
    c = text[at]
    return text[:at] + ("1" if c == "0" else "0" if c in "123456789abcdef" else "x" if c != "x" else "y") + text[at + 1:]


class Signer:
    """Throw-away keys, made for this run only."""

    def __init__(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from dilithium_py.ml_dsa import ML_DSA_65
        self.ec, (self.pk, self.sk) = ec.generate_private_key(ec.SECP384R1()), ML_DSA_65.keygen()

    def head(self, lines, t, name="tamper-test"):
        from cryptography.hazmat.primitives import hashes, serialization as s
        from cryptography.hazmat.primitives.asymmetric import ec
        from dilithium_py.ml_dsa import ML_DSA_65
        root = v.merkle_root([v.sha256(b"\x00" + x.encode()) for x in lines], len(lines)).hex()
        msg = f"SINECLAVE-LOG/1|{name}|{len(lines)}|{t}|{root}".encode()
        return {"ime": name, "n": len(lines), "t": t, "korijen": root,
                "pk_ec": self.ec.public_key().public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint).hex(),
                "pk_pq": self.pk.hex(), "pot_ec": self.ec.sign(msg, ec.ECDSA(hashes.SHA384())).hex(),
                "pot_pq": ML_DSA_65.sign(self.sk, msg).hex()}


def made_up(n, t0=1_800_000_000_000):
    return [json.dumps({"i": i, "t": t0 + i * 60_000, "vrsta": "zig",
                        "sazetak": hashlib.sha384(b"file %d" % i).hexdigest(),
                        "tst_sha256": hashlib.sha256(b"token %d" % i).hexdigest()}, separators=(",", ":"))
            for i in range(n)]


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__.strip())
        return 0
    v.ensure_packages()
    v.SEEN = SEEN
    rnd = random.Random(1)                                # the same changes on every run
    live = "--live" in sys.argv
    if live:
        head = json.loads(v.get("/log/glava"))
        lines = []
        while len(lines) < head["n"]:
            part = [x for x in v.get(f"/log/zapisi?od={len(lines)}&koliko={v.PAGE}").split("\n") if x]
            if not part:
                break
            lines += part
        lines = lines[:head["n"]]
        print(f"A copy of the public log at {v.LOG}: {v.plural(len(lines))}")
    else:
        mine = Signer()
        lines = made_up(200)
        head = mine.head(lines, 1_800_100_000_000)
        v.LOG, v.NAME = "made-up log", head["ime"]
        v.KEY_EC, v.KEY_PQ = (v.sha256(bytes.fromhex(head[k])).hex() for k in ("pk_ec", "pk_pq"))
        print(f"A made-up log with throw-away keys: {v.plural(len(lines))}")
    n = len(lines)
    good = verifies(head, lines)
    results.append(good)
    print(f"  [{'OK  ' if good else 'FAIL'}] the unchanged log verifies")
    if not good or n < 2:
        print("error: this log cannot be used for the test", file=sys.stderr)
        return 1

    def line(i, new):
        return head, lines[:i] + [new] + lines[i + 1:]

    places = [(i, j) for i in range(n) for j in range(len(lines[i]))]
    one_each = [(i, rnd.randrange(len(lines[i]))) for i in range(n)]
    some = one_each + rnd.sample(places, min(len(places), 300))
    each("one character of an entry changed", (line(i, flip(lines[i], j)) for i, j in some))
    each("an entry removed", ((head, lines[:i] + lines[i + 1:]) for i in range(n)))
    each("two neighbouring entries swapped",
         ((head, lines[:i] + [lines[i + 1], lines[i]] + lines[i + 2:]) for i in range(n - 1) if lines[i] != lines[i + 1]))
    each("an entry repeated", ((head, lines[:i] + [lines[i]] + lines[i:]) for i in range(n - 1)))
    each("an entry replaced by an invented one", (line(i, made_up(n, 1_700_000_000_000)[i]) for i in range(n)))
    each("the newest entries hidden, old number kept", ((head, lines[:k]) for k in range(1, n)))
    each("the newest entries hidden, number adjusted, old signatures kept", (
        (dict(head, n=k, korijen=v.merkle_root([v.sha256(b"\x00" + x.encode()) for x in lines[:k]], k).hex()), lines[:k])
        for k in range(1, n)))
    each("the time of the signed state changed", ((dict(head, t=head["t"] + d), lines) for d in (-86_400_000, -1, 1, 86_400_000)))
    for field, what in (("korijen", "root"), ("pot_ec", "classical signature"), ("pot_pq", "post-quantum signature")):
        where = rnd.sample(range(len(head[field])), min(64, len(head[field])))
        each(f"one digit of the {what} changed", ((dict(head, **{field: flip(head[field], j)}), lines) for j in where))

    thief = Signer()
    forged = [flip(x, x.index('"t":') + 6) if '"t":' in x else x for x in lines]
    other = thief.head(forged, head["t"], head["ime"])
    each("the log rewritten and signed with somebody else's keys", [(other, forged)])
    each("somebody else's signature under the genuine keys", [
        (dict(other, pk_ec=head["pk_ec"], pk_pq=head["pk_pq"]), forged),
        (dict(other, pk_ec=head["pk_ec"], pot_ec=head["pot_ec"]), forged),
        (dict(other, pk_pq=head["pk_pq"], pot_pq=head["pot_pq"]), forged)])
    if not live:
        # The hardest case: the owner of the genuine keys rewrites the past and signs it correctly.
        caught = 0
        for _ in range(20):
            verifies(head, lines)                          # this computer has seen the true log
            i = rnd.randrange(n)
            past = lines[:i] + [flip(lines[i], lines[i].index("sazetak") + 12)] + lines[i + 1:] + made_up(n + 5)[n:]
            caught += not verifies(mine.head(past, head["t"] + 1), past, keep_seen=True)
        report("the past rewritten and signed with the genuine keys, on a computer that saw the log before", 20, caught)
        verifies(head, lines)
        longer = made_up(n + 5)
        ok = verifies(mine.head(longer, head["t"] + 1), longer, keep_seen=True)
        results.append(ok)
        print(f"  [{'OK  ' if ok else 'FAIL'}] a log that only grew still verifies on that computer")
    for f in (HEAD, ENTRIES, SEEN):
        if f.exists():
            f.unlink()
    TMP.rmdir()
    print("Every change was noticed." if all(results) else "AT LEAST ONE CHANGE WAS NOT NOTICED.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
