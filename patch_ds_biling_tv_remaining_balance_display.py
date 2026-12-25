#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''            val allTotalLabel=label("",16f,Color.rgb(75,207,145),true)
            fun refreshLiveTotals(){
                val currentBill=liveBillForTv(i)
                psTotalLabel.text="TOTAL PS       Rp"+rupiah(currentBill?.ps?:0)
                fnbTotalLabel.text="TOTAL F&B      Rp"+rupiah(currentBill?.fnb?:0)
                allTotalLabel.text="TOTAL SEMUA    Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill))
            }
            refreshLiveTotals()
            c.addView(psTotalLabel);c.addView(fnbTotalLabel);c.addView(allTotalLabel)'''
new='''            val paidTotalLabel=label("",12f,Color.rgb(116,190,150),true)
            val allTotalLabel=label("",18f,Color.rgb(255,205,95),true)
            fun refreshLiveTotals(){
                val currentBill=liveBillForTv(i)
                val total=if(currentBill==null)0 else payTotal(currentBill)
                val paid=if(currentBill==null)0 else payCollected(currentBill.id)
                val due=if(currentBill==null)0 else payDue(currentBill)
                psTotalLabel.text="TOTAL PS       Rp"+rupiah(currentBill?.ps?:0)
                fnbTotalLabel.text="TOTAL F&B      Rp"+rupiah(currentBill?.fnb?:0)
                paidTotalLabel.text="SUDAH DIBAYAR  Rp"+rupiah(paid)+" dari Rp"+rupiah(total)
                allTotalLabel.text="SISA TAGIHAN   Rp"+rupiah(due)
                allTotalLabel.setTextColor(if(due==0)Color.rgb(75,207,145) else Color.rgb(255,205,95))
            }
            refreshLiveTotals()
            c.addView(psTotalLabel);c.addView(fnbTotalLabel);c.addView(paidTotalLabel);c.addView(allTotalLabel)'''
if s.count(old)!=1: raise SystemExit("TV control live total block not uniquely found: "+str(s.count(old)))
s=s.replace(old,new,1)

old='''            val initialBill=liveBillForTv(i)
            val tileTotal=label("TOTAL TAGIHAN  Rp"+rupiah(if(initialBill==null)0 else payTotal(initialBill)),14f,Color.rgb(255,215,125),true).apply{'''
new='''            val initialBill=liveBillForTv(i)
            val tileTotal=label("SISA TAGIHAN  Rp"+rupiah(if(initialBill==null)0 else payDue(initialBill)),14f,Color.rgb(255,215,125),true).apply{'''
if s.count(old)!=1: raise SystemExit("Monitor tile initial amount label not uniquely found: "+str(s.count(old)))
s=s.replace(old,new,1)

old='''                        val totalText="TOTAL TAGIHAN  Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill))'''
new='''                        val totalText="SISA TAGIHAN  Rp"+rupiah(if(currentBill==null)0 else payDue(currentBill))'''
if s.count(old)!=1: raise SystemExit("Monitor tile refresh amount not uniquely found: "+str(s.count(old)))
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("PASS: TV control shows original PS/F&B amounts plus amount paid and remaining balance; monitor card now shows remaining balance. Payment ledger and billing calculations are unchanged.")
