# TianShu Vision · 凌渊天枢视觉辅助

本仓库公开天枢地面站的前视目标筛查和下视机位判读代码。前视输出候选框，下视分别检查 S01、S02、S03。它读取本机相机网关，向本地目录写出带时间和帧标识的 JSON，供操作员复核。没有飞控写入、夹爪控制或释放接口。

## 可复现测试

使用 Python 3.10 或更新版本，在项目目录执行 `python -m unittest -v test_vision`。测试仅使用标准库。输入为人工构造的检测框，覆盖阈值、延迟、遮挡、冲突、机位隔离、状态切换及前视排序，不检验任何模型的实际准确率。

## 连接已有网关

推理需要另行准备与环境匹配的 OpenCV、NumPy、[Ultralytics](https://github.com/ultralytics/ultralytics)、本地专用权重及下视相机的鱼眼标定。请提前安装依赖并禁用自动下载和联网服务，离线核对。权重、数据集、标定、网关和地面站本体均不在本仓库内。只使用自己信任且有权使用的模型文件。

```sh
python vision_worker.py front.pt ./run --camera front
python vision_worker.py down.pt ./run --camera down --calibration calibration.json
```

两个进程各读 http://127.0.0.1:8766 的 GET /state 与 GET /frame/0 或 /frame/1。前者返回 JSON，至少含 video、frame_age_s、units 三项。第 0 路为前视，第 1 路为下视。指定 video 元素等于 2、units[0].hb 为真且图像年龄位于 [0,2) 秒才处理相应图像。后者返回可由 OpenCV 解码的图像字节。标定 JSON 必须有 K 的 9 个数及 D 的 4 个数，采用实测相机参数。前视写 front-vision.json，下视写 vision.json。消费者应按 at 和 frame_id 丢弃过期或重复结果，进程中断时不得继续沿用旧提示。

每个下视类别由机号、下划线和 on、off、open 或 occluded 组成。连续三次有效判读中，同机位必须只有一个候选框、类别一致且每次置信度至少 0.70。重复的相邻帧不会增加计数，超过一秒的采样间断会清空历史。缺失、冲突、遮挡返回未知。前视按置信度取最多八个候选框。阈值不代表准确率。画面无法证明锁止、夹持力或安全分离。仿真计数不属于视觉推理。

## 版本与范围

源于天枢 V2.3.2 的 vision_worker.py，公开版增加下视置信度有限范围检查。仓库代码采用 AGPL-3.0，第三方软件及模型按各自许可使用。相关项目见 [TianShu Monitor](https://github.com/GEZI-feather/TianShu-Monitor)。
