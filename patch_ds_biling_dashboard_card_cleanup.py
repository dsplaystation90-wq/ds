#!/usr/bin/env python3
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
f=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=f.read_text()
s=re.sub(r'\s*val connection=label\(if\(ip\.isBlank\(\)\)"● IP belum diisi" else "● Memeriksa koneksi\.\.\.",.*?;\s*val timerLabel=label\(timerDisplay\(i\),16f,white,true\)', '\n            val timerLabel=label(timerDisplay(i),18f,white,true)', s, count=1)
s=s.replace('val tvName=names().getOrElse(i){"TV"};val totals=tvBillTotals(tvName)\n            info.addView(label("TOTAL PS: Rp"+rupiah(totals.first),12f,white,true))\n            info.addView(label("TOTAL FNB: Rp"+rupiah(totals.second),12f,white,true))\n            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(totals.third),16f,green,true))','val tvName=names().getOrElse(i){"TV"}',1)
s=re.sub(r'\n\s*actions\.addView\(btn\("■ STOP RENTAL",red\)\{\n\s*updateLocalTimer\(i,"/stop"\).*?\n\s*\}\)\n(?=\s*c\.addView\(row\))','\n',s,count=1,flags=re.S)
f.write_text(s)
print("Cleaned duplicate connection, repeated totals and duplicate STOP RENTAL.")
