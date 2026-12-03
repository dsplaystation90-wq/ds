#!/usr/bin/env python3
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
print("=== ALL FUNCTION SIGNATURES ===")
for m in re.finditer(r'^\s*(?:private\s+)?fun\s+[^\n]+',s,re.M):
 print(m.group(0).strip())
for term in ["private fun showLogin","private fun settings","private fun settingsPage","staff_pin_hash","private fun products","private fun saveProducts","private fun stock","private fun editProduct","private fun fnb","private fun closeShift"]:
 i=s.find(term)
 if i>=0:
  print("\n=== CONTEXT:",term,"===")
  print(s[max(0,i-500):min(len(s),i+6000)])
