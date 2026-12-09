#!/usr/bin/env python3
from pathlib import Path
import re,sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
pattern=r'row\.addView\(actions\)\s*;\s*c\.addView\(row\)\s*;\s*content\.addView\(c\)\s*;\s*gap\(content,7\)'
replacement='''c.addView(row)
            actions.layoutParams=LinearLayout.LayoutParams(-1,-2)
            c.addView(actions)
            content.addView(c);gap(content,7)'''
if "so long button labels cannot squeeze the status column" in s:
    print("Portrait dashboard layout fix already applied.")
elif re.search(pattern,s):
    s=re.sub(pattern,replacement,s,count=1)
    p.write_text(s,encoding="utf-8")
    print("Fixed dashboard: full-width TV header and controls below it.")
else:
    i=s.find("row.addView(actions)")
    context=s[max(0,i-500):i+900] if i>=0 else "row.addView(actions) not found"
    raise SystemExit("Dashboard action row anchor not found. Context: "+context)
