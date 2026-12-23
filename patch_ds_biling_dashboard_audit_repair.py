#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")
checks = []

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected exactly 1 match, found {n}")
    s = s.replace(old, new, 1)
    checks.append(label)

replace_once(
    'val refreshTargets = mutableListOf<Pair<String, TextView>>()',
    'val refreshTargets = mutableListOf<Triple<String, String, TextView>>()',
    'refresh target stores port'
)
replace_once(
    'refreshTargets.forEach { (host, view) -> checkTvConnection(host, "8765", view) }',
    'refreshTargets.forEach { (host, port, view) -> checkTvConnection(host, port, view) }',
    'refresh uses configured port'
)
replace_once(
    'content.addView(btn("KAS KECIL / UANG KELUAR OPERASIONAL",purple){cashPage()})\n        if(role=="Owner" || role=="Karyawan"){',
    'if(role=="Owner" || role=="Karyawan"){',
    'remove duplicate petty cash button'
)
replace_once(
    'val monitorGrid=android.widget.GridLayout(this).apply{columnCount=2}',
    'val dashboardWidthDp=resources.configuration.screenWidthDp\n        val monitorColumns=when{dashboardWidthDp>=1000->3;dashboardWidthDp>=600->2;else->1}\n        val monitorGrid=android.widget.GridLayout(this).apply{columnCount=monitorColumns}',
    'responsive monitor grid'
)
replace_once(
    'refreshTargets.add(ip to status)',
    'refreshTargets.add(Triple(ip,port,status))',
    'refresh target uses each TV port'
)

old_timer = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(timer.isAttachedToWindow){
                        expireTimerIfNeeded(i)
                        val shown=timerDisplay(i)
                        runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown}
                        mirrorTimerToTv(i)
                    }
                    Thread.sleep(1000)
                }
            }'''
new_timer = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                var mirrorTick=0
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    // Rental deadline remains authoritative even when the TV control popup is closed.
                    expireTimerIfNeeded(i)
                    val shown=timerDisplay(i)
                    if(timer.isAttachedToWindow)runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown}
                    // Avoid flooding the TV server: mirror state at a bounded 5-second interval.
                    if(mirrorTick%5==0)mirrorTimerToTv(i)
                    mirrorTick++
                    Thread.sleep(1000)
                }
            }'''
replace_once(old_timer, new_timer, 'timer expiry independent of popup')

old_totals = '''                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(timer.isAttachedToWindow)runOnUiThread{if(timer.isAttachedToWindow)refreshLiveTotals()}
                    Thread.sleep(1000)
                }'''
new_totals = '''                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    runOnUiThread{if(monitorGrid.isAttachedToWindow)refreshLiveTotals()}
                    Thread.sleep(1000)
                }'''
replace_once(old_totals, new_totals, 'live totals refresh without popup')

# Keep the monitor tile timer/status current every second, but probe network every 5 seconds.
old_tile = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(monitorTile.isAttachedToWindow){
                        val state=timerState(i)
                        val currentBill=liveBillForTv(i)
                        val totalText="TOTAL TAGIHAN  Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill))
                        runOnUiThread{
                            if(monitorTile.isAttachedToWindow){
                                tileTimer.text=timerDisplay(i)
                                tileTotal.text=totalText
                                tileStatus.text=if(state=="RUNNING"||state=="PAUSED"||state=="LOS")"● AKTIF" else if(state=="LOCKED")"● HABIS" else "● KOSONG"
                                tileStatus.setTextColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(116,255,190) else if(state=="LOCKED")Color.rgb(255,145,145) else Color.rgb(190,205,225))
                                tileStatus.background=android.graphics.drawable.GradientDrawable().apply{
                                    cornerRadius=dp(20).toFloat()
                                    setColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(19,75,64) else if(state=="LOCKED")Color.rgb(83,39,48) else Color.rgb(39,55,77))
                                }
                            }
                        }
                        if(ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},tileConnection)
                    }
                    Thread.sleep(5000)
                }
            }'''
new_tile = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                var connectionTick=0
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(monitorTile.isAttachedToWindow){
                        val state=timerState(i)
                        val currentBill=liveBillForTv(i)
                        val totalText="TOTAL TAGIHAN  Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill))
                        runOnUiThread{
                            if(monitorTile.isAttachedToWindow){
                                tileTimer.text=timerDisplay(i)
                                tileTotal.text=totalText
                                tileStatus.text=if(state=="RUNNING"||state=="PAUSED"||state=="LOS")"● AKTIF" else if(state=="LOCKED")"● HABIS" else "● KOSONG"
                                tileStatus.setTextColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(116,255,190) else if(state=="LOCKED")Color.rgb(255,145,145) else Color.rgb(190,205,225))
                                tileStatus.background=android.graphics.drawable.GradientDrawable().apply{
                                    cornerRadius=dp(20).toFloat()
                                    setColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(19,75,64) else if(state=="LOCKED")Color.rgb(83,39,48) else Color.rgb(39,55,77))
                                }
                            }
                        }
                        if(connectionTick%5==0 && ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},tileConnection)
                    }
                    connectionTick++
                    Thread.sleep(1000)
                }
            }'''
replace_once(old_tile, new_tile, 'monitor tile refresh every second with network check every five seconds')

p.write_text(s, encoding="utf-8")
print("Dashboard repairs applied: " + "; ".join(checks))
