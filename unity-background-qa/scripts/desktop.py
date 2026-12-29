"""Windows process isolation for a single, owned Unity Editor."""
import ctypes as ct
from ctypes import wintypes as wt
import subprocess
import time


class Startup(ct.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("reserved", wt.LPWSTR), ("desktop", wt.LPWSTR),
        ("title", wt.LPWSTR), ("dimensions", wt.DWORD * 8),
        ("show", wt.WORD), ("size", wt.WORD), ("data", ct.c_void_p),
        ("stdin", wt.HANDLE), ("stdout", wt.HANDLE), ("stderr", wt.HANDLE),
    ]


class Process(ct.Structure):
    _fields_ = [("process", wt.HANDLE), ("thread", wt.HANDLE),
                ("pid", wt.DWORD), ("tid", wt.DWORD)]


def api(dll, name, result, *args):
    function = getattr(dll, name)
    function.argtypes = args
    function.restype = result
    return function


def run_editor(argv, folder, desktop, seconds):
    # Use real handle types on x64. Never switch the input desktop or attach to
    # another process. A failed desktop creation must not fall back to Default.
    user = ct.WinDLL("user32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    new_desktop = api(user, "CreateDesktopW", wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR,
                      ct.c_void_p, wt.DWORD, wt.DWORD, ct.c_void_p)
    close_desktop = api(user, "CloseDesktop", wt.BOOL, wt.HANDLE)
    create = api(kernel, "CreateProcessW", wt.BOOL, wt.LPCWSTR, wt.LPWSTR,
                 ct.c_void_p, ct.c_void_p, wt.BOOL, wt.DWORD, ct.c_void_p,
                 wt.LPCWSTR, ct.POINTER(Startup), ct.POINTER(Process))
    wait = api(kernel, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
    exit_code = api(kernel, "GetExitCodeProcess", wt.BOOL, wt.HANDLE, ct.POINTER(wt.DWORD))
    stop = api(kernel, "TerminateProcess", wt.BOOL, wt.HANDLE, wt.UINT)
    close = api(kernel, "CloseHandle", wt.BOOL, wt.HANDLE)
    ct.set_last_error(0)
    handle = new_desktop(desktop, None, None, 0, 0x01FF, None)
    error = ct.get_last_error()
    if not handle:
        raise ct.WinError(error)
    process = Process()
    try:
        if error == 183:
            raise RuntimeError("独立桌面名称已存在")
        start = Startup()
        start.cb = ct.sizeof(start)
        start.desktop = desktop
        command = ct.create_unicode_buffer(subprocess.list2cmdline(argv))
        if not create(argv[0], command, None, None, False, 0, None, str(folder),
                      ct.byref(start), ct.byref(process)):
            raise ct.WinError(ct.get_last_error())
        close(process.thread)
        try:
            (folder / "pid.txt").write_text(str(process.pid), encoding="ascii")
            print(f"Unity PID {process.pid}  {folder}", flush=True)
            deadline = time.monotonic() + seconds
            while True:
                status = wait(process.process, 250)
                if status == 0:
                    break
                if status != 258:
                    raise ct.WinError(ct.get_last_error())
                if (folder / "cancel").exists():
                    raise RuntimeError("本轮已取消")
                if time.monotonic() >= deadline:
                    raise TimeoutError("等待独立 Editor 超时，检查 Editor.log 与 events.jsonl")
            code = wt.DWORD()
            if not exit_code(process.process, ct.byref(code)):
                raise ct.WinError(ct.get_last_error())
            return process.pid, code.value
        finally:
            # On cancellation allow normal cleanup before stopping only this
            # exact child handle. Never look up or kill a PID from a file.
            try:
                if wait(process.process, 0) == 258:
                    try:
                        (folder / "cancel").touch(exist_ok=True)
                    finally:
                        if wait(process.process, 12000) == 258:
                            if not stop(process.process, 125) or wait(process.process, 5000) != 0:
                                raise RuntimeError("本轮 Editor 未确认退出，保留工作目录并检查 PID")
            finally:
                close(process.process)
    finally:
        close_desktop(handle)
