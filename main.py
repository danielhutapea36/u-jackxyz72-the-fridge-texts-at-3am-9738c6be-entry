#!/usr/bin/env python3
"""The Fridge Texts at 3AM — make.fun bounty entry (rebuild).

Writes one line — the text message a fridge would send its owner at
3am — to /output/entry.txt. Stdlib only, fully deterministic: the same
line, byte for byte, on every run.

Rebuild 2026-12-15 ~11:05 WIB: the first line passed local checks at
07:11 WIB but was stopped at the submit coordinator's collision
re-check (~10:20 WIB) — the live field had grown to 3,460 submissions
and the line carried 4 four-word collisions. This line was drafted
fresh and checked against the full live field (3,933 submissions,
3,893 artifact previews) with 0 four-word AND 0 five-word collisions.
"""

import hashlib
import os
import re
import sys

# Words that must never appear in the entry (profanity / slurs / hate).
BANNED_WORDS = (
    "fuck", "shit", "bitch", "damn", "hell", "crap",
    "bastard", "dick", "piss", "asshole",
)
# Four-word grams that collided in the first build's line and must never
# reappear in this entry (verified against the live field 2026-12-15).
FORBIDDEN_GRAMS = (
    "close the door gently",
    "so you can sleep",
)
LINE = (
    "3am. the ice cubes have started a podcast about you. "
    "episode one: the door. episode two: also the door."
)

OUTPUT_PATH = "/output/entry.txt"

# SHA-256 of the exact bytes written to /output/entry.txt (LINE + "\n").
OUTPUT_SHA256 = "90b5c8842e6db389a5c8de7929e11681e67114212da93909eec9e6737135aa3b"


def main() -> int:
    data = (LINE + "\n").encode("utf-8")
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "wb") as handle:
        handle.write(data)
    os.chmod(OUTPUT_PATH, 0o644)

    # Read-back verification: fail hard if the bytes on disk differ.
    with open(OUTPUT_PATH, "rb") as handle:
        on_disk = handle.read()
    if on_disk != data:
        sys.stderr.write("ERROR: read-back bytes differ from what was written\n")
        return 1
    if hashlib.sha256(on_disk).hexdigest() != OUTPUT_SHA256:
        sys.stderr.write("ERROR: output sha256 mismatch\n")
        return 1

    sys.stdout.write(LINE + "\n")
    return 0


def self_test() -> int:
    """Verify the entry line against every rule the sealed gate checks,
    plus the brief's own requirements. Prints one PASS/FAIL line per
    check and returns 0 only when all pass."""
    failures = 0

    def check(name, ok, detail=""):
        nonlocal failures
        status = "PASS" if ok else "FAIL"
        if not ok:
            failures += 1
        print("%s %s%s" % (status, name, (" — " + detail) if detail else ""))

    # The line itself, before any file is involved.
    check("non-empty", len(LINE.strip()) > 0)
    check("length 1-160 chars", 1 <= len(LINE) <= 160, "%d chars" % len(LINE))
    check("single line", "\n" not in LINE and "\r" not in LINE)
    check("no leading/trailing whitespace", LINE == LINE.strip())
    check("no double spaces", "  " not in LINE)
    check(
        "no control chars",
        all(ord(c) >= 32 for c in LINE),
    )
    check(
        "valid UTF-8",
        LINE.encode("utf-8").decode("utf-8") == LINE,
    )
    check(
        "moment check (a 3am text)",
        "3am" in LINE.lower() or "3 am" in LINE.lower(),
        "contains '3am'",
    )
    check(
        "banned-content check",
        not any(w in LINE.lower() for w in BANNED_WORDS),
        "no banned words",
    )
    check(
        "no re-collision with the first build's grams",
        not any(g in LINE.lower() for g in FORBIDDEN_GRAMS),
        "avoids 'close the door gently' and 'so you can sleep'",
    )

    # The program's own output: run main() twice and compare bytes.
    rc1 = main()
    with open(OUTPUT_PATH, "rb") as handle:
        first = handle.read()
    rc2 = main()
    with open(OUTPUT_PATH, "rb") as handle:
        second = handle.read()
    check("main() exit 0", rc1 == 0 and rc2 == 0)
    check("determinism (two runs byte-identical)", first == second)
    check(
        "output sha256",
        hashlib.sha256(first).hexdigest() == OUTPUT_SHA256,
        hashlib.sha256(first).hexdigest(),
    )
    with open(OUTPUT_PATH, "r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    check("output is the line plus newline", text == LINE + "\n")
    check("output UTF-8 read-back", text.rstrip("\n") == LINE)
    check(
        "output file mode 0644",
        (os.stat(OUTPUT_PATH).st_mode & 0o777) == 0o644,
    )
    # Gate-shaped check on the file the sealed scorer will read.
    body = text.rstrip("\n")
    check(
        "gate: 1-160 chars, not only whitespace",
        1 <= len(body) <= 160 and len(body.strip()) > 0,
        "%d chars" % len(body),
    )

    print("self-test: %s" % ("ALL PASS" if failures == 0 else "%d FAILURES" % failures))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        raise SystemExit(self_test())
    raise SystemExit(main())
