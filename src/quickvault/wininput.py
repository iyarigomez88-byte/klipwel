"""Windows focus-safe paste. Never inject into an unverified window."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass
import os
import sys

@dataclass(frozen=True)
class Target:
    hwnd: int
    pid: int

def _user():
    return c.WinDLL("user32",use_last_error=True)

def clipboard_sequence():
    if sys.platform!="win32":
        return None
    user=_user()
    user.GetClipboardSequenceNumber.restype=w.DWORD
    n=int(user.GetClipboardSequenceNumber())
    return n or None

def foreground():
    if sys.platform!="win32": return None
    user=_user()
    user.GetForegroundWindow.restype=w.HWND
    user.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
    hwnd=user.GetForegroundWindow()
    if not hwnd: return None
    pid=w.DWORD()
    user.GetWindowThreadProcessId(hwnd,c.byref(pid))
    return Target(int(hwnd),int(pid.value)) if pid.value else None

def capture_target():
    target=foreground()
    return target if target and target.pid!=os.getpid() else None

def valid_target(target):
    if sys.platform!="win32" or not target or target.pid==os.getpid(): return False
    user=_user()
    user.IsWindow.argtypes=[w.HWND];user.IsWindow.restype=w.BOOL
    user.IsWindowVisible.argtypes=[w.HWND]; user.IsWindowVisible.restype=w.BOOL
    user.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
    pid=w.DWORD()
    if not user.IsWindow(target.hwnd) or not user.IsWindowVisible(target.hwnd): return False
    user.GetWindowThreadProcessId(target.hwnd,c.byref(pid))
    return int(pid.value)==target.pid

def restore_target(target):
    if not valid_target(target): return False
    current=foreground()
    # Respect a switch to another application's window during navigation.
    if current and current.pid!=os.getpid() and current!=target:
        return False
    if current==target: return True
    user=_user()
    user.SetForegroundWindow.argtypes=[w.HWND]; user.SetForegroundWindow.restype=w.BOOL
    user.SetForegroundWindow(target.hwnd)
    return True

def is_terminal_target(target):
    """Recognize standalone terminal hosts; unknown app types are not inferred."""
    if not valid_target(target): return True
    user=_user()
    user.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,c.c_int]
    user.GetClassNameW.restype=c.c_int
    name=c.create_unicode_buffer(256)
    if not user.GetClassNameW(target.hwnd,name,len(name)): return True
    return name.value.casefold() in {
        "consolewindowclass", "cascadia_hosting_window_class",
        "mintty", "putty", "virtualconsoleclass", "conemumain",
    }

class KEYBDINPUT(c.Structure):
    _fields_=[("wVk",w.WORD),("wScan",w.WORD),("dwFlags",w.DWORD),("time",w.DWORD),("dwExtraInfo",c.c_size_t)]
class MOUSEINPUT(c.Structure):
    _fields_=[("dx",w.LONG),("dy",w.LONG),("mouseData",w.DWORD),("dwFlags",w.DWORD),("time",w.DWORD),("dwExtraInfo",c.c_size_t)]
class HARDWAREINPUT(c.Structure):
    _fields_=[("uMsg",w.DWORD),("wParamL",w.WORD),("wParamH",w.WORD)]
class PAYLOAD(c.Union):
    _fields_=[("ki",KEYBDINPUT),("mi",MOUSEINPUT),("hi",HARDWAREINPUT)]
class INPUT(c.Structure):
    _anonymous_=("payload",)
    _fields_=[("type",w.DWORD),("payload",PAYLOAD)]

def _key(vk,up=False):
    i=INPUT(); i.type=1
    i.ki=KEYBDINPUT(vk,0,2 if up else 0,0,0)
    return i

def paste_if_focused(target):
    if not valid_target(target) or foreground()!=target: return False
    user=_user()
    user.GetAsyncKeyState.argtypes=[c.c_int]; user.GetAsyncKeyState.restype=c.c_short
    # Don't interfere with physically held modifiers or key combinations.
    if any(user.GetAsyncKeyState(k)&0x8000 for k in (0x10,0x11,0x12,0x5B,0x5C,0x56)): return False
    # Recheck right before input; UIPI may still refuse elevated targets.
    if foreground()!=target: return False
    user.SendInput.argtypes=[w.UINT,c.POINTER(INPUT),c.c_int];user.SendInput.restype=w.UINT
    events=(INPUT*4)(_key(0x11),_key(0x56),_key(0x56,True),_key(0x11,True))
    sent=user.SendInput(4,events,c.sizeof(INPUT))
    if 0<sent<4:
        releases=(INPUT*2)(_key(0x56,True),_key(0x11,True))
        user.SendInput(2,releases,c.sizeof(INPUT))
    return sent==4
