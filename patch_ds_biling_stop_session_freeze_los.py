#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helper='''    // Dipanggil oleh tombol STOP yang tampil pada kartu TV (bukan tombol terpisah).
    // Bekukan semua penghitung LOS sebelum timer dan dialog pembayaran diproses.
    private fun finalizeTvBillingOnStop(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        val units=assignedUnits(i).ifEmpty{psUnits()}
        try{liveBillForTv(i)}catch(_:Exception){}
        val edit=prefs.edit()
        units.forEach{unit->
            val key="los_started_"+i+"_"+unit.id
            val began=prefs.getLong(key,0L)
            if(began>0L){
                val elapsed=((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1)
                val room=when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
                val amount=elapsed*roomLosRate(unit,room)
                recordPsSession(tvName,elapsed,unit,amount,"Paket LOS")
            }
            edit.remove(key)
        }
        edit.remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)
            .putString("bill_mode_"+tvName,"STOPPED")
            .apply()
    }

'''
if "private fun finalizeTvBillingOnStop(i:Int)" not in s:
    marker="    private fun stopRental(i:Int){"
    if marker not in s: raise SystemExit("stopRental function insertion point not found")
    s=s.replace(marker,helper+marker,1)

# This is the single STOP action's confirmation handler. Freeze LOS here,
# before /stop, the payment popup, and the TV end-session command.
old='''            .setPositiveButton("STOP RENTAL"){_,_->
                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()'''
new='''            .setPositiveButton("STOP RENTAL"){_,_->
                finalizeTvBillingOnStop(i)
                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()'''
if old in s:
    s=s.replace(old,new,1)
elif "finalizeTvBillingOnStop(i)" not in s:
    raise SystemExit("Single STOP confirmation handler not found; no change made")

# Guard against an accidentally unhooked helper.
if "finalizeTvBillingOnStop(i)" not in s or 'putString("bill_mode_"+tvName,"STOPPED")' not in s:
    raise SystemExit("STOP billing freeze verification failed")
p.write_text(s,encoding="utf-8")
print("Single STOP action now freezes LOS billing, records final LOS charge, removes live LOS clocks, and then opens payment.")
