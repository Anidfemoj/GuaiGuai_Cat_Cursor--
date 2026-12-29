# Cat Cursor · 猫咪鼠标

当前开发版本：**GuaiGuai_cat_1.0.2**。基于首个发布版本 1.0.1 升级，保留原有偏好文件兼容。

## 1.0.2 新功能

- 柔和明暗、毛绒边缘、圆润身体和肉垫组成的 2.5D 萌宠动画，由本地代码绘制。
- 单击鼠标主键：左前爪向前拍；按系统双击速度连续双击：左右爪先后扑抓玩具小老鼠。
- 滚轮：宠物蜷成毛绒团，出现彩色蝴蝶与深蓝光环。可单独关闭「滚轮彩蝶魔法」。不会拦截原有点击与滚动。
- 原有橘白、奶牛、蓝灰、三花保持不变，新增 20 种伙伴，共 24 种；包含布偶、暹罗、金渐层、缅因、哈士奇、柯基、柴犬、萨摩耶、金毛和边境牧羊犬等。猫狗的耳形、脸部花纹、口鼻和部分体形不同。
- 静止约 3.3 秒趴窝、6 秒入睡，睡梦中偶尔流口水；移动或点击可唤醒。
- 粉色系列界面，深蓝诞生光环、悬浮汽车和飞行动画；提供猫狗筛选和四种动作试用按钮。

## 平台支持

| 平台 | 可以使用的功能 | 启动方式 |
| --- | --- | --- |
| Windows 10 / 11 | 桌面跟随、普通箭头替换、主键单击 / 双击 / 滚轮、托盘和全局快捷键 | 根目录 `CatCursor.exe` 或 `python main.py` |
| Linux X11（启用桌面合成器） | 点击穿透桌面跟随、单击 / 双击 / 滚轮、粉色面板；不替换系统光标，无托盘 | `python3 main.py`，详见 `linux/README.md` |
| Linux Wayland | 窗口内萌宠互动预览；可点击动作按钮与滚轮互动 | `python3 main.py` |
| iOS / iPadOS 16+ | 独立互动 App；点按拍爪、双击扑抓、滑动 / 滚动蜷缩、24 种伙伴和本地偏好 | 用 macOS Xcode 打开 `ios/GuaiGuaiPets.xcodeproj` |

iOS App 在自身窗口内运行，不提供覆盖其他 App 的桌面悬浮或全局鼠标监听。Linux 完整桌面跟随需要原生 X11 会话；Wayland 会明确降级为窗口内模式。两个新平台的构建与验证方法见各自说明；Windows 不生成 Linux 或 iOS 安装包。

## Windows 使用

**直接使用**　双击项目根目录的 `CatCursor.exe`，不用安装 Python。第一次启动会打开中文设置面板，默认是橘白小猫跟随鼠标。把鼠标移到面板外，或点「收起到托盘」，就能在其他软件上看到小猫。

**在 PyCharm 里运行**　打开项目根目录的 `main.py`，右键选择「运行 'main'」。本项目在 Windows 11 和 Python 3.9.1 上实测，运行源码只用 Python 标准库、Tk 和 Windows 自带接口。

同一登录会话只开一份。已经运行时再次启动会叫回原来的面板。修改代码后要先点「退出」，再从 PyCharm 启动，新代码才会生效。双击 `Cat Cursor.pyw` 也可以用已关联的 Python 无控制台运行源码。

## 两种模式

| 面板选项 | 桌面效果 | 可以调整 |
| --- | --- | --- |
| 萌宠跟随 | 保留原有鼠标，萌宠追着跑、转身、眨眼、拍爪、扑抓、蜷缩和睡觉 | 伙伴大小、跟随速度 |
| 猫咪光标 | 普通箭头替换为带尖端的猫咪图案，左上角是实际点击位置 | 光标大小、猫爪或猫脸 |

- 两种模式都能选择全部 24 种伙伴，并可分别开关「点击爱心」与「滚轮彩蝶魔法」。关闭爱心不影响拍爪与扑抓。
- 面板上方的粉色星云是互动预览。移进去试试追逐、单击、双击和滚轮，也可以使用「试试拍爪 / 双爪扑抓 / 彩蝶变团 / 呼呼入睡」。预览图案会放大，桌面上的实际大小由档位决定。
- 光标模式保持静态系统指针，在点击和滚轮时临时显示对应宠物动作。
- 小猫和爱心使用不抢焦点、可穿透点击的透明窗口。鼠标位于设置面板上时，桌面猫会自动避开面板。
- 猫咪光标只修改 Windows 的普通选择箭头，输入文字、链接手形和调整窗口大小时仍会出现相应指针。使用自己光标的程序可能不显示猫咪指针。
- 所有调整当场生效。选择模式会继续运行，暂停只影响本次会话。「恢复默认」回到橘白跟随模式并还原默认偏好。

## 如何收起和退出

