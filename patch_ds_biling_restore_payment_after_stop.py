#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
old='''            .setPositiveButton("STOP RENTAL"){_,_->
                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()
                sendSessionCommand(i,"/endsession"){showTvBillDialog(i,true)}
            }.show()'''
new='''            .setPositiveButton("STOP RENTAL"){_,_->
                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()
                // Open the cashier immediately and allow partial or full payment,
                // even if the TV is offline or does not answer /endsession.
                showTvBillDialog(i,false)
                sendSessionCommand(i,"/endsession")
            }.show()'''
if s.count(old)!=1: raise SystemExit(f"STOP RENTAL handler expected once, found {s.count(old)}")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("STOP RENTAL now opens payment dialog immediately, allows partial/full payments, and sends TV end-session independently.")
