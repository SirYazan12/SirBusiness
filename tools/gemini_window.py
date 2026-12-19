"""Native Windows key setup. No browser, terminal input, clipboard reads or child process."""

import ctypes as ct
import sys
from ctypes import wintypes as w
from queue import SimpleQueue
from threading import Thread

import httpx

from server import credentials
from tools.setup_gemini import save

ui = ct.WinDLL("user32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
gdi = ct.WinDLL("gdi32", use_last_error=True)
ptr = ct.c_void_p
result = ct.c_ssize_t
handler = ct.WINFUNCTYPE(result, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WindowClass(ct.Structure):
    _fields_ = [
        ("style", w.UINT),
        ("windowProc", handler),
        ("classExtra", ct.c_int),
        ("windowExtra", ct.c_int),
        ("instance", w.HINSTANCE),
        ("icon", ptr),
        ("cursor", ptr),
        ("background", ptr),
        ("menuName", w.LPCWSTR),
        ("className", w.LPCWSTR),
    ]


def bind(lib, name, returns, *args):
    fn = getattr(lib, name)
    fn.restype = returns
    fn.argtypes = args
    return fn


create = bind(
    ui,
    "CreateWindowExW",
    w.HWND,
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    ptr,
    ptr,
    ptr,
    ptr,
)
default = bind(ui, "DefWindowProcW", result, ptr, w.UINT, w.WPARAM, w.LPARAM)
send = bind(ui, "SendMessageW", result, ptr, w.UINT, w.WPARAM, w.LPARAM)
post = bind(ui, "PostMessageW", w.BOOL, ptr, w.UINT, w.WPARAM, w.LPARAM)
settext = bind(ui, "SetWindowTextW", w.BOOL, ptr, w.LPCWSTR)
gettext = bind(ui, "GetWindowTextW", ct.c_int, ptr, w.LPWSTR, ct.c_int)
focus = bind(ui, "SetFocus", ptr, ptr)
enable = bind(ui, "EnableWindow", w.BOOL, ptr, w.BOOL)
destroy = bind(ui, "DestroyWindow", w.BOOL, ptr)
box = bind(ui, "MessageBoxW", ct.c_int, ptr, w.LPCWSTR, w.LPCWSTR, w.UINT)
instance = bind(kernel, "GetModuleHandleW", ptr, w.LPCWSTR)(None)
create_font = bind(gdi, "CreateFontW", ptr, *([ct.c_int] * 13), w.LPCWSTR)
register = bind(ui, "RegisterClassW", w.ATOM, ct.POINTER(WindowClass))
show = bind(ui, "ShowWindow", w.BOOL, ptr, ct.c_int)
dialog = bind(ui, "IsDialogMessageW", w.BOOL, ptr, ct.POINTER(w.MSG))
dispatch = bind(ui, "DispatchMessageW", result, ct.POINTER(w.MSG))
SETMASK = 0xCC
GETMASK = 0xD2
COMMAND = 0x111
COMPLETE = 0x8001
PASTE = 0x302
MASK = 0x25CF
TITLE = "SirBusiness  |  Configure Gemini"
MESSAGES = {
    "ready": "A verified credential is already configured. You can close this window or enter a replacement.",
    "saved": "Success. Google confirmed the key and model. Refresh SirBusiness and choose Auto or Cloud in a fictional demo chat.",
    "removed": "Cloud setup disabled. A separate environment variable, if present, is unchanged.",
    "verify": "Renew your daily Free tier confirmation. Leave the field blank to reuse the existing credential.",
    "missing": "Enter or paste a Gemini API key. Your key will be stored in Windows Credential Manager.",
    "empty": "Enter or paste a key first.",
    "format": "Invalid key format. Enter the key alone, without quotes, spaces or labels.",
    "quota": "Google reported a quota limit. Stay local until your quota resets.",
    "denied": "Google rejected the key or its permissions. Check your key restrictions in AI Studio.",
    "model": "This model is unavailable. Keep local mode enabled.",
    "network": "Google did not respond. Check connectivity and try again later.",
    "environment": "A different GEMINI_API_KEY is set. Remove the environment override before changing keys.",
    "storage": "Unable to complete setup. Check Windows Credential Manager and access to the project folder.",
    "confirm": "Confirm the Free tier and no billing before verification.",
}


class Setup:
    def __init__(self):
        self.busy = False
        self.visible = False
        self.responses = SimpleQueue()
        self.callback = handler(self.handle)
        self.wc = WindowClass(
            windowProc=self.callback,
            instance=instance,
            background=16,
            className="SirBusinessGeminiSetup",
        )
        self.wc.cursor = bind(ui, "LoadCursorW", ptr, ptr, ptr)(None, 32512)
        if not register(ct.byref(self.wc)):
            raise OSError
        self.fonts = [
            create_font(-size, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
            for size, weight in ((17, 400), (24, 600), (17, 600))
        ]
        width, height = 610, 555
        self.window = create(
            0,
            self.wc.className,
            TITLE,
            0x80CA0000,
            (ui.GetSystemMetrics(0) - width) // 2,
            (ui.GetSystemMetrics(1) - height) // 2,
            width,
            height,
            None,
            None,
            instance,
            None,
        )
        if not self.window:
            raise OSError
        self.controls = {}
        self.label("SirBusiness   /   Gemini", 20, 38, 1)
        self.label(
            "Free tier only   ·   "
            + credentials.MODEL
            + "\nEnter a new key or leave the field blank to verify the saved credential.",
            66,
            54,
        )
        self.label("Private API key", 127, 23, 2)
        self.field = self.add("Edit", "", 24, 155, 374, 34, 10, 0x10080, 0x200)
        send(self.field, 0xC5, 512, 0)
        self.mask()
        self.button(11, "Paste", 405, 154, 77, 36)
        self.button(12, "Show", 489, 154, 83, 36)
        self.label(
            "Ctrl+V pastes from your clipboard. Only Google receives the key for the model check. Verification sends no financial records.",
            204,
            52,
        )
        self.confirm = self.add(
            "Button",
            "I verified Free tier, available quota and no billing for this project.",
            24,
            263,
            550,
            34,
            13,
            0x10003,
        )
        self.label(
            "Google may review free-tier content and use it to improve products. Cloud use needs separate consent in the app. Use fictional data only.",
            309,
            56,
        )
        self.status = self.label("Checking setup...", 375, 70, 2)
        self.button(14, "Save and Verify", 24, 453, 186, 42, 1)
        self.button(15, "Remove key", 223, 453, 139, 42)
        self.button(16, "Close", 456, 453, 115, 42)
        focus(self.field)

    def add(self, kind, title, x, y, width, height, idx=0, flags=0, extra=0, font=0):
        control = create(
            extra,
            kind,
            title,
            0x50000000 | flags,
            x,
            y,
            width,
            height,
            self.window,
            idx,
            instance,
            None,
        )
        if not control:
            raise OSError
        send(control, 0x30, self.fonts[font], 1)
        if idx:
            self.controls[idx] = control
        return control

    def label(self, text, y, height, font=0):
        return self.add("Static", text, 24, y, 550, height, font=font)

    def button(self, idx, title, x, y, width, height, style=0):
        self.add("Button", title, x, y, width, height, idx, 0x10000 | style)

    def mask(self, reveal=False):
        self.visible = reveal
        send(self.field, SETMASK, 0 if reveal else MASK, 0)
        if 12 in self.controls:
            settext(self.controls[12], "Hide" if reveal else "Show")
        bind(ui, "InvalidateRect", w.BOOL, ptr, ptr, w.BOOL)(self.field, None, True)

    def worker(self, value):
        try:
            with httpx.Client(
                trust_env=False, follow_redirects=False, timeout=12
            ) as client:
                code = save(value, client)
        except Exception:  # noqa: BLE001 -- report a fixed message only
            code = "storage"
        self.responses.put(code)
        post(self.window, COMPLETE, 0, 0)

    def message(self, code):
        settext(self.status, MESSAGES.get(code, MESSAGES["storage"]))

    def action(self, idx):
        if self.busy:
            return
        if idx == 11:
            focus(self.field)
            send(self.field, 0xB1, 0, -1)
            send(self.field, PASTE, 0, 0)
        elif idx == 12:
            self.mask(not self.visible)
            focus(self.field)
        elif idx == 14:
            self.mask()
            if not send(self.confirm, 0xF0, 0, 0):
                self.message("confirm")
                return
            key = ct.create_unicode_buffer(513)
            gettext(self.field, key, len(key))
            self.busy = True
            for control in self.controls.values():
                enable(control, False)
            settext(self.status, "Verifying the key and model with Google...")
            Thread(target=self.worker, args=(key.value,), daemon=True).start()
            ct.memset(ct.addressof(key), 0, ct.sizeof(key))
        elif idx == 15:
            if (
                box(
                    self.window,
                    "Remove the SirBusiness credential and disable cloud setup?",
                    TITLE,
                    0x124,
                )
                == 6
            ):
                credentials.RECEIPT.unlink(missing_ok=True)
                credentials.vault("delete")
                settext(self.field, "")
                self.message("storage" if credentials.vault() else "removed")
        elif idx == 16:
            post(self.window, 0x10, 0, 0)

    def handle(self, hwnd, msg, wp, lp):
        try:
            if msg == COMMAND and (wp >> 16) == 0 and hasattr(self, "status"):
                self.action(wp & 0xFFFF)
                return 0
            if msg == COMPLETE:
                self.busy = False
                code = self.responses.get_nowait()
                for control in self.controls.values():
                    enable(control, True)
                if code == "saved":
                    settext(self.field, "")
                    send(self.confirm, 0xF1, 0, 0)
                self.message(code)
                return 0
            if msg == 6 and wp & 0xFFFF == 0 and hasattr(self, "field"):
                self.mask()
            if msg == 0x10:
                if not self.busy:
                    settext(self.field, "")
                    destroy(hwnd)
                return 0
            if msg == 2:
                ui.PostQuitMessage(0)
                return 0
        except Exception:  # noqa: BLE001 -- mask all Windows exception details
            if hasattr(self, "status"):
                self.message("storage")
            return 0
        return default(hwnd, msg, wp, lp)

    def run(self):
        self.message(credentials.configured()[0])
        show(self.window, 5)
        focus(self.field)
        event = w.MSG()
        while ui.GetMessageW(ct.byref(event), None, 0, 0) > 0:
            if event.message == 0x100 and event.wParam in (13, 27):
                self.action(14 if event.wParam == 13 else 16)
            elif not dialog(self.window, ct.byref(event)):
                ui.TranslateMessage(ct.byref(event))
                dispatch(ct.byref(event))


def check():
    setup = Setup()

    def read(control):
        buf = ct.create_unicode_buffer(512)
        gettext(control, buf, len(buf))
        return buf.value

    assert send(setup.field, GETMASK, 0, 0) == MASK
    for letter in "dummy":
        send(setup.field, 0x102, ord(letter), 0)
    assert read(setup.field) == "dummy"
    from unittest.mock import patch

    native_send = send

    def simulated_clipboard(hwnd, msg, wp, lp):
        if msg == PASTE:
            assert hwnd == setup.field
            settext(hwnd, "dummy-paste")
            return 0
        return native_send(hwnd, msg, wp, lp)

    with patch.object(sys.modules[__name__], "send", side_effect=simulated_clipboard):
        setup.action(11)
        assert read(setup.field) == "dummy-paste"
    send(setup.window, COMMAND, 12, 0)
    assert not send(setup.field, GETMASK, 0, 0)
    send(setup.window, COMMAND, 12, 0)
    assert send(setup.field, GETMASK, 0, 0) == MASK
    send(setup.window, COMMAND, 14, 0)
    assert read(setup.status) == MESSAGES["confirm"] and not setup.busy
    send(setup.confirm, 0xF1, 1, 0)
    send(setup.window, COMMAND, 14, 0)
    assert setup.responses.get(timeout=5) == "format"
    setup.busy = False
    destroy(setup.window)
    print(
        "Native controls passed: masked typing, simulated paste, visibility, free-tier guard, rejected dummy key."
    )


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        check()
    else:
        try:
            Setup().run()
        except Exception:  # noqa: BLE001
            box(
                None,
                "Unable to open the SirBusiness configuration window.",
                TITLE,
                0x10,
            )
