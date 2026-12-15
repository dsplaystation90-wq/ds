#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Store surcharge details independently from PS and F&B totals so reporting
# can identify the extra-person and extra-controller income separately.
if "private fun extraChargeAmount(billId:Long)" not in s:
    helper=r'''
    private data class ExtraCharge(val room:String,val people:Int,val extraPeople:Int,val personRate:Int,val sticks:Int,val stickRate:Int,val miscNote:String="",val miscAmount:Int=0){
        val peopleTotal:Int get()=extraPeople*personRate
        val stickTotal:Int get()=sticks*stickRate
        val total:Int get()=peopleTotal+stickTotal+miscAmount
    }
    private fun extraCharge(billId:Long):ExtraCharge? {
        val raw=prefs.getString("bill_extra_"+billId,"") ?: ""
        if(raw.isBlank())return null
        val a=raw.split("|")
        if(a.size<6)return null
        return ExtraCharge(a[0],a[1].toIntOrNull()?:0,a[2].toIntOrNull()?:0,
            a[3].toIntOrNull()?:0,a[4].toIntOrNull()?:0,a[5].toIntOrNull()?:0,
            if(a.size>6)a[6] else "",if(a.size>7)a[7].toIntOrNull()?:0 else 0)
    }
    private fun extraChargeAmount(billId:Long)=extraCharge(billId)?.total?:0

    private fun extraChargeSettings(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengatur tarif biaya tambahan",Toast.LENGTH_LONG).show();return}
        val box=dialogColumn()
        box.addView(label("KAPASITAS & TARIF TAMBAHAN ORANG",14f,cyan,true))
        val fields=mutableListOf<android.widget.EditText>()
        val keys=listOf("Reguler","VIP","VVIP")
        val capacities=keys.mapIndexed{i,k->field("Kapasitas maksimal $k (orang)",prefs.getInt("extra_capacity_"+k.lowercase(),listOf(4,6,8)[i]).toString(),true)}
        val rates=keys.map{ k->field("Tarif setiap orang di atas kapasitas $k (Rp)",prefs.getInt("extra_person_"+k.lowercase(),0).toString(),true)}
        box.addView(label("Isi tarif 0 jika belum ingin mengenakan biaya.",11f,muted))
        capacities.forEach{box.addView(it);gap(box,5)}
        rates.forEach{box.addView(it);gap(box,5)}
        box.addView(label("TARIF TAMBAHAN STIK",14f,cyan,true))
        val stick=field("Harga per stik tambahan (Rp)",prefs.getInt("extra_stick_rate",0).toString(),true)
        box.addView(stick)
        AlertDialog.Builder(this).setTitle("Pengaturan Biaya Tambahan")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SIMPAN"){_,_->
                val all=capacities+rates+listOf(stick)
                val values=all.map{it.text.toString().toIntOrNull()}
                if(values.any{it==null || it<0} || capacities.any{(it.text.toString().toIntOrNull()?:0)<=0}){
                    Toast.makeText(this,"Kapasitas harus lebih dari 0 dan semua tarif tidak boleh negatif",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val edit=prefs.edit()
                keys.forEachIndexed{i,k->edit.putInt("extra_capacity_"+k.lowercase(),values[i]!!)}
                keys.forEachIndexed{i,k->edit.putInt("extra_person_"+k.lowercase(),values[i+3]!!)}
                edit.putInt("extra_stick_rate",values[6]!!).apply()
                Toast.makeText(this,"Pengaturan biaya tambahan disimpan",Toast.LENGTH_SHORT).show()
            }.setNegativeButton("BATAL",null).show()
    }

    private fun showExtraChargeDialog(tvIndex:Int){
        val tv=names().getOrElse(tvIndex){"TV "+(tvIndex+1)}
        val room=prefs.getString("room_type_"+tvIndex,"Reguler") ?: "Reguler"
        val key=room.lowercase()
        val capacity=prefs.getInt("extra_capacity_"+key,when(room){"VIP"->6;"VVIP"->8;else->4})
        val personRate=prefs.getInt("extra_person_"+key,0)
        val stickRate=prefs.getInt("extra_stick_rate",0)
        val oldBillId=prefs.getLong("pay_active_bill_"+tv,0L)
        val bill=payBill(oldBillId) ?: payEnsureBill(tv)
        val old=extraCharge(bill.id)
        val people=field("Jumlah seluruh pelanggan di ruangan ini",old?.people?.toString()?:"$capacity",true)
        val sticks=field("Jumlah stik tambahan",old?.sticks?.toString()?: "0",true)
        val miscNote=field("Keterangan biaya tambahan tidak terduga",old?.miscNote?: "",false)
        val miscAmount=field("Nominal biaya tambahan tidak terduga (Rp)",old?.miscAmount?.toString()?: "0",true)
        val box=dialogColumn()
        box.addView(label(tv+" • "+room+" ROOM",15f,cyan,true))
        box.addView(label("Kapasitas: $capacity orang • Tarif kelebihan: Rp"+rupiah(personRate)+"/orang",12f,muted))
        box.addView(people)
        box.addView(label("Tarif stik tambahan: Rp"+rupiah(stickRate)+"/stik",12f,muted))
        box.addView(sticks)
        box.addView(label("BIAYA TAMBAHAN LAIN-LAIN / TIDAK TERDUGA",14f,cyan,true))
        box.addView(miscNote)
        box.addView(miscAmount)
        box.addView(label("Isi keterangan dan nominal bila ada biaya tak terduga. Isi 0 bila tidak ada.",11f,muted))
        if(old!=null)box.addView(label("Biaya tambahan saat ini: Rp"+rupiah(old.total),12f,yellow,true))
        AlertDialog.Builder(this).setTitle("BIAYA TAMBAHAN • "+tv)
            .setView(box).setPositiveButton("SIMPAN KE TAGIHAN"){_,_->
                val count=people.text.toString().toIntOrNull()?:-1
                val stickCount=sticks.text.toString().toIntOrNull()?:-1
                val miscValue=miscAmount.text.toString().toIntOrNull()?:-1
                if(count<0||stickCount<0||miscValue<0){
                    Toast.makeText(this,"Jumlah orang dan stik harus angka 0 atau lebih",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val extra=(count-capacity).coerceAtLeast(0)
                val detail=ExtraCharge(room,count,extra,personRate,stickCount,stickRate,miscNote.text.toString().trim(),miscValue)
                prefs.edit().putString("bill_extra_"+bill.id,
                    listOf(detail.room,detail.people,detail.extraPeople,detail.personRate,detail.sticks,detail.stickRate,detail.miscNote,detail.miscAmount).joinToString("|")).apply()
                Toast.makeText(this,"Biaya tambahan Rp"+rupiah(detail.total)+" dimasukkan ke tagihan "+tv,Toast.LENGTH_LONG).show()
                showTvBillDialog(tvIndex)
            }.setNegativeButton("BATAL",null).show()
    }
'''
    marker="    private fun dashboard(){"
    if marker not in s: raise SystemExit("Dashboard insertion point missing for extra charge feature")
    s=s.replace(marker,helper+"\n"+marker,1)

