#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '"Laporan & Riwayat"->{tab="Tagihan";render()}'
new = '"Laporan & Riwayat"->{tab="Tagihan";reportsPage()}'

if new in s:
    print("Laporan & Riwayat navigation already fixed")
elif old in s:
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")
    print("Fixed Settings > Laporan & Riwayat navigation")
else:
    raise SystemExit("Settings > Laporan & Riwayat navigation target not found; source left unchanged")
