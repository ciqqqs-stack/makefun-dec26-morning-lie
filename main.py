#!/usr/bin/env python3
"""The Lie You Tell Yourself — write the one-sentence entry.

Writes the entry line to $MAKEFUN_OUTPUT_DIR/entry.txt
(default /output). Standard library only.
"""
import os
import sys
from pathlib import Path

LINE = (
    "Every morning I tell myself that if I just get through today, "
    "tomorrow will finally be the easy day I've been promising myself "
    "since March — usually while standing in the kitchen reheating "
    "yesterday's tea."
)
MAX_CHARS = 240
DEFAULT_OUTPUT_DIR = "/output"
ENTRY_FILENAME = "entry.txt"


def validate(line=LINE):
    """Return a list of specific problems with *line* (empty if valid).

    The entry must be exactly one sentence: 1-MAX_CHARS characters, on a
    single line, with no leading/trailing whitespace, no control
    characters or double spaces, exactly one full stop, no other
    sentence terminator, and ending in that full stop.
    """
    errors = []
    if not isinstance(line, str):
        return [f"line must be a string, got {type(line).__name__}"]
    if not line:
        errors.append("line must not be empty")
    if len(line) > MAX_CHARS:
        errors.append(
            f"line is {len(line)} characters, over the {MAX_CHARS} limit")
    if "\n" in line or "\r" in line:
        errors.append("line must not contain a newline")
    if line != line.strip():
        errors.append("line must not have leading or trailing whitespace")
    if "  " in line:
        errors.append("line must not contain double spaces")
    control = sorted({c for c in line if ord(c) < 32 or ord(c) == 127})
    if control:
        errors.append(
            "line must not contain control characters: "
            + ", ".join(repr(c) for c in control))
    periods = line.count(".")
    if periods != 1:
        errors.append(
            f"line must contain exactly one full stop, found {periods}")
    for terminator in "!?":
        if terminator in line:
            errors.append(
                f"line must be one sentence; found {terminator!r}")
    if line and not line.endswith("."):
        errors.append("line must end with a full stop")
    return errors


def output_path(output_dir=None):
    """Resolve where entry.txt goes.

    An explicit *output_dir* wins; otherwise $MAKEFUN_OUTPUT_DIR is used,
    falling back to /output. An empty env var is treated as unset rather
    than writing into the current directory by accident.
    """
    if output_dir is None:
        output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR
    return Path(output_dir) / ENTRY_FILENAME


def write_entry(line=LINE, output_dir=None):
    """Validate *line*, write it (plus a trailing newline) and return
    the destination Path. Raises ValueError listing every validation
    problem; OSError from creating/writing propagates unchanged.
    """
    errors = validate(line)
    if errors:
        raise ValueError("; ".join(errors))
    destination = output_path(output_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # newline="" keeps the bytes identical on every platform.
    with destination.open("w", encoding="utf-8", newline="") as handle:
        handle.write(line + "\n")
    return destination


def main():
    try:
        destination = write_entry()
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: could not write entry: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {destination} ({len(LINE)} characters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
