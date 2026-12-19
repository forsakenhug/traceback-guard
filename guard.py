"""Check that a log filter keeps Python traceback summaries."""
import argparse
import re
import sys
from pathlib import Path

HEADER = "Traceback (most recent call last):"
FRAME = re.compile(r'^  File ".+", line \d+(?:, in .+)?$')
SUMMARY = re.compile(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?::(?: .*)?)?$')
MAX_BYTES = 4 * 1024 * 1024


def read_log(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("each log must be 4 MiB or smaller")
    data = data.decode("utf-8")
    if '\x1b' in data or '\x00' in data or "Exception Group Traceback" in data:
        raise ValueError("ANSI, NUL and ExceptionGroup logs are unsupported")
    return data.splitlines()


def blocks(lines):
    result = []
    for i, line in enumerate(lines):
        if line != HEADER:
            continue
        j = i + 1
        frame = False
        while j < len(lines) and (not lines[j] or lines[j].startswith((" ", "\t"))):
            frame |= FRAME.fullmatch(lines[j]) is not None
            j += 1
        summary = lines[j] if frame and j < len(lines) and SUMMARY.fullmatch(lines[j]) else None
        result.append(summary)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raw", help="captured Python stderr in UTF-8")
    cli.add_argument("filtered", help="same log after filtering, without extra formatting")
    args = cli.parse_args()
    try:
        expected = blocks(read_log(args.raw))
        if not expected or None in expected:
            raise ValueError("raw log does not contain complete supported tracebacks")
        actual = blocks(read_log(args.filtered))
    except (OSError, ValueError) as exc:
        print(f"Inconclusive: {exc}", file=sys.stderr)
        return 2
    if expected != actual:
        mismatch = next((i for i, pair in enumerate(zip(expected, actual), 1)
                         if pair[0] != pair[1]), min(len(expected), len(actual)) + 1)
        print(f"FAIL: summary {mismatch} lost, changed, or reordered (raw: {len(expected)}, filtered: {len(actual)}).")
        return 1
    print(f"PASS: retained {len(expected)} traceback summary line(s) in order.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
