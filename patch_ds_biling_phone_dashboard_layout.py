#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''            row.addView(actions);c.addView(row);content.addView(c);gap(content,7)'''
new='''            // Keep TV identity/status in a full-width header row. Put controls below it
            // so long button labels cannot squeeze the status column to a few pixels on phones.
            row.layoutParams=LinearLayout.LayoutParams(-1,-2)
            c.addView(row)
            actions.layoutParams=LinearLayout.LayoutParams(-1,-2)
            c.addView(actions)
            content.addView(c);gap(content,7)'''
# Remove the earlier insertion of actions into the horizontal row before adding it below.
s=s.replace('            row.addView(actions);c.addView(row);content.addView(c);gap(content,7)', '            c.addView(row);content.addView(c);gap(content,7)')
if "so long button labels cannot squeeze the status column" in s:
    print("Portrait dashboard layout fix already applied.")
elif old in s:
    s=s.replace(old,new,1)
else:
    raise SystemExit("Dashboard card/action row anchor not found; no source changed.")

p.write_text(s,encoding="utf-8")
print("Fixed dashboard: TV name/status remains in a full-width header; action buttons are placed beneath it.")
