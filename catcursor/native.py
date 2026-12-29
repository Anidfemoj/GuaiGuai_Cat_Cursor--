import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass

from .drawing import Image

user = ct.WinDLL("user32", use_last_error=True)
gdi = ct.WinDLL("gdi32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
shell = ct.WinDLL("shell32", use_last_error=True)

UINT = wt.UINT
DWORD = wt.DWORD
BOOL = wt.BOOL
HANDLE = wt.HANDLE
INT = ct.c_int
PTR = ct.c_void_p
WSTR = wt.LPCWSTR
POINT = wt.POINT
SIZE = wt.SIZE
RECT = wt.RECT
LPARAM = ct.c_ssize_t
WPARAM = ct.c_size_t
P = ct.POINTER
ref = ct.byref
PROC = ct.WINFUNCTYPE(LPARAM, HANDLE, UINT, WPARAM, LPARAM)


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


def check(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


class BitmapInfo(ct.Structure):
    _fields_ = [
        ("size", DWORD), ("width", wt.LONG), ("height", wt.LONG),
        ("planes", wt.WORD), ("bits", wt.WORD), ("compression", DWORD),
        ("length", DWORD), ("xppm", wt.LONG), ("yppm", wt.LONG),
        ("used", DWORD), ("important", DWORD),
    ]


class Blend(ct.Structure):
    _fields_ = [("operation", ct.c_ubyte), ("flags", ct.c_ubyte),
                ("opacity", ct.c_ubyte), ("format", ct.c_ubyte)]


class IconInfo(ct.Structure):
    _fields_ = [("icon", BOOL), ("x", DWORD), ("y", DWORD),
                ("mask", HANDLE), ("color", HANDLE)]


class MonitorInfo(ct.Structure):
    _fields_ = [("size", DWORD), ("monitor", RECT), ("work", RECT), ("flags", DWORD)]


class CursorInfo(ct.Structure):
    _fields_ = [("size", DWORD), ("flags", DWORD), ("cursor", HANDLE), ("point", POINT)]


class WinClass(ct.Structure):
    _fields_ = [
        ("style", UINT), ("proc", PROC), ("clsBytes", INT), ("wndBytes", INT),
        ("instance", HANDLE), ("icon", HANDLE), ("cursor", HANDLE), ("background", HANDLE),
        ("menu", WSTR), ("name", WSTR),
    ]


class NotifyIcon(ct.Structure):
    _fields_ = [
        ("size", DWORD), ("window", HANDLE), ("id", UINT), ("flags", UINT),
        ("callback", UINT), ("icon", HANDLE), ("tip", ct.c_wchar * 128),
        ("state", DWORD), ("stateMask", DWORD), ("info", ct.c_wchar * 256),
        ("version", UINT), ("title", ct.c_wchar * 64), ("infoFlags", DWORD),
        ("guid", ct.c_ubyte * 16), ("balloonIcon", HANDLE),
    ]


get_module = bind(kernel, "GetModuleHandleW", HANDLE, WSTR)
close_handle = bind(kernel, "CloseHandle", BOOL, HANDLE)
create_mutex = bind(kernel, "CreateMutexW", HANDLE, PTR, BOOL, WSTR)
open_process = bind(kernel, "OpenProcess", HANDLE, DWORD, BOOL, DWORD)
create_event = bind(kernel, "CreateEventW", HANDLE, PTR, BOOL, BOOL, WSTR)
open_event = bind(kernel, "OpenEventW", HANDLE, DWORD, BOOL, WSTR)
set_event = bind(kernel, "SetEvent", BOOL, HANDLE)
wait_many = bind(kernel, "WaitForMultipleObjects", DWORD, DWORD, P(HANDLE), BOOL, DWORD)

register_class = bind(user, "RegisterClassW", wt.ATOM, P(WinClass))
unregister_class = bind(user, "UnregisterClassW", BOOL, WSTR, HANDLE)
default_proc = bind(user, "DefWindowProcW", LPARAM, HANDLE, UINT, WPARAM, LPARAM)
create_window = bind(user, "CreateWindowExW", HANDLE, DWORD, WSTR, WSTR, DWORD,
                     INT, INT, INT, INT, HANDLE, HANDLE, HANDLE, PTR)
destroy_window = bind(user, "DestroyWindow", BOOL, HANDLE)
show_window = bind(user, "ShowWindow", BOOL, HANDLE, INT)
window_pos = bind(user, "SetWindowPos", BOOL, HANDLE, HANDLE, INT, INT, INT, INT, UINT)
get_parent = bind(user, "GetParent", HANDLE, HANDLE)
get_rect = bind(user, "GetWindowRect", BOOL, HANDLE, P(RECT))
set_foreground = bind(user, "SetForegroundWindow", BOOL, HANDLE)
allow_foreground = bind(user, "AllowSetForegroundWindow", BOOL, DWORD)
find_window = bind(user, "FindWindowW", HANDLE, WSTR, WSTR)
window_process = bind(user, "GetWindowThreadProcessId", DWORD, HANDLE, P(DWORD))
post_message = bind(user, "PostMessageW", BOOL, HANDLE, UINT, WPARAM, LPARAM)
register_message = bind(user, "RegisterWindowMessageW", UINT, WSTR)
register_hotkey = bind(user, "RegisterHotKey", BOOL, HANDLE, INT, UINT, UINT)
unregister_hotkey = bind(user, "UnregisterHotKey", BOOL, HANDLE, INT)
notify_icon = bind(shell, "Shell_NotifyIconW", BOOL, DWORD, P(NotifyIcon))
create_menu = bind(user, "CreatePopupMenu", HANDLE)
append_menu = bind(user, "AppendMenuW", BOOL, HANDLE, UINT, WPARAM, WSTR)
track_menu = bind(user, "TrackPopupMenu", UINT, HANDLE, UINT, INT, INT, INT, HANDLE, PTR)
destroy_menu = bind(user, "DestroyMenu", BOOL, HANDLE)

get_cursor_info = bind(user, "GetCursorInfo", BOOL, P(CursorInfo))
get_cursor_pos = bind(user, "GetCursorPos", BOOL, P(POINT))
get_key = bind(user, "GetAsyncKeyState", ct.c_short, INT)
metric = bind(user, "GetSystemMetrics", INT, INT)
monitor_at = bind(user, "MonitorFromPoint", HANDLE, POINT, DWORD)
get_monitor = bind(user, "GetMonitorInfoW", BOOL, HANDLE, P(MonitorInfo))
try:
    get_dpi = bind(ct.WinDLL("shcore"), "GetDpiForMonitor", ct.c_long,
                   HANDLE, INT, P(UINT), P(UINT))
except (OSError, AttributeError):
    get_dpi = None

create_dc = bind(gdi, "CreateCompatibleDC", HANDLE, HANDLE)
delete_dc = bind(gdi, "DeleteDC", BOOL, HANDLE)
create_dib = bind(gdi, "CreateDIBSection", HANDLE, HANDLE, P(BitmapInfo),
                  UINT, P(PTR), HANDLE, DWORD)
create_bitmap = bind(gdi, "CreateBitmap", HANDLE, INT, INT, UINT, UINT, PTR)
select_object = bind(gdi, "SelectObject", HANDLE, HANDLE, HANDLE)
delete_object = bind(gdi, "DeleteObject", BOOL, HANDLE)
update_layer = bind(user, "UpdateLayeredWindow", BOOL, HANDLE, HANDLE, P(POINT),
                    P(SIZE), HANDLE, P(POINT), DWORD, P(Blend), DWORD)
create_icon = bind(user, "CreateIconIndirect", HANDLE, P(IconInfo))
destroy_icon = bind(user, "DestroyIcon", BOOL, HANDLE)
destroy_cursor = bind(user, "DestroyCursor", BOOL, HANDLE)
copy_icon = bind(user, "CopyIcon", HANDLE, HANDLE)
load_cursor = bind(user, "LoadCursorW", HANDLE, HANDLE, PTR)
set_system_cursor = bind(user, "SetSystemCursor", BOOL, HANDLE, DWORD)
system_parameters = bind(user, "SystemParametersInfoW", BOOL, UINT, UINT, PTR, UINT)

MODULE = get_module(None)
WS_POPUP = 0x80000000
WS_EX_TOOLWINDOW = 0x80
WS_EX_NOACTIVATE = 0x08000000
WS_EX_LAYERED = 0x80000
WS_EX_TRANSPARENT = 0x20
WS_EX_TOPMOST = 0x8
OCR_NORMAL = 32512
SPI_SETCURSORS = 0x57
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4


def enable_dpi():
    try:
        use_dpi = bind(user, "SetProcessDpiAwarenessContext", BOOL, HANDLE)
        if use_dpi(-4):
            return
    except AttributeError:
        pass
    user.SetProcessDPIAware()


@dataclass(frozen=True)
class Display:
    bounds: tuple
    work: tuple
    scale: float


def screen_for(x, y):
    mon = check(monitor_at(POINT(x, y), 2))
    info = MonitorInfo(ct.sizeof(MonitorInfo))
    check(get_monitor(mon, ref(info)))
    dpi_x, dpi_y = UINT(96), UINT(96)
    if get_dpi:
        get_dpi(mon, 0, ref(dpi_x), ref(dpi_y))

    def coords(r):
        return r.left, r.top, r.right, r.bottom

    return Display(coords(info.monitor), coords(info.work), max(.75, dpi_x.value / 96))


def cursor():
    info = CursorInfo(ct.sizeof(CursorInfo))
    if get_cursor_info(ref(info)) and info.flags & 1:
        return info.point.x, info.point.y
    return None


def position():
    pt = POINT()
    get_cursor_pos(ref(pt))
    return pt.x, pt.y


def window_box(hwnd):
    r = RECT()
    if hwnd and get_rect(hwnd, ref(r)):
        return r.left, r.top, r.right, r.bottom
    return 0, 0, 0, 0


def contains(bounds, xy):
    return bounds[0] <= xy[0] < bounds[2] and bounds[1] <= xy[1] < bounds[3]


def dib(width, height):
    info = BitmapInfo(ct.sizeof(BitmapInfo), width, -height, 1, 32)
    bits = PTR()
    handle = check(create_dib(None, ref(info), 0, ref(bits), None, 0))
    return handle, bits


def make_icon(image: Image, hotspot=None):
    color, bits = dib(image.w, image.h)
    mask = None
    try:
        ct.memmove(bits, image.win_pixels, len(image.data))
        zeros = ct.create_string_buffer(((image.w + 15) // 16) * 2 * image.h)
        mask = check(create_bitmap(image.w, image.h, 1, 1, zeros))
        ix, iy = hotspot or (0, 0)
        return check(create_icon(ref(IconInfo(hotspot is None, ix, iy, mask, color))))
    finally:
        delete_object(color)
        if mask:
            delete_object(mask)


class Layer:
    def __init__(self, title):
        styles = (WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST |
                  WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        self.hwnd = check(create_window(styles, "STATIC", title, WS_POPUP, 0, 0, 1, 1,
                                        None, None, MODULE, None))
        self.dc = check(create_dc(None))
        self.bitmap = self.old = self.bits = None
        self.size = self.image = self.opacity = self.xy = None
        self.visible = False

    def _resize(self, size):
        bitmap, bits = dib(*size)
        old = select_object(self.dc, bitmap)
        if not old:
            delete_object(bitmap)
            check(old)
        if self.bitmap:
            delete_object(self.bitmap)
        else:
            self.old = old
        self.bitmap, self.bits, self.size = bitmap, bits, size
        self.image = None

    def draw(self, image, x, y, opacity=255):
        if self.size != (image.w, image.h):
            self._resize((image.w, image.h))
        if image is not self.image or opacity != self.opacity:
            if image is not self.image:
                ct.memmove(self.bits, image.win_pixels, len(image.data))
            check(update_layer(self.hwnd, None, ref(POINT(x, y)), ref(SIZE(*self.size)),
                               self.dc, ref(POINT()), 0, ref(Blend(0, 0, opacity, 1)), 2))
            self.image, self.opacity = image, opacity
        elif self.xy != (x, y):
            check(window_pos(self.hwnd, None, x, y, 0, 0, 0x15))
        self.xy = (x, y)
        if not self.visible:
            show_window(self.hwnd, SW_SHOWNOACTIVATE)
            self.visible = True

    def hide(self):
        if self.visible:
            show_window(self.hwnd, SW_HIDE)
            self.visible = False

    def close(self):
        if self.bitmap:
            select_object(self.dc, self.old)
            delete_object(self.bitmap)
            self.bitmap = self.bits = None
        if self.dc:
            delete_dc(self.dc)
            self.dc = None
        if self.hwnd:
            destroy_window(self.hwnd)
            self.hwnd = None
