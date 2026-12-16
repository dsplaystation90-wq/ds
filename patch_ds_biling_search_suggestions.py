from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'remote/src/main/java/id/dsgame/remote/MainActivity.kt'
s=p.read_text()
marker='    private fun dialogColumn()=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(14),dp(12),dp(14),dp(12));setBackgroundColor(navy)}'
helper=r'''    private fun attachSearchSuggestions(input:EditText, source:()->List<String>){
        var suggestionPopup:android.widget.PopupWindow?=null
        input.addTextChangedListener(object:android.text.TextWatcher{
            override fun beforeTextChanged(s:CharSequence?,start:Int,count:Int,after:Int){}
            override fun onTextChanged(s:CharSequence?,start:Int,before:Int,count:Int){}
            override fun afterTextChanged(editable:android.text.Editable?){
                val query=editable?.toString()?.trim().orEmpty()
                if(query.isBlank()){suggestionPopup?.dismiss();suggestionPopup=null;return}
                val matches=source().filter{it.isNotBlank() && it.contains(query,true)}.distinct().sortedBy{it.lowercase(Locale.ROOT)}.take(8)
                if(matches.isEmpty()){suggestionPopup?.dismiss();suggestionPopup=null;return}
                val list=android.widget.ListView(this@MainActivity).apply{
                    dividerHeight=dp(1)
                    adapter=android.widget.ArrayAdapter(this@MainActivity,android.R.layout.simple_list_item_1,matches)
                    setOnItemClickListener{_,_,position,_->
                        input.setText(matches[position]);input.setSelection(input.text.length)
                        suggestionPopup?.dismiss();suggestionPopup=null
                    }
                }
                suggestionPopup?.dismiss()
                suggestionPopup=android.widget.PopupWindow(list,input.width.coerceAtLeast(dp(220)),dp(220),true).apply{
                    isOutsideTouchable=true
                    setBackgroundDrawable(android.graphics.drawable.ColorDrawable(Color.WHITE))
                    elevation=dp(8).toFloat()
                    if(input.isAttachedToWindow && input.width>0)showAsDropDown(input)
                }
            }
        })
        input.setOnFocusChangeListener{_,hasFocus->if(!hasFocus){input.postDelayed({suggestionPopup?.dismiss();suggestionPopup=null},150)}}
    }
    private fun cashierSuggestionNames():List<String> = (listOf(user,prefs.getString("active_shift_employee","")?:"") + psSessions().map{it.employee} + fnbSales().map{it.employee}).filter{it.isNotBlank()}.distinct()
'''
if marker not in s: raise SystemExit('dialogColumn marker not found')
if 'private fun attachSearchSuggestions' not in s: s=s.replace(marker,helper+'\n'+marker,1)
repls={
'            content.addView(searchInput)':'            attachSearchSuggestions(searchInput){products().map{it.name}}\n            content.addView(searchInput)',
'        content.addView(managerSearchInput)':'        attachSearchSuggestions(managerSearchInput){products().map{it.name}}\n        content.addView(managerSearchInput)',
'        content.addView(filterInput);content.addView(cashierInput)':'        attachSearchSuggestions(filterInput){cashierSuggestionNames()}\n        attachSearchSuggestions(cashierInput){cashierSuggestionNames()}\n        content.addView(filterInput);content.addView(cashierInput)',
'            AlertDialog.Builder(this).setTitle("FILTER KASIR")':'            attachSearchSuggestions(input){cashierSuggestionNames()}\n            AlertDialog.Builder(this).setTitle("FILTER KASIR")'
}
for old,new in repls.items():
    if old not in s: print('WARNING missing anchor:',old)
    else: s=s.replace(old,new,1)
p.write_text(s)
print('search suggestion patch applied')
