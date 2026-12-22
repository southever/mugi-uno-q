# 视觉组件与权重来源

麦芽在 UNO Q 上使用 [MediaPipe](https://github.com/google-ai-edge/mediapipe) 和 [OpenCV](https://github.com/opencv/opencv)。手势模型使用 Google 发布的 [Gesture Recognizer](https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task)。首次启动时保留其掌部检测器和嵌入模型，将关键点回归器替换为 MediaPipe 0.10.18 所附的轻量模型，补齐原任务的输入输出元数据。正脸检测使用 [BlazeFace 短距离模型](https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite)，不做人脸身份比对。读卡复用 [OpenCV ArUco](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)。

`python/gesture_weights.npz` 由 [HaGRID](https://github.com/hukenovs/hagrid) 的手部关键点训练得到。原始数据由 Alexander Kapitanov、Karina Kvanchiani、Alexander Nagaev、Roman Kraynov、Andrei Makhliarchuk 等贡献。抽样来源为 Christian Mills 发布的 [384p 子集](https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p)。处理过程包括按拍摄者划分、按框裁剪、关键点提取、合并类别和拟合线性分类器。训练权重沿用 [HaGRID 专项许可](https://github.com/hukenovs/hagrid/blob/master/license/en_us.pdf)。保留上游的署名、相同条件共享要求和免责条款。应用包不含训练照片。

离线解释器来自 [Python Build Standalone](https://github.com/astral-sh/python-build-standalone)。所有下载件的来源网址和 SHA-256 在同目录 `runtime.lock.json`，二进制包保留其上游许可文件。运行时不联网下载模型。
