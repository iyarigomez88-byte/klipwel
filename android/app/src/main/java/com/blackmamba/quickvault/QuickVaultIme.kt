package com.blackmamba.quickvault

import android.content.ClipboardManager
import android.content.Intent
import android.inputmethodservice.InputMethodService
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.KeyEvent
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/**
 * A local IME: ordinary keys are never recorded. The vault is opened only by
 * an explicit gesture; optional clipboard monitoring is limited to visible,
 * non-private input sessions.
 */
class QuickVaultIme : InputMethodService() {
    private lateinit var clipboard: ClipboardAccess
    private lateinit var prefs: Preferences
    private lateinit var root: LinearLayout
    private lateinit var body: LinearLayout
    private lateinit var toolbar: LinearLayout
    private lateinit var suggestionRow: LinearLayout
    private var panel: VaultTab? = null
    private var active = false
    private var privateField = true
    private var incognito = false
    private var symbols = false
    private var shift = false
    private var developer = false
    private var inputEpoch = 0L
    private var listening = false
    private var busy = false
    private var refreshId = 0L
    private var selectionEpoch = 0L
    private var status: TextView? = null
    private val handler = Handler(Looper.getMainLooper())
    private val suggestionTask = Runnable { updateSuggestions() }
    private val captureTask = Runnable { captureClipboard(manual=false) }
    private val listener = ClipboardManager.OnPrimaryClipChangedListener {
        handler.removeCallbacks(captureTask)
        handler.postDelayed(captureTask,90)
    }

    override fun onCreate() {
        super.onCreate()
        clipboard = ClipboardAccess(this)
        prefs = Preferences(this)
    }

    override fun onEvaluateFullscreenMode(): Boolean = false

    override fun onCreateInputView(): View {
        root = ObsidianUi.column(this).apply {
            setBackgroundColor(ObsidianUi.background)
            setPadding(dp(4),dp(5),dp(4),dp(5))
        }
        toolbar = ObsidianUi.row(this)
        body = ObsidianUi.column(this)
        suggestionRow = ObsidianUi.row(this)
        root.addView(toolbar); root.addView(body)
        render()
        return root
    }

    override fun onStartInput(info: EditorInfo?, restarting: Boolean) {
        super.onStartInput(info,restarting)
        ++inputEpoch
        active = false
        clearSession()
        privateField = info == null || VaultPolicy.isPrivateField(info.inputType, info.imeOptions)
        val cls=(info?.inputType ?: 0) and InputType.TYPE_MASK_CLASS
        symbols=cls == InputType.TYPE_CLASS_NUMBER || cls == InputType.TYPE_CLASS_PHONE || cls == InputType.TYPE_CLASS_DATETIME
        shift=false; developer=false
    }

