#!/usr/bin/env python3
"""Restore only the HP dashboard TV rental cards to a light appearance."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")
start = s.find("    private fun dashboard(){")
end = s.find("    private fun addTv(){", start)
if start < 0 or end < 0:
    raise SystemExit("Dashboard boundaries not found; no changes made.")
block = s[start:end]

replacements = {
    "intArrayOf(Color.rgb(29,43,64),Color.rgb(16,24,39))": "intArrayOf(Color.WHITE,Color.rgb(246,248,251))",
    "setStroke(dp(1),Color.rgb(74,91,117))": "setStroke(dp(1),Color.rgb(218,225,235))",
    "label(n.uppercase(Locale.getDefault()),19f,Color.WHITE,true)": "label(n.uppercase(Locale.getDefault()),19f,Color.rgb(31,41,55),true)",
    "label(\"IP  $ip\",10f,Color.rgb(170,184,204))": "label(\"IP  $ip\",10f,Color.rgb(100,116,139))",
    "label(\"SISA WAKTU\",10f,Color.rgb(245,196,81),true)": "label(\"SISA WAKTU\",10f,Color.rgb(161,98,7),true)",
    "setColor(Color.rgb(36,52,75));cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(245,196,81))": "setColor(Color.rgb(240,244,249));cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(218,225,235))",
    "label(timerDisplay(i),23f,Color.WHITE,true)": "label(timerDisplay(i),23f,Color.rgb(31,41,55),true)",
    "label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,Color.WHITE,true)": "label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,Color.rgb(31,41,55),true)",
    "label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,Color.WHITE,true)": "label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,Color.rgb(31,41,55),true)",
}
for old, new in replacements.items():
    if old not in block:
        raise SystemExit("Expected dashboard color anchor missing: " + old)
    block = block.replace(old, new, 1)

s = s[:start] + block + s[end:]
p.write_text(s, encoding="utf-8")
print("Restored light colors only inside dashboard TV cards; other HP theme and TV APK source unchanged.")
