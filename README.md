# Traceback Guard

Verify that a log filter still preserves the Python exception summaries that explain why a command failed. Give it two UTF-8 stderr snapshots: the raw output and the same output after filtering.

```sh
python guard.py raw.log filtered.log
```

Exit **0**: summaries are unchanged and in order. Exit **1**: a summary was lost, changed, added, or reordered. Exit **2**: missing, unreadable, or unsupported evidence. The command is read-only and never prints the captured messages.

This checks the first summary line of ordinary, uncolored CPython tracebacks, including chains, with explicit frame lines. It does not compare frames, continuation lines, exception notes, standalone warning records, or ExceptionGroup trees. Logs must contain only trusted diagnostic data, be UTF-8, and be at most 4 MiB. This is a CI check, not a log sanitizer or traceback parser for arbitrary output.

The tests reproduce the line-drop behavior described in [RD-Agent #1577](https://github.com/microsoft/RD-Agent/issues/1577) with real Python subprocess failures. Removing every line containing "warning" drops distinct KeyError summaries and an exception raised by promoting a warning. Removing only earlier ordinary warning output does not fail the check. The suite does not run RD-Agent, pandas, NumPy, or an AI model.

```sh
python -B -m unittest -v
```
