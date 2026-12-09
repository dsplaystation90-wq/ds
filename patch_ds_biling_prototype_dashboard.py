#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Reshape each TV card vertically; keep existing timer worker and rental actions.
old='''            info.addView(label(n,16f,white,true))'''
new='''            info.addView(label(n,19f,white,true))
            val statusLabel=label("MEMERIKSA KONEKSI...",11f,yellow,true)
            info.addView(statusLabel)
            checkTvConnection(ip,ports().getOrElse(i){"8765"},statusLabel)'''
if old in s:
    s=s.replace(old,new,1)
elif 'checkTvConnection(ip,ports().getOrElse(i){"8765"},statusLabel)' not in s:
    raise SystemExit("TV card header anchor not found")
old='''            info.addView(label("PS: Rp"+rupiah(totals.first)+" • F&B: Rp"+rupiah(totals.second),11f,cyan,true))
            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(totals.third),13f,green,true))
            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}'''
new='''            info.addView(label("TOTAL PS: Rp"+rupiah(totals.first),12f,white,true))
            info.addView(label("TOTAL FNB: Rp"+rupiah(totals.second),12f,white,true))
            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(totals.third),16f,green,true))
            c.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}'''
if old in s:
    s=s.replace(old,new,1)
elif 'TOTAL PS: Rp"+rupiah(totals.first)' not in s:
    raise SystemExit("TV card totals anchor not found")

# The previous patch leaves the action row attached to the card's main row.
# Keep the TV header row, then place the existing actions in a two-column grid.
# The phone-dashboard layout script may vary whitespace; match the stable Kotlin statements.
replacement='''            val actionGrid=android.widget.GridLayout(this).apply{columnCount=2;useDefaultMargins=true}
            while(actions.childCount>0){
                val child=actions.getChildAt(0);actions.removeViewAt(0)
                val lp=android.widget.GridLayout.LayoutParams().apply{
                    width=0;height=-2
                    columnSpec=android.widget.GridLayout.spec(android.widget.GridLayout.UNDEFINED,1f)
                    setMargins(dp(3),dp(3),dp(3),dp(3))
                }
                actionGrid.addView(child,lp)
            }
            row.removeView(actions)
            c.addView(row)
            c.addView(actionGrid)
            content.addView(c);gap(content,7)'''
if 'val actionGrid=android.widget.GridLayout(this)' in s:
    # The preceding final-dashboard patch already created the two-column action grid.
    pass
else:
    s,count=re.subn(r'row\.addView\(actions\)\s*;\s*c\.addView\(row\)\s*;\s*content\.addView\(c\)\s*;\s*gap\(content,7\)',replacement,s,count=1)
    if count==0:
        raise SystemExit("TV card action grid is missing after the final-dashboard patch")

# Expand MENU TV with editable identity/network details and the missing display controls.
start=s.find("    private fun tvControl(i:Int){")
end=s.find("    private fun foodPage(){",start)
if start<0 or end<0: raise SystemExit("tvControl function boundary not found")
part=s[start:end]
# Normalize all legacy declarations in tvControl before adding the single canonical set.
# Some earlier patch attempts left a second declaration later in the function.
part=re.sub(r'(?m)^[ \t]*(?:val|var) (?:host|port|box)=.*(?:\n|$)', '', part)
signature="    private fun tvControl(i:Int){"
identity_block="""        var host=ips().getOrElse(i){""};var port=ports().getOrElse(i){"8765"}
        val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
        val tvNameField=field("Nama TV",names().getOrElse(i){"TV"})
        val tvIpField=field("Alamat IP TV",host)
        val tvPortField=field("Port server",port,true)
        box.addView(label("IDENTITAS & KONEKSI TV",14f,cyan,true))
        box.addView(tvNameField);box.addView(tvIpField);box.addView(tvPortField)
        box.addView(btn("SIMPAN NAMA / IP / PORT",green){
            val nn=names().toMutableList();val ii=ips().toMutableList();val pp=ports().toMutableList();val mm=mins().toMutableList()
            while(nn.size<=i)nn.add("TV "+(nn.size+1));while(ii.size<=i)ii.add("");while(pp.size<=i)pp.add("8765");while(mm.size<=i)mm.add("60")
            val newIp=tvIpField.text.toString().trim();val newPort=tvPortField.text.toString().trim()
            if(newIp.isBlank()||newPort.toIntOrNull()==null){Toast.makeText(this,"IP dan port harus benar",Toast.LENGTH_LONG).show()}
            else{nn[i]=tvNameField.text.toString().trim().ifBlank{"TV "+(i+1)};ii[i]=newIp;pp[i]=newPort;saveTvs(nn,ii,pp,mm);host=newIp;port=newPort;Toast.makeText(this,"Pengaturan TV disimpan",Toast.LENGTH_SHORT).show();render()}
        })
"""
if signature not in part: raise SystemExit("tvControl signature not found")
part=part.replace(signature,signature+"\n"+identity_block,1)
part=part.replace('val min=field("Durasi manual (menit)","60",true);val msg=field("Pesan bawah layar")','val min=field("Durasi manual (menit)","60",true);val msg=field("Pesan untuk TV")',1)
if 'val tvNameField=field("Nama TV"' not in part: raise SystemExit("Unable to add TV identity settings")
part=part.replace('''        box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min);box.addView(msg)''',
'''        box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min)
        box.addView(label("PESAN UNTUK TV",13f,cyan,true));box.addView(msg)''',1)