# Include surcharges in the amount due, while preserving separate PS and F&B totals.
old="private fun payTotal(b:PayBill)=b.ps+b.fnb"
if old not in s: raise SystemExit("payTotal function target missing")
s=s.replace(old,"private fun payTotal(b:PayBill)=b.ps+b.fnb+extraChargeAmount(b.id)",1)

# Show the surcharge as its own line on payment receipts.
old='appendLine("TOTAL TAGIHAN: Rp"+rupiah(total))'
new='''extraCharge(b.id)?.let{e->
                appendLine("Biaya tambahan orang ("+e.extraPeople+" x Rp"+rupiah(e.personRate)+"): Rp"+rupiah(e.peopleTotal))
                appendLine("Tambahan stik ("+e.sticks+" x Rp"+rupiah(e.stickRate)+"): Rp"+rupiah(e.stickTotal))
                if(e.miscAmount>0)appendLine("Biaya lain-lain "+e.miscNote+": Rp"+rupiah(e.miscAmount))
            }
            appendLine("TOTAL TAGIHAN: Rp"+rupiah(total))'''
if old not in s: raise SystemExit("Payment receipt total line missing")
s=s.replace(old,new,1)

# Show the same breakdown in the per-TV bill dialog.
old='box.addView(label("TOTAL F&B: Rp"+rupiah(bill.fnb),15f,white,true))'
new='''box.addView(label("TOTAL F&B: Rp"+rupiah(bill.fnb),15f,white,true))
        val extra=extraCharge(bill.id)
        if(extra!=null){
            box.addView(label("TAMBAHAN ORANG ("+extra.extraPeople+"): Rp"+rupiah(extra.peopleTotal),13f,yellow,true))
            box.addView(label("TAMBAHAN STIK ("+extra.sticks+"): Rp"+rupiah(extra.stickTotal),13f,yellow,true))
            if(extra.miscAmount>0)box.addView(label("BIAYA LAIN-LAIN ("+extra.miscNote+"): Rp"+rupiah(extra.miscAmount),13f,yellow,true))
        }'''
if old not in s: raise SystemExit("Per-TV bill dialog F&B line missing")
s=s.replace(old,new,1)

# Add the Owner's configuration to the existing Settings list.
old='''"Harga Reguler, VIP & VVIP","Kelola TV"'''
new='''"Harga Reguler, VIP & VVIP","Biaya Tambahan Stik & Orang","Kelola TV"'''
if old not in s: raise SystemExit("Owner settings sections insertion point missing")
s=s.replace(old,new,1)
old='''"Harga Reguler, VIP & VVIP"->psUnitSettings();"Kelola TV"'''
new='''"Harga Reguler, VIP & VVIP"->psUnitSettings();"Biaya Tambahan Stik & Orang"->extraChargeSettings();"Kelola TV"'''
if old not in s: raise SystemExit("Owner settings route insertion point missing")
s=s.replace(old,new,1)

# Keep the control available directly on every TV card, not hidden in MENU.
old='''actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})'''
new='''actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})
            actions.addView(btn("BIAYA TAMBAHAN • STIK / ORANG",purple){showExtraChargeDialog(i)})'''
if old not in s: raise SystemExit("TV card action insertion point missing")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("Added Owner-managed per-room capacity and per-person rates, free-form per-stick price, per-TV surcharge entry, and billing/receipt totals.")
