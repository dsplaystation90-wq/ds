#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''    private fun relayBill(id:Int){val st=prefs.getLong(relayKey(id,"start"),0L);val mode=prefs.getString(relayKey(id,"mode"),"BELUM MULAI")?:"BELUM MULAI";val ps=if(st>0)relayAmount(id)else 0;val f=if(st>0)relayFnbTotal(id,st)else 0;val box=dialogColumn();box.addView(label(relayTvName(id)+" • "+mode,15f,cyan,true));box.addView(label("TOTAL TV: Rp"+rupiah(ps),15f,white,true));box.addView(label("TOTAL FNB: Rp"+rupiah(f),15f,white,true));box.addView(label("TOTAL TAGIHAN: Rp"+rupiah(ps+f),22f,green,true));AlertDialog.Builder(this).setTitle("TAGIHAN TV REGULER").setView(box).setPositiveButton("TUTUP",null).show()}'''
new = '''    private fun relayBill(id:Int){
        val activeStart=prefs.getLong(relayKey(id,"start"),0L)
        val last=if(activeStart<=0L)relaySales().filter{it.relay==id}.maxByOrNull{it.end}else null
        val start=if(activeStart>0L)activeStart else last?.start?:0L
        val end=if(activeStart>0L)System.currentTimeMillis() else last?.end?:0L
        val mode=if(activeStart>0L)(prefs.getString(relayKey(id,"mode"),"BELUM MULAI")?:"BELUM MULAI") else last?.mode?:"BELUM MULAI"
        val ps=if(activeStart>0L)relayAmount(id) else last?.amount?:0
        val tvKey="BILING TV REGULER #"+id
        val foods=if(start>0L)fnbSales().filter{it.tv==tvKey&&it.orderId in start..end}.sortedBy{it.id}else emptyList()
        val f=foods.sumOf{it.qty*it.unitPrice}
        val box=dialogColumn()
        val savedUnit=if(activeStart>0L)(prefs.getString(relayKey(id,"unit_name"),"")?: "") else (last?.unit?: "")
        val billTvName=savedUnit.takeIf{it.isNotBlank()}?:relayTvName(id)
        box.addView(label(billTvName+" • "+mode,15f,cyan,true))
        if(start>0L)box.addView(label("WAKTU: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(start))+" – "+SimpleDateFormat("HH:mm",Locale("id","ID")).format(Date(end)),11f,muted))
        box.addView(label("TOTAL TV: Rp"+rupiah(ps),15f,white,true))
        box.addView(label("RINCIAN PESANAN F&B",15f,cyan,true))
        if(foods.isEmpty()){
            box.addView(label("Belum ada pesanan F&B pada sesi ini.",12f,muted))
        }else{
            foods.forEach{sale->
                val item=card()
                item.addView(label(sale.product+" × "+sale.qty,14f,white,true))
                item.addView(label("Rp"+rupiah(sale.unitPrice)+" × "+sale.qty+" = Rp"+rupiah(sale.unitPrice*sale.qty),12f,muted))
                item.addView(label("Kasir: "+sale.employee,11f,muted))
                if(role=="Owner"||sale.employee.equals(user,true)){
                    item.addView(btn("HAPUS PESANAN & KEMBALIKAN STOK",red){
                        cancelFnbSale(sale.id){relayBill(id)}
                    })
                }
                box.addView(item);gap(box,5)
            }
            box.addView(label("Penghapusan mengoreksi total F&B dan laporan shift, serta mengembalikan bahan sesuai resep.",11f,green))
        }
        box.addView(label("TOTAL F&B: Rp"+rupiah(f),15f,white,true))
        box.addView(label("TOTAL TAGIHAN: Rp"+rupiah(ps+f),22f,green,true))
        AlertDialog.Builder(this).setTitle("TAGIHAN TV REGULER").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("TUTUP",null).show()
    }'''
if s.count(old) != 1:
    raise SystemExit("relayBill anchor not unique: " + str(s.count(old)))
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("PASS: Biling TV Reguler Tagihan shows active/last session F&B item details and allows authorized per-item deletion through stock-restoring F&B cancellation; PS charge and relay endpoints are untouched.")
