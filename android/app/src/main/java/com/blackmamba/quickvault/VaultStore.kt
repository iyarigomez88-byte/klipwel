package com.blackmamba.quickvault

import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import java.util.UUID
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

data class VaultItem(val id: String, val kind: String, val text: String, val created: Long, val pinned: Boolean)
enum class VaultTab { HISTORY, NOTES, FAVORITES }

private const val DB_NAME = "quickvault.db"
private const val KEY_ALIAS = "blackmamba.quickvault.aes.v1"

/** Must only be called by VaultRuntime's single worker. No plaintext columns or logs. */
class VaultStore(context: Context) {
    private val app = context.applicationContext
    private val cipher = CipherBox(loadKey())
    private val helper = object : SQLiteOpenHelper(app, DB_NAME, null, 1) {
        override fun onConfigure(db: SQLiteDatabase) {
            db.execSQL("PRAGMA secure_delete=ON")
        }
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("""CREATE TABLE items(
                id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('clip','note')),
                payload BLOB NOT NULL, created INTEGER NOT NULL, pinned INTEGER NOT NULL DEFAULT 0
                CHECK(pinned IN (0,1)))""")
            db.execSQL("CREATE INDEX idx_kind_created ON items(kind, created)")
            db.execSQL("CREATE INDEX idx_retention ON items(kind, pinned, created)")
        }
        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
            error("Unsupported vault migration")
        }
        override fun onDowngrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
            error("Unsupported vault downgrade")
        }
    }.apply { setWriteAheadLoggingEnabled(true) }

    private fun loadKey(): SecretKey {
        val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        if (ks.containsAlias(KEY_ALIAS)) return ks.getKey(KEY_ALIAS, null) as? SecretKey
            ?: error("Vault key unavailable")
        // Fail closed instead of regenerating a key over an existing encrypted database.
        check(!app.getDatabasePath(DB_NAME).exists()) { "Vault key missing" }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).setRandomizedEncryptionRequired(true).build())
            generateKey()
        }
    }

    private fun insert(db: SQLiteDatabase, kind: String, text: String): String {
        val id = UUID.randomUUID().toString()
        val values = ContentValues().apply {
            put("id", id); put("kind", kind); put("created", System.currentTimeMillis())
            put("pinned", 0); put("payload", cipher.seal(id, kind, text))
        }
        db.insertOrThrow("items", null, values)
        return id
    }

    fun recordClipboard(text: String): Boolean {
        if (!VaultPolicy.allowClip(text, false)) return false
        val db = helper.writableDatabase
        db.beginTransaction()
        try {
            val latest = db.rawQuery("SELECT id,kind,payload FROM items WHERE kind='clip' ORDER BY created DESC,rowid DESC LIMIT 1", null).use {
                if (it.moveToFirst()) cipher.open(it.getString(0), it.getString(1), it.getBlob(2)) else null
            }
            val inserted = latest != text
            if (inserted) insert(db, "clip", text)
            pruneLocked(db)
            db.setTransactionSuccessful()
            return inserted
        } finally { db.endTransaction() }
    }

    private fun pruneLocked(db: SQLiteDatabase) {
        db.delete("items", "kind='clip' AND pinned=0 AND created<?",
            arrayOf((System.currentTimeMillis() - VaultPolicy.RETENTION_MS).toString()))
        db.execSQL("""DELETE FROM items WHERE id IN
            (SELECT id FROM items WHERE kind='clip' AND pinned=0 ORDER BY created DESC,rowid DESC LIMIT -1 OFFSET ?)""",
            arrayOf(VaultPolicy.HISTORY_LIMIT))
    }
    fun prune() {
        val db = helper.writableDatabase
        db.beginTransaction()
        try { pruneLocked(db); db.setTransactionSuccessful() } finally { db.endTransaction() }
    }

    fun addNote(text: String): String {
        require(VaultPolicy.allowNote(text)) { "Note rejected by policy" }
        return insert(helper.writableDatabase, "note", text)
    }
    fun editNote(id: String, text: String): Boolean {
        require(VaultPolicy.allowNote(text))
        return helper.writableDatabase.update("items", ContentValues().apply {
            put("payload", cipher.seal(id, "note", text))
        }, "id=? AND kind='note'", arrayOf(id)) == 1
    }

    private fun read(c: Cursor): VaultItem {
        val id = c.getString(0); val kind = c.getString(1)
        return VaultItem(id, kind, cipher.open(id, kind, c.getBlob(2)), c.getLong(3), c.getInt(4) != 0)
    }

    fun list(tab: VaultTab, query: String = "", limit: Int = 200): List<VaultItem> {
        require(limit in 1..500)
        val where = when (tab) {
            VaultTab.HISTORY -> "kind='clip'"
            VaultTab.NOTES -> "kind='note'"
            VaultTab.FAVORITES -> "pinned=1"
        }
        val out = ArrayList<VaultItem>()
        val needle = query.trim()
        // Metadata filtering and newest-first ordering in SQLite; plaintext search only in memory.
        helper.readableDatabase.rawQuery(
            "SELECT id,kind,payload,created,pinned FROM items WHERE $where ORDER BY created DESC,rowid DESC",null
        ).use { c ->
            while (out.size < limit && c.moveToNext()) {
                val item = read(c)
                if (needle.isEmpty() || item.text.contains(needle, ignoreCase = true)) out.add(item)
            }
        }
        return out
    }
    fun get(id: String): VaultItem? =
        helper.readableDatabase.rawQuery("SELECT id,kind,payload,created,pinned FROM items WHERE id=?", arrayOf(id)).use {
            if (it.moveToFirst()) read(it) else null
        }

    fun pin(id: String, pinned: Boolean): Boolean = helper.writableDatabase.update(
        "items", ContentValues().apply { put("pinned", if (pinned) 1 else 0) }, "id=?", arrayOf(id)
    ) == 1
    fun delete(id: String): Boolean = helper.writableDatabase.delete("items", "id=?", arrayOf(id)) == 1
    fun clearHistory(): Int = helper.writableDatabase.delete("items", "kind='clip' AND pinned=0", null)
}
