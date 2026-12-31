package com.blackmamba.quickvault

/** Portable, deterministic policy: no Android dependencies and no user telemetry. */
object VaultPolicy {
    const val MAX_CHARS = 100_000
    const val HISTORY_LIMIT = 200
    const val RETENTION_DAYS = 14
    val RETENTION_MS = RETENTION_DAYS * 86_400_000L
    private val secrets = listOf(
        Regex("-----BEGIN [^-]*PRIVATE KEY-----", RegexOption.IGNORE_CASE),
        Regex("""\b(?:gh[pousr]_[a-z0-9_]{20,}|github_pat_[a-z0-9_]{20,}|sk-[a-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b""", RegexOption.IGNORE_CASE),
        Regex("""\b(?:password|passwd|contraseña|api[_ -]?key|access[_ -]?token|authorization)\s*[:=]\s*\S+""", RegexOption.IGNORE_CASE),
        Regex("""\bBearer\s+[a-z0-9._~+/-]{12,}""", RegexOption.IGNORE_CASE)
    )

    // Android InputType masks are stable public API values; kept pure for JVM tests.
    fun isPrivateField(inputType: Int, imeOptions: Int): Boolean {
        val cls = inputType and 0x0f
        val variation = inputType and 0x00000ff0
        if (imeOptions and 0x01000000 != 0 || cls == 0) return true
        return when (cls) {
            1 -> variation == 0x80 || variation == 0x90 || variation == 0xe0
            2 -> variation == 0x10
            else -> false
        }
    }

    fun mayReadClipboard(active: Boolean, privateField: Boolean, incognito: Boolean, manual: Boolean, consent: Boolean) =
        active && !privateField && !incognito && (manual || consent)

    fun allowClip(text: String, sensitive: Boolean) =
        !sensitive && text.length <= MAX_CHARS && text.isNotBlank() && secrets.none { it.containsMatchIn(text) }

    fun allowNote(text: String) = allowClip(text, false)

    fun preview(text: String): String =
        text.take(500).replace(Regex("""\s+"""), " ").trim().take(180).ifEmpty { "(Sin texto visible al inicio)" }
}
