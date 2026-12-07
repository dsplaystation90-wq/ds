#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helper=r'''
    private fun showPsReportPopup(){
        val bounds=rptBounds()
        val from=bounds.first
        val to=bounds.second
        val cashier=prefs.getString("rpt_filter","")?:""
        val rows=rptPs(from,to,cashier).sortedByDescending{it.timestamp}
        val total=rows.sumOf{it.amount}
        val minutes=rows.sumOf{it.minutes}
        val box=dialogColumn()
        box.addView(label("PERIODE: "+rptDate(from)+" - "+rptDate(to),12f,cyan,true))
        box.addView(label("KASIR: "+cashier.ifBlank{"SEMUA KASIR"},12f,muted))
        box.addView(label("TOTAL SESI: "+rows.size+" • TOTAL DURASI: "+minutes+" MENIT",13f,white,true))
        box.addView(label("TOTAL PENDAPATAN PS: Rp"+rupiah(total),21f,green,true))
        if(rows.isEmpty()){
            box.addView(label("Belum ada transaksi PS pada periode ini.",13f,muted))
        }else{
            rows.groupBy{it.tv}.toSortedMap().forEach{(tv,tvRows)->
                val card=card()
                val tvTotal=tvRows.sumOf{it.amount}
                card.addView(label(tv,16f,cyan,true))
                card.addView(label(tvRows.size.toString()+" sesi • "+tvRows.sumOf{it.minutes}+" menit",12f,muted))
                tvRows.groupBy{it.psUnit}.toSortedMap().forEach{(unit,unitRows)->
                    card.addView(label(unit+" • "+unitRows.size+" sesi • Rp"+rupiah(unitRows.sumOf{it.amount}),13f,white,true))
                    unitRows.forEach{sale->
                        card.addView(label(sale.date+" "+sale.time+" • "+sale.minutes+" menit • Rp"+rupiah(sale.amount),11f,muted))
                        card.addView(label("Kasir: "+sale.employee,10f,muted))
                    }
                }
                card.addView(label("SUBTOTAL "+tv+": Rp"+rupiah(tvTotal),14f,green,true))
                box.addView(card)
                gap(box,7)
            }
        }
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
        AlertDialog.Builder(this)
            .setTitle("LAPORAN PS PER TV")
            .setView(ScrollView(this).apply{addView(box)})
            .setNegativeButton("TUTUP",null)
            .setPositiveButton("CETAK THERMAL"){_,_->printReceipt(printable)}
            .show()
    }
'''
if "private fun showPsReportPopup()" not in s:
    anchor="    private fun reportsPage(){"
    if anchor not in s: raise SystemExit("reportsPage anchor missing")
    s=s.replace(anchor,helper+"\n"+anchor,1)

button='''        content.addView(label("RINCIAN F&B",15f,white,true))'''
replacement='''        content.addView(btn("BUKA LAPORAN PS PER TV",blue){showPsReportPopup()})
        content.addView(label("RINCIAN F&B",15f,white,true))'''
if button not in s: raise SystemExit("F&B report section anchor missing")
if 'content.addView(btn("BUKA LAPORAN PS PER TV",blue){showPsReportPopup()})' not in s:
    s=s.replace(button,replacement,1)

p.write_text(s,encoding="utf-8")
print("Added PS per-TV report popup with session details and thermal print")
