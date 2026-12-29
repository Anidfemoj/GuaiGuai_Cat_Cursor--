# Linux 1.0.2

需要 Python 3.9+、Tk 8.6 和桌面显示环境。运行源码不依赖 pip 图像包。

Ubuntu / Debian：

```bash
sudo apt install python3 python3-tk libx11-6 libxext6 libxi6
python3 main.py
```

Fedora 对应软件包为 `python3`、`python3-tkinter`、`libX11`、`libXext`、`libXi`。

- 原生 X11 会话且桌面启用合成器：在其他窗口上方显示透明、点击穿透的萌宠。支持 24 种伙伴、单击拍爪、双击扑抓、滚轮蜷缩与彩蝶、静止趴窝和睡觉。主键和滚轮通过 XI2 原始事件观察，始终保留应用原本操作。
- 缺少 XI2 时：保留桌面跟随与主键轮询降级；滚轮动作仍可在面板内试用。
- Wayland 会话、缺少合成器或 X11 透明窗口能力：在窗口内提供互动预览，界面底部显示原因。若要完整桌面跟随，请在登录界面选择 Xorg / X11 会话。
- Linux 不替换系统光标，不提供托盘或桌面全局快捷键；面板的光标选项禁用，收起按钮改为最小化。Esc 最小化；窗口内 Ctrl+Q 或关闭窗口退出。
- 偏好默认保存在 `~/.config/GuaiGuaiCat/settings.json`。只允许同一配置目录一个实例。

在 Linux 本机打包（不能在 Windows 交叉生成 Linux 可执行文件）：

```bash
python3 -m venv .buildenv
.buildenv/bin/python -m pip install -r requirements-build.txt
.buildenv/bin/python build.py
./CatCursor
```

输出到项目根目录。CI 使用 Ubuntu、Xvfb 和 xcompmgr 检查 X11 ARGB 图层、指针读取、应用启动与清理；实际桌面兼容性还需在发行版 / 合成器上验证。
