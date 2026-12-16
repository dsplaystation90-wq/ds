#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun employeePsTvReportPage()")
if start < 0:
    raise SystemExit("employeePsTvReportPage() not found")
end=s.find("\n    private fun ", start+10)
if end < 0:
    end=len(s)
block=s[start:end]
button='''        content.addView(btn("TUTUP SHIFT + HITUNG STOK FISIK",red){closeShift()})
'''
if 'TUTUP SHIFT + HITUNG STOK FISIK' not in block:
    anchor='''        content.addView(btn("KEMBALI",panel){dashboard()})'''
    if anchor not in block:
        raise SystemExit("Tombol KEMBALI pada halaman laporan karyawan tidak ditemukan")
    block=block.replace(anchor,button+anchor,1)
    s=s[:start]+block+s[end:]
p.write_text(s,encoding="utf-8")
print("Tombol tutup shift + hitung stok fisik ditambahkan ke halaman laporan karyawan.")