| 操作 | 效果 |
| --- | --- |
| 收起到托盘 / Esc | 隐藏面板，保留桌面效果 |
| 左键单击托盘猫头 / Ctrl + Alt + F8 | 打开设置面板 |
| 右键单击托盘猫头 | 直接切换模式、暂停或退出 |
| Ctrl + Alt + F9 | 暂停或继续。暂停时还原原来的普通箭头 |
| 面板右上角 × / 退出 / 面板内 Ctrl + Q | 关闭整个程序并还原光标 |
| Tab、方向键、空格和回车 | 在面板上移动焦点并执行当前按钮 |

托盘图标可能位于任务栏右下角的隐藏图标区域。全局快捷键被其他程序占用时，面板会显示可行的替代操作。托盘不可用时，收起按钮会改为最小化。

## 本地设置与光标恢复

Windows 把模式、伙伴、速度、尺寸、指针造型、爱心和滚轮特效开关保存在 `%LOCALAPPDATA%\CatCursor\settings.json`。旧版本配置会补齐新选项。Linux 使用 `$XDG_CONFIG_HOME/GuaiGuaiCat/settings.json`（默认 `~/.config/GuaiGuaiCat/settings.json`），iOS 使用 App 内本地偏好。不添加开机启动项，不记录鼠标轨迹，不上传数据，运行时不需要网络。

进入猫咪光标模式前，主进程和独立保护进程各保留一份原始箭头。正常退出、暂停或切回跟随模式时，主进程恢复箭头。主进程单独意外终止时，保护进程负责恢复。任务管理器中可能因此出现多个同名进程。

如果把整棵进程树同时强制结束，保护进程也可能被终止。确认程序已经退出后，可以在项目目录的 PowerShell 中运行下面的恢复命令。它会重新读取 Windows 当前保存的整套光标方案。

```powershell
.\CatCursor.exe --restore
```

## 想改代码时从哪里看

建议先看 `main.py`，再打开 `catcursor\app.py`，从 `_tick` 和 `_desktop` 了解每帧如何更新。

| 文件 | 负责什么 | 可以从这里尝试修改 |
| --- | --- | --- |
| `main.py` | 启动、单实例判断、恢复辅助进程入口 | 启动流程和异常提示 |
| `catcursor/model.py` | 偏好校验、追逐、转向、睡眠和爱心轨迹 | `CAT_WIDTHS`、`CURSOR_WIDTHS`、`SPEEDS`、`Chase.step` |
| `catcursor/catalog.py`、`art.py`、`soft.py` | 24 种伙伴、12 帧动作、柔和明暗与毛绒边缘 | 配色、体形、左右爪轨迹、呼吸与流口水 |
| `catcursor/drawing.py` | 像素点、线段、椭圆、描边、缩放、PNG 与位图 | 图案边缘和像素格式 |
| `catcursor/scene.py` | 粉色星云、深蓝诞生光环 | 背景渐变与光环 |
| `catcursor/panel.py` | 面板布局、互动预览和按钮 | 选项名称、大小与位置 |
| `catcursor/widgets.py` | 圆角、主题色、命中检测与键盘焦点 | 面板颜色和交互反馈 |
| `catcursor/app.py` | 连接界面、桌面图层和用户配置 | 显示逻辑与动画刷新间隔 |
| `catcursor/native.py` | Windows 接口、透明窗口、DPI 与显示器 | 原生窗口和绘制方式 |
| `catcursor/cursors.py` | 原始光标备份、替换和异常恢复 | 保护进程的启动与清理过程 |
| `catcursor/shell.py` | 单实例、托盘图标、快捷键与右键菜单 | `HOTKEYS` 和菜单文字 |
| `catcursor/mouse.py` | Windows 非阻塞主键 / 滚轮监听 | 事件队列、回调转发与清理 |
| `catcursor/linux_app.py`、`linux_native.py` | Linux 启动与 X11 透明图层 / XI2 事件 | Wayland 降级、桌面图层与事件 |
| `ios/`、`tools/export_ios_assets.py` | iOS SwiftUI 工程与共享动画图集导出 | 点按、双击、滑动、偏好与宠物选择 |
| `tests/` | 动作、资源、偏好和语法检查 | 修改后新增回归测试 |
| `build.py` | 生成程序图标和 Windows 单文件版 | 构建参数与版本资源 |

## 测试和重新打包

在项目根目录的 PowerShell 中使用项目解释器执行测试。测试用临时配置目录和私有图标，不会更改真实系统光标。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

只有重新生成 EXE 时才需要安装 PyInstaller。先退出正在使用的 EXE，避免文件被占用。以下命令在单独的构建环境内执行，项目解释器可以保持原样。

```powershell
.\.venv\Scripts\python.exe -m venv .buildenv
.\.buildenv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.buildenv\Scripts\python.exe build.py
```

打包完成后，`CatCursor.exe` 会直接生成在项目根目录。

运行 `python tools/export_ios_assets.py` 可重新导出全部 iOS 动画图集。需要在修改绘制代码后执行；本次已随项目提供图集，Xcode 不依赖 Python。`.github/workflows/platform-checks.yml` 提供 Windows / Linux 测试和 macOS iOS 模拟器构建检查，推送后由 GitHub Actions 执行。

`licenses` 目录保留随 Python、Tk 和 PyInstaller 提供的许可文档。
