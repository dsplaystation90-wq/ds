#!/usr/bin/env python3
"""Use the selected room's own hourly rate in live billing, not the unit's default rate."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = 'livePs=dsHalfHourPrice(unit.hourlyRate,billed)'
new = 'livePs=dsHalfHourPrice(roomHourlyRate(unit,selectedRoomRateIndex(tvIndex)),billed)'

if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Blok live billing per jam tidak ditemukan; sumber tarif tidak diubah.")

if s.count(new) != 1:
    raise SystemExit("Verifikasi gagal: kalkulasi live billing per jam tidak unik.")

p.write_text(s, encoding="utf-8")
print("Live hourly billing now uses the selected TV room tariff (Reguler/VIP/VVIP/Paket Hemat), matching the transaction price.")
