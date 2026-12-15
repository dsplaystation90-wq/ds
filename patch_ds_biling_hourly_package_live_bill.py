#!/usr/bin/env python3
"""Keep hourly package billing at the selected package price while the timer runs."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = 'val billed=if(limit>0) minOf(elapsed,limit) else elapsed'
new = 'val billed=if(limit>0) limit else elapsed'
assert s.count(old) == 1, f"Expected one live hourly billing expression, found {s.count(old)}"
s = s.replace(old, new, 1)

old = 'prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM").apply()'
new = 'prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putInt("bill_limit_minutes_"+tv,d).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM").apply()'
assert s.count(old) == 1, f"Expected one hourly start preference write, found {s.count(old)}"
s = s.replace(old, new, 1)

old = 'recordPsSession(tvName,duration,unit,price,roomLabel(room)+" - Tambahan Waktu")'
new = 'if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,prefs.getInt("bill_limit_minutes_"+tvName,0)+duration).apply()\n                recordPsSession(tvName,duration,unit,price,roomLabel(room)+" - Tambahan Waktu")'
assert s.count(old) == 1, f"Expected one add-time session write, found {s.count(old)}"
s = s.replace(old, new, 1)

old = 'else if(payCorrectLatestPsSession(tvName,duration,unit)){'
new = 'else if(payCorrectLatestPsSession(tvName,duration,unit)){\n                    if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,duration).apply()'
assert s.count(old) == 1, f"Expected one timer correction branch, found {s.count(old)}"
s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("Hourly package bills now use the selected duration; add-time and timer correction keep the planned duration in sync.")
