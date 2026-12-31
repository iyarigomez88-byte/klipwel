package com.blackmamba.quickvault

import android.content.Context
import android.os.Handler
import android.os.Looper
import java.util.concurrent.Executors

/** One shared executor and store across IME/settings. Results posted to main thread. */
object VaultRuntime {
    private val executor = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private var store: VaultStore? = null
    fun <T> submit(context: Context, operation: (VaultStore) -> T, done: (Result<T>) -> Unit) {
        val app = context.applicationContext
        executor.execute {
            val result = runCatching {
                val s = store ?: VaultStore(app).also { store = it }
                operation(s)
            }
            main.post { done(result) }
        }
    }
}
