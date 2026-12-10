#!/usr/bin/env python3
"""Apply Premium Dark Navy & Gold theme to the PHONE remote app only."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
if not p.exists():
    raise SystemExit(f"Remote MainActivity not found: {p}")
s = p.read_text(encoding="utf-8")

replacements = {
    "private val navy = Color.rgb(6, 13, 30)": "private val navy = Color.rgb(16, 24, 39)",
    "private val panel = Color.rgb(25, 36, 60)": "private val panel = Color.rgb(29, 43, 64)",
    "private val panel2 = Color.rgb(15, 25, 47)": "private val panel2 = Color.rgb(36, 52, 75)",
    "private val blue = Color.rgb(0, 105, 255)": "private val blue = Color.rgb(37, 99, 235)",
    "private val cyan = Color.rgb(0, 190, 255)": "private val cyan = Color.rgb(245, 196, 81)",
    "private val green = Color.rgb(0, 190, 85)": "private val green = Color.rgb(34, 160, 107)",
    "private val red = Color.rgb(235, 55, 70)": "private val red = Color.rgb(224, 82, 82)",
    "private val yellow = Color.rgb(255, 195, 25)": "private val yellow = Color.rgb(245, 196, 81)",
    "private val purple = Color.rgb(135, 45, 230)": "private val purple = Color.rgb(124, 111, 234)",
    "private val muted = Color.rgb(180, 194, 220)": "private val muted = Color.rgb(170, 184, 204)",
    "intArrayOf(Color.WHITE,Color.rgb(248,249,250))": "intArrayOf(Color.rgb(29,43,64),Color.rgb(16,24,39))",
    "setStroke(dp(2),Color.rgb(217,119,40))": "setStroke(dp(1),Color.rgb(74,91,117))",
    "label(n.uppercase(Locale.getDefault()),19f,Color.rgb(32,37,43),true)": "label(n.uppercase(Locale.getDefault()),19f,Color.WHITE,true)",
    "label(\"UNIT TV • %02d\".format(i+1),10f,Color.rgb(217,119,40),true)": "label(\"UNIT TV • %02d\".format(i+1),10f,Color.rgb(245,196,81),true)",
    "label(\"IP  $ip\",10f,Color.rgb(105,113,122))": "label(\"IP  $ip\",10f,Color.rgb(170,184,204))",
    "label(\"\",12f,Color.rgb(217,119,40),true)": "label(\"\",12f,Color.rgb(245,196,81),true)",
    "label(\"JENIS RUANGAN\",10f,Color.rgb(217,119,40),true)": "label(\"JENIS RUANGAN\",10f,Color.rgb(245,196,81),true)",
    "label(\"PILIH UNIT PLAYSTATION\",10f,Color.rgb(217,119,40),true)": "label(\"PILIH UNIT PLAYSTATION\",10f,Color.rgb(245,196,81),true)",
    "label(\"JENIS PAKET\",10f,Color.rgb(217,119,40),true)": "label(\"JENIS PAKET\",10f,Color.rgb(245,196,81),true)",
    "setColor(Color.rgb(246,247,248));cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(217,119,40))": "setColor(Color.rgb(36,52,75));cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(245,196,81))",
    "label(\"SISA WAKTU\",10f,Color.rgb(217,119,40),true)": "label(\"SISA WAKTU\",10f,Color.rgb(245,196,81),true)",
    "label(timerDisplay(i),23f,Color.rgb(32,37,43),true)": "label(timerDisplay(i),23f,Color.WHITE,true)",
    "label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,Color.rgb(32,37,43),true)": "label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,Color.WHITE,true)",
    "label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,Color.rgb(32,37,43),true)": "label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,Color.WHITE,true)",
    "label(\"TOTAL SEMUA    Rp\"+rupiah(if(bill==null)0 else payTotal(bill)),16f,Color.rgb(35,131,77),true)": "label(\"TOTAL SEMUA    Rp\"+rupiah(if(bill==null)0 else payTotal(bill)),16f,Color.rgb(75,207,145),true)",
    "setColor(Color.WHITE);cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(225,228,232))": "setColor(Color.rgb(29,43,64));cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(74,91,117))",
    "label(titleText,15f,Color.rgb(32,37,43),true)": "label(titleText,15f,Color.WHITE,true)",
    "label(description,11f,Color.rgb(105,113,122))": "label(description,11f,Color.rgb(170,184,204))",
    "btn(caption,Color.rgb(217,119,40),action)": "btn(caption,Color.rgb(37,99,235),action)",
}

missing = [old for old in replacements if old not in s]
if missing:
    raise SystemExit("Theme patch stopped; expected UI anchors missing:\n" + "\n".join(missing))
for old, new in replacements.items():
    s = s.replace(old, new)

s = s.replace("setBackgroundColor(Color.rgb(3,8,20))", "setBackgroundColor(Color.rgb(10,16,29))")
p.write_text(s, encoding="utf-8")
print("Premium Dark Navy & Gold theme applied to remote/HP MainActivity only.")
