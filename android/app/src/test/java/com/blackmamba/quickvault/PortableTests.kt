package com.blackmamba.quickvault

import org.junit.Assert.*
import org.junit.Test
import javax.crypto.KeyGenerator
import javax.crypto.spec.SecretKeySpec

class PortableTests {
    @Test fun privateEditorTypesFailClosed() {
        assertTrue(VaultPolicy.isPrivateField(0,0))
        for(type in listOf(0x81,0x91,0xe1,0x12))
            assertTrue("Password type $type",VaultPolicy.isPrivateField(type,0))
        assertTrue(VaultPolicy.isPrivateField(1,0x01000000))
        assertFalse(VaultPolicy.isPrivateField(1,0))
        assertFalse(VaultPolicy.isPrivateField(0x21,0)) // email field; not password
    }
    @Test fun clipboardNeverReadsHiddenOrPrivateInput() {
        for(active in listOf(false,true)) for(privateField in listOf(false,true))
            for(incognito in listOf(false,true)) for(manual in listOf(false,true)) for(consent in listOf(false,true))
                assertEquals(active&&!privateField&&!incognito&&(manual||consent),
                    VaultPolicy.mayReadClipboard(active,privateField,incognito,manual,consent))
    }
    @Test fun sensitiveAndOversizedClipsRejected() {
        assertTrue(VaultPolicy.allowClip("Hola mundo",false))
        assertFalse(VaultPolicy.allowClip("hidden text",true))
        assertFalse(VaultPolicy.allowClip("password=fixture-secret",false))
        assertFalse(VaultPolicy.allowClip("Bearer abcdefghijklmnop",false))
        assertFalse(VaultPolicy.allowClip("ghp_"+"a".repeat(30),false))
        assertFalse(VaultPolicy.allowClip(" ".repeat(5),false))
        assertFalse(VaultPolicy.allowClip("x".repeat(VaultPolicy.MAX_CHARS+1),false))
        assertFalse(VaultPolicy.allowNote("api_key=fixture"))
    }
    @Test fun previewBoundedAndOriginalPreserved() {
        val text="hola\n   mundo "+"x".repeat(100_000)
        val preview=VaultPolicy.preview(text)
        assertTrue(preview.startsWith("hola mundo"))
        assertTrue(preview.length<=180)
        assertTrue(text.contains("\n"))
    }
    @Test fun suggestionsAreDeterministicAndOnlyAppendSuffix() {
        assertEquals(listOf("Hola","Gracias","Perfecto"),SuggestionEngine.suggest(""))
        assertTrue(SuggestionEngine.suggest("hola per").contains("perfecto"))
        assertEquals("fecto ",SuggestionEngine.completion("hola per","perfecto"))
        assertNull(SuggestionEngine.completion("actual","perfecto"))
        assertEquals("Gracias ",SuggestionEngine.completion("","Gracias"))
        assertEquals(" ",SuggestionEngine.completion("perfecto","perfecto"))
    }
    @Test fun aesRoundTripUniqueIvAndNoPlaintext() {
        val box=CipherBox(KeyGenerator.getInstance("AES").apply { init(256) }.generateKey())
        val text="fixture: línea uno\nlínea dos"
        val first=box.seal("item1","clip",text);val second=box.seal("item1","clip",text)
        assertFalse(first.contentEquals(second))
        assertEquals(text,box.open("item1","clip",first))
        assertFalse(first.toString(Charsets.UTF_8).contains("fixture:"))
    }
    @Test fun rowBindingAndTamperingFail() {
        val box=CipherBox(SecretKeySpec(ByteArray(32){ 42 },"AES"))
        val payload=box.seal("item1","note","fixture payload")
        assertThrows(Exception::class.java) { box.open("item2","note",payload) }
        assertThrows(Exception::class.java) { box.open("item1","clip",payload) }
        val changed=payload.clone().apply { this[lastIndex]=(this[lastIndex].toInt() xor 1).toByte() }
        assertThrows(Exception::class.java) { box.open("item1","note",changed) }
        val wrong=CipherBox(SecretKeySpec(ByteArray(32){ 21 },"AES"))
        assertThrows(Exception::class.java) { wrong.open("item1","note",payload) }
    }
}
