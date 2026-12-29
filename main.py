import sys


def main():
    if sys.platform.startswith("linux"):
        from catcursor.linux_app import main as linux_main
        return linux_main(sys.argv[1:])
    if sys.platform != "win32":
        print("桌面版支持 Windows / Linux；iOS 请使用 ios 目录中的 Xcode 工程。", file=sys.stderr)
        return 1
    from catcursor import native as win
    win.enable_dpi()
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == "--cursor-guard":
        from catcursor.cursors import guard
        return guard(int(args[1]), args[2])
    if args == ["--restore"]:
        from catcursor.cursors import reload_scheme
        reload_scheme()
        return 0

    from catcursor.shell import Instance
    with Instance() as instance:
        if not instance.first:
            instance.send("quit" if args == ["--quit"] else "show")
            return 0
        if args == ["--quit"]:
            return 0
        from catcursor.app import Application
        return Application().run()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        import traceback
        if sys.stderr is not None:
            traceback.print_exc()
        if sys.platform == "win32" and "--cursor-guard" not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, "启动或运行失败\n\n" + traceback.format_exc()[-1400:],
                                            "Cat Cursor", 0x10)
        sys.exit(1)
