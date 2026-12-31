package com.blackmamba.quickvault

import android.content.Context

class Preferences(context: Context) {
    private val prefs = context.getSharedPreferences("settings", Context.MODE_PRIVATE)
    var capture: Boolean
        get() = prefs.getBoolean("clipboard_opt_in", false)
        set(value) { prefs.edit().putBoolean("clipboard_opt_in", value).apply() }
}
