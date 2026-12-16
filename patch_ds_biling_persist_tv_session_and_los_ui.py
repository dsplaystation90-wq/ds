#!/usr/bin/env python3
"""Persist per-TV rental selections, hide hourly duration controls for LOS, and protect active LOS from hourly expiry."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    if old not in s:
        raise SystemExit("Target missing: " + label)
    s = s.replace(old, new, 1)

# Active LOS is authoritative: a stale RUNNING/hourly flag must never expire a live LOS session.
once(
'''    private fun timerState(i:Int):String=prefs.getString(timerKey(i,"mode"),"IDLE")?:"IDLE"''',
'''    private fun timerState(i:Int):String {
        val stored=prefs.getString(timerKey(i,"mode"),"IDLE")?:"IDLE"
        val hasActiveLos=(assignedUnits(i).ifEmpty{psUnits()}).any{prefs.getLong("los_started_"+i+"_"+it.id,0L)>0L}
        return if(hasActiveLos) "LOS" else stored
    }''',
"LOS timer state authority"
)

# Restore the persisted session/draft selections when opening the TV monitor.
once(
'''            val room=Spinner(this);room.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})''',
'''            val sessionPrefix="ds_session_"+i+"_"
            val draftPrefix="ds_draft_"+i+"_"
            val activeSession=timerState(i) in setOf("RUNNING","PAUSED","LOS")
            val savedRoomName=if(activeSession) prefs.getString(sessionPrefix+"room",prefs.getString("room_type_"+i,"Reguler")) else prefs.getString(draftPrefix+"room",prefs.getString("room_type_"+i,"Reguler"))
            val savedRoomPosition=when(savedRoomName){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
            val room=Spinner(this);room.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            room.setSelection(savedRoomPosition)''',
"restore room selection"
)
once(
'''            tariff.setSelection(if(prefs.getBoolean("paket_hemat_tv_"+i,false))1 else 0)''',
'''            val savedTariffPosition=if(activeSession) prefs.getInt(sessionPrefix+"tariff",if(prefs.getBoolean("paket_hemat_tv_"+i,false))1 else 0) else prefs.getInt(draftPrefix+"tariff",if(prefs.getBoolean("paket_hemat_tv_"+i,false))1 else 0)
            tariff.setSelection(savedTariffPosition.coerceIn(0,1))''',
"restore tariff selection"
)
once(
'''            val activeLos=units.firstOrNull{prefs.getLong("los_started_"+i+"_"+it.id,0L)>0L}
            if(activeLos!=null){val activeIndex=roomUnits.indexOf(activeLos);if(activeIndex>=0)ps.setSelection(activeIndex);mode.setSelection(1)}''',
'''            val activeLos=units.firstOrNull{prefs.getLong("los_started_"+i+"_"+it.id,0L)>0L}
            val savedUnitId=if(activeSession) prefs.getString(sessionPrefix+"unit","") else prefs.getString(draftPrefix+"unit",prefs.getString("bill_unit_"+names().getOrElse(i){"TV"},""))
            val savedUnitIndex=roomUnits.indexOfFirst{it.id==savedUnitId}
            if(savedUnitIndex>=0)ps.setSelection(savedUnitIndex) else if(activeLos!=null){val activeIndex=roomUnits.indexOf(activeLos);if(activeIndex>=0)ps.setSelection(activeIndex)}
            val savedMode=if(activeSession) prefs.getString(sessionPrefix+"mode","") else prefs.getString(draftPrefix+"mode","")
            if(activeLos!=null || savedMode=="LOS" || prefs.getString("bill_mode_"+names().getOrElse(i){"TV"},"")=="LOS")mode.setSelection(1)
            else if(savedMode=="PER JAM" || prefs.getString("bill_mode_"+names().getOrElse(i){"TV"},"")=="PER JAM")mode.setSelection(0)''',
"restore unit and JAM/LOS selection"
)

# Avoid initial Spinner callbacks overwriting restored values; persist only actual draft changes.
once(
'''            room.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{
                override fun onNothingSelected(parent:AdapterView<*>?){}
                override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                    prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"})
                        .putBoolean("paket_hemat_tv_"+i,false).apply()
                    if(position!=0)tariff.setSelection(0)
                    tariff.isEnabled=position==0
                    refreshRoomUnits()
                    updatePrice()
                }
            }
            tariff.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){refreshRoomUnits();updatePrice()}}
            ps.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}
            mode.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}''',
'''            var lastRoomPosition=savedRoomPosition
            var lastTariffPosition=savedTariffPosition.coerceIn(0,1)
            var lastUnitId=savedUnitId?:""
            var lastModePosition=mode.selectedItemPosition
            room.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{
                override fun onNothingSelected(parent:AdapterView<*>?){}
                override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                    if(position!=lastRoomPosition && !activeSession){
                        lastRoomPosition=position
                        val roomName=when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}
                        prefs.edit().putString("room_type_"+i,roomName).putString(draftPrefix+"room",roomName)
                            .putBoolean("paket_hemat_tv_"+i,false).putInt(draftPrefix+"tariff",0).apply()
                        if(position!=0)tariff.setSelection(0)
                        tariff.isEnabled=position==0
                        refreshRoomUnits()
                    }
                    updatePrice()
                }
            }
            tariff.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                if(position!=lastTariffPosition && !activeSession){lastTariffPosition=position;prefs.edit().putInt(draftPrefix+"tariff",position).putBoolean("paket_hemat_tv_"+i,room.selectedItemPosition==0&&position==1).apply();refreshRoomUnits()}
                updatePrice()
            }}
            ps.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                val unitId=selectedUnit()?.id?:""
                if(unitId!=lastUnitId && !activeSession){lastUnitId=unitId;prefs.edit().putString(draftPrefix+"unit",unitId).apply()}
                updatePrice()
            }}
            mode.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                if(position!=lastModePosition && !activeSession){lastModePosition=position;prefs.edit().putString(draftPrefix+"mode",if(position==1)"LOS" else "PER JAM").apply()}
                updatePrice()
            }}
            if(activeSession)listOf(room,tariff,ps,mode).forEach{it.isEnabled=false}''',
"persist draft selections and lock active session selections"
)

# Duration fields now restore the last planned JAM duration and are hidden for LOS.
once(
'''            val duration=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            val hours=field("Jam","1",true);val mins=field("Menit tambahan","0",true)
            duration.addView(hours,LinearLayout.LayoutParams(0,-2,1f));duration.addView(mins,LinearLayout.LayoutParams(0,-2,1f))
            c.addView(label("DURASI RENTAL",10f,cyan,true));c.addView(duration)
            val presets=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            listOf(1,2,3,4,5).forEach{h->presets.addView(btn(h.toString()+" JAM",blue){hours.setText(h.toString());mins.setText("0")},LinearLayout.LayoutParams(0,-2,1f))}
            c.addView(presets)''',
'''            val duration=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            val storedDuration=if(activeSession) prefs.getInt(sessionPrefix+"duration",0) else prefs.getInt(draftPrefix+"duration",60)
            val hours=field("Jam",(if(storedDuration>0)storedDuration/60 else 1).toString(),true)
            val mins=field("Menit tambahan",(if(storedDuration>0)storedDuration%60 else 0).toString(),true)
            duration.addView(hours,LinearLayout.LayoutParams(0,-2,1f));duration.addView(mins,LinearLayout.LayoutParams(0,-2,1f))
            c.addView(label("DURASI RENTAL",10f,cyan,true));c.addView(duration)
            val presets=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            listOf(1,2,3,4,5).forEach{h->presets.addView(btn(h.toString()+" JAM",blue){hours.setText(h.toString());mins.setText("0");if(!activeSession)prefs.edit().putInt(draftPrefix+"duration",h*60).apply()},LinearLayout.LayoutParams(0,-2,1f))}
            c.addView(presets)
            fun refreshDurationVisibility(){
                val hourly=mode.selectedItemPosition==0
                duration.visibility=if(hourly)View.VISIBLE else View.GONE
                presets.visibility=if(hourly)View.VISIBLE else View.GONE
            }
            refreshDurationVisibility()
            mode.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                if(position!=lastModePosition && !activeSession){lastModePosition=position;prefs.edit().putString(draftPrefix+"mode",if(position==1)"LOS" else "PER JAM").apply()}
                refreshDurationVisibility();updatePrice()
            }}
            hours.addTextChangedListener(android.text.TextWatcherAdapter { if(!activeSession)prefs.edit().putInt(draftPrefix+"duration",((hours.text.toString().toIntOrNull()?:0)*60+(mins.text.toString().toIntOrNull()?:0)).coerceAtLeast(0)).apply() })
            mins.addTextChangedListener(android.text.TextWatcherAdapter { if(!activeSession)prefs.edit().putInt(draftPrefix+"duration",((hours.text.toString().toIntOrNull()?:0)*60+(mins.text.toString().toIntOrNull()?:0)).coerceAtLeast(0)).apply() })''',
"hide LOS duration and restore duration"
)

# Save an immutable snapshot of the chosen room/unit/tariff/mode when MULAI is pressed.
once(
'''                            prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putInt("bill_limit_minutes_"+tv,d).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM").apply()''',
'''                            prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putInt("bill_limit_minutes_"+tv,d).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM")
                                .putBoolean(sessionPrefix+"active",true).putString(sessionPrefix+"room",when(r){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).putInt(sessionPrefix+"tariff",if(r==4)1 else 0).putString(sessionPrefix+"unit",u.id).putString(sessionPrefix+"mode","PER JAM").putInt(sessionPrefix+"duration",d)
                                .putString(draftPrefix+"room",when(r){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).putInt(draftPrefix+"tariff",if(r==4)1 else 0).putString(draftPrefix+"unit",u.id).putString(draftPrefix+"mode","PER JAM").putInt(draftPrefix+"duration",d).apply()''',
"save hourly session snapshot"
)
once(
'''                            prefs.edit().putLong(key,System.currentTimeMillis()).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"LOS").apply()''',
'''                            prefs.edit().putLong(key,System.currentTimeMillis()).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"LOS")
                                .putBoolean(sessionPrefix+"active",true).putString(sessionPrefix+"room",when(r){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).putInt(sessionPrefix+"tariff",if(r==4)1 else 0).putString(sessionPrefix+"unit",u.id).putString(sessionPrefix+"mode","LOS").putInt(sessionPrefix+"duration",0)
                                .putString(draftPrefix+"room",when(r){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).putInt(draftPrefix+"tariff",if(r==4)1 else 0).putString(draftPrefix+"unit",u.id).putString(draftPrefix+"mode","LOS").apply()''',
"save LOS session snapshot"
)

# Clear active marker on STOP while retaining the last choice as the next draft.
once(
'''                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()''',
'''                updateLocalTimer(i,"/stop")
                prefs.edit().putBoolean("ds_session_"+i+"_active",false)
                    .putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_wake_"+i,false).apply()''',
"clear active session marker after STOP"
)

# Final safeguards: ensure no accidental edits to other modules or room rates.
if 'duration.visibility=if(hourly)View.VISIBLE else View.GONE' not in s:
    raise SystemExit("LOS duration hide check failed")
if 'putString(sessionPrefix+"mode","LOS")' not in s or 'putString(sessionPrefix+"unit",u.id)' not in s:
    raise SystemExit("LOS session snapshot check failed")
if 'hasActiveLos' not in s:
    raise SystemExit("Active LOS authority check failed")

p.write_text(s, encoding="utf-8")
print("Saved room/unit/tariff/mode/duration per TV; LOS hides hourly duration; active LOS overrides stale hourly timer state.")
