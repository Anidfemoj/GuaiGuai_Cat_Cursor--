"""X11 ARGB overlays and XI2 events. Wayland is handled as preview-only."""
import ctypes as ct
import ctypes.util
import time
from collections import namedtuple

Event = namedtuple("Event", "kind now point delta")
PTR, INT, LONG, ULONG = ct.c_void_p, ct.c_int, ct.c_long, ct.c_ulong


class VisualInfo(ct.Structure):
    _fields_ = [("visual", PTR), ("id", ULONG), ("screen", INT), ("depth", INT),
                ("kind", INT), ("red", ULONG), ("green", ULONG), ("blue", ULONG),
                ("colors", INT), ("bits", INT)]


class Attributes(ct.Structure):
    _fields_ = [("background_pixmap", ULONG), ("background_pixel", ULONG),
                ("border_pixmap", ULONG), ("border_pixel", ULONG),
                ("bit_gravity", INT), ("win_gravity", INT), ("backing_store", INT),
                ("backing_planes", ULONG), ("backing_pixel", ULONG), ("save_under", INT),
                ("event_mask", LONG), ("propagate", LONG), ("override_redirect", INT),
                ("colormap", ULONG), ("cursor", ULONG)]


class Cookie(ct.Structure):
    _fields_ = [("type", INT), ("serial", ULONG), ("send", INT), ("display", PTR),
                ("extension", INT), ("evtype", INT), ("cookie", ct.c_uint), ("data", PTR)]


class XEvent(ct.Union):
    _fields_ = [("type", INT), ("cookie", Cookie), ("padding", LONG*24)]


class RawButton(ct.Structure):
    _fields_ = [("type", INT), ("serial", ULONG), ("send", INT), ("display", PTR),
                ("extension", INT), ("evtype", INT), ("time", ULONG),
                ("device", INT), ("source", INT), ("detail", INT), ("flags", INT)]


class EventMask(ct.Structure):
    _fields_ = [("device", INT), ("length", INT), ("mask", ct.POINTER(ct.c_ubyte))]


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


