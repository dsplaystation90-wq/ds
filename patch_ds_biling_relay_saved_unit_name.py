#!/usr/bin/env python3
"""Keep Biling TV Reguler detail and live receipts tied to the saved unit name."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = 'relayReceipt(RelaySale(System.currentTimeMillis(),id,mode,st,System.currentTimeMillis(),relayMinutes(st),ps,user))'
new = 'relayReceipt(RelaySale(System.currentTimeMillis(),id,mode,st,System.currentTimeMillis(),relayMinutes(st),ps,user,prefs.getString(relayKey(id,"unit_name"),"")?.takeIf{it.isNotBlank()}?:relayTvName(id)))'
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Active relay receipt constructor not found; refusing partial patch")

# The report and saved sale already use RelaySale.unit. This assertion ensures
# that the live detail label is backed by the persisted transaction name too.
if 'val billTvName=savedUnit.takeIf{it.isNotBlank()}?:relayTvName(id)' not in s:
    raise SystemExit("Saved transaction name is not used by relay bill detail")
# saveRelaySale is the single persistence path used by both manual STOP and
# automatic duration expiry. Verify its actual implementation rather than an
# obsolete inline RelaySale constructor.
sale_start = s.find("    private fun saveRelaySale(")
sale_end = s.find("\n    private fun ", sale_start + 1)
if sale_start < 0 or sale_end < 0:
    raise SystemExit("saveRelaySale persistence function not found")
sale_block = s[sale_start:sale_end]
if 'prefs.getString(relayKey(id,"unit_name"),"")' not in sale_block:
    raise SystemExit("saveRelaySale does not capture the selected TV name")
if 'it.unit.replace("|","/")' not in sale_block:
    raise SystemExit("saveRelaySale does not persist the historical TV name")

p.write_text(s, encoding="utf-8")
print("PASS: bill detail and live receipt use the unit name saved with that session; report rows retain the historical unit name.")
