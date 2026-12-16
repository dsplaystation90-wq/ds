#!/usr/bin/env python3
"""Close the active bill link after a TV rental session is stopped.

The historical bill and payment rows remain untouched. Only the per-TV pointer
used to append new PS/F&B charges is cleared after final LOS capture.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

marker = '    private fun finalizeTvBillingOnStop(i:Int){'
if s.count(marker) != 1:
    raise SystemExit("Expected exactly one finalizeTvBillingOnStop helper")

old = '''        edit.remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)
            .putString("bill_mode_"+tvName,"STOPPED")
            .apply()'''
new = '''        // Putuskan tautan tagihan aktif setelah semua biaya sesi ini dicatat.
        // Riwayat pay_bills/pay_entries tidak dihapus; sesi berikutnya membuat ID baru.
        edit.remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)
            .remove("pay_active_bill_"+tvName)
            .putString("bill_mode_"+tvName,"STOPPED")
            .apply()'''
if s.count(old) != 1:
    raise SystemExit(f"Expected one STOP finalization block, found {s.count(old)}")
s = s.replace(old, new, 1)

if '.remove("pay_active_bill_"+tvName)' not in s:
    raise SystemExit("Active bill pointer reset verification failed")
if 'pay_bills' not in s or 'pay_entries' not in s:
    # This is a guard only; historical stores must remain present in source.
    raise SystemExit("Payment history stores not found; refusing unsafe patch")

p.write_text(s, encoding="utf-8")
print("PASS: STOP finalization records pending LOS first, then clears only the active bill pointer; historical bills/payments are retained.")
