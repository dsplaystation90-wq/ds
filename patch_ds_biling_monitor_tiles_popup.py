#!/usr/bin/env python3
"""Move DS BILING TV control cards into per-monitor popups; keep existing card actions intact."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''        content.addView(btn("▦  MONITOR TV  •  STATUS & TIMER",cyan){tab="Monitor TV";render()})
        gap(content,10)
        names().forEachIndexed{i,n->
'''
new = '''        content.addView(label("MONITOR TV",15f,Color.rgb(31,41,55),true));gap(content,8)
        val monitorGrid=android.widget.GridLayout(this).apply{columnCount=2}
        names().forEachIndexed{i,n->
'''
assert old in s, "Monitor TV button/dashboard loop anchor not found"
s = s.replace(old, new, 1)

# Keep the full TV control card detached until its matching monitor is tapped.
old = '''            thread{while(!timer.isAttachedToWindow)Thread.sleep(100);while(timer.isAttachedToWindow){
                if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis())prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                val shown=timerDisplay(i);runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown};mirrorTimerToTv(i);Thread.sleep(1000)
            }}
'''
new = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(timer.isAttachedToWindow){
                        if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis())prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                        val shown=timerDisplay(i)
                        runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown}
                        mirrorTimerToTv(i)
                    }
                    Thread.sleep(1000)
                }
            }
'''
assert old in s, "TV card timer loop anchor not found"
s = s.replace(old, new, 1)

old = '''            thread{
                while(!timer.isAttachedToWindow)Thread.sleep(100)
                while(timer.isAttachedToWindow){
                    runOnUiThread{if(timer.isAttachedToWindow)refreshLiveTotals()}
                    Thread.sleep(1000)
                }
            }
            val duration=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
'''
new = '''            thread{
                while(!isFinishing && content.indexOfChild(monitorGrid)<0)Thread.sleep(100)
                while(!isFinishing && monitorGrid.isAttachedToWindow){
                    if(timer.isAttachedToWindow)runOnUiThread{if(timer.isAttachedToWindow)refreshLiveTotals()}
                    Thread.sleep(1000)
                }
            }
            var tvDialog:AlertDialog?=null
            val duration=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
'''
assert old in s, "Live total loop/action dialog anchor not found"
s = s.replace(old, new, 1)

# If an action changes the page, close this TV popup first so the new page is not hidden behind it.
s = s.replace('sendSessionCommand(i,"/clear"){Toast.makeText(this,"Rental dimulai • Rp"+rupiah(amount),Toast.LENGTH_LONG).show()}\n                            render()',
              'sendSessionCommand(i,"/clear"){Toast.makeText(this,"Rental dimulai • Rp"+rupiah(amount),Toast.LENGTH_LONG).show()}\n                            tvDialog?.dismiss();render()', 1)
s = s.replace('sendSessionCommand(i,"/clear"){Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()};render()',
              'sendSessionCommand(i,"/clear"){Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()};tvDialog?.dismiss();render()', 1)
s = s.replace('addAction("■ STOP",red){stopRental(i)}',
              'addAction("■ STOP",red){tvDialog?.dismiss();stopRental(i)}', 1)
s = s.replace('addAction("PESAN F&B",purple){foodTvContext=n;tab="F&B";render()}',
              'addAction("PESAN F&B",purple){tvDialog?.dismiss();foodTvContext=n;tab="F&B";render()}', 1)
s = s.replace('addAction("PENGATURAN TV",blue){tvControl(i)}',
              'addAction("PENGATURAN TV",blue){tvDialog?.dismiss();tvControl(i)}', 1)

old = '''            c.addView(grid);content.addView(c);gap(content,12)
        }
        val bottom=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
'''
new = '''            c.addView(grid)
            // Give every control row the full popup width and prevent button captions from clipping.
            fun fitTvCardText(v: View) {
                if (v is TextView) {
                    // Keep button captions centered; allow long labels to wrap instead of clipping.
                    v.maxLines = 2
                    v.isSingleLine = false
                    v.minHeight = dp(46)
                    v.includeFontPadding = true
                    v.ellipsize = null
                    v.textSize = 12f
                    v.setPadding(dp(5), dp(8), dp(5), dp(8))
                    v.gravity = Gravity.CENTER
                }
                if (v is android.view.ViewGroup) {
                    for (j in 0 until v.childCount) fitTvCardText(v.getChildAt(j))
                }
            }
            grid.layoutParams = LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.WRAP_CONTENT
            )
            for (j in 0 until grid.childCount) {
                val child = grid.getChildAt(j)
                val childLp = child.layoutParams as android.widget.GridLayout.LayoutParams
                childLp.width = android.view.ViewGroup.LayoutParams.MATCH_PARENT
                childLp.height = android.view.ViewGroup.LayoutParams.WRAP_CONTENT
                childLp.columnSpec = android.widget.GridLayout.spec(0)
                child.layoutParams = childLp
                fitTvCardText(child)
            }

            val monitorTile=card()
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
            val tileLp=android.widget.GridLayout.LayoutParams().apply{
                width=0;height=-2
                columnSpec=android.widget.GridLayout.spec(android.widget.GridLayout.UNDEFINED,1f)
                setMargins(dp(4),dp(4),dp(4),dp(4))
            }
            monitorGrid.addView(monitorTile,tileLp)
            monitorTile.setOnClickListener{
                checkTvConnection(ip,ports().getOrElse(i){"8765"},status)
                val scroll=ScrollView(this).apply{isFillViewport=true}
                (c.parent as? android.view.ViewGroup)?.removeView(c)
                scroll.addView(c)
                tvDialog=AlertDialog.Builder(this).setTitle(n+" • KONTROL TV")
                    .setView(scroll).setPositiveButton("TUTUP",null).create()
                tvDialog?.setOnDismissListener{(c.parent as? android.view.ViewGroup)?.removeView(c)}
                tvDialog?.show()
                tvDialog?.window?.setLayout(
                    (resources.displayMetrics.widthPixels-dp(28)).coerceAtLeast(dp(280)),
                    (resources.displayMetrics.heightPixels*0.86f).toInt()
                )
            }
            thread{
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
                                tileStatus.setTextColor(if(state=="RUNNING"||state=="PAUSED"||state=="LOS")green else if(state=="LOCKED")red else muted)
                            }
                        }
                        if(ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},tileConnection)
                    }
                    Thread.sleep(5000)
                }
            }
        }
        content.addView(monitorGrid);gap(content,10)
        val bottom=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
'''
assert old in s, "TV card attachment anchor not found"
s = s.replace(old, new, 1)

# Improve generated control popup layout after the original TV card is built.
s=s.replace('val grid=android.widget.GridLayout(this).apply{columnCount=2}', 'val grid=android.widget.GridLayout(this).apply{columnCount=1}', 1)
s=s.replace('                tvDialog?.show()\\n            }', '                tvDialog?.show()\\n                tvDialog?.window?.setLayout((resources.displayMetrics.widthPixels-dp(28)).coerceAtLeast(dp(280)),(resources.displayMetrics.heightPixels*0.86f).toInt())\\n            }', 1)
s=s.replace('namesBox.addView(label(n.uppercase(Locale.getDefault()),19f,white,true))', 'namesBox.addView(label(n,19f,white,true))', 1)
p.write_text(s, encoding="utf-8")
print("Beranda now shows monitor tiles; tapping a tile opens that TV's original control card in a popup.")
