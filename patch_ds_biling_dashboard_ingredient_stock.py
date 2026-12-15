#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''        val low=products().filter{it.stock<=5}'''
new='''        // Ingredient inventory is stored separately from menu-product records.
        // The dashboard must never read products().stock for ingredient warnings.
        val ingredients=fnbIngredients()
        val low=ingredients.filter{it.stock<=5}'''
if old not in s: raise SystemExit("Dashboard stock summary source not found")
s=s.replace(old,new,1)

old='''        if(low.isNotEmpty())c.addView(label("⚠ STOK MENIPIS: "+low.joinToString(", "){it.name+" ("+it.stock+")"},12f,red,true))'''
new='''        if(ingredients.isNotEmpty()){
            c.addView(label("STOK BAHAN SAAT INI: "+ingredients.joinToString(" • "){it.name+" "+it.stock+" sachet"},11f,white,true))
            if(low.isNotEmpty())c.addView(label("⚠ STOK BAHAN MENIPIS (≤5 sachet): "+low.joinToString(", "){it.name+" ("+it.stock+" sachet)"},12f,red,true))
            else c.addView(label("✓ STOK BAHAN AMAN",12f,green,true))
        }else{
            c.addView(label("DATA STOK BAHAN BELUM DIISI",12f,muted,true))
        }'''
if old not in s: raise SystemExit("Dashboard low-stock label source not found")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("Dashboard stock summary now reads the ingredient inventory (fnb_ingredients), not menu-product stock fields.")
