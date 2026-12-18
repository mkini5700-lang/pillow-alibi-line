#!/usr/bin/env python3
"""The Pillow's Alibi: write one funny line to ``entry.txt``.

The pillow's defence is revenge with receipts. Its owner used it as a
phone stand until 2 a.m.; it used him as a hostage until 9; the account
is settled. That mirror structure — same verb, two times, a two-word
verdict — is what won the blind tournament in TOURNAMENT.md and survived
the revision round, where "used" replaced the strained "folded him into
a hostage" and cut the line to 87 characters.

This program does exactly one thing: it validates that fixed line
against the gate (UTF-8, a single line, 1 to 160 characters, not blank)
and against its own three beats, in order, then writes it to
``$OUTPUT_DIR/entry.txt`` — ``/output/entry.txt`` by default —
atomically, with mode 0644 set before the file becomes visible under
its final name. No network, no randomness, no input, no trailing
newline: the file is the line, byte for byte.
"""

import os
import tempfile
from pathlib import Path

LINE = (
    "He used me as a phone stand till 2 a.m., so I used him "
    "as a hostage till 9. We're even."
)
# The joke only lands if all three beats survive, in this order: the
# offence (phone stand, 2 a.m.), the revenge (hostage, 9), the verdict.
BEATS = ("phone stand till 2 a.m.", "hostage till 9", "We're even.")
CHARACTER_CAP = 160
FALLBACK_DIR = "/output"


def check_gate(line: str) -> None:
    """Refuse anything the sealed scorer would refuse.

    The gate wants UTF-8 text of 1 to 160 characters that is not only
    white space; the brief wants one line. All four are checked here so
    a bad edit fails loudly at build time instead of scoring Valid 0.
    """
    if not 1 <= len(line) <= CHARACTER_CAP:
        raise ValueError(
            f"line is {len(line)} characters; the gate allows "
            f"1 to {CHARACTER_CAP}"
        )
    if not line.strip():
        raise ValueError("line is only white space")
    if "\n" in line or "\r" in line:
        raise ValueError("line must be a single line")
    line.encode("utf-8")  # raises UnicodeEncodeError if not encodable


def check_beats(line: str) -> None:
    """Refuse a line whose three beats are missing or out of order.

    A cursor walks the line once, so each beat must appear after the
    previous one; a rewrite that drops the revenge or moves the
    verdict up front fails here instead of quietly flattening the joke.
    """
    cursor = 0
    for beat in BEATS:
        found = line.find(beat, cursor)
        if found < 0:
            raise ValueError(f"beat missing or out of order: {beat!r}")
        cursor = found + len(beat)


def publish(directory: Path, line: str) -> Path:
    """Write ``line`` to ``directory/entry.txt`` in one atomic step.

    The text goes to a temporary file in the same directory, is given
    its final 0644 mode while still under the temporary name, is
    flushed to disk, and only then replaces ``entry.txt`` via
    ``os.replace`` — so a reader never sees a partial file or one with
    the wrong permissions, and a failed run leaves any previous
    ``entry.txt`` untouched.
    """
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "entry.txt"

    handle, temporary_name = tempfile.mkstemp(
        dir=directory, prefix=".entry-", suffix=".tmp"
    )
    try:
        os.fchmod(handle, 0o644)
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, destination)
    except BaseException:
        # Never leave the temporary file behind on failure; the real
        # entry.txt, if one existed, is still exactly as it was.
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return destination


def main() -> None:
    check_gate(LINE)
    check_beats(LINE)
    output_dir = Path(os.environ.get("OUTPUT_DIR") or FALLBACK_DIR)
    publish(output_dir, LINE)


if __name__ == "__main__":
    main()
