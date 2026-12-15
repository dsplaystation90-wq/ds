from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text()
old = '''        val method=Spinner(this).apply{adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,listOf("TUNAI","QRIS"))}
        val allocation=Spinner(this).apply{adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,if(fullOnly) listOf("GABUNGAN PS + F&B") else listOf("GABUNGAN PS + F&B","PS","F&B"))}
        val note=field("Catatan / nomor referensi QRIS (opsional)")
        val box=dialogColumn()
        box.addView(label("Tagihan "+b.tv+" • Total Rp"+rupiah(payTotal(b))+" • Sisa Rp"+rupiah(due),13f,cyan,true))
        listOf(android.widget.TextView(this).apply{text="Nama pembayar"},payer,
            android.widget.TextView(this).apply{text="Metode pembayaran"},method,
            android.widget.TextView(this).apply{text="Alokasi pembayaran"},allocation,
            android.widget.TextView(this).apply{text="Nominal diterima"},amount,note).forEach{box.addView(it);gap(box,5)}
'''
new = '''        fun paymentAdapter(items:List<String>)=object: android.widget.ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,items){
            override fun getView(position:Int,convertView:View?,parent:android.view.ViewGroup):View {
                return (super.getView(position,convertView,parent) as TextView).apply {
                    setTextColor(white); textSize=15f; setPadding(dp(10),dp(8),dp(10),dp(8))
                    setBackgroundColor(panel2)
                }
            }
            override fun getDropDownView(position:Int,convertView:View?,parent:android.view.ViewGroup):View {
                return (super.getDropDownView(position,convertView,parent) as TextView).apply {
                    setTextColor(white); textSize=15f; setPadding(dp(12),dp(12),dp(12),dp(12))
                    setBackgroundColor(panel)
                }
            }
        }
        val method=Spinner(this).apply{adapter=paymentAdapter(listOf("TUNAI","QRIS"));backgroundTintList=android.content.res.ColorStateList.valueOf(cyan)}
        val allocation=Spinner(this).apply{adapter=paymentAdapter(if(fullOnly) listOf("GABUNGAN PS + F&B") else listOf("GABUNGAN PS + F&B","PS","F&B"));backgroundTintList=android.content.res.ColorStateList.valueOf(cyan)}
        val note=field("Catatan / nomor referensi QRIS (opsional)")
        val box=dialogColumn()
        box.addView(label("Tagihan "+b.tv+" • Total Rp"+rupiah(payTotal(b))+" • Sisa Rp"+rupiah(due),13f,cyan,true))
        fun paymentCaption(value:String)=TextView(this).apply {
            text=value; textSize=14f; setTextColor(white); setTypeface(null,Typeface.BOLD)
            setPadding(dp(2),dp(5),dp(2),dp(3))
        }
        listOf(paymentCaption("Nama pembayar"),payer,
            paymentCaption("Metode pembayaran"),method,
            paymentCaption("Alokasi pembayaran"),allocation,
            paymentCaption("Nominal diterima"),amount,paymentCaption("Catatan / nomor referensi (opsional)"),note).forEach{box.addView(it);gap(box,5)}
'''
if old not in s:
    raise SystemExit("Target payment dialog block not found; no changes made")
p.write_text(s.replace(old,new,1))
print("Patched payment dialog contrast")
