#!/usr/bin/env python3
"""Add a separate TV monitoring page to the phone app without changing TV cards."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

route_old = 'when(tab){"Beranda"->dashboard();'
route_new = 'when(tab){"Beranda"->dashboard();"Monitor TV"->monitorTvsPage();'
if route_old not in s:
    raise SystemExit("Render tab routing anchor not found")
if '"Monitor TV"->monitorTvsPage()' not in s:
    s = s.replace(route_old, route_new, 1)

button_anchor = 'content.addView(dashboardSummaryCard());gap(content,10)'
button_new = '''content.addView(dashboardSummaryCard());gap(content,8)
        content.addView(btn("▦  MONITOR TV  •  STATUS & TIMER",cyan){tab="Monitor TV";render()})
        gap(content,10)'''
if button_anchor not in s:
    raise SystemExit("Dashboard insertion point not found")
if 'MONITOR TV  •  STATUS & TIMER' not in s:
    s = s.replace(button_anchor, button_new, 1)

method_anchor = '    private fun dashboard(){'
monitor_method = r'''    private fun monitorTvsPage(){
        title("MONITORING TV","Pantau status rental, koneksi, unit PS, dan timer setiap TV.")
        val back=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        back.addView(btn("← KEMBALI KE BERANDA",blue){tab="Beranda";render()},LinearLayout.LayoutParams(0,-2,1f))
        back.addView(btn("↻ SEGARKAN",purple){render()},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(back);gap(content,10)

        val tvNames=names()
        val activeCount=tvNames.indices.count{timerState(it) in setOf("RUNNING","PAUSED","LOS")}
        val emptyCount=(tvNames.size-activeCount).coerceAtLeast(0)
        val summary=card()
        summary.addView(label("RINGKASAN SEMUA TV",14f,cyan,true))
        val stats=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        fun stat(caption:String,value:String,color:Int){
            val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f);setPadding(dp(7),dp(8),dp(7),dp(8))}
            box.addView(label(caption,10f,muted,true));box.addView(label(value,22f,color,true));stats.addView(box)
        }
        stat("TV AKTIF",activeCount.toString(),green)
        stat("TV KOSONG",emptyCount.toString(),yellow)
        summary.addView(stats);content.addView(summary);gap(content,10)

        if(tvNames.isEmpty()){
            content.addView(label("Belum ada TV. Tambahkan TV melalui Beranda.",13f,muted))
            return
        }
        tvNames.forEachIndexed{i,tvName->
            val box=card()
            val head=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val nameBox=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            nameBox.addView(label(tvName.uppercase(Locale.getDefault()),18f,white,true))
            nameBox.addView(label("MONITOR • UNIT %02d".format(i+1),10f,cyan,true))
            head.addView(nameBox)
            val mode=timerState(i)
            val rentalActive=mode=="RUNNING"||mode=="PAUSED"||mode=="LOS"
            val rentalStatus=label(if(rentalActive)"● AKTIF" else if(mode=="LOCKED")"● WAKTU HABIS" else "● KOSONG",11f,if(rentalActive)green else if(mode=="LOCKED")red else muted,true)
            head.addView(rentalStatus);box.addView(head);gap(box,6)

            val ip=ips().getOrElse(i){""}
            val connection=label(if(ip.isBlank())"● IP BELUM DIISI" else "● MEMERIKSA KONEKSI...",11f,yellow,true)
            box.addView(connection)
            if(ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},connection)
            box.addView(label("IP: "+if(ip.isBlank())"Belum diatur" else ip,10f,muted))

            val unitId=prefs.getString("bill_unit_"+tvName,"")?:""
            val assigned=assignedUnits(i)
            val unit=(if(unitId.isNotBlank())psUnits().firstOrNull{it.id==unitId} else null)
                ?: assigned.firstOrNull()
            val psName=if(rentalActive)unit?.name?:"Unit PS belum tercatat" else "—"
            val psRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            psRow.addView(label("PLAYSTATION",10f,muted,true),LinearLayout.LayoutParams(0,-2,1f))
            psRow.addView(label(psName,13f,white,true));box.addView(psRow);gap(box,5)

            val timerBox=LinearLayout(this).apply{
                orientation=LinearLayout.VERTICAL;gravity=Gravity.CENTER
                setPadding(dp(10),dp(10),dp(10),dp(10))
                background=android.graphics.drawable.GradientDrawable().apply{
                    setColor(panel2);cornerRadius=dp(10).toFloat();setStroke(dp(1),yellow)
                }
            }
            timerBox.addView(label("TIMER TERCERMIN",10f,yellow,true))
            val timer=label(timerDisplay(i),22f,white,true).apply{gravity=Gravity.CENTER}
            timerBox.addView(timer);box.addView(timerBox)
            gap(box,5)
            val bill=liveBillForTv(i)
            box.addView(label("TOTAL TAGIHAN  Rp"+rupiah(if(bill==null)0 else payTotal(bill)),12f,muted,true))
            content.addView(box);gap(content,9)

            thread{
                while(!timer.isAttachedToWindow)Thread.sleep(100)
                while(timer.isAttachedToWindow){
                    if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()){
                        prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                    }
                    val currentMode=timerState(i)
                    val isActive=currentMode=="RUNNING"||currentMode=="PAUSED"||currentMode=="LOS"
                    val shown=timerDisplay(i)
                    runOnUiThread{
                        if(timer.isAttachedToWindow){
                            timer.text=shown
                            rentalStatus.text=if(isActive)"● AKTIF" else if(currentMode=="LOCKED")"● WAKTU HABIS" else "● KOSONG"
                            rentalStatus.setTextColor(if(isActive)green else if(currentMode=="LOCKED")red else muted)
                        }
                    }
                    Thread.sleep(1000)
                }
            }
        }
    }

'''
if method_anchor not in s:
    raise SystemExit("Dashboard method anchor not found")
if 'private fun monitorTvsPage()' not in s:
    s = s.replace(method_anchor, monitor_method + method_anchor, 1)

p.write_text(s, encoding="utf-8")
print("Added separate Monitor TV page; existing TV card rendering and controls were left unchanged.")
