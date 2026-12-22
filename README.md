# 麦芽 Mugi

麦芽是一只住在 Arduino UNO Q 上的橘猫。伸出食指，它会看向指尖。做出单手比心，它会亮起爱心。

![麦芽在海边的桌面窗口，右下角模拟板载点阵](docs/mugi.png)

## 快速开始

先看桌面效果。安装 Node.js 后，在仓库根目录执行以下命令。

```sh
npm ci
npm run build
```

用浏览器打开生成的 `dist/Mugi.html`。离线预览会模拟点阵，支持喂鱼、玩毛线球、摘星和专注计时。

连接开发板时，按[构建与复现](docs/开发与复现.md)准备板端运行环境并启动 Windows 窗口。摄像头接在电脑上时，窗口通过 USB 传送图像，UNO Q 在本地识别。点右上角的相机可以查看镜像画面或关闭视觉。

[使用说明](docs/使用说明.md) · [手势与实机测试](docs/验证记录.md) · [支架装配](enclosure/装配说明.md)

## 源码与实测

- `pet/` 是 Arduino 应用。Linux 运行 MediaPipe、OpenCV、行为逻辑和计时。STM32 独立绘制点阵、控制 LED3 与 LED4，回传每个灯位的亮度。
- `desktop/` 负责 Windows 窗口和 USB 转发，`web/` 负责像素动画、操作和预览。`enclosure/` 存放支架、贴纸与三维预览源码。
- `openspec/` 保留规格、提案和验收任务。`verification/` 保留测试摘要和点阵回放。
- [构建与复现](docs/开发与复现.md) · [验证记录](docs/验证记录.md) · [组件与许可](THIRD_PARTY.md)

本仓库提供源码与测试记录。运行时依赖和本地交付文件按构建说明生成。
