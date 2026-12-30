"""DPAPI-protected AES key; authenticated encryption of row contents."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]

def dpapi(data: bytes, protect: bool) -> bytes:
    if sys.platform != "win32":
        raise RuntimeError("DPAPI requiere Windows")
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    inp = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    out = Blob()
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    fn.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    fn.restype = wintypes.BOOL
    if not fn(ctypes.byref(inp), None, None, None, None, 1, ctypes.byref(out)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel.LocalFree(out.pbData)

def load_key(root: Path, create: bool = True) -> bytes:
    path = root / "key.dpapi"
    if path.exists():
        key = dpapi(path.read_bytes(), False)
    else:
        if not create or (root / "vault.sqlite3").exists():
            raise FileNotFoundError("Clave ausente; no se regenerará sobre una bóveda existente")
        root.mkdir(parents=True, exist_ok=True)
        key = AESGCM.generate_key(bit_length=256)
        blob = dpapi(key, True)
        # Only one GUI instance may initialize the store.
        with path.open("xb") as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
    if len(key) != 32:
        raise ValueError("Clave de bóveda inválida")
    return key

class Cipher:
    def __init__(self, key: bytes):
        if len(key) != 32:
            raise ValueError("Se requiere AES-256")
        self.aes = AESGCM(key)

    def seal(self, plaintext: str, aad: bytes) -> bytes:
        nonce = os.urandom(12)
        return nonce + self.aes.encrypt(nonce, plaintext.encode("utf-8"), aad)

    def open(self, blob: bytes, aad: bytes) -> str:
        return self.aes.decrypt(blob[:12], blob[12:], aad).decode("utf-8")