class X11:
    def __init__(self):
        name = ctypes.util.find_library("X11")
        if not name:
            raise OSError("缺少 libX11；请安装系统的 libx11-6")
        self.x = ct.CDLL(name)
        self.display = None
        self.layers = []
        self.raw_available = False
        self.primary_button = 1
        self._bind()
        self.display = self.open(None)
        if not self.display:
            raise OSError("无法连接 X11 显示服务")
        try:
            screen = self.default_screen(self.display)
            self.root = self.root_window(self.display, screen)
            self.bounds = (0, 0, self.width(self.display, screen), self.height(self.display, screen))
            self.visual = VisualInfo()
            if not self.match_visual(self.display, screen, 32, 4, ct.byref(self.visual)):
                raise OSError("当前 X11 显示服务没有 32 位透明窗口支持")
            atom = self.atom(self.display, ("_NET_WM_CM_S%d" % screen).encode(), False)
            if not self.selection_owner(self.display, atom):
                raise OSError("当前桌面未运行合成器，使用窗口内互动预览")
            ext_name = ctypes.util.find_library("Xext")
            if not ext_name:
                raise OSError("缺少 libXext，无法建立可穿透点击的宠物窗口")
            self.ext = ct.CDLL(ext_name)
            self.shape = bind(self.ext, "XShapeCombineRectangles", None,
                              PTR, ULONG, INT, INT, INT, PTR, INT, INT, INT)
            query_shape = bind(self.ext, "XShapeQueryExtension", INT, PTR,
                               ct.POINTER(INT), ct.POINTER(INT))
            a, b = INT(), INT()
            if not query_shape(self.display, ct.byref(a), ct.byref(b)):
                raise OSError("当前 X11 服务不支持点击穿透")
            self.colormap = self.create_colormap(self.display, self.root, self.visual.visual, 0)
            self._input()
        except BaseException:
            self.close()
            raise

    def _bind(self):
        signatures = {
            "open": ("XOpenDisplay", PTR, ct.c_char_p),
            "close_display": ("XCloseDisplay", INT, PTR),
            "default_screen": ("XDefaultScreen", INT, PTR),
            "root_window": ("XRootWindow", ULONG, PTR, INT),
            "width": ("XDisplayWidth", INT, PTR, INT),
            "height": ("XDisplayHeight", INT, PTR, INT),
            "match_visual": ("XMatchVisualInfo", INT, PTR, INT, INT, INT, ct.POINTER(VisualInfo)),
            "atom": ("XInternAtom", ULONG, PTR, ct.c_char_p, INT),
            "selection_owner": ("XGetSelectionOwner", ULONG, PTR, ULONG),
            "create_colormap": ("XCreateColormap", ULONG, PTR, ULONG, PTR, INT),
            "free_colormap": ("XFreeColormap", INT, PTR, ULONG),
            "create_window": ("XCreateWindow", ULONG, PTR, ULONG, INT, INT, ct.c_uint,
                              ct.c_uint, ct.c_uint, INT, ct.c_uint, PTR, ULONG, ct.POINTER(Attributes)),
            "destroy_window": ("XDestroyWindow", INT, PTR, ULONG),
            "create_gc": ("XCreateGC", PTR, PTR, ULONG, ULONG, PTR),
            "free_gc": ("XFreeGC", INT, PTR, PTR),
            "map": ("XMapWindow", INT, PTR, ULONG),
            "unmap": ("XUnmapWindow", INT, PTR, ULONG),
            "raise_window": ("XRaiseWindow", INT, PTR, ULONG),
            "move_resize": ("XMoveResizeWindow", INT, PTR, ULONG, INT, INT, ct.c_uint, ct.c_uint),
            "flush": ("XFlush", INT, PTR),
            "query_pointer": ("XQueryPointer", INT, PTR, ULONG, ct.POINTER(ULONG), ct.POINTER(ULONG),
                              ct.POINTER(INT), ct.POINTER(INT), ct.POINTER(INT), ct.POINTER(INT), ct.POINTER(ct.c_uint)),
            "create_image": ("XCreateImage", PTR, PTR, PTR, ct.c_uint, INT, INT, PTR,
                             ct.c_uint, ct.c_uint, INT, INT),
            "put_image": ("XPutImage", INT, PTR, ULONG, PTR, PTR, INT, INT, INT, INT, ct.c_uint, ct.c_uint),
            "destroy_image": ("XDestroyImage", INT, PTR),
            "pending": ("XPending", INT, PTR),
            "next_event": ("XNextEvent", INT, PTR, ct.POINTER(XEvent)),
            "get_cookie": ("XGetEventData", INT, PTR, ct.POINTER(Cookie)),
            "free_cookie": ("XFreeEventData", None, PTR, ct.POINTER(Cookie)),
        }
        for key, (name, result, *args) in signatures.items():
            setattr(self, key, bind(self.x, name, result, *args))
        libc = ct.CDLL(ctypes.util.find_library("c") or "libc.so.6")
        self.malloc = bind(libc, "malloc", PTR, ct.c_size_t)
        self.free = bind(libc, "free", None, PTR)

    def _input(self):
        try:
            xi_name = ctypes.util.find_library("Xi")
            if not xi_name:
                return
            xi = ct.CDLL(xi_name)
            version = bind(xi, "XIQueryVersion", INT, PTR, ct.POINTER(INT), ct.POINTER(INT))
            major, minor = INT(2), INT(0)
            if version(self.display, ct.byref(major), ct.byref(minor)):
                return
            opcode, first, error = INT(), INT(), INT()
            query = bind(self.x, "XQueryExtension", INT, PTR, ct.c_char_p,
                         ct.POINTER(INT), ct.POINTER(INT), ct.POINTER(INT))
            if not query(self.display, b"XInputExtension", ct.byref(opcode), ct.byref(first), ct.byref(error)):
                return
            self.opcode = opcode.value
            mask = (ct.c_ubyte*3)(0, 1 << 7, 0)  # XI_RawButtonPress = 15
            selection = EventMask(1, 3, mask)  # XIAllMasterDevices
            select = bind(xi, "XISelectEvents", INT, PTR, ULONG, ct.POINTER(EventMask), INT)
            if select(self.display, self.root, ct.byref(selection), 1):
                return
            mapping = (ct.c_ubyte*32)()
            get_mapping = bind(self.x, "XGetPointerMapping", INT, PTR, ct.POINTER(ct.c_ubyte), INT)
            count = get_mapping(self.display, mapping, 32)
            self.primary_button = next((i+1 for i in range(min(count, 32)) if mapping[i] == 1), 1)
            self.raw_available = True
            self.flush(self.display)
        except (OSError, AttributeError):
            self.raw_available = False

    def pointer(self):
        root, child = ULONG(), ULONG()
        x, y, wx, wy, mask = INT(), INT(), INT(), INT(), ct.c_uint()
        if not self.query_pointer(self.display, self.root, ct.byref(root), ct.byref(child),
                                  ct.byref(x), ct.byref(y), ct.byref(wx), ct.byref(wy), ct.byref(mask)):
            return None
        return x.value, y.value, mask.value

    def events(self):
        result = []
        while self.pending(self.display):
            event = XEvent()
            self.next_event(self.display, ct.byref(event))
            cookie = event.cookie
            if (event.type != 35 or not self.raw_available or cookie.extension != self.opcode
                    or not self.get_cookie(self.display, ct.byref(cookie))):
                continue
            try:
                if cookie.evtype == 15:
                    button = ct.cast(cookie.data, ct.POINTER(RawButton)).contents.detail
                    point = self.pointer()
                    if point and (button == self.primary_button or button in (4, 5, 6, 7)):
                        result.append(Event("press" if button == self.primary_button else "wheel",
                                            time.perf_counter(), point[:2], 120 if button in (4, 6) else -120))
            finally:
                self.free_cookie(self.display, ct.byref(cookie))
        return result

    def layer(self):
        layer = Layer(self)
        self.layers.append(layer)
        return layer

    def close(self):
        if self.display:
            for layer in self.layers:
                layer.close()
            if getattr(self, "colormap", None):
                self.free_colormap(self.display, self.colormap)
            self.close_display(self.display)
            self.display = None


