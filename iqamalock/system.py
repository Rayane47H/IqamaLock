"""Everything that talks to Windows directly. On other systems these are
harmless stand-ins, so the app can be developed and tested anywhere."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from . import APP_NAME

WINDOWS = sys.platform == "win32"

if WINDOWS:
    import ctypes
    import winreg
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                    ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_size_t)]

    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.SetWindowsHookExW.restype = wintypes.HHOOK
    user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype = LRESULT
    user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.OpenInputDesktop.restype = wintypes.HANDLE
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.GetUserObjectInformationW.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID,
                                                 wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

# Virtual key codes
TAB, ESC, F4, LWIN, RWIN, APPS = 0x09, 0x1B, 0x73, 0x5B, 0x5C, 0x5D
CTRL, LLKHF_ALTDOWN = 0x11, 0x20


def is_escape_key(vk: int, alt: bool, ctrl: bool) -> bool:
    """Shortcuts that would leave the prayer screen."""
    return (vk in (LWIN, RWIN, APPS)
            or (alt and vk in (TAB, ESC, F4))
            or (ctrl and vk == ESC))


class KeyBlocker:
    """Blocks the shortcuts above while the PC is locked for prayer.

    It only compares the key with that short list. Nothing is ever recorded.
    """

    def __init__(self):
        self._hook = None
        self._proc = HOOKPROC(self._on_key) if WINDOWS else None

    def _on_key(self, code, wparam, lparam):
        if code == 0:
            k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            ctrl = user32.GetAsyncKeyState(CTRL) < 0
            if is_escape_key(k.vkCode, bool(k.flags & LLKHF_ALTDOWN), ctrl):
                return 1
        return user32.CallNextHookEx(None, code, wparam, lparam)

    def start(self) -> None:
        if WINDOWS and not self._hook:
            self._hook = user32.SetWindowsHookExW(13, self._proc, kernel32.GetModuleHandleW(None), 0)

    def stop(self) -> None:
        if self._hook:
            user32.UnhookWindowsHookEx(self._hook)
            self._hook = None


def our_window_in_front() -> bool:
    if not WINDOWS:
        return True
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    return pid.value == os.getpid()


def bring_to_front(hwnd: int) -> None:
    if WINDOWS:
        # Windows only lets the program with the latest input take the front,
        # so send an empty key event first.
        user32.keybd_event(0, 0, 0, 0)
        user32.SetForegroundWindow(hwnd)


def lock_windows() -> None:
    if WINDOWS:
        user32.LockWorkStation()


def windows_is_locked() -> bool:
    """True while the Windows sign-in screen (or a security prompt) is showing."""
    if not WINDOWS:
        return False
    desk = user32.OpenInputDesktop(0, False, 0x0001)
    if not desk:
        return True
    name = ctypes.create_unicode_buffer(64)
    ok = user32.GetUserObjectInformationW(desk, 2, name, ctypes.sizeof(name), None)
    user32.CloseDesktop(desk)
    return bool(ok) and name.value.lower() != "default"


def dark_title_bar(hwnd: int, on: bool) -> None:
    if WINDOWS:
        value = ctypes.c_int(on)
        try:
            ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(
                wintypes.HWND(hwnd), 20, ctypes.byref(value), ctypes.sizeof(value))
        except OSError:
            pass


def animations_wanted() -> bool:
    """False when "Animation effects" is off in the Windows settings."""
    if not WINDOWS:
        return True
    on = wintypes.BOOL(True)
    user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
    return bool(on.value)


# -- starting the app -------------------------------------------------------

def command(*args: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    exe = Path(sys.executable)
    quiet = exe.with_name("pythonw.exe")
    return [str(quiet if WINDOWS and quiet.exists() else exe), "-m", "iqamalock", *args]


def launch(*args: str) -> None:
    # The packaged .exe must not pass its unpacking folder on to the new copy.
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    if WINDOWS:
        flags = {"creationflags": 0x00000008 | 0x00000200}  # detached, own group
    else:
        quiet = subprocess.DEVNULL
        flags = {"start_new_session": True, "stdin": quiet, "stdout": quiet, "stderr": quiet}
    cwd = None if getattr(sys, "frozen", False) else str(Path(__file__).parent.parent)
    subprocess.Popen(command(*args), env=env, cwd=cwd, close_fds=True, **flags)


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def set_autostart(on: bool) -> None:
    # Only the packaged app registers itself; a copy run from source does not.
    if not WINDOWS or not getattr(sys, "frozen", False):
        return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if on:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ,
                              subprocess.list2cmdline(command("--hidden")))
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


def process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if WINDOWS:
        handle = kernel32.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
        if not handle:
            return False
        running = kernel32.WaitForSingleObject(handle, 0) == 0x102
        kernel32.CloseHandle(handle)
        return running
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def open_location_settings() -> None:
    if WINDOWS:
        os.startfile("ms-settings:privacy-location")
