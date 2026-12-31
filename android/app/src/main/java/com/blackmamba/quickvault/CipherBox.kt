package com.blackmamba.quickvault

import javax.crypto.Cipher
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Each row is bound to its ID and kind; key remains in Android Keystore in production. */
class CipherBox(private val key: SecretKey) {
    private fun aad(id: String, kind: String) = "quickvault:v1:$id:$kind".toByteArray(Charsets.UTF_8)
    fun seal(id: String, kind: String, text: String): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        // Android Keystore requires a fresh provider-generated IV for encryption.
        cipher.init(Cipher.ENCRYPT_MODE, key)
        val iv = cipher.iv
        require(iv.size == 12)
        cipher.updateAAD(aad(id, kind))
        return iv + cipher.doFinal(text.toByteArray(Charsets.UTF_8))
    }
    fun open(id: String, kind: String, payload: ByteArray): String {
        require(payload.size >= 28)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, payload.copyOfRange(0, 12)))
        cipher.updateAAD(aad(id, kind))
        return cipher.doFinal(payload.copyOfRange(12, payload.size)).toString(Charsets.UTF_8)
    }
}
