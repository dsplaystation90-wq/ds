#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''        box.addView(label("TOTAL F&B: Rp"+rupiah(bill.fnb),15f,white,true))
        val extra=extraCharge(bill.id)'''
new = '''        box.addView(label("TOTAL F&B: Rp"+rupiah(bill.fnb),15f,white,true))
        box.addView(label("RINCIAN PESANAN F&B",15f,cyan,true))
        var billDialog:AlertDialog?=null
        val billFnbRows=fnbSales().filter{prefs.getLong("pay_fnb_order_"+it.orderId,0L)==bill.id}.sortedBy{it.id}
        if(billFnbRows.isEmpty()){
            box.addView(label("Belum ada pesanan F&B pada tagihan ini.",12f,muted))
        }else{
            billFnbRows.forEach{sale->
                val item=card()
                item.addView(label(sale.product+" × "+sale.qty,14f,white,true))
                item.addView(label("Rp"+rupiah(sale.unitPrice)+" × "+sale.qty+" = Rp"+rupiah(sale.unitPrice*sale.qty),12f,muted))
                item.addView(label("Kasir: "+sale.employee,11f,muted))
                if(role=="Owner"||sale.employee.equals(user,true)){
                    item.addView(btn("HAPUS PESANAN & KEMBALIKAN STOK",red){
                        billDialog?.dismiss()
                        cancelFnbSale(sale.id){showTvBillDialog(tvIndex,fullOnly)}
                    })
                }
                box.addView(item);gap(box,5)
            }
            box.addView(label("Pesanan yang dihapus akan mengurangi tagihan dan mengembalikan bahan sesuai resep ke stok.",11f,green))
        }
        val extra=extraCharge(bill.id)'''
if s.count(old) != 1:
    raise SystemExit("Bill F&B detail insertion anchor not unique: " + str(s.count(old)))
s = s.replace(old, new, 1)

old = '''        val builder=AlertDialog.Builder(this).setTitle("CEK TAGIHAN • "+tvName)
            .setView(ScrollView(this).apply{addView(box)})
            .setNeutralButton("RIWAYAT PEMBAYARAN"){_,_->payHistoryPage(bill.id)}
            .setNegativeButton("TUTUP",null)
        if(due>0)builder.setPositiveButton(if(fullOnly)"BAYAR LUNAS" else "TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id,fullOnly)}
        else builder.setPositiveButton("LUNAS",null)
        builder.show()'''
new = '''        val builder=AlertDialog.Builder(this).setTitle("CEK TAGIHAN • "+tvName)
            .setView(ScrollView(this).apply{addView(box)})
            .setNeutralButton("RIWAYAT PEMBAYARAN"){_,_->payHistoryPage(bill.id)}
            .setNegativeButton("TUTUP",null)
        if(due>0)builder.setPositiveButton(if(fullOnly)"BAYAR LUNAS" else "TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id,fullOnly)}
        else builder.setPositiveButton("LUNAS",null)
        billDialog=builder.create()
        billDialog?.show()'''
if s.count(old) != 1:
    raise SystemExit("Bill dialog create anchor not unique: " + str(s.count(old)))
s = s.replace(old, new, 1)

old = '''    private fun cancelFnbSale(id:Long){
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val sale=rows[index]
        if(role!="Owner"&&!sale.employee.equals(user,true)){Toast.makeText(this,"Karyawan hanya boleh membatalkan pesanan miliknya sendiri",Toast.LENGTH_LONG).show();return}
        AlertDialog.Builder(this).setTitle("Batalkan transaksi?").setMessage("${sale.product} × ${sale.qty} akan dikembalikan ke stok. Gunakan untuk transaksi gagal atau salah input.").setPositiveButton("Ya, Batalkan"){_,_->
            if(!payAdjustFnbOrder(sale.orderId,-sale.qty*sale.unitPrice))return@setPositiveButton
            if(!adjustRecipeStock(sale.product,-sale.qty)){
                payAdjustFnbOrder(sale.orderId,sale.qty*sale.unitPrice)
                Toast.makeText(this,"Gagal mengembalikan stok bahan; tagihan dikembalikan seperti semula",Toast.LENGTH_LONG).show()
                return@setPositiveButton
            }
            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
            rows.removeAt(index);saveFnbSales(rows);fnbAuditAdd("BATAL",sale,0);render()
        }.setNegativeButton("Jangan",null).show()
    }'''
new = '''    private fun cancelFnbSale(id:Long,onFinished:(()->Unit)?=null){
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0){onFinished?.invoke();return}
        val sale=rows[index]
        if(role!="Owner"&&!sale.employee.equals(user,true)){
            Toast.makeText(this,"Karyawan hanya boleh membatalkan pesanan miliknya sendiri",Toast.LENGTH_LONG).show()
            onFinished?.invoke();return
        }
        AlertDialog.Builder(this).setTitle("Batalkan pesanan F&B?")
            .setMessage("${sale.product} × ${sale.qty} akan dihapus dari tagihan. Bahan sesuai resep akan dikembalikan ke stok dan laporan penjualan dikoreksi.")
            .setPositiveButton("YA, HAPUS PESANAN"){_,_->
                if(!payAdjustFnbOrder(sale.orderId,-sale.qty*sale.unitPrice)){onFinished?.invoke();return@setPositiveButton}
                if(!adjustRecipeStock(sale.product,-sale.qty)){
                    payAdjustFnbOrder(sale.orderId,sale.qty*sale.unitPrice)
                    Toast.makeText(this,"Gagal mengembalikan stok bahan; tagihan dikembalikan seperti semula",Toast.LENGTH_LONG).show()
                    onFinished?.invoke();return@setPositiveButton
                }
                if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
                rows.removeAt(index);saveFnbSales(rows);fnbAuditAdd("BATAL",sale,0);render()
                Toast.makeText(this,"Pesanan dihapus dan stok bahan dikembalikan sesuai resep",Toast.LENGTH_LONG).show()
                onFinished?.invoke()
            }.setNegativeButton("JANGAN HAPUS"){_,_->onFinished?.invoke()}.show()
    }'''
if s.count(old) != 1:
    raise SystemExit("F&B cancellation function anchor not unique: " + str(s.count(old)))

p.write_text(s.replace(old, new, 1), encoding="utf-8")
print("PASS: Tagihan now lists its linked F&B sale rows; authorized deletion uses existing stock-return, bill-adjustment, shift-counter and audit path; dialog refreshes after confirm/cancel.")
