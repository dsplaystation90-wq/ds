#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
if "private var fnbSearchQuery" not in s:
    marker="    private var selectedFnbCategory="
    if marker not in s: raise SystemExit("F&B category state missing")
    s=s.replace(marker,'    private var fnbSearchQuery=""\n'+marker,1)

block='''            val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")
'''
ui='''            content.addView(label("CARI PRODUK F&B",13f,white,true))
            val searchInput=field("Ketik nama produk, misalnya kopi atau mie",fnbSearchQuery)
            content.addView(searchInput)
            val searchActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            searchActions.addView(btn("CARI",blue){fnbSearchQuery=searchInput.text.toString().trim();render()},LinearLayout.LayoutParams(0,-2,1f))
            searchActions.addView(btn("RESET",panel){fnbSearchQuery="";selectedFnbCategory="Semua";render()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(searchActions);gap(content,7)
'''
if block not in s: raise SystemExit("F&B category menu block not found")
s=s.replace(block,ui+block)

old='''val visible=ps.withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}'''
new='''val query=fnbSearchQuery.trim().lowercase(Locale.ROOT)
            val visible=ps.withIndex().filter{
                (selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory) &&
                (query.isBlank()||it.value.name.lowercase(Locale.ROOT).contains(query))
            }'''
if old not in s: raise SystemExit("TV order product filter not found")
s=s.replace(old,new,1)

old2='''val visible=products().withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}'''
new2='''val query=fnbSearchQuery.trim().lowercase(Locale.ROOT)
        val visible=products().withIndex().filter{
            (selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory) &&
            (query.isBlank()||it.value.name.lowercase(Locale.ROOT).contains(query))
        }'''
if old2 not in s: raise SystemExit("F&B management product filter not found")
s=s.replace(old2,new2,1)
p.write_text(s,encoding="utf-8")
print("F&B search restored in both management and TV order menus.")
