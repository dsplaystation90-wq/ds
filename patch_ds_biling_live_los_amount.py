#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''        val units=assignedUnits(tvIndex)
        val unitId=prefs.getString("bill_unit_"+tvName,"") ?: ""
        val unit=units.firstOrNull{it.id==unitId} ?: units.firstOrNull()
        val now=System.currentTimeMillis()
        val losUnit=units.firstOrNull{prefs.getLong("los_started_"+tvIndex+"_"+it.id,0L)>0L}
        val losStarted=if(losUnit==null)0L else prefs.getLong("los_started_"+tvIndex+"_"+losUnit.id,0L)
        val mode=prefs.getString("bill_mode_"+tvName,"") ?: ""
        var livePs:Int?=null

        if(losUnit!=null && losStarted>0L){
            val elapsed=((now-losStarted)/60000L).toInt().coerceAtLeast(1)
            val losBase=prefs.getInt("bill_los_base_"+tvName,current.ps)
            livePs=losBase+elapsed*losUnit.losRate
        }else if(started>0L && mode=="HOURLY" && unit!=null){'''
new='''        val units=assignedUnits(tvIndex).ifEmpty { psUnits() }
        val unitId=prefs.getString("bill_unit_"+tvName,"") ?: ""
        val unit=units.firstOrNull{it.id==unitId} ?: units.firstOrNull()
        val now=System.currentTimeMillis()
        val losUnit=units.firstOrNull{prefs.getLong("los_started_"+tvIndex+"_"+it.id,0L)>0L}
        val losStarted=if(losUnit==null)0L else prefs.getLong("los_started_"+tvIndex+"_"+losUnit.id,0L)
        val mode=prefs.getString("bill_mode_"+tvName,"") ?: ""
        var livePs:Int?=null

        if(losUnit!=null && losStarted>0L){
            val elapsed=((now-losStarted)/60000L).toInt().coerceAtLeast(1)
            val room=when(prefs.getString("room_type_"+tvIndex,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
            val losBase=prefs.getInt("bill_los_base_"+tvName,current.ps)
            livePs=losBase+elapsed*roomLosRate(losUnit,room)
        }else if(started>0L && (mode=="HOURLY" || mode=="PER JAM") && unit!=null){'''
if old not in s: raise SystemExit("liveBillForTv LOS calculation block not found")
s=s.replace(old,new,1)

old='''            val bill=liveBillForTv(i)
            c.addView(label("TOTAL PS       Rp"+rupiah(bill?.ps?:0),12f,Color.rgb(31,41,55),true))
            c.addView(label("TOTAL F&B      Rp"+rupiah(bill?.fnb?:0),12f,Color.rgb(31,41,55),true))
            c.addView(label("TOTAL SEMUA    Rp"+rupiah(if(bill==null)0 else payTotal(bill)),16f,Color.rgb(75,207,145),true))'''
new='''            val psTotalLabel=label("",12f,Color.rgb(31,41,55),true)
            val fnbTotalLabel=label("",12f,Color.rgb(31,41,55),true)
            val allTotalLabel=label("",16f,Color.rgb(75,207,145),true)
            fun refreshLiveTotals(){
                val currentBill=liveBillForTv(i)
                psTotalLabel.text="TOTAL PS       Rp"+rupiah(currentBill?.ps?:0)
                fnbTotalLabel.text="TOTAL F&B      Rp"+rupiah(currentBill?.fnb?:0)
                allTotalLabel.text="TOTAL SEMUA    Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill))
            }
            refreshLiveTotals()
            c.addView(psTotalLabel);c.addView(fnbTotalLabel);c.addView(allTotalLabel)
            thread{
                while(!timer.isAttachedToWindow)Thread.sleep(100)
                while(timer.isAttachedToWindow){
                    runOnUiThread{if(timer.isAttachedToWindow)refreshLiveTotals()}
                    Thread.sleep(1000)
                }
            }'''
if old not in s: raise SystemExit("TV live total labels block not found")
s=s.replace(old,new,1)

old='''                val shown=timerDisplay(i);runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown};mirrorTimerToTv(i);Thread.sleep(1000)'''
new='''                val shown=timerDisplay(i);runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown};mirrorTimerToTv(i);Thread.sleep(1000)'''
if old not in s: raise SystemExit("TV timer refresh loop not found")
s=s.replace(old,new,1)

old='''            val los=if(idx<0)0 else assignedUnits(idx).fold(0){total,unit->
            val began=prefs.getLong("los_started_"+idx+"_"+unit.id,0L)
            total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.losRate else 0
        }'''
new='''            val los=if(idx<0)0 else assignedUnits(idx).ifEmpty{psUnits()}.fold(0){total,unit->
            val began=prefs.getLong("los_started_"+idx+"_"+unit.id,0L)
            val room=when(prefs.getString("room_type_"+idx,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
            total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*roomLosRate(unit,room) else 0
        }'''
if old in s:
    s=s.replace(old,new,1)
else:
    # tolerate indentation variation but require the exact old pricing expression to be present
    if 'total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.losRate else 0' not in s:
        raise SystemExit("tvBillTotals active LOS pricing expression not found")
    s=s.replace('total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.losRate else 0',
'''val room=when(prefs.getString("room_type_"+idx,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
            total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*roomLosRate(unit,room) else 0''',1)

# Receipt live LOS uses the same room-specific rate as the dashboard and closeout.
s=s.replace('appendLine("Rp"+rupiah(mins*unit.losRate))',
'''val room=when(prefs.getString("room_type_"+idx,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
                    appendLine("Rp"+rupiah(mins*roomLosRate(unit,room)))''',1)

# If the TV already has an active LOS session, reopen its billing popup in LOS mode.
needle='''            val mode=Spinner(this);mode.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("PER JAM","LOS / MENIT")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            listOf(room,ps,mode).forEach'''
repl='''            val mode=Spinner(this);mode.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("PER JAM","LOS / MENIT")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            val activeLos=units.firstOrNull{prefs.getLong("los_started_"+i+"_"+it.id,0L)>0L}
            if(activeLos!=null){ps.setSelection(units.indexOf(activeLos));mode.setSelection(1)}
            listOf(room,ps,mode).forEach'''
if needle not in s: raise SystemExit("Billing popup mode spinner insertion point not found")
s=s.replace(needle,repl,1)

p.write_text(s,encoding="utf-8")
print("Fixed live LOS amount, room-specific LOS rate, live total refresh, and LOS mode restoration.")
