#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

marker='    private fun updateLocalTimer(i:Int,path:String){'
helper='''    // Finalize LOS billing when a finite rental timer expires. First snapshot the
    // current amount into the active payment bill, then remove live LOS clocks.
    private fun expireTimerIfNeeded(i:Int):Boolean{
        if(timerState(i)!="RUNNING" || prefs.getLong(timerKey(i,"end"),0L)>System.currentTimeMillis())return false
        try{ liveBillForTv(i) }catch(_:Exception){}
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        val edit=prefs.edit()
        (assignedUnits(i).ifEmpty{psUnits()}).forEach{unit->edit.remove("los_started_"+i+"_"+unit.id)}
        edit.putLong(timerKey(i,"end"),0L)
            .putLong(timerKey(i,"paused"),0L)
            .putString(timerKey(i,"mode"),"LOCKED")
            .putString("bill_mode_"+tvName,"STOPPED")
            .remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)
            .apply()
        return true
    }

'''
if "private fun expireTimerIfNeeded(i:Int)" not in s:
    if marker not in s: raise SystemExit("timer helper insertion point not found")
    s=s.replace(marker,helper+marker,1)

old='''        if(mode=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()){
            prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
        }'''
new='''        expireTimerIfNeeded(i)'''
if old in s:
    s=s.replace(old,new,1)
else:
    # Accept already-modified variants only if the timer expiry logic is present.
    if 'expireTimerIfNeeded(i)' not in s: raise SystemExit("mirror timer expiry block not found")

old='''if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()){
                        prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                    }'''
if old in s: s=s.replace(old,'expireTimerIfNeeded(i)',1)
else:
    old2='''if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis())prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()'''
    if old2 in s:s=s.replace(old2,'expireTimerIfNeeded(i)',1)
    elif s.count('expireTimerIfNeeded(i)')<2: raise SystemExit("dashboard timer expiry block not found")

old3='''if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis())prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()'''
if old3 in s:s=s.replace(old3,'expireTimerIfNeeded(i)',1)
# Ensure at least the dashboard and monitor refresh paths both invoke the finalizer.
if s.count('expireTimerIfNeeded(i)')<3:
    raise SystemExit(f"Expected expiry finalizer in mirror, dashboard and monitor paths; found {s.count('expireTimerIfNeeded(i)')}")
p.write_text(s,encoding="utf-8")
print("Finite timer expiry now snapshots LOS bill, clears live LOS clocks, stops PS live billing, and locks the TV.")
