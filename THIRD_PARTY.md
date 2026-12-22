# 麦芽使用的开源项目与资料

## 开发板

- [Arduino UNO Q](https://docs.arduino.cc/hardware/uno-q/) 提供板图、硬件资料和示例。[用户手册](https://docs.arduino.cc/tutorials/uno-q/user-manual/) 与[单板电脑接法](https://docs.arduino.cc/tutorials/uno-q/single-board-computer/)用于核对相机、扩展坞与 USB 主从关系。
- [Arduino App CLI](https://github.com/arduino/arduino-app-cli) 管理板上应用、默认启动项和导出。[应用结构](https://github.com/arduino/arduino-app-cli/blob/main/docs/app-specification.md)对应 `pet/`。单片机使用 [ArduinoCore-zephyr](https://github.com/arduino/ArduinoCore-zephyr) 的 LED Matrix 和 RouterBridge。实际板卡的平台版本为 1.0.0。
- [CadQuery](https://github.com/CadQuery/cadquery)、[Trimesh](https://github.com/mikedh/trimesh)、[Shapely](https://github.com/shapely/shapely) 用于支架建模和检验。[Three.js](https://github.com/mrdoob/three.js) 用于离线浏览。官方 STEP 和 PCB 文件的地址及校验值保存在 `enclosure/board.py`。结构衍生几何沿用官方硬件资料的 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 许可，坐标转换和设计改动见装配说明。

## 视觉与验证

模型、训练数据和权重许可详见 [板端组件说明](pet/assets/NOTICE.md)。七类手势测试使用 [HaGRID 数据集](https://github.com/hukenovs/hagrid)。另用 [QUT Code Network 的 CN Gesture Recognition](https://huggingface.co/datasets/CNGR/CN_Gesture_Recognition/tree/f4d9164b6e42175f921579dc11f8654b4f4c7ccc) 中的手指比心与摇滚手势两类做独立检查，该数据集页面标注 MIT 许可。

比心几何规则的开发参考 [Emblems](https://github.com/shuindec/Emblems/tree/f3f7972f659e32d94ec8e91dd4213d01f8cb8554/web_image_scraper/outputs/dataset_raw/2-finger-heart) 的手指比心样例。动作回放另取 Google 的 [MediaPipe 测试资源](https://storage.googleapis.com/mediapipe-assets/victory.jpg) 和三张 HaGRID 开发样本。回放样本的完整路径、标识和校验值在 `tools/fixtures.py`。原照片不随仓库及交付包分发。用户相机没有用于训练。

训练和检查脚本使用 [scikit-learn](https://scikit-learn.org/)、[NumPy](https://numpy.org/)、[Polars](https://pola.rs/)、[pytest](https://pytest.org/)、[HTTPX](https://www.python-httpx.org/) 和 [Playwright](https://playwright.dev/python/)。板内套接字使用 [FastAPI](https://fastapi.tiangolo.com/) 和 [Uvicorn](https://www.uvicorn.org/)。文档和打印检查还使用 ReportLab、pypdf 和 PyMuPDF。

## 桌面与工程

- [Kontra.js](https://github.com/straker/kontra) 管理画面循环。海岸、小猫、手势道具、点阵字模和提示音由本项目代码生成。界面采用 [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) 与 [Lucide](https://lucide.dev/)，HTML 内附上游许可。
- [pywebview](https://pywebview.flowrl.com/) 和 [PyInstaller](https://pyinstaller.org/) 构建 Windows 窗口。电脑与板子间使用 [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) 的 ADB。视频转换来自 [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) 附带的 [FFmpeg](https://ffmpeg.org/download.html)。本地目录内保留 Platform-Tools 的 NOTICE、版本文件及桌面第三方许可。当前二进制交付供本机使用，没有向外发布。
- [OpenSpec](https://github.com/Fission-AI/OpenSpec) 管理提案、设计、场景和验收。网页打包使用 [esbuild](https://esbuild.github.io/)。
