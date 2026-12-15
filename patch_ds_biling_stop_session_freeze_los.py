#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

pattern=r'''        box\.addView\(btn\("Stop sesi",red\)\{.*?\n        \}\)'''
replacement='''        box.addView(btn("Stop sesi",red){
            val tvName=names().getOrElse(i){"TV "+(i+1)}
            val units=assignedUnits(i).ifEmpty{psUnits()}
            // Save the final live LOS amount into the bill before stopping its clock.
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
                    edit.remove(key)
                }
            }
            edit.remove("bill_started_"+tvName)
                .remove("bill_los_base_"+tvName)
                .remove("pay_active_bill_"+tvName)
                .putString("bill_mode_"+tvName,"STOPPED")
                .apply()
            send("/stop")
            render()
        })'''
s,n=re.subn(pattern,lambda _:replacement,s,count=1,flags=re.S)
if n!=1:
    raise SystemExit(f"Expected exactly one Stop sesi button to patch, found {n}")
if 'edit.remove("bill_los_base_"+tvName)' not in s or 'putString("bill_mode_"+tvName,"STOPPED")' not in s:
    raise SystemExit("LOS stop finalization verification failed")
p.write_text(s,encoding="utf-8")
print("STOP SESI now snapshots final LOS billing, records the PS session, removes active LOS clocks and freezes the bill.")
