# GuaiGuai Pets · iOS / iPadOS 1.0.2

SwiftUI 原生独立 App，最低 iOS / iPadOS 16。包含与桌面版一致的 24 位伙伴、9 组状态、每组 12 帧透明动画图集。

## 操作

- 在顶部宠物区域点按：左前爪拍击。连续快速点两次：左右爪先后扑抓玩具小老鼠。
- 在宠物区域拖动：宠物轻轻跟随；松手蜷成团并出现彩蝶与深蓝光环。滚动选择区时也会触发蜷缩动画。
- 放下手指约 3.3 秒后趴窝，6 秒后睡觉，偶尔流口水。四个试用按钮可直接观看动作。
- 可筛选猫咪 / 狗狗，选择 24 位伙伴、大小、爱心与彩蝶效果。偏好保存在本地。
- 粉色界面、深蓝诞生光环、悬浮汽车与飞行图案。App 不联网，无相机、麦克风、定位或后台运行权限。

## 在 Mac 上构建

1. 安装支持 iOS 16 SDK 或以上的 Xcode（建议 Xcode 15+）。
2. 打开 `ios/GuaiGuaiPets.xcodeproj`，选择共享方案 `GuaiGuaiPets`。
3. 模拟器：选择 iPhone / iPad 模拟器，点击 Run。
4. 真机：在 Signing & Capabilities 中选择你自己的开发团队；如有 Bundle ID 冲突，修改 `com.anidfemoj.GuaiGuaiCat`。连接设备并按 Xcode 的签名 / 开发者模式提示操作。
5. TestFlight / App Store：需要自己的 Apple Developer 账户，使用 Product → Archive 后签名上传。

命令行模拟器构建：

```bash
xcodebuild -project ios/GuaiGuaiPets.xcodeproj -scheme GuaiGuaiPets \
  -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
  CODE_SIGNING_ALLOWED=NO build
```

图集已包含在 `GuaiGuaiPets/Pets/`，Xcode 无须 Python。修改桌面宠物绘制后，在项目根目录执行 `python tools/export_ios_assets.py` 更新图集与图标。图集使用透明 PNG，不下载外部模型。

## 平台范围和验证

iOS 是独立互动 App，不覆盖其他 App，不替换 iPhone / iPad 系统指针，不监听其他 App 的触控。桌面版无法直接安装到 iPhone；Windows 也不能构建或签名 iOS 安装包。

本次在 Windows 中验证了 PNG 图集、资源清单与 Xcode 配置引用；尚未在 Mac 上编译或运行，不能视为已通过真机验证。仓库已附 GitHub Actions 的 macOS iOS 模拟器构建任务，推送后查看其结果，再处理可能的 SDK / Swift 编译差异。
