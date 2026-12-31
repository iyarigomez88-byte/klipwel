package com.blackmamba.quickvault

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView

/** Explicit setup and local vault manager; no automatic clipboard reads here. */
class MainActivity : Activity() {
    private lateinit var prefs: Preferences
    private lateinit var list: LinearLayout
    private lateinit var status: TextView
    private lateinit var search: EditText
    private lateinit var tabBar: LinearLayout
    private var tab=VaultTab.HISTORY
    private var generation=0L
    private var visible=false
    private val handler=Handler(Looper.getMainLooper())
    private val refreshTask=Runnable { refresh() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        prefs=Preferences(this)
        val root=ObsidianUi.column(this).apply {
            setBackgroundColor(ObsidianUi.background)
            setPadding(dp(15),dp(12),dp(15),dp(8))
        }
        val title=ObsidianUi.label(this,"QUICKVAULT",25f,ObsidianUi.accent)
        val subtitle=ObsidianUi.label(this,"BlackMamba Keyboard · Iyari Gómez",13f,ObsidianUi.muted)
        root.addView(title); root.addView(subtitle)
        val setup=ObsidianUi.row(this)
        action(setup,"1. Habilitar") { startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)) }
        action(setup,"2. Seleccionar") { (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager).showInputMethodPicker() }
        root.addView(setup)
        val opt=Switch(this).apply {
            text="Captura voluntaria mientras se usa el teclado"
            setTextColor(ObsidianUi.foreground)
            isChecked=prefs.capture
            setOnCheckedChangeListener { _, checked -> prefs.capture=checked }
        }
        root.addView(opt)
        root.addView(ObsidianUi.label(this,"Desactivada de inicio · sin red · no registra teclas ni contraseñas",12f,ObsidianUi.muted))
        val actions=ObsidianUi.row(this)
        action(actions,"Guardar clip") { saveClipboard() }
        action(actions,"Nueva nota") { noteDialog(null) }
        root.addView(actions)
        tabBar=ObsidianUi.row(this); root.addView(tabBar); updateTabs()
        search=EditText(this).apply {
            hint="Buscar localmente"
            setTextColor(ObsidianUi.foreground); setHintTextColor(ObsidianUi.muted)
            inputType=InputType.TYPE_CLASS_TEXT
            imeOptions=EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING or EditorInfo.IME_ACTION_DONE
            addTextChangedListener(object: TextWatcher {
                override fun beforeTextChanged(s: CharSequence?,start:Int,count:Int,after:Int) {}
                override fun onTextChanged(s: CharSequence?,start:Int,before:Int,count:Int) {
                    ++generation; handler.removeCallbacks(refreshTask); handler.postDelayed(refreshTask,220)
                }
                override fun afterTextChanged(s: Editable?) {}
            })
        }
        root.addView(search)
        status=ObsidianUi.label(this,"Bóveda local",12f,ObsidianUi.muted); root.addView(status)
        list=ObsidianUi.column(this)
        val scroll=ScrollView(this).apply { addView(list) }
        root.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
        val clear=ObsidianUi.button(this,"Limpiar historial sin fijar",size=13f,height=42) { confirmClear() }
        ObsidianUi.full(this,clear,42);root.addView(clear)
        if(android.os.Build.VERSION.SDK_INT >= 35) {
            root.setOnApplyWindowInsetsListener { view, insets ->
                val bars=insets.getInsets(android.view.WindowInsets.Type.systemBars())
                view.setPadding(dp(15)+bars.left,dp(12)+bars.top,dp(15)+bars.right,dp(8)+bars.bottom)
                insets
            }
        }
        setContentView(root)
    }

    override fun onResume() {
        super.onResume();visible=true;refresh()
    }
    override fun onPause() {
        visible=false; ++generation; handler.removeCallbacks(refreshTask)
        if(::list.isInitialized) list.removeAllViews()
        super.onPause()
    }
    override fun onDestroy() {
        visible=false; ++generation; handler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }
    private fun dp(n:Int)=ObsidianUi.dp(this,n)
    private fun action(row: LinearLayout,title:String,active:Boolean=false,weight:Float=1f,callback:()->Unit) {
        val b=ObsidianUi.button(this,title,active=active,height=40,size=12f,action=callback)
        (b.layoutParams as LinearLayout.LayoutParams).weight=weight
        row.addView(b)
    }
    private fun updateTabs() {
        tabBar.removeAllViews()
        listOf(VaultTab.HISTORY to "Historial",VaultTab.NOTES to "Notas",VaultTab.FAVORITES to "Favoritos").forEach { (t,label) ->
            action(tabBar,label,t==tab) { tab=t; updateTabs();refresh() }
        }
    }

    private fun refresh() {
        if (!visible || !::list.isInitialized) return
        val token=++generation;val query=search.text.toString();val selection=tab
        list.removeAllViews();status.text="Consultando…"
        VaultRuntime.submit(this,{ it.prune();it.list(selection,query,200) }) { result ->
            if(!visible || generation!=token) return@submit
            result.fold(onSuccess={ items ->
                status.text=if(items.isEmpty()) "Sin registros" else "${items.size} resultados recientes"
                items.forEach(::addRow)
            },onFailure={status.text="Bóveda no disponible. No se reemplazará la clave ni la base."})
        }
    }

    private fun addRow(item:VaultItem) {
        val cell=ObsidianUi.column(this).apply {
            background=ObsidianUi.rounded(ObsidianUi.panel,dp(9).toFloat());setPadding(dp(8),dp(5),dp(8),dp(5))
        }
        val preview=ObsidianUi.label(this,VaultPolicy.preview(item.text),15f)
        preview.maxLines=3
        cell.addView(preview)
        val meta=java.text.DateFormat.getDateTimeInstance().format(java.util.Date(item.created))
        cell.addView(ObsidianUi.label(this,"${if(item.kind=="note") "NOTA" else "CLIP"} · $meta",11f,ObsidianUi.muted))
        val buttons=ObsidianUi.row(this)
        action(buttons,"Ver") { viewItem(item) }
        if(item.kind=="note") action(buttons,"Editar") { noteDialog(item) }
        action(buttons,if(item.pinned) "★" else "☆") {
            VaultRuntime.submit(this,{ it.pin(item.id,!item.pinned) }) { if(visible) refresh() }
        }
        action(buttons,"Eliminar") {
            AlertDialog.Builder(this).setTitle("Eliminar entrada").setMessage("¿Eliminar este registro?")
                .setNegativeButton("Cancelar",null).setPositiveButton("Eliminar") { _,_ ->
                    VaultRuntime.submit(this,{ it.delete(item.id) }) { if(visible) refresh() }
                }.show()
        }
        cell.addView(buttons);ObsidianUi.full(this,cell);list.addView(cell)
    }

    private fun viewItem(item:VaultItem) {
        val sc=ScrollView(this)
        val text=ObsidianUi.label(this,item.text,14f).apply {
            setPadding(dp(15),dp(8),dp(15),dp(8));setTextIsSelectable(true)
        }
        sc.addView(text)
        val dialog=AlertDialog.Builder(this).setTitle("Registro privado").setView(sc).setPositiveButton("Cerrar",null).show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }

    private fun noteDialog(item:VaultItem?) {
        val field=EditText(this).apply {
            setText(item?.text.orEmpty()); hint="Escribe una nota (no credenciales)"
            inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
            imeOptions=EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            minLines=4
        }
        val dialog=AlertDialog.Builder(this).setTitle(if(item==null) "Nueva nota" else "Editar nota")
            .setView(field).setNegativeButton("Cancelar",null).setPositiveButton("Guardar",null).create()
        dialog.show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            val text=field.text.toString()
            if(!VaultPolicy.allowNote(text)) { field.error="Texto vacío, demasiado largo o posible secreto";return@setOnClickListener }
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled=false
            VaultRuntime.submit(this,{ store ->
                if(item==null) { store.addNote(text);true } else store.editNote(item.id,text)
            }) { result ->
                if(!visible||!dialog.isShowing) return@submit
                if(result.getOrNull()==true) { dialog.dismiss();tab=VaultTab.NOTES;updateTabs();refresh() }
                else { field.error="No se pudo guardar";dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled=true }
            }
        }
    }
    private fun saveClipboard() {
        if(!visible||!hasWindowFocus()) return
        val text=ClipboardAccess(this).readAllowed()
        if(text==null) { status.text="Sin texto permitido en portapapeles";return }
        VaultRuntime.submit(this,{ it.recordClipboard(text) }) { result ->
            if(!visible) return@submit
            if(result.isSuccess) { tab=VaultTab.HISTORY;updateTabs();refresh() }
            else status.text="No se pudo guardar el clip"
        }
    }
    private fun confirmClear() {
        AlertDialog.Builder(this).setTitle("Limpiar historial")
            .setMessage("Se eliminan clips no fijados. Notas y favoritos se conservan.")
            .setNegativeButton("Cancelar",null).setPositiveButton("Limpiar") { _,_ ->
                VaultRuntime.submit(this,{ it.clearHistory() }) { if(visible) refresh() }
            }.show()
    }
}
