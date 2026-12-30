"""Native mouse hook, one dedicated Windows message pump."""
import ctypes as c
from ctypes import wintypes as w
import sys
import threading

class MouseHook:
    def __init__(self, on_middle, on_error, consume=True):
        self.on_middle, self.on_error, self.consume = on_middle, on_error, consume
        self.thread = None
        self.tid = 0
        self.ready = threading.Event()
        self.stop_requested = threading.Event()

    def start(self):
        if sys.platform != "win32":
            raise RuntimeError("MouseHook requiere Windows")
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        user = c.WinDLL("user32", use_last_error=True)
        kernel = c.WinDLL("kernel32", use_last_error=True)
        LRESULT = c.c_ssize_t
        HOOKPROC = c.WINFUNCTYPE(LRESULT, c.c_int, w.WPARAM, w.LPARAM)
        user.SetWindowsHookExW.argtypes = [c.c_int, HOOKPROC, w.HINSTANCE, w.DWORD]
        user.SetWindowsHookExW.restype = w.HANDLE
        user.CallNextHookEx.argtypes = [w.HANDLE, c.c_int, w.WPARAM, w.LPARAM]
        user.CallNextHookEx.restype = LRESULT
        user.UnhookWindowsHookEx.argtypes = [w.HANDLE]
        user.GetMessageW.argtypes = [c.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
        user.GetMessageW.restype = c.c_int
        user.PeekMessageW.argtypes = [c.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
        kernel.GetModuleHandleW.argtypes = [w.LPCWSTR]
        kernel.GetModuleHandleW.restype = w.HMODULE
        kernel.GetCurrentThreadId.restype = w.DWORD
        msg = w.MSG()
        user.PeekMessageW(c.byref(msg), None, 0, 0, 0)
        self.tid = kernel.GetCurrentThreadId()
        pressed = False
        @HOOKPROC
        def callback(code, wp, lp):
            nonlocal pressed
            if code == 0:
                if wp == 0x0207:  # WM_MBUTTONDOWN
                    pressed = True
                    return 1 if self.consume else user.CallNextHookEx(None,code,wp,lp)
                if wp == 0x0208 and pressed:  # WM_MBUTTONUP
                    pressed = False
                    try:
                        self.on_middle()
                    except Exception:
                        pass
                    if self.consume:
                        return 1
            return user.CallNextHookEx(None,code,wp,lp)
        hook = user.SetWindowsHookExW(14, callback, kernel.GetModuleHandleW(None), 0)
        self.ready.set()
        if not hook:
            self.on_error("No se pudo iniciar el hook de mouse; usa el icono de bandeja.")
            return
        try:
            while not self.stop_requested.is_set():
                result = user.GetMessageW(c.byref(msg), None, 0, 0)
                if result <= 0:
                    if result < 0:
                        self.on_error("Falló la cola de mensajes del mouse.")
                    break
                user.TranslateMessage(c.byref(msg))
                user.DispatchMessageW(c.byref(msg))
        finally:
            user.UnhookWindowsHookEx(hook)

    def stop(self):
        self.stop_requested.set()
        if not self.thread:
            return
        self.ready.wait(2)
        if self.tid:
            user = c.WinDLL("user32", use_last_error=True)
            user.PostThreadMessageW.argtypes = [w.DWORD,w.UINT,w.WPARAM,w.LPARAM]
            user.PostThreadMessageW(self.tid, 0x0012, 0, 0)
        self.thread.join(timeout=2)
