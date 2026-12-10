#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]); p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
a=s.find("    private fun dashboard(){"); b=s.find("    private fun addTv(){",a)
if a<0 or b<0: raise SystemExit("Dashboard TV tidak ditemukan")
new=r'''    private fun dashboard(){
        title("DS BILING  •  DASHBOARD","DS GAME  |  Pusat kontrol rental PlayStation")
        val top=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
        val brand=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
        brand.addView(label("DS BILING",23f,white,true));brand.addView(label("PLAY  •  RELAX  •  ENJOY",10f,yellow,true))
        top.addView(brand);top.addView(btn("TAGIHAN & PEMBAYARAN",green){showPayBillsPopup()})
        content.addView(top);gap(content,10);content.addView(label(activeShiftSummary(),12f,cyan,true))
        content.addView(dashboardSummaryCard());gap(content,10)
        names().forEachIndexed{i,n->
            val c=LinearLayout(this).apply{
                orientation=LinearLayout.VERTICAL;setPadding(dp(13),dp(13),dp(13),dp(13))
                background=android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TL_BR,intArrayOf(Color.rgb(10,28,66),Color.rgb(3,10,29))).apply{cornerRadius=dp(17).toFloat();setStroke(dp(2),Color.rgb(0,145,255))}
                elevation=dp(4).toFloat()
            }
            val head=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val namesBox=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            namesBox.addView(label(n.uppercase(Locale.getDefault()),19f,white,true));namesBox.addView(label("UNIT TV • %02d".format(i+1),10f,cyan,true))
            head.addView(namesBox);val status=label("● MEMERIKSA...",11f,yellow,true);head.addView(status);c.addView(head)
            val ip=ips().getOrElse(i){""};checkTvConnection(ip,ports().getOrElse(i){"8765"},status)
            c.addView(label("IP  $ip",10f,muted));gap(c,6)
            val assigned=assignedUnits(i);val units=if(assigned.isNotEmpty())assigned else psUnits()
            val room=Spinner(this);room.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})
            val ps=Spinner(this);ps.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,if(units.isEmpty())listOf("Belum ada unit PS") else units.map{it.name}).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            val mode=Spinner(this);mode.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("PER JAM","LOS / MENIT")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            listOf(room,ps,mode).forEach{it.setBackgroundTintList(android.content.res.ColorStateList.valueOf(cyan))}
            fun selectedRoom()=room.selectedItemPosition.coerceIn(0,3)
            fun selectedUnit()=units.getOrNull(ps.selectedItemPosition)
            val price=label("",12f,yellow,true)
            fun updatePrice(){
                val u=selectedUnit()
                price.text=if(u==null)"Tambahkan unit PS di Pengaturan" else if(mode.selectedItemPosition==0)
                    u.name+" • Rp"+rupiah(roomHourlyRate(u,selectedRoom()))+"/jam"
                else u.name+" • Rp"+rupiah(roomLosRate(u,selectedRoom()))+"/menit"
            }
            c.addView(label("JENIS RUANGAN",10f,cyan,true));c.addView(room)
            c.addView(label("PILIH UNIT PLAYSTATION",10f,cyan,true));c.addView(ps)
            c.addView(label("JENIS PAKET",10f,cyan,true));c.addView(mode);c.addView(price)
            room.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{
                override fun onNothingSelected(parent:AdapterView<*>?){}
                override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){
                    prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).apply();updatePrice()
                }
            }
            ps.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}
            mode.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}
            val timerBox=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;gravity=Gravity.CENTER;setPadding(dp(10),dp(11),dp(10),dp(11));background=android.graphics.drawable.GradientDrawable().apply{setColor(Color.rgb(2,17,42));cornerRadius=dp(12).toFloat();setStroke(dp(1),cyan)}}
            timerBox.addView(label("SISA WAKTU",10f,cyan,true))
            val timer=label(timerDisplay(i),23f,white,true).apply{gravity=Gravity.CENTER};timerBox.addView(timer);c.addView(timerBox)
            thread{while(!timer.isAttachedToWindow)Thread.sleep(100);while(timer.isAttachedToWindow){
                if(timerState(i)=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis())prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                val shown=timerDisplay(i);runOnUiThread{if(timer.isAttachedToWindow)timer.text=shown};mirrorTimerToTv(i);Thread.sleep(1000)
            }}
            val bill=liveBillForTv(i)
            c.addView(label("TOTAL PS       Rp"+rupiah(bill?.ps?:0),12f,white,true))
            c.addView(label("TOTAL F&B      Rp"+rupiah(bill?.fnb?:0),12f,white,true))
            c.addView(label("TOTAL SEMUA    Rp"+rupiah(if(bill==null)0 else payTotal(bill)),16f,green,true))
            val duration=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            val hours=field("Jam","1",true);val mins=field("Menit tambahan","0",true)
            duration.addView(hours,LinearLayout.LayoutParams(0,-2,1f));duration.addView(mins,LinearLayout.LayoutParams(0,-2,1f))
            c.addView(label("DURASI RENTAL",10f,cyan,true));c.addView(duration)
            val presets=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            listOf(1,2,3,4,5).forEach{h->presets.addView(btn(h.toString()+" JAM",blue){hours.setText(h.toString());mins.setText("0")},LinearLayout.LayoutParams(0,-2,1f))}
            c.addView(presets)
            val grid=android.widget.GridLayout(this).apply{columnCount=2}
            fun addAction(t:String,col:Int,fn:()->Unit){
                val lp=android.widget.GridLayout.LayoutParams().apply{width=0;height=-2;columnSpec=android.widget.GridLayout.spec(android.widget.GridLayout.UNDEFINED,1f);setMargins(dp(3),dp(3),dp(3),dp(3))}
                grid.addView(btn(t,col,fn),lp)
            }
            addAction("▶ MULAI",green){
                val u=selectedUnit()
                if(u==null)Toast.makeText(this,"Tambahkan unit PS terlebih dahulu",Toast.LENGTH_LONG).show()
                else{
                    val tv=names().getOrElse(i){"TV"};val r=selectedRoom()
                    if(mode.selectedItemPosition==0){
                        val entered=(hours.text.toString().toIntOrNull()?:0)*60+(mins.text.toString().toIntOrNull()?:0);val d=dsBilledMinutes(entered)
                        if(d<=0)Toast.makeText(this,"Isi durasi dengan benar",Toast.LENGTH_LONG).show()
                        else{
                            val amount=dsHalfHourPrice(roomHourlyRate(u,r),d)
                            prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"PER JAM").apply()
                            recordPsSession(tv,d,u,amount,roomLabel(r)+" - Paket Per Jam")
                            updateLocalTimer(i,"/start?minutes="+d+"&ps="+URLEncoder.encode(u.name,"UTF-8"))
                            sendSessionCommand(i,"/clear"){Toast.makeText(this,"Rental dimulai • Rp"+rupiah(amount),Toast.LENGTH_LONG).show()}
                            render()
                        }
                    }else{
                        val key="los_started_"+i+"_"+u.id
                        if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"Paket LOS unit ini sudah berjalan",Toast.LENGTH_SHORT).show()
                        else{
                            if(prefs.getLong("bill_started_"+tv,0L)<=0L)prefs.edit().putLong("bill_started_"+tv,System.currentTimeMillis()).apply()
                            prefs.edit().putLong(key,System.currentTimeMillis()).putString("bill_unit_"+tv,u.id).putString("bill_mode_"+tv,"LOS").apply()
                            val b=payEnsureBill(tv);prefs.edit().putInt("bill_los_base_"+tv,b.ps).apply()
                            updateLocalTimer(i,"/loss?ps="+URLEncoder.encode(u.name,"UTF-8"))
                            sendSessionCommand(i,"/clear"){Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()};render()
                        }
                    }
                }
            }
            addAction("◷ ATUR WAKTU",blue){tvControl(i)}
            addAction("▤ TAGIHAN",purple){showTvBillDialog(i)}
            addAction("■ STOP",red){stopRental(i)}
            addAction("F&B",purple){foodTvContext=n;tab="F&B";render()}
            addAction("STIK / TAMBAH ORANG",blue){showExtraChargeDialog(i)}
            addAction("CETAK STRUK",green){showReceiptEditor(buildCombinedReceipt(n))}
            addAction("PENGATURAN TV",blue){tvControl(i)}
            c.addView(grid);content.addView(c);gap(content,12)
        }
        val bottom=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        bottom.addView(btn("↻ REFRESH",purple){render()},LinearLayout.LayoutParams(0,-2,1f))
        bottom.addView(btn("+ TAMBAH TV",blue){addTv()},LinearLayout.LayoutParams(0,-2,1f));content.addView(bottom)
    }
'''
ptext=s[:a]+new+s[b:];p.write_text(ptext,encoding="utf-8")
print("Dashboard neon prototype diterapkan.")
