#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private fun openReportPagePopup(" not in s:
    raise SystemExit("Popup helper tidak ditemukan; batalkan agar tidak merusak menu.")

replacements = [
('''"KELOLA PRODUK F&B" to {productEditor()}''',
 '''"KELOLA PRODUK F&B" to {openReportPagePopup("KELOLA PRODUK F&B"){productEditor()}}'''),
('''"BUKA LAPORAN & RIWAYAT" to {reportsPage()}''',
 '''"BUKA LAPORAN & RIWAYAT" to {openReportPagePopup("LAPORAN & RIWAYAT"){reportsPage()}}''')
]
for old,new in replacements:
    if new in s:
        continue
    if old not in s:
        raise SystemExit("Menu tidak ditemukan: "+old)
    s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("Kelola Produk F&B and Buka Laporan & Riwayat now open in scrollable popup dialogs.")
