#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
if "private var fnbSearchQuery" not in s:
    marker="    private var selectedFnbCategory="
    if marker not in s: raise SystemExit("F&B category state missing")
    s=s.replace(marker,'    private var fnbSearchQuery=""\n'+marker,1)

# Search in the per-TV order menu.
tv_anchor='''            content.addView(label("DAFTAR MENU",16f,white,true))
            val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")'''
tv_ui='''            content.addView(label("CARI PRODUK F&B",13f,white,true))
            val searchInput=field("Ketik nama produk, misalnya kopi atau mie",fnbSearchQuery)
            content.addView(searchInput)
            val searchActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            searchActions.addView(btn("CARI",blue){fnbSearchQuery=searchInput.text.toString().trim();render()},LinearLayout.LayoutParams(0,-2,1f))
            searchActions.addView(btn("RESET",panel){fnbSearchQuery="";selectedFnbCategory="Semua";render()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(searchActions);gap(content,7)
            content.addView(label("DAFTAR MENU",16f,white,true))
            val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")'''
if tv_anchor not in s: raise SystemExit("TV order category anchor missing")
s=s.replace(tv_anchor,tv_ui,1)
old='''            val visible=ps.withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}'''
new='''            val query=fnbSearchQuery.trim().lowercase(Locale.ROOT)
            val visible=ps.withIndex().filter{
                (selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory) &&
                (query.isBlank()||it.value.name.lowercase(Locale.ROOT).contains(query))
            }'''
if old not in s: raise SystemExit("TV order product filter missing")
s=s.replace(old,new,1)

# Search in the management page as well.
manager_anchor='''        content.addView(label("DAFTAR PRODUK & STOK TERSEDIA",15f,white,true))
        products().forEach{product->'''
manager_ui='''        content.addView(label("CARI PRODUK F&B",13f,white,true))
        val managerSearchInput=field("Ketik nama produk yang ingin dicari",fnbSearchQuery)
        content.addView(managerSearchInput)
        val managerSearchActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        managerSearchActions.addView(btn("CARI",blue){fnbSearchQuery=managerSearchInput.text.toString().trim();render()},LinearLayout.LayoutParams(0,-2,1f))
        managerSearchActions.addView(btn("RESET",panel){fnbSearchQuery="";render()},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(managerSearchActions);gap(content,7)
        content.addView(label("DAFTAR PRODUK & STOK TERSEDIA",15f,white,true))
        val query=fnbSearchQuery.trim().lowercase(Locale.ROOT)
        products().filter{query.isBlank()||it.name.lowercase(Locale.ROOT).contains(query)}.forEach{product->'''
if manager_anchor not in s: raise SystemExit("F&B management list anchor missing")
s=s.replace(manager_anchor,manager_ui,1)
p.write_text(s,encoding="utf-8")
print("F&B product search restored in both TV ordering and F&B management menus.")
