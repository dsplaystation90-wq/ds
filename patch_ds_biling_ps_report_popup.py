#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helpers=r'''
    private fun showPsReportDetailPopup(from:Long,to:Long,cashier:String){
        val rows=rptPs(from,to,cashier).sortedByDescending{it.timestamp}
        val box=dialogColumn()
        if(rows.isEmpty()){
            box.addView(label("Belum ada transaksi PS pada periode ini.",13f,muted))
        }else{
            rows.groupBy{it.tv}.toSortedMap().forEach{(tv,tvRows)->
                val c=card()
                c.addView(label(tv,15f,cyan,true))
                c.addView(label(tvRows.size.toString()+" sesi • "+tvRows.sumOf{it.minutes}+" menit • Rp"+rupiah(tvRows.sumOf{it.amount}),12f,green,true))
                tvRows.forEach{sale->
                    c.addView(label(sale.date+" "+sale.time+" • "+sale.psUnit,12f,white,true))
                    c.addView(label(sale.minutes.toString()+" menit • Rp"+rupiah(sale.amount)+" • "+sale.employee,11f,muted))
                }
                box.addView(c);gap(box,6)
            }
        }
        AlertDialog.Builder(this).setTitle("RINCIAN LAPORAN PS PER TV")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("TUTUP",null).show()
    }

    private fun showPsReportPopup(){
        val bounds=rptBounds()
        val from=bounds.first
        val to=bounds.second
        val cashier=prefs.getString("rpt_filter","")?:""
        val rows=rptPs(from,to,cashier)
        val total=rows.sumOf{it.amount}
        val minutes=rows.sumOf{it.minutes}
        val mode=prefs.getString("rpt_mode","DAY")?:"DAY"
        val box=dialogColumn()
        val summary=card()
        summary.addView(label("PERIODE: "+rptDate(from)+" - "+rptDate(to),12f,cyan,true))
        summary.addView(label("KASIR: "+cashier.ifBlank{"SEMUA KASIR"},12f,muted))
        summary.addView(label("TOTAL SESI: "+rows.size+" • DURASI: "+minutes+" MENIT",13f,white,true))
        summary.addView(label("TOTAL PENDAPATAN PS",12f,muted,true))
        summary.addView(label("Rp"+rupiah(total),24f,green,true))
        box.addView(summary)
        val period=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        period.addView(btn("HARIAN",if(mode=="DAY")green else panel){
            rptPeriod(false);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))
        period.addView(btn("BULANAN",if(mode=="MONTH")green else panel){
            rptPeriod(true);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))
        box.addView(period)
        box.addView(btn("FILTER KASIR",blue){
            val input=EditText(this).apply{
                setSingleLine(true)
                hint="Kosongkan untuk semua kasir"
                setText(cashier)
                setPadding(24,16,24,16)
            }
            AlertDialog.Builder(this).setTitle("FILTER KASIR")
                .setView(input)
                .setNegativeButton("BATAL",null)
                .setPositiveButton("TERAPKAN"){_,_->
                    prefs.edit().putString("rpt_filter",input.text.toString().trim()).apply()
                    showPsReportPopup()
                }.show()
        })
        box.addView(btn("LIHAT RINCIAN PER TV",purple){
            showPsReportDetailPopup(from,to,cashier)
        })
        val printable=buildString{
            appendLine("DS BILING / DS GAME")
            appendLine("LAPORAN RENTAL PS PER TV")
            appendLine("Periode: "+rptDate(from)+" - "+rptDate(to))
            appendLine("Kasir: "+cashier.ifBlank{"SEMUA KASIR"})
            appendLine("--------------------------------")
            rows.groupBy{it.tv}.toSortedMap().forEach{(tv,tvRows)->
                appendLine(tv+" • "+tvRows.size+" sesi")
                tvRows.groupBy{it.psUnit}.toSortedMap().forEach{(unit,unitRows)->
                    appendLine(unit+" • "+unitRows.size+" sesi • Rp"+rupiah(unitRows.sumOf{it.amount}))
                    unitRows.forEach{appendLine(it.date+" "+it.time+" • "+it.minutes+" mnt • Rp"+rupiah(it.amount)+" • "+it.employee)}
                }
                appendLine("Subtotal TV: Rp"+rupiah(tvRows.sumOf{it.amount}))
                appendLine("--------------------------------")
            }
            appendLine("TOTAL SESI: "+rows.size)
            appendLine("TOTAL DURASI: "+minutes+" menit")
            appendLine("TOTAL PS: Rp"+rupiah(total))
        }
        box.addView(btn("CETAK LAPORAN THERMAL",green){printReceipt(printable)})
        AlertDialog.Builder(this).setTitle("LAPORAN PS")
            .setView(box)
            .setNegativeButton("TUTUP",null)
            .show()
    }
'''

pattern=r'    private fun showPsReportPopup\s*\(\s*\)\s*\{.*?\n    \}'
m=re.search(pattern,s,re.S)
if m:
    s=s[:m.start()]+helpers.rstrip()+s[m.end():]
else:
    anchor="    private fun reportsPage(){"
    if anchor not in s:
        raise SystemExit("reportsPage() insertion point missing; source unchanged")
    s=s.replace(anchor,helpers.rstrip()+"\\n\\n"+anchor,1)
p.write_text(s,encoding="utf-8")
print("Restored compact Laporan PS popup menu; moved long TV details into a separate popup.")
