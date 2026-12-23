# 计算机视觉

本仓库收录了 17 个传统计算机视觉课程实验。实验从图像读写、滤波和特征检测出发，逐步进入图像拼接、相机标定、位姿估计和三维重建。根目录按实验编号组织，主要使用 Python 和 OpenCV，双目重建另有 MATLAB 实现，多视角重建使用 PyCOLMAP。
主要分为课程资料、代码实现思路、开源代码、结果记录四部分

## 实验路线

| 实验 | 主题 | 代码与实验内容 |
| --- | --- | --- |
| 01–05 | 图像基础与预处理 | OpenCV 图像读写与显示，颜色空间转换，MSE 与峰值信噪比（PSNR），均值、高斯和中值滤波，以及直方图均衡化。 |
| 06–07 | 投影与单目标定 | 使用相机内外参与畸变参数将三维点投影到图像平面。实验 07 用棋盘格图像标定相机，带输出版本会额外保留角点检测图。 |
| 08–11 | 边缘与局部特征 | 比较 Prewitt、Sobel、LoG、Canny，观察 Harris 角点与 SIFT、ORB 特征。实验 11 逐步生成高斯与 DoG 金字塔，再定位关键点、分配方向并计算描述子。 |
| 12–13 | 图像配准与拼接 | 分别对两张和多张有重叠区域的图像做配准与全景拼接。 |
| 14–15 | 双目标定与重建 | 实验 14 配对左右棋盘格照片，输出 `stereo_calibration.json`。实验 15 用立体校正与 SGBM 计算视差并导出 PLY 点云，另有无标定参数的近似重建版本及 MATLAB 版本。 |
| 16 | PnP 位姿估计 | 使用实验 14 的标定参数与单张原始棋盘格图像，求相机与棋盘格的相对位姿，保存坐标轴叠加图和 JSON。 |
| 17 | 多视角三维重建 | 由同一场景的多张照片提取和匹配特征，以增量式 SfM 恢复相机和稀疏点云。可选 CUDA 稠密 MVS，进一步生成稠密点云和 Poisson 网格。 |

## 目录结构

```text
.
├── 1_*.py … 17_*.py                      # 按编号独立运行，部分实验有多个版本
├── experient15_matlab_stereo_reconstruction.m
├── experient15_matlab_stereo_reconstruction.asv  # MATLAB 自动保存文件
├── images/
│   ├── calib/、双目标定/                 # 棋盘格左右图像与标定样例
│   ├── 三维重建数据集/                   # 多视角输入（如 dinoRing）及部分重建结果
│   └── 输出/、opencv_output/、season/    # 部分早期实验输出，根下还有示例图像
├── records/                             # 按实验归档的截图、图表、标定参数和点云
│   ├── experiment_11实现详解sift_results/ # SIFT 中间过程
│   ├── experiment16_pnp位姿估计/         # PnP 实验记录
│   └── experiment17_三维重建结果/        # COLMAP 点云、网格及中间结果
├── harris_results/、pnp_results/         # 角点与位姿估计输出样例
├── stereo_results/、stereo_result_ptrlkubi/ # 双目视差、深度与点云样例
├── 课程资料/                             # 课件、示例图像压缩包和视频
├── colmap-x64-windows-cuda/              # Windows COLMAP 工具文件，克隆后不含完整 CUDA 依赖
└── .idea/、.vscode/                     # 编辑器配置
```

课程资料包含绪论、图像滤波与几何变换、边缘和特征点检测、尺度不变特征、图像配准、多视几何与三维重构。本目录还保留了三维重建专题课件的两份副本，其中原资料子目录附带其自身的 `README.md` 和 `LICENSE`。

## 快速开始

以下命令面向 Windows PowerShell。运行示例已用 Python 3.11 验证。克隆后请在仓库根目录创建虚拟环境并安装依赖。

```powershell
git clone https://github.com/DangYudong0730/computer_vision_experient.git
Set-Location computer_vision_experient
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install opencv-python numpy matplotlib pillow scipy
```

用仓库自带的图像运行边缘检测和分步 SIFT。`--no-show` 会让边缘检测只保存结果，`--auto` 会让 SIFT 自动执行各阶段并保存中间结果。

```powershell
.\.venv\Scripts\python.exe "8_Image Edge Detection(Prewitt、Sobel、LoG、Canny).py" "images/lena.jpg" --out "edge_results" --no-show
.\.venv\Scripts\python.exe "11_sift_step_by_step.py" "images/lena.jpg" --output "sift_results" --auto
```

部分早期脚本和 MATLAB 脚本使用本机绝对路径。运行前请把输入和输出路径改为自己的路径。MATLAB 版实验 15 使用 Computer Vision Toolbox 和 Image Processing Toolbox。

### 几何实验入口

| 任务 | 入口与输入 |
| --- | --- |
| 双目标定 | `14_stereo_camera_calibration.py`。按提示输入左右图像目录、棋盘格内角点数和实际方格边长（mm）。 |
| 双目重建 | `15_stereo_reconstruction.py`。提供同一场景的左右图像和对应的实验 14 标定 JSON。`15_lastest_stereo_reconstruction_uncalibrated.py` 可用 SIFT 匹配和近似内参从未知标定的图像对重建，结果没有可靠的绝对尺度。 |
| PnP 位姿估计 | `16_pnp_pose_estimation.py` 或 `16_lastest_pnp_pose_estimation_exp16 (1).py`。输入标定 JSON 及同一相机拍摄、分辨率相同的原始棋盘格图像。 |
| 多视角重建 | `17_experiment17_multiview_reconstruction.py`。输入至少 3 张有足够重叠的照片，可先试 `images/三维重建数据集/dinoRing/`。 |

实验 17 需要额外安装脚本使用的 PyCOLMAP 版本。

```powershell
.\.venv\Scripts\python.exe -m pip install pycolmap==4.2.1
.\.venv\Scripts\python.exe "17_experiment17_multiview_reconstruction.py"
```

稀疏阶段可以在 CPU 上运行。稠密阶段需要支持 CUDA 的 PyCOLMAP 或本机安装的完整 CUDA 版 COLMAP。仓库排除了 COLMAP 压缩包及 `onnxruntime_providers_cuda.dll`，克隆后请自行准备完整安装。没有标定尺度、基线或控制点时，多视角重建结果使用相对尺度。

## 结果预览

| 实验 15 · 视差图 | 实验 16 · 棋盘格位姿 |
| --- | --- |
| ![双目重建视差图](stereo_results/20261216_153524_9g3el77z/03_disparity.png) | ![棋盘格上的位姿坐标轴](pnp_results/left13_left_d66hnmcc/pose_overlay.png) |

实验 17 的[稀疏点云](records/experiment17_三维重建结果/sparse_cloud.ply)、[稠密点云](records/experiment17_三维重建结果/dense_cloud.ply)和 [Poisson 网格](records/experiment17_三维重建结果/mesh_poisson.ply)可以下载后用支持 PLY 的工具查看。`records/experiment17_meshroom_workspace/` 另存有 Meshroom 工程记录。

## 资料与许可

仓库根目录目前没有统一的许可证。课程资料、示例图像和第三方工具各自适用其来源的许可或使用条件。`课程资料/计算机视觉_北京理工大学/` 中的 MIT 许可证属于该子目录所收录的资料。
