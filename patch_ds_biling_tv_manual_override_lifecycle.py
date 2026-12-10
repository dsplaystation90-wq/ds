#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

def patch_func(src, start_marker, end_marker, transform, label):
    a=src.find(start_marker)
    b=src.find(end_marker,a+len(start_marker))
    if a<0 or b<0: raise SystemExit(label+" function boundaries missing")
    part=src[a:b]
    part2=transform(part)
    if part2==part: return src
    return src[:a]+part2+src[b:]

def timer_transform(part):
    # A new rental must clear any previous manual TV lock/sleep override.
    replacements=[
      ('edit.putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)\n                    .putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"RUNNING")',
       'edit.putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false)\n                    .putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)\n                    .putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"RUNNING")'),
      ('path.startsWith("/loss")->edit.putLong(timerKey(i,"start"),now).putString(timerKey(i,"mode"),"LOS")',
       'path.startsWith("/loss")->edit.putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).putLong(timerKey(i,"start"),now).putString(timerKey(i,"mode"),"LOS")'),
      ('path=="/pause"->{\n                val end=prefs.getLong(timerKey(i,"end"),0L)',
       'path=="/pause"->{\n                edit.putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false)\n                val end=prefs.getLong(timerKey(i,"end"),0L)'),
      ('path=="/resume"->{\n                val left=prefs.getLong(timerKey(i,"paused"),0L)',
       'path=="/resume"->{\n                edit.putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false)\n                val left=prefs.getLong(timerKey(i,"paused"),0L)')
    ]
    for old,new in replacements:
        if old in part: part=part.replace(old,new,1)
        elif new not in part: raise SystemExit("Timer lifecycle anchor missing: "+old[:60])
    edit_old='''            path.startsWith("/edit?")->{
                if(duration<=0L)return
                edit.putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)'''
    edit_new='''            path.startsWith("/edit?")->{
                if(duration<=0L)return
                edit.putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false)
                    .putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)'''
    if edit_old in part: part=part.replace(edit_old,edit_new,1)
    return part

s=patch_func(s,'    private fun updateLocalTimer(i:Int,path:String){','\n    private fun sendTvControlCommand',timer_transform,"updateLocalTimer")

# Distinguish manual wake/unlock from timer expiry. A manual wake must not be
# immediately reversed by the one-second timer mirror when the session has expired.
def mirror_transform(part):
    old='''        val current=timerState(i)
        if(current=="IDLE")return
        val path=when(current){'''
    new='''        val current=timerState(i)
        if(current=="IDLE")return
        if(current=="LOCKED" && prefs.getBoolean("tv_manual_wake_"+i,false))return
        val path=when(current){'''
    if old in part: part=part.replace(old,new,1)
    elif 'tv_manual_wake_"+i' not in part: raise SystemExit("Timer mirror manual wake anchor missing")
    return part
s=patch_func(s,'    private fun mirrorTimerToTv(i:Int){','\n    private fun archiveYesterdayAutomatically',mirror_transform,"mirrorTimerToTv")

# Make TV commands preserve timer state and control only the display override.
def command_transform(part):
    old='''        when(path.substringBefore("?")){
            "/lock"->prefs.edit().putBoolean("tv_manual_lock_"+i,true).putBoolean("tv_manual_sleep_"+i,false).apply()
            "/sleep"->prefs.edit().putBoolean("tv_manual_sleep_"+i,true).putBoolean("tv_manual_lock_"+i,false).apply()
            "/wake","/unlock"->prefs.edit().putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_lock_"+i,false).apply()
        }'''
    new='''        when {
            path=="/lock" -> prefs.edit().putBoolean("tv_manual_lock_"+i,true).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()
            path=="/sleep" -> prefs.edit().putBoolean("tv_manual_sleep_"+i,true).putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()
            path=="/wake" || path=="/unlock" -> prefs.edit().putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_wake_"+i,true).apply()
            path=="/pause" || path=="/resume" -> prefs.edit().putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()
            path.startsWith("/text?") -> prefs.edit().putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_wake_"+i,true).apply()
        }'''
    if old in part: part=part.replace(old,new,1)
    elif 'tv_manual_wake_"+i' not in part: raise SystemExit("TV command override anchor missing")
    return part
s=patch_func(s,'    private fun sendTvControlCommand(i:Int,path:String,done:()->Unit={}){','\n    private fun mirrorTimerToTv',command_transform,"sendTvControlCommand")

# Sending an image should wake a manually sleeping/locked TV so the image can be seen.
needle='''        box.addView(btn("KIRIM GAMBAR KE TV",purple){
            pendingImageTvIndex=i'''
repl='''        box.addView(btn("KIRIM GAMBAR KE TV",purple){
            prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,true).apply()
            pendingImageTvIndex=i'''
if needle in s: s=s.replace(needle,repl,1)
elif 'KIRIM GAMBAR KE TV' not in s: raise SystemExit("Send image button anchor missing")

# Remove all per-TV display override flags when a TV is deleted or rental is stopped.
s=s.replace('prefs.edit().remove("tv_manual_lock_"+i).remove("tv_manual_sleep_"+i).apply()',
            'prefs.edit().remove("tv_manual_lock_"+i).remove("tv_manual_sleep_"+i).remove("tv_manual_wake_"+i).apply()',1)
s=s.replace('putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).apply()\n                sendSessionCommand(i,"/endsession")',
            'putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()\n                sendSessionCommand(i,"/endsession")',1)

p.write_text(s,encoding="utf-8")
print("Manual Lock/Sleep/Wake overrides now survive timer mirroring correctly; new rentals and Resume clear old screen overrides without resetting rental time.")