    override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
        super.onStartInputView(info,restarting)
        ++inputEpoch
        active=true
        privateField=info == null || VaultPolicy.isPrivateField(info.inputType, info.imeOptions)
        // Restrict screenshots of the keyboard window, especially the vault.
        window?.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        updateListener()
        if (::root.isInitialized) render()
    }

    override fun onFinishInputView(finishingInput: Boolean) {
        active=false; ++inputEpoch; clearSession()
        super.onFinishInputView(finishingInput)
    }
    override fun onFinishInput() {
        active=false; ++inputEpoch; clearSession(); privateField=true
        super.onFinishInput()
    }
    override fun onWindowHidden() {
        active=false; ++inputEpoch; clearSession()
        super.onWindowHidden()
    }
    override fun onWindowShown() {
        super.onWindowShown()
        if (currentInputEditorInfo != null && isInputViewShown) {
            active=true
            privateField=currentInputEditorInfo?.let { VaultPolicy.isPrivateField(it.inputType,it.imeOptions) } ?: true
            updateListener(); if (::root.isInitialized) render()
        }
    }
    override fun onDestroy() {
        active=false; ++inputEpoch; clearSession()
        super.onDestroy()
    }

    private fun clearSession() {
        panel=null; busy=false; status=null; ++refreshId
        handler.removeCallbacks(suggestionTask)
        handler.removeCallbacks(captureTask)
        updateListener()
        if (::body.isInitialized) body.removeAllViews()
        if (::suggestionRow.isInitialized) suggestionRow.removeAllViews()
    }
    private fun vaultAllowed() = active && !privateField && !incognito
    private fun current(epoch: Long) = epoch == inputEpoch && vaultAllowed()

    private fun updateListener() {
        val wanted = ::clipboard.isInitialized && ::prefs.isInitialized &&
            VaultPolicy.mayReadClipboard(active, privateField, incognito, false, prefs.capture)
        if (wanted && !listening) { clipboard.manager.addPrimaryClipChangedListener(listener); listening=true }
        else if (!wanted && listening) { clipboard.manager.removePrimaryClipChangedListener(listener); listening=false }
    }

    private fun dp(n: Int) = ObsidianUi.dp(this,n)
    private fun key(row: LinearLayout, text: String, desc: String=text, active: Boolean=false,
                    weight: Float=1f,height: Int=43,size: Float=18f, action:()->Unit): android.widget.Button {
        val b=ObsidianUi.button(this,text,desc,active,height,size,action)
        (b.layoutParams as LinearLayout.LayoutParams).weight=weight
        row.addView(b)
        return b
    }

    private fun render() {
        if (!::root.isInitialized) return
        toolbar.removeAllViews(); body.removeAllViews(); status=null
        key(toolbar,"BM","Cambiar teclado",height=35,size=13f) {
            (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager).showInputMethodPicker()
        }
        if (vaultAllowed()) {
            key(toolbar,"Historial","Historial QuickVault",panel==VaultTab.HISTORY,height=35,size=11f) { togglePanel(VaultTab.HISTORY) }
            key(toolbar,"Notas","Notas QuickVault",panel==VaultTab.NOTES,height=35,size=12f) { togglePanel(VaultTab.NOTES) }
            key(toolbar,"★","Favoritos",panel==VaultTab.FAVORITES,height=35,size=16f) { togglePanel(VaultTab.FAVORITES) }
            key(toolbar,"DEV","Modo desarrollo",developer,height=35,size=12f) {
                developer=!developer; panel=null; render()
            }
        } else {
            toolbar.addView(ObsidianUi.label(this,"Modo privado",13f,ObsidianUi.muted), LinearLayout.LayoutParams(0,dp(35),3f))
        }
        key(toolbar,if(incognito) "Privado" else "🔒","Alternar modo incógnito",incognito,height=35,size=11f) {
            incognito=!incognito; ++inputEpoch; panel=null; busy=false; updateListener(); render()
        }
        val tab=panel
        if (tab != null && vaultAllowed()) renderVault(tab)
        else { panel=null; renderKeyboard() }
    }

    private fun togglePanel(tab: VaultTab) {
        if (!vaultAllowed()) return
        panel=if(panel==tab) null else tab; ++refreshId
        handler.removeCallbacks(suggestionTask)
        render()
    }

    private fun renderKeyboard() {
        if (!::body.isInitialized) return
        body.removeAllViews()
        suggestionRow=ObsidianUi.row(this)
        if (vaultAllowed() && !developer && !symbols) {
            body.addView(suggestionRow)
            updateSuggestions()
        }
        if (developer) {
            val tools=ObsidianUi.row(this)
            listOf("Esc" to KeyEvent.KEYCODE_ESCAPE,"Tab" to KeyEvent.KEYCODE_TAB,
                "←" to KeyEvent.KEYCODE_DPAD_LEFT,"→" to KeyEvent.KEYCODE_DPAD_RIGHT,
                "↑" to KeyEvent.KEYCODE_DPAD_UP,"↓" to KeyEvent.KEYCODE_DPAD_DOWN).forEach { (label,code) ->
                key(tools,label,height=34,size=13f) { sendKey(code) }
            }
            body.addView(tools)
            val signs=ObsidianUi.row(this)
            listOf("/", "-", "_", "|", "{", "}", "[", "]", ":").forEach { ch ->
                key(signs,ch,height=33,size=14f) { type(ch) }
            }
            body.addView(signs)
        }
        val rows=if(symbols) listOf("1234567890","@#\$%&*()-+","!?\"':;.,/") else listOf("qwertyuiop","asdfghjklñ","zxcvbnm")
        for ((i,letters) in rows.withIndex()) {
            val row=ObsidianUi.row(this)
            if(i==2 && !symbols) key(row,"⇧","Mayúsculas",shift,1.2f) { shift=!shift; render() }
            for(ch in letters) {
                val s=if(shift&&!symbols) ch.uppercaseChar().toString() else ch.toString()
                val button=key(row,s) {
                    type(s)
                    if(shift&&!symbols) { shift=false; render() }
                }
                val accented=mapOf('a' to "á",'e' to "é",'i' to "í",'o' to "ó",'u' to "ú")[ch]
                if(!symbols && accented!=null) {
                    button.setOnLongClickListener {
                        type(if(shift) accented.uppercase() else accented)
                        if(shift) { shift=false;render() }; true
                    }
                }
            }
            if(i==2) key(row,"⌫","Borrar",weight=1.25f) { backspace() }
            body.addView(row)
        }
        val bottom=ObsidianUi.row(this)
        key(bottom,if(symbols) "ABC" else "123","Cambiar símbolos",weight=1.3f) { symbols=!symbols; render() }
        key(bottom,",",weight=.8f) { type(",") }
        key(bottom,"Espacio","Espacio",weight=4f,size=14f) { type(" ") }
        key(bottom,".",weight=.8f) { type(".") }
        key(bottom,"↵","Intro",weight=1.3f) { enter() }
        body.addView(bottom)
    }

    private fun type(text: String) {
        if (!active) return
        currentInputConnection?.commitText(text,1)
        scheduleSuggestions()
    }
    private fun backspace() {
        if (!active) return
        val ic=currentInputConnection ?: return
        // KEYCODE_DEL respects selected text and secure input editors; no read of passwords.
        val sent=ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN,KeyEvent.KEYCODE_DEL))
        if(sent) ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_UP,KeyEvent.KEYCODE_DEL))
        else ic.deleteSurroundingTextInCodePoints(1,0)
        scheduleSuggestions()
    }
    private fun sendKey(code: Int) {
        if (!active) return
        val ic=currentInputConnection ?: return
        ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN,code)); ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_UP,code))
        scheduleSuggestions()
    }
    private fun enter() {
        if (!active) return
        val ic=currentInputConnection ?: return
        val options=currentInputEditorInfo?.imeOptions ?: 0
        val action=options and EditorInfo.IME_MASK_ACTION
        if(options and EditorInfo.IME_FLAG_NO_ENTER_ACTION == 0 && action != EditorInfo.IME_ACTION_NONE &&
            action != EditorInfo.IME_ACTION_UNSPECIFIED) ic.performEditorAction(action)
        else ic.commitText("\n",1)
        scheduleSuggestions()
    }
    private fun scheduleSuggestions() {
        handler.removeCallbacks(suggestionTask)
        if (vaultAllowed() && panel==null && !symbols && !developer) handler.postDelayed(suggestionTask,70)
    }
    override fun onUpdateSelection(oldSelStart: Int, oldSelEnd: Int, newSelStart: Int, newSelEnd: Int,
                                   candidatesStart: Int, candidatesEnd: Int) {
        super.onUpdateSelection(oldSelStart,oldSelEnd,newSelStart,newSelEnd,candidatesStart,candidatesEnd)
        if(oldSelStart!=newSelStart || oldSelEnd!=newSelEnd) ++selectionEpoch
        scheduleSuggestions()
    }

    private fun before(): String? {
        if (!vaultAllowed()) return null
        val ic=currentInputConnection ?: return null
        return try { if (!ic.getSelectedText(0).isNullOrEmpty()) null else ic.getTextBeforeCursor(48,0)?.toString() }
        catch (_: RuntimeException) { null }
    }
    private fun updateSuggestions() {
        if (!vaultAllowed() || panel!=null || symbols || developer || !::suggestionRow.isInitialized) return
        suggestionRow.removeAllViews()
        val prefix=before() ?: return
        val epoch=inputEpoch
        SuggestionEngine.suggest(prefix).forEach { candidate ->
            key(suggestionRow,candidate,"Sugerencia $candidate",height=33,size=13f) {
                if (current(epoch) && panel==null) {
                    val live=before()
                    if(live!=null && live==prefix) SuggestionEngine.completion(live,candidate)?.let(::type)
                    else scheduleSuggestions()
                }
            }
        }
    }

    private fun renderVault(tab: VaultTab) {
        val top=ObsidianUi.row(this)
        key(top,"← Teclado",height=37,size=12f) { panel=null; render() }
        key(top,"Guardar clip","Guardar texto actual del portapapeles",height=37,size=12f) { captureClipboard(manual=true) }
        key(top,"Gestor","Abrir gestor QuickVault",height=37,size=12f) {
            if(vaultAllowed()) startActivity(Intent(this,MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }
        body.addView(top)
        status=ObsidianUi.label(this,"Cargando bóveda local…",12f,ObsidianUi.muted).also { body.addView(it) }
        val scroll=ScrollView(this); val content=ObsidianUi.column(this)
        scroll.addView(content); body.addView(scroll,LinearLayout.LayoutParams(-1,dp(220)))
        val epoch=inputEpoch; val generation=++refreshId
        VaultRuntime.submit(this,{ store -> store.prune(); store.list(tab,limit=100) }) { result ->
            if(!current(epoch)||generation!=refreshId||panel!=tab) return@submit
            result.fold(onSuccess={ items ->
                status?.text=if(items.isEmpty()) "Sin registros" else "Toca para insertar · ★ para fijar"
                items.forEach { item ->
                    val row=ObsidianUi.row(this)
                    key(row,VaultPolicy.preview(item.text),"Insertar "+VaultPolicy.preview(item.text),weight=5f,height=46,size=13f) {
                        insertVault(item,epoch)
                    }
                    key(row,if(item.pinned) "★" else "☆","Alternar favorito",height=46,size=20f) {
                        if(current(epoch)) VaultRuntime.submit(this,{ it.pin(item.id,!item.pinned) }) {
                            if(current(epoch)&&panel==tab) render()
                        }
                    }
                    content.addView(row)
                }
            },onFailure={ status?.text="No se pudo abrir la bóveda. Revisa el gestor." })
        }
    }

    private fun insertVault(item: VaultItem, epoch: Long) {
        if(!current(epoch)||busy||panel==null) return
        busy=true
        val tab=panel
        val generation=refreshId
        val selection=selectionEpoch
        VaultRuntime.submit(this,{ it.get(item.id) }) { result ->
            if(!current(epoch)) return@submit
            busy=false
            if(panel!=tab || generation!=refreshId || selection!=selectionEpoch) {
                status?.text="El destino o la selección cambió; vuelve a seleccionar"
                return@submit
            }
            val fresh=result.getOrNull()
            if(fresh==null||fresh.text!=item.text||fresh.kind!=item.kind) {
                status?.text="La selección dejó de estar disponible"; return@submit
            }
            // The user tapped an item; insert once into the still-active input session.
            val inserted=currentInputConnection?.commitText(fresh.text,1)==true
            if(inserted) { panel=null; render() } else status?.text="El campo ya no admite inserción"
        }
    }
    private fun captureClipboard(manual: Boolean) {
        if(!VaultPolicy.mayReadClipboard(active,privateField,incognito,manual,prefs.capture)) return
        val text=clipboard.readAllowed()
        if(text==null) { if(manual) status?.text="Sin texto permitido en portapapeles";return }
        val epoch=inputEpoch
        VaultRuntime.submit(this,{ it.recordClipboard(text) }) { result ->
            if(!current(epoch)) return@submit
            if(result.isSuccess) { if(panel!=null) { render();status?.text="Clip guardado o ya existente" } }
            else if(manual) status?.text="No se pudo guardar el clip"
        }
    }
}
