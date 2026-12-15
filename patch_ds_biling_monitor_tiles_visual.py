#!/usr/bin/env python3
"""Give DS BILING monitor tiles a premium gaming-dashboard appearance."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''            val monitorTile=card()
            monitorTile.setPadding(dp(11),dp(12),dp(11),dp(12))
            val tileHead=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val tileName=label(n,18f,Color.WHITE,true)
            tileHead.addView(tileName,LinearLayout.LayoutParams(0,-2,1f));tileName.maxLines=2
            val tileStatus=label(if(timerState(i) in setOf("RUNNING","PAUSED","LOS"))"● AKTIF" else if(timerState(i)=="LOCKED")"● HABIS" else "● KOSONG",11f,Color.WHITE,true);tileHead.addView(tileStatus)
            monitorTile.addView(tileHead)
            monitorTile.addView(label("MONITOR • UNIT %02d".format(i+1),12f,Color.WHITE,true))
            val tileConnection=label(if(ip.isBlank())"● IP BELUM DIISI" else "● MEMERIKSA KONEKSI",12f,Color.WHITE,true)
            monitorTile.addView(tileConnection)
            val tileTimer=label(timerDisplay(i),26f,Color.WHITE,true).apply{gravity=Gravity.CENTER}
            monitorTile.addView(tileTimer)
            val initialBill=liveBillForTv(i)
            val tileTotal=label("TOTAL TAGIHAN  Rp"+rupiah(if(initialBill==null)0 else payTotal(initialBill)),17f,Color.WHITE,true)
            monitorTile.addView(tileTotal)
            monitorTile.addView(label("Ketuk untuk membuka kontrol TV",11f,Color.WHITE))
'''
new = '''            val monitorTile=card().apply{orientation=LinearLayout.VERTICAL}
            monitorTile.setPadding(dp(12),dp(12),dp(12),dp(12))
            monitorTile.background=android.graphics.drawable.GradientDrawable(
                android.graphics.drawable.GradientDrawable.Orientation.TL_BR,
                intArrayOf(Color.rgb(20,36,62),Color.rgb(7,15,30))
            ).apply{cornerRadius=dp(18).toFloat();setStroke(dp(1),Color.rgb(47,91,143))}
            val accentBar=View(this).apply{
                background=android.graphics.drawable.GradientDrawable(
                    android.graphics.drawable.GradientDrawable.Orientation.LEFT_RIGHT,
                    intArrayOf(Color.rgb(0,210,255),Color.rgb(44,105,255),Color.rgb(150,90,255))
                ).apply{cornerRadius=dp(4).toFloat()}
            }
            monitorTile.addView(accentBar,LinearLayout.LayoutParams(-1,dp(4)))
            gap(monitorTile,10)
            val tileHead=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val tileIcon=label("▣",22f,Color.rgb(66,210,255),true)
            tileHead.addView(tileIcon,LinearLayout.LayoutParams(dp(30),-2))
            val tileName=label(n,18f,Color.WHITE,true)
            tileHead.addView(tileName,LinearLayout.LayoutParams(0,-2,1f));tileName.maxLines=2
            val tileStatus=label(if(timerState(i) in setOf("RUNNING","PAUSED","LOS"))"● AKTIF" else if(timerState(i)=="LOCKED")"● HABIS" else "● KOSONG",10f,Color.rgb(190,205,225),true).apply{
                setPadding(dp(8),dp(5),dp(8),dp(5))
                background=android.graphics.drawable.GradientDrawable().apply{cornerRadius=dp(20).toFloat();setColor(Color.rgb(39,55,77))}
            }
            tileHead.addView(tileStatus)
            monitorTile.addView(tileHead)
            monitorTile.addView(label("DS GAME  /  MONITOR TV • UNIT %02d".format(i+1),10f,Color.rgb(125,160,198),true))
            gap(monitorTile,7)
            val tileConnection=label(if(ip.isBlank())"● IP BELUM DIISI" else "● MEMERIKSA KONEKSI",11f,Color.rgb(150,190,225),true).apply{
                setPadding(dp(8),dp(6),dp(8),dp(6))
                background=android.graphics.drawable.GradientDrawable().apply{cornerRadius=dp(8).toFloat();setColor(Color.rgb(24,43,68))}
            }
            monitorTile.addView(tileConnection)
            gap(monitorTile,7)
            val timerPanel=LinearLayout(this).apply{
                orientation=LinearLayout.VERTICAL
                gravity=Gravity.CENTER
                setPadding(dp(8),dp(8),dp(8),dp(8))
                background=android.graphics.drawable.GradientDrawable().apply{cornerRadius=dp(12).toFloat();setColor(Color.rgb(5,12,25));setStroke(dp(1),Color.rgb(34,70,111))}
            }
            timerPanel.addView(label("SISA WAKTU",9f,Color.rgb(112,151,191),true).apply{gravity=Gravity.CENTER})
            val tileTimer=label(timerDisplay(i),27f,Color.rgb(78,224,255),true).apply{gravity=Gravity.CENTER}
            timerPanel.addView(tileTimer)
            monitorTile.addView(timerPanel)
            gap(monitorTile,7)
            val initialBill=liveBillForTv(i)
            val tileTotal=label("TOTAL TAGIHAN  Rp"+rupiah(if(initialBill==null)0 else payTotal(initialBill)),14f,Color.rgb(255,215,125),true).apply{
                gravity=Gravity.CENTER
                setPadding(dp(4),dp(5),dp(4),dp(5))
            }
            monitorTile.addView(tileTotal)
            monitorTile.addView(label("↗  Ketuk kartu untuk membuka kontrol TV",10f,Color.rgb(135,165,198)))
'''
assert old in s, "Monitor tile UI block not found; source was not changed"
s = s.replace(old, new, 1)

old2 = '''                                tileStatus.text=if(state=="RUNNING"||state=="PAUSED"||state=="LOS")"● AKTIF" else if(state=="LOCKED")"● HABIS" else "● KOSONG"
                                tileStatus.setTextColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")green else if(state=="LOCKED")red else muted)
'''
new2 = '''                                tileStatus.text=if(state=="RUNNING"||state=="PAUSED"||state=="LOS")"● AKTIF" else if(state=="LOCKED")"● HABIS" else "● KOSONG"
                                tileStatus.setTextColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(116,255,190) else if(state=="LOCKED")Color.rgb(255,145,145) else Color.rgb(190,205,225))
                                tileStatus.background=android.graphics.drawable.GradientDrawable().apply{
                                    cornerRadius=dp(20).toFloat()
                                    setColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")Color.rgb(19,75,64) else if(state=="LOCKED")Color.rgb(83,39,48) else Color.rgb(39,55,77))
                                }
'''
assert old2 in s, "Monitor tile live status update block not found"
s = s.replace(old2, new2, 1)

p.write_text(s, encoding="utf-8")
print("Styled monitor tiles with a dark neon gaming theme; original controls and live data are preserved.")
