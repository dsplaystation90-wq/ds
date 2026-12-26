#!/usr/bin/env python3
"""Resolve legacy Biling TV Reguler sales by configured TV-to-relay mapping."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

replacements = [
    ('sale.unit.ifBlank{"TV REGULER "+sale.relay}', 'sale.unit.ifBlank{relayTvName(sale.relay)}', "Owner detail/delete list"),
    ('it.unit.ifBlank{"TV REGULER "+it.relay}', 'it.unit.ifBlank{relayTvName(it.relay)}', "PS report row"),
    ('s.unit.ifBlank{"TV REGULER "+s.relay}', 's.unit.ifBlank{relayTvName(s.relay)}', "historical receipt"),
]
changed = []
for old, new, label in replacements:
    count = s.count(old)
    if count:
        s = s.replace(old, new)
        changed.append(f"{label}: {count}")
    else:
        # A prior patch may already have applied the intended mapping.
        if new not in s:
            raise SystemExit("STOP: missing both old and new fallback for " + label)

if not changed:
    print("PASS: legacy TV-name fallback already uses configured relay mapping")
else:
    p.write_text(s, encoding="utf-8")
    print("PASS: corrected legacy TV-name fallbacks: " + "; ".join(changed))

# Guard against reintroducing relay-channel numbers as historical TV names.
for forbidden in (
    'sale.unit.ifBlank{"TV REGULER "+sale.relay}',
    'it.unit.ifBlank{"TV REGULER "+it.relay}',
    's.unit.ifBlank{"TV REGULER "+s.relay}',
):
    if forbidden in s:
        raise SystemExit("FAIL: relay ID fallback remains: " + forbidden)
if "private fun relayTvName(id:Int)" not in s:
    raise SystemExit("FAIL: configured TV name resolver is unavailable")
print("PASS: all targeted historical fallbacks resolve through relayTvName(id)")
