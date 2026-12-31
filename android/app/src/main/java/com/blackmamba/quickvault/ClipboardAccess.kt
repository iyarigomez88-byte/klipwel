package com.blackmamba.quickvault

import android.content.ClipboardManager
import android.content.Context

/** Reads only explicit/consented plain text. Does not resolve URIs or intents. */
class ClipboardAccess(context: Context) {
    val manager = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
    fun readAllowed(): String? {
        return try {
            val clip = manager.primaryClip ?: return null
            if (clip.itemCount != 1 || clip.description.extras?.getBoolean("android.content.extra.IS_SENSITIVE", false) == true)
                return null
            val item = clip.getItemAt(0)
            if (item.uri != null || item.intent != null) return null
            val text = item.text?.toString() ?: return null
            text.takeIf { VaultPolicy.allowClip(it, false) }
        } catch (_: SecurityException) { null }
    }
}
