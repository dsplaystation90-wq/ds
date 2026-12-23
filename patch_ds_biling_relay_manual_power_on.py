#!/usr/bin/env python3
"""Add a manual TV power-on action that does not create a billing session."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old_guard = 'if(st>0||active)Toast.makeText(this@MainActivity,"Sesi sudah aktif",Toast.LENGTH_SHORT).show()else relayStart(id)'
new_guard = 'if(st>0)Toast.makeText(this@MainActivity,"Sesi billing sudah aktif",Toast.LENGTH_SHORT).show()else relayStart(id)'
if new_guard not in s:
    if s.count(old_guard) != 1:
        raise SystemExit(f"Start button guard anchor expected once; found {s.count(old_guard)}. No source changed.")
    s = s.replace(old_guard, new_guard, 1)

anchor = '''            val r1=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL};r1.addView(btn("MULAI",green){if(st>0)Toast.makeText(this@MainActivity,"Sesi billing sudah aktif",Toast.LENGTH_SHORT).show()else relayStart(id)},LinearLayout.LayoutParams(0,-2,1f));'''
if 'btn("NYALAKAN TV",green)' not in s:
    if s.count(anchor) != 1:
        raise SystemExit(f"TV card button row anchor expected once; found {s.count(anchor)}. No source changed.")
    power = '''            c.addView(btn("NYALAKAN TV",green){relayCommand("/api/relay/control",org.json.JSONObject().put("relay",id).put("action","on")){Toast.makeText(this@MainActivity,relayTvName(id)+" dinyalakan. Timer dan tagihan belum dimulai.",Toast.LENGTH_LONG).show();relayLoadStatus()}})
'''
    s = s.replace(anchor, power + anchor, 1)

p.write_text(s, encoding="utf-8")
print("PASS: added standalone NYALAKAN TV action; Start now starts billing even when relay is already ON, while preventing duplicate active billing sessions.")
