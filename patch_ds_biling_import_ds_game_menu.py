from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Explicit product names keep temperature variants and different prices separate.
menu=[
("Intermie",4000),("Indomie",6000),("Sedap",6000),("Telur",4000),("Nasi",3000),
("Pop Ice",3000),("Nutrisari",3000),("DS Tea",2000),("Milo Dingin",6000),
("Chocolatos Dingin",6000),("Matcha Dingin",6000),("Joshua",6000),("Extrajos",4000),
("Es Teh",4000),("Good Day Choco Dingin",5000),("Good Day Cappuccino Dingin",6000),
("Susu Dingin",4000),("White Coffee Dingin",5000),("Aqua",5000),
("White Coffee Panas",4000),("Good Day Choco Panas",4000),
("Good Day Cappuccino Panas",6000),("Kapal Api",4000),("ABC Plus",3000),
("Teh Panas",4000),("Susu Panas",4000),("Snack DS",1000)
]
literal=",\n".join('            Product("'+n.replace('"','\\"')+'",0,'+str(price)+',0)' for n,price in menu)
helper='''
    private fun importDsGameMenu(){
        if(prefs.getBoolean("ds_game_menu_2026_imported",false))return
        val supplied=listOf(
'''+literal+'''
        )
        val current=products().toMutableList()
        supplied.forEach{item->
            val i=current.indexOfFirst{it.name.equals(item.name,true)}
            if(i<0)current.add(item) else current[i]=current[i].copy(price=item.price)
        }
        saveProducts(current)
        prefs.edit().putBoolean("ds_game_menu_2026_imported",true).apply()
    }
'''
if "private fun importDsGameMenu()" not in s:
    marker="    private fun foodPage(){"
    if marker not in s:raise SystemExit("foodPage marker missing for menu import helper")
    s=s.replace(marker,helper+"\n"+marker,1)

# Add explicit food-category recognition for the supplied menu.
old='''            listOf("mie","mi ","roti","sosis","nugget","kentang","burger","sandwich","goreng").any{n.contains(it)}->"Makanan Ringan"'''
new='''            listOf("intermie","indomie","sedap","telur","nasi").any{n.contains(it)}->"Makanan"
            listOf("mie","mi ","roti","sosis","nugget","kentang","burger","sandwich","goreng").any{n.contains(it)}->"Makanan"'''
if old not in s:raise SystemExit("category mapping anchor missing")
s=s.replace(old,new,1)
s=s.replace('listOf("snack","keripik","chips","chiki","wafer","biskuit","biscuit","ciki").any{n.contains(it)}->"Snack"',
            'listOf("snack","keripik","chips","chiki","wafer","biskuit","biscuit","ciki").any{n.contains(it)}->"Snack"',1)
s=s.replace('val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")',
            'val categories=listOf("Semua","Makanan","Minuman","Snack","Lainnya")',1)

# Import once during app startup; existing products are retained and matching names get the supplied price.
old='override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();showLogin()}'
new='override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();importDsGameMenu();showLogin()}'
if old not in s:raise SystemExit("onCreate import hook missing")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("Imported 27 DS GAME F&B menu products and prices; preserved other products and existing stock")
