#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helper=r'''
    private fun showEmployeePsTodayPopup(){
        if(role!="Karyawan"){
            Toast.makeText(this,"Laporan ini khusus akun Karyawan",Toast.LENGTH_SHORT).show()
            return
        }
        val started=prefs.getLong("active_shift_started_at",0L)
        val ended=System.currentTimeMillis()
        val box=dialogColumn()
        box.addView(label("KARYAWAN: "+user,13f,cyan,true))
        if(started<=0L){
            box.addView(label("Waktu mulai shift tidak ditemukan. Silakan login kembali.",13f,muted))
        }else{
            val fmt=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID"))
            box.addView(label("MULAI JAGA: "+fmt.format(Date(started)),12f,muted))
            box.addView(label("DILIHAT SAMPAI: "+fmt.format(Date(ended)),12f,muted))
            val rows=psSessions()
                .filter{it.timestamp>=started && it.timestamp<=ended && it.employee.equals(user,true)}
                .sortedByDescending{it.timestamp}
            if(rows.isEmpty()){
                box.addView(label("Belum ada transaksi PS tercatat pada shift ini.",13f,muted))
            }else{
                rows.groupBy{it.tv}.toSortedMap().forEach{(tv,items)->
                    val c=card()
                    c.addView(label(tv,16f,white,true))
                    c.addView(label(items.size.toString()+" sesi • "+items.sumOf{it.minutes}+" menit",12f,cyan,true))
                    items.forEach{sale->
                        c.addView(label(sale.date+" • "+sale.time,12f,muted))
                        c.addView(label(sale.minutes.toString()+" menit • Rp"+rupiah(sale.amount),13f,white))
                    }
                    c.addView(label("SUBTOTAL TV: Rp"+rupiah(items.sumOf{it.amount}),14f,green,true))
                    box.addView(c);gap(box,7)
                }
                box.addView(label("TOTAL SHIFT: "+rows.size+" sesi • Rp"+rupiah(rows.sumOf{it.amount}),16f,green,true))
            }
        }
        AlertDialog.Builder(this).setTitle("LAPORAN HARI INI • RIWAYAT PS PER TV")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("TUTUP",null)
            .show()
    }
'''
if "private fun showEmployeePsTodayPopup()" not in s:
    anchor="    private fun dashboardSummaryCard():LinearLayout {"
    if anchor not in s: raise SystemExit("dashboardSummaryCard insertion point missing")
    s=s.replace(anchor,helper+"\n"+anchor,1)

old='c.addView(btn("BUKA LAPORAN HARI INI",panel){tab="Laporan PS";render()})'
new='''c.addView(btn("BUKA LAPORAN HARI INI",panel){
            if(role=="Karyawan")showEmployeePsTodayPopup()
            else {tab="Laporan PS";render()}
        })'''
if old in s:
    s=s.replace(old,new,1)
elif new not in s:
    raise SystemExit("BUKA LAPORAN HARI INI button anchor missing")

p.write_text(s,encoding="utf-8")
print("Employee daily PS report now opens as a scrollable popup from dashboard.")