class Layer:
    def __init__(self, backend):
        self.b = backend
        attrs = Attributes()
        attrs.colormap, attrs.override_redirect = backend.colormap, True
        self.window = backend.create_window(backend.display, backend.root, 0, 0, 1, 1, 0, 32, 1,
                                            backend.visual.visual, 2 | 8 | 512 | 8192, ct.byref(attrs))
        if not self.window:
            raise OSError("无法创建 X11 宠物图层")
        backend.shape(backend.display, self.window, 2, 0, 0, None, 0, 0, 0)
        self.gc = backend.create_gc(backend.display, self.window, 0, None)
        if not self.gc:
            backend.destroy_window(backend.display, self.window)
            raise OSError("无法创建 X11 绘图资源")
        self.visible = False
        self.last = None
        self.size = None

    def draw(self, image, x, y, opacity=255):
        b, d = self.b, self.b.display
        if self.size != (image.w, image.h):
            self.size = (image.w, image.h)
            self.last = None
        b.move_resize(d, self.window, round(x), round(y), image.w, image.h)
        if not self.visible:
            b.map(d, self.window)
            self.visible = True
            self.last = None
        key = (image, opacity)
        if key != self.last:
            pixels = image.win_pixels
            if opacity != 255:
                pixels = bytes((channel*opacity+127)//255 for channel in pixels)
            data = b.malloc(len(pixels))
            if not data:
                raise MemoryError("X11 图像内存不足")
            ct.memmove(data, pixels, len(pixels))
            surface = b.create_image(d, b.visual.visual, 32, 2, 0, data, image.w, image.h, 32, image.w*4)
            if not surface:
                b.free(data)
                raise OSError("无法创建 X11 ARGB 图像")
            try:
                b.put_image(d, self.window, self.gc, surface, 0, 0, 0, 0, image.w, image.h)
            finally:
                b.destroy_image(surface)  # XDestroyImage also releases its malloc'ed pixels.
            self.last = key
        b.raise_window(d, self.window)
        b.flush(d)

    def hide(self):
        if self.visible:
            self.b.unmap(self.b.display, self.window)
            self.b.flush(self.b.display)
            self.visible = False
            self.last = None

    def close(self):
        if self.window:
            self.b.free_gc(self.b.display, self.gc)
            self.b.destroy_window(self.b.display, self.window)
            self.window = None
