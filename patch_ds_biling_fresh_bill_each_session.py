#!/usr/bin/env python3
"""Start each new hourly/LOS customer session with a fresh bill and receipt window.
Historical bills and sales remain untouched; only the active TV bill pointer and
the per-session receipt start timestamp are reset.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

helper = r'''
    // Mulai jendela tagihan baru untuk pelanggan/sesi baru pada TV ini.
    // Tagihan lama tetap tersimpan sebagai riwayat/piutang; tidak ikut ke struk baru.
    private fun beginFreshTvBillingSession(tv:String){
        val psRows=(prefs.getString("ps_receipt_rows","")?:"").lines().filter{it.isNotBlank()}
        val latestPs=psRows.maxOfOrNull{it.substringBefore("|").toLongOrNull()?:0L}?:0L
        val latestFnb=fnbSales().filter{it.tv==tv}.maxOfOrNull{it.id}?:0L
        val now=maxOf(System.currentTimeMillis(),latestPs+1L,latestFnb+1L)
        prefs.edit()
            .remove("pay_active_bill_"+tv)
            .putLong("bill_started_"+tv,now)
            .remove("bill_los_base_"+tv)
            .remove("bill_limit_minutes_"+tv)
            .putString("bill_mode_"+tv,"STARTING")
            .apply()
    }
'''
if s.count("private fun beginFreshTvBillingSession(tv:String)") == 0:
    marker = "    private fun recordPsSession("
    if s.count(marker) != 1:
        raise SystemExit("recordPsSession insertion point not unique")
    s = s.replace(marker, helper + "\n" + marker, 1)

old_hourly = 'prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putInt("bill_limit_minutes_"+tv,d).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM")'
new_hourly = 'beginFreshTvBillingSession(tv)\n                            prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putInt("bill_limit_minutes_"+tv,d).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM")'
if s.count(old_hourly) != 1:
    raise SystemExit(f"Hourly start anchor count={s.count(old_hourly)}")
s = s.replace(old_hourly, new_hourly, 1)

old_los = 'if(prefs.getLong("bill_started_"+tv,0L)<=0L)prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).apply()'
new_los = 'beginFreshTvBillingSession(tv)'
if s.count(old_los) != 1:
    raise SystemExit(f"LOS start anchor count={s.count(old_los)}")
s = s.replace(old_los, new_los, 1)

if s.count("beginFreshTvBillingSession(tv)") != 2:
    raise SystemExit("Expected exactly two call sites: hourly and LOS")
p.write_text(s, encoding="utf-8")
print("PASS: new hourly and LOS sessions clear only the active bill link and start a fresh receipt window; historical bills remain saved.")