# Add clear message, sleep/wake, and image picker using the app's existing image-transfer handler.
if 'KIRIM GAMBAR KE TV INI' not in part:
    part=part.replace(
'''        actions.forEach{(s,a)->box.addView(btn(s,blue,a))}''',
'''        actions.forEach{(s,a)->box.addView(btn(s,blue,a))}
        box.addView(btn("HAPUS PESAN TV",panel){send("/text?text=")})
        box.addView(btn("SLEEP / LAYAR HITAM",panel){send("/black")})
        box.addView(btn("BANGUNKAN TV",green){send("/wake")})
        box.addView(btn("PILIH GAMBAR DARI HP",purple){
            pendingImageTvIndex=i
            val pick=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{addCategory(Intent.CATEGORY_OPENABLE);type="image/*";addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)}
            startActivityForResult(pick,579)
        })
        box.addView(btn("KIRIM GAMBAR KE TV INI",blue){Toast.makeText(this,"Pilih gambar terlebih dahulu",Toast.LENGTH_SHORT).show()})''',1)
part=part.replace('''AlertDialog.Builder(this).setTitle(names().getOrElse(i){"TV"})''','''AlertDialog.Builder(this).setTitle("MENU TV • "+names().getOrElse(i){"TV"})''',1)
s=s[:start]+part+s[end:]
# Repair dialog layouts in the generated source. Earlier feature patches may leave
# references to box without constructing the dialog container in these functions.
def ensure_dialog_box(function_name, anchor, statement):
    global s
    start=s.find("    private fun "+function_name+"(")
    if start<0:
        return
    end=s.find("\n    private fun ",start+1)
    if end<0: end=len(s)
    part=s[start:end]
    if re.search(r'\bval box\s*=',part):
        return
    if anchor not in part:
        raise SystemExit("Cannot locate dialog fields in "+function_name)
    part=part.replace(anchor,anchor+statement,1)
    s=s[:start]+part+s[end:]

ensure_dialog_box("editFnbIngredient",
    'val n=field("Nama bahan",old?.name?:"");val q=field("Stok (sachet)",old?.stock?.toString()?:"0",true);val cost=field("Modal per sachet (Rp)",old?.cost?.toString()?:"0",true)',
    '\n        val box=dialogColumn();listOf(n,q,cost).forEach{box.addView(it);gap(box,7)}')
ensure_dialog_box("editFnbIngredientStock",
    'val reason=field("Catatan update (contoh: beli stok baru)")',
    '\n        val box=dialogColumn();box.addView(label(ing.name,16f,white,true));box.addView(label("Stok saat ini: "+ing.stock+" sachet",12f,muted));box.addView(stock);gap(box,6);box.addView(reason)')
ensure_dialog_box("fnbAddIngredientStock",
    'val note=field("Catatan pembelian / penambahan")',
    '\n        val box=dialogColumn();box.addView(label(ing.name,16f,white,true));box.addView(label("Stok sebelum: "+ing.stock+" sachet",12f,muted));box.addView(qty);gap(box,6);box.addView(note)')
ensure_dialog_box("editFnbRecipe",
    'val old=fnbRecipe(product);val fields=ingredients.map{it to field(it.name+" sachet per porsi",old[it.name]?.toString()?: "0",true)}',
    '\n        val box=dialogColumn();fields.forEach{(ing,input)->box.addView(label(ing.name+" • stok "+ing.stock+" sachet",13f,white,true));box.addView(input)}')
ensure_dialog_box("cashExpenseEditor",
    'val note=field("Keterangan wajib, contoh beli es batu")',
    '\n        val box=dialogColumn();listOf(amount,category,note).forEach{box.addView(it);gap(box,7)}')
ensure_dialog_box("cashPurchaseEditor",
    'val note=field("Catatan / toko pembelian")',
    '\n        val box=dialogColumn();listOf(ingredient,qty,amount,note).forEach{box.addView(it);gap(box,7)}')
ensure_dialog_box("cashInternalEditor",
    'val reason=field("Untuk: karyawan / Owner / tester / lainnya")',
    '\n            val box=dialogColumn();box.addView(label(product.name+" • Rp"+rupiah(product.price)+" (tidak dihitung penjualan)",12f,cyan,true));box.addView(qty);box.addView(reason)')
ensure_dialog_box("cashCloseReview",
    'val outstanding=payBills().filter{it.created>=start}.sumOf{payDue(it)}',
    '\n        val box=dialogColumn()')

p.write_text(s,encoding="utf-8")
print("Dashboard cards reshaped vertically; separate PS/FNB totals and connection status; MENU TV gains editable name/IP/port, sleep/wake, clear-message and image selection.")
