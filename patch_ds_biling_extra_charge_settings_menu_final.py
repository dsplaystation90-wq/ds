#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private fun extraChargeSettings()" not in s:
    raise SystemExit("Fitur pengaturan tarif tambahan belum ditemukan; hentikan agar tidak membuat tombol kosong.")

marker='        content.addView(label("Mode Owner • Data disimpan lokal di HP kasir",11f,muted))'
panel='''        panel("Biaya Tambahan Stik & Orang","Atur kapasitas ruangan, tarif per orang yang melebihi kapasitas, dan harga setiap stik tambahan.",listOf("EDIT HARGA TAMBAHAN STIK & ORANG" to {extraChargeSettings()}))
'''
if panel.strip() not in s:
    if marker not in s:
        raise SystemExit("Titik pemasangan menu Biaya Tambahan tidak ditemukan pada halaman Pengaturan.")
    s=s.replace(marker,panel+marker,1)
p.write_text(s,encoding="utf-8")
print("Menu Biaya Tambahan Stik & Orang dipasang pada halaman Pengaturan Owner setelah seluruh perubahan UI.")
