#!/usr/bin/env python3
from pathlib import Path
import re,sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
pattern=r'    private fun dashboard\(\)\{.*?\n    \}\n    private fun addTv'
replacement=r'''    private fun dashboard(){
        title("Dashboard TV","Status perangkat dan kontrol rental")
        content.addView(btn("☕  SELAMAT DATANG DI DS GAME",blue){})
        val screenWidthDp=(resources.displayMetrics.widthPixels/resources.displayMetrics.density).toInt()
        val columns=if(screenWidthDp>=600)2 else 1
        val grid=android.widget.GridLayout(this).apply{columnCount=columns;rowCount=(names().size+columns-1)/columns}
        names().forEachIndexed{i,n->
            val c=card()
            c.setPadding(dp(10),dp(10),dp(10),dp(10))
            val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            row.addView(label("TV\n%02d".format(i+1),19f,white,true).apply{gravity=Gravity.CENTER;setPadding(dp(12),dp(12),dp(12),dp(12));setBackgroundColor(blue)})
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(12),0,dp(6),0);layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            val ip=ips().getOrElse(i){""}
            info.addView(label(n,17f,white,true))
            info.addView(label(if(ip.isBlank())"● IP belum diisi" else "● Menunggu pemeriksaan koneksi",12f,yellow,true))
            info.addView(label("--:--:--",24f,white,true))
            row.addView(info)
            row.addView(btn("MENU",green){tvControl(i)})
            c.addView(row)
            val params=android.widget.GridLayout.LayoutParams(
                android.widget.GridLayout.spec(i/columns,1f),
                android.widget.GridLayout.spec(i%columns,1f)
            ).apply{width=0;height=-2;setMargins(dp(5),dp(5),dp(5),dp(5))}
            grid.addView(c,params)
        }
        content.addView(grid)
        val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        row.addView(btn("↻ Refresh",purple){render()},LinearLayout.LayoutParams(0,-2,1f))
        row.addView(btn("+ Tambah TV",blue){addTv()},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(row)
    }
    private fun addTv'''
s,n=re.subn(pattern,lambda _m: replacement,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Fungsi dashboard tidak ditemukan; patch dihentikan.")
p.write_text(s,encoding="utf-8")
print("Beranda TV sekarang memakai grid responsif: 2 kolom untuk layar >=600dp, 1 kolom untuk HP.")
