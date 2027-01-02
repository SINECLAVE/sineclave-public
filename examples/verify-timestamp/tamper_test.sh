#!/usr/bin/env bash
# Does a time-stamp really stop matching when the file changes? Try it on your own file.
# Needs only OpenSSL. Everything happens on your computer, on copies; your file and token are not changed.
#
#   ./timestamp.sh contract.pdf          first get a time-stamp (writes contract.pdf.tsr)
#   ./tamper_test.sh contract.pdf        then try to get a changed file past it
#
# The test changes one byte at a time (every byte of a small file, 200 places spread over a larger one), cuts and
# lengthens the file, and moves the date inside the token. Exit code: 0 = every change was noticed, 1 = one was not.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT_PEM:-$HERE/sineclave-trust-root.pem}"
f="${1:?usage: $0 <file> [token]}"
tsr="${2:-$f.tsr}"
[ -s "$f" ] || { echo "no such file, or it is empty: $f" >&2; exit 1; }
[ -s "$tsr" ] || { echo "no token $tsr - get one first:  ./timestamp.sh \"$f\"" >&2; exit 1; }
d="$(mktemp -d)"; trap 'rm -f "$d/file" "$d/token"; rmdir "$d"' EXIT
bad=0

matches() { openssl ts -verify -data "$1" -in "$2" -CAfile "$ROOT" >/dev/null 2>&1; }
# write one byte (decimal value $3) at place $2 of file $1
put() { printf "\\$(printf '%03o' "$3")" | dd of="$1" bs=1 seek="$2" conv=notrunc 2>/dev/null; }
byte() { od -An -tu1 -j "$2" -N 1 "$1" | tr -d ' '; }
report() { if [ "$2" = "$3" ]; then echo "  [OK  ] $1: $3 of $2 noticed"; else echo "  [FAIL] $1: $3 of $2 noticed"; bad=1; fi; }

if matches "$f" "$tsr"; then echo "  [OK  ] the unchanged file matches its time-stamp"
else echo "  [FAIL] the unchanged file does not match this token; nothing to test" >&2; exit 1; fi

size=$(wc -c <"$f" | tr -d ' ')
n=$size; [ "$n" -le 200 ] || n=200
cp "$f" "$d/file"; chmod u+w "$d/file"
caught=0
for ((i = 0; i < n; i++)); do
  at=$((i * size / n)); old=$(byte "$f" "$at")
  put "$d/file" "$at" $((old ^ 1))
  matches "$d/file" "$tsr" || caught=$((caught + 1))
  put "$d/file" "$at" "$old"
done
report "one byte of the file changed (a single bit of it)" "$n" "$caught"
cmp -s "$f" "$d/file" || { echo "error: the test did not restore its copy" >&2; exit 1; }

caught=0
head -c $((size - 1)) "$f" >"$d/file"; matches "$d/file" "$tsr" || caught=$((caught + 1))
{ cat "$f"; printf ' '; } >"$d/file"; matches "$d/file" "$tsr" || caught=$((caught + 1))
report "the last byte removed, one space added" 2 "$caught"

# The date in the token is readable text (YYYYMMDDhhmmssZ). Earlier and later years are tried.
when=$(openssl ts -reply -in "$tsr" -text 2>/dev/null | sed -n 's/^Time stamp: //p')
year=$(printf '%s' "$when" | sed -n 's/.* \([0-9]\{4\}\) GMT$/\1/p')
places=$(LC_ALL=C grep -abo "$year[01][0-9][0-3][0-9][0-2][0-9][0-5][0-9][0-5][0-9]" "$tsr" | cut -d: -f1 || true)
tried=0; caught=0
for at in $places; do
  for digit in 0 1 2 3 4 5 6 7 8 9; do
    [ "$digit" != "${year:3:1}" ] || continue
    cp "$tsr" "$d/token"; chmod u+w "$d/token"; put "$d/token" $((at + 3)) $((48 + digit))
    tried=$((tried + 1)); matches "$f" "$d/token" || caught=$((caught + 1))
  done
done
if [ "$tried" -gt 0 ]; then report "the year inside the token changed ($when)" "$tried" "$caught"
else echo "  [FAIL] the date was not found inside the token"; bad=1; fi

if [ "$bad" = 0 ]; then echo "Every change was noticed."; else echo "AT LEAST ONE CHANGE WAS NOT NOTICED."; fi
exit "$bad"
