from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''            if(old.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(old.product,delta,delta*old.unitPrice)
            if(newQty==0) rows.removeAt(index) else rows[index]=old.copy(qty=newQty)
            saveFnbSales(rows);render()'''
new='''            if(old.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(old.product,delta,delta*old.unitPrice)
            if(!payAdjustFnbOrder(old.orderId,delta*old.unitPrice))return@setPositiveButton
            if(newQty==0) rows.removeAt(index) else rows[index]=old.copy(qty=newQty)
            saveFnbSales(rows);render()'''
if old not in s: raise SystemExit("F&B edit integration anchor missing")
s=s.replace(old,new,1)

old='''            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
            rows.removeAt(index);saveFnbSales(rows);render()'''
new='''            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
            if(!payAdjustFnbOrder(sale.orderId,-sale.qty*sale.unitPrice))return@setPositiveButton
            rows.removeAt(index);saveFnbSales(rows);render()'''
if old not in s: raise SystemExit("F&B cancel integration anchor missing")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("F&B edit/cancel now adjusts the matching bill before saving inventory and sales changes")
