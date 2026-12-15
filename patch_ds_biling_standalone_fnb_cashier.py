#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Add a dedicated cashier entry point on the F&B management page.
anchor='''        title("KELOLA F&B","Pengaturan produk, persediaan bahan, dan laporan penjualan.")
'''
insert='''        title("KELOLA F&B","Pengaturan produk, persediaan bahan, dan laporan penjualan.")
        content.addView(btn("PENJUALAN FNB TANPA SEWA PS",green){
            if(fnbCart.isNotEmpty() && fnbCartTv!="Kasir"){
                Toast.makeText(this,"Selesaikan keranjang TV terlebih dahulu.",Toast.LENGTH_LONG).show()
            }else{
                foodTvContext="Kasir"
                selectedFnbCategory="Semua"
                fnbSearchQuery=""
                render()
            }
        })
'''
if 'PENJUALAN FNB TANPA SEWA PS' not in s:
    if anchor not in s: raise SystemExit("Kelola F&B page title anchor missing")
    s=s.replace(anchor,insert,1)

# Make the cashier screen clearly distinct from per-TV ordering.
old='''            title("PESAN F&B • "+tvContext,"Pilih menu, atur jumlah, lalu masukkan ke tagihan TV ini.")
            content.addView(btn("← KEMBALI KE KARTU TV",panel){foodTvContext=null;tab="Beranda";render()})'''
new='''            val isCashier=tvContext=="Kasir"
            title(if(isCashier)"PENJUALAN FNB TANPA SEWA PS" else "PESAN F&B • "+tvContext,
                if(isCashier)"Pilih makanan/minuman, masukkan keranjang, lalu simpan dan cetak struk. Tidak memakai timer atau tagihan PS."
                else "Pilih menu, atur jumlah, lalu masukkan ke tagihan TV ini.")
            content.addView(btn(if(isCashier)"← KEMBALI KE KELOLA F&B" else "← KEMBALI KE KARTU TV",panel){
                foodTvContext=null
                if(isCashier)tab="F&B" else tab="Beranda"
                render()
            })'''
if new not in s:
    if old not in s: raise SystemExit("F&B ordering header anchor missing")
    s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("Dedicated standalone F&B cashier menu added.")
