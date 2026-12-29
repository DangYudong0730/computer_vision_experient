# 计算机视觉

本仓库收录了 17 个传统计算机视觉课程实验。实验从图像读写、滤波和特征检测出发，逐步进入图像拼接、相机标定、位姿估计和三维重建。
根目录按实验编号组织，主要使用 Python 和 OpenCV，双目重建另有 MATLAB 实现，多视角重建使用 PyCOLMAP。

非常感谢哈尔滨工业大学VTL视觉研究室的曲老师在课程中提供指导,碍于整理者自身水平有限,对效果的复原不能说是完美,但也尽力分享给大家学习的思路与感悟
主要的复现思路是基于python3.10下的OpenCV2库,在利用CUDA实现三维多角度重建时利用了COLMAP工具,双目识别和部分标注使用了matlab中的calibration tools工具箱

可以从[课程资料](课程资料/)和[思路介绍与报告](思路介绍与报告/)了解实验原理，再对照根目录的编号脚本和 [`records/`](records/) 中的过程图与结果。

## 有趣结果预览

![实验 13 将多张重叠的街景照片拼接成全景](records/experiment13合成图像.png)

*实验 13 · 多图拼接。多张有重叠区域的照片经配准与融合后，得到一张街景全景图。*

| 实验 08 · Canny 边缘 | 实验 11 · SIFT 描述子 |
| --- | --- |
| ![Canny 检测得到的物体轮廓](records/experiment_8%28比较%20Prewitt、Sobel、LoG%20和%20Canny算子边缘检测效果%29/canny.png) | ![SIFT 关键点附近的梯度分布和描述子直方图](records/experiment_11实现详解sift_results/left01_20261209_101359_v1utpvli/07_descriptors/descriptor_example.png) |
| 从灰度图中提取轮廓和纹理边缘。 | 观察一个关键点周围的梯度如何形成 128 维描述子。 |

![同一张棋盘格照片的 SIFT 和 ORB 特征点对比](records/experiment_10%28检测出来的特征点1%29.png)

*实验 10 · SIFT 与 ORB 特征点对比。左图为 SIFT，右图为 ORB，绿色圆圈标出各自检测到的关键点。*

| 实验 11 · 高斯金字塔 | 实验 11 · 高斯差分（DoG）金字塔 |
| --- | --- |
| [![棋盘格照片在不同分辨率和模糊尺度下的高斯金字塔](records/experiment_11实现详解sift_gaussian_pyramid.png)](records/experiment_11实现详解sift_gaussian_pyramid.png) | [![相邻高斯层相减得到的 DoG 响应](records/experiment_11实现详解sift_dog_pyramid.png)](records/experiment_11实现详解sift_dog_pyramid.png) |
| 每行对应一种分辨率，同一行从左到右逐渐增加模糊程度。 | 同一分辨率下将相邻高斯层相减，再从差分响应中寻找局部极值作为候选关键点。 |

| 实验 15 · 双目视差 | 实验 16 · 棋盘格位姿 |
| --- | --- |
| ![双目立体匹配得到的彩色视差图](records/experiment16_最终版结果记录/03_disparity.png) | ![PnP 求解后投影到棋盘格图像上的三维坐标轴](records/experiment16_pnp位姿估计/pose_overlay.png) |
| 以颜色显示左右图像间的像素视差。 | 把估计的三维坐标轴投影回原图，直观检查位姿。 |

**实验 17 · 多视角重建**　可下载[稀疏点云](records/experiment17_三维重建结果/sparse_cloud.ply)、[稠密点云](records/experiment17_三维重建结果/dense_cloud.ply)和 [Poisson 网格](records/experiment17_三维重建结果/mesh_poisson.ply)，用支持 PLY 的工具查看。另有 [Meshroom 工程记录](records/experiment17_meshroom_workspace/)。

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

## 思路介绍与报告

[`思路介绍与报告/`](思路介绍与报告/) 收录了实验指导、扫描报告和相机标定参考资料。报告链接沿用文档中的实验编号，脚本索引见上面的实验路线。

| 资料 | 入口 |
| --- | --- |
| 实验指导 | [实验指导 PDF](思路介绍与报告/实验指导.pdf) |
| 扫描报告 | [实验一](思路介绍与报告/实验一_扫描版.pdf)、[实验二](思路介绍与报告/实验二%20_扫描版.pdf)、[实验三](思路介绍与报告/实验三_扫描版.pdf)、[实验四](思路介绍与报告/实验四_扫描版.pdf)、[实验五](思路介绍与报告/实验五_扫描版.pdf)、[实验六](思路介绍与报告/实验六_扫描版.pdf)、[实验七](思路介绍与报告/实验七_扫描版.pdf)、[实验八](思路介绍与报告/实验八_扫描版.pdf) |
| 标定理论 | [文献参考](思路介绍与报告/计算机视觉_实验三_标定理论文献参考.txt)与[焦距和主点说明图](思路介绍与报告/计算机视觉_实验三_标定理论问题%28fx＆fy的含义_principle的含义%29.png) |
| 标定论文 | [英文原文](思路介绍与报告/Flexible%20Camera%20Calibration%20By%20Viewing%20a%20Plane%20From%20Unknown%20Orientations.pdf)与[中文译文](思路介绍与报告/Camera_Calibiration_Translation.pdf) |

## 目录结构

编号脚本都在仓库根目录。`images/` 主要提供实验输入，也保留了部分早期输出。`records/` 按实验保存过程与结果，根目录的 `*_results/` 等路径则保留了部分脚本的运行输出。下方目录树列出全部实验脚本，以及各目录中有代表性的文件。

| 要找的内容 | 从这里开始 |
| --- | --- |
| 滤波、边缘检测和 SIFT 的示例图片 | [`images/`](images/)，可先用 `lena.jpg` |
| 双目标定要用的棋盘格照片 | [`images/双目标定/`](images/双目标定/)，左右图分开放置 |
| 用于双目重建或 PnP 的标定参数 | [`实验 14 的标定结果`](records/experiment14_opencv标定的参数_stereo_calibration.json) |
| 可用于实验 17 的多视角照片 | [`dinoRing/`](images/三维重建数据集/dinoRing/) 或 [`templeRing 样例`](records/experiment17_原始数据集/) |
| 已生成的点云、网格和重建中间文件 | [`COLMAP 结果`](records/experiment17_三维重建结果/) |
| 按课程章节阅读的讲义 | [`课程资料/`](课程资料/) |
| 实验报告、实验指导与标定资料 | [`思路介绍与报告/`](思路介绍与报告/) |

<details>
<summary>根目录与实验脚本</summary>

```text
.
├── README.md
├── .gitignore
├── .idea/                                       # PyCharm 项目配置
├── .vscode/                                     # VS Code 工作区配置
├── 1_basic(install＆helloworld).py
├── 2_grayscale＆color.py
├── 3_MSE(MeanSquaredError)＆SNR(SignalToNoiseRatio).py
├── 4_Image Smoothing Filtering.py
├── 5_Image Enhancement Based on Histogram Equalization.py
├── 6_3D-to-2D Point Projection.py
├── 7_camera_calibration.py
├── 7_camera_calibration(output_processed_images).py
├── 8_Image Edge Detection(Prewitt、Sobel、LoG、Canny).py
├── 9_harris_corner_detection(complete path).py
├── 10_image feature point detection(SIFT＆ORB detector).py
├── 11_In-Depth Understanding of the SIFT Operator.py
├── 11_sift_step_by_step.py
├── 12_stitch_two_images.py
├── 13_stitch_multiple_images.py
├── 14_stereo_camera_calibration.py
├── 15_stereo_reconstruction.py                  # 使用标定参数，或输入已校正的图像对
├── 15_lastest_stereo_reconstruction_uncalibrated.py
├── experient15_matlab_stereo_reconstruction.m   # 实验 15 的 MATLAB 实现
├── experient15_matlab_stereo_reconstruction.asv # MATLAB 自动保存文件
├── 16_pnp_pose_estimation.py
├── 16_lastest_pnp_pose_estimation_exp16 (1).py
├── 17_experiment17_multiview_reconstruction.py
├── images/
├── records/
├── harris_results/
├── pnp_results/
├── stereo_results/
├── stereo_result_ptrlkubi/
├── 课程资料/
├── 思路介绍与报告/
└── colmap-x64-windows-cuda/
```

</details>

<details>
<summary>示例图像、标定数据与多视角照片</summary>

```text
images/
├── lena.jpg                                     # 快速开始使用的图像
├── season.jpg                                   # 灰度与颜色通道实验输入
├── aloeL.jpg
├── aloeR.jpg                                     # 与 aloeL.jpg 配对的双目图像
├── sImages/                                      # 拼接样例
├── sImages.zip
├── calib/
│   ├── left/                                     # 左图与部分角点、SIFT 等实验输出
│   ├── right/                                    # 右图与部分投影结果
│   └── C.npz
├── 双目标定/
│   ├── left/
│   ├── right/
│   └── stereo_calibration_output/               # 角点图、校正预览和标定 JSON
├── 三维重建数据集/
│   ├── apple/
│   ├── cat_images/
│   ├── dataset_monstree-master/
│   │   ├── full/
│   │   ├── mini3/
│   │   └── mini6/
│   ├── dinoRing/
│   ├── 原始数据集/                              # templeRing 图像和附带参数
│   └── 三维重建结果/                            # COLMAP 模型、MVS 工作区和 PLY
├── opencv_output/                                # 灰度、RGB 和 HSV 通道图
├── season/                                       # 颜色通道分离结果
└── 输出/
    └── panorama.png                              # 拼接结果
```

运行实验 17 时，建议选择 `dinoRing/` 等单个数据集目录。脚本会递归读取图片，选择上一级目录会混入其他场景的照片和已有结果。

</details>

<details>
<summary>实验记录与运行输出</summary>

```text
records/
├── experiment_2_output(单通道图像)/
├── experiment_7(用opencv和py实现)/
├── experiment_7(Matlab做的)/
├── experiment_8(比较 Prewitt、Sobel、LoG 和 Canny算子边缘检测效果)/
├── experiment_11实现详解sift_results/           # 预处理、尺度空间到描述子的分步输出
├── experiment13合成图像.png
├── experiment14_利用openCV库双目标定/
│   └── run_yh8u5mf9/                             # 标定 JSON、角点图和校正预览
├── experiment14_opencv标定的参数_stereo_calibration.json
├── experiment14_matlab标定的参数.mat.mat
├── experiment15_dyd)self.ply
├── experiment15_teacher.ply
├── experiment16_pnp位姿估计/                     # 位姿叠加图和 JSON
├── experiment16_最终版结果记录/                 # 历史目录名，内容为双目重建结果
├── experiment17_原始数据集/                      # templeRing 样例
├── experiment17_meshroom_workspace/
│   ├── 11.mg
│   ├── 2222.mg
│   └── MeshroomCache/
└── experiment17_三维重建结果/
    ├── database.db                              # SfM 特征与匹配数据
    ├── sfm_models/                               # 增量重建生成的相机和点模型
    ├── sparse/                                   # 选出的稀疏模型
    ├── mvs/
    │   ├── images/                               # 去畸变图像
    │   ├── sparse/                               # 与去畸变图像对应的模型
    │   └── stereo/
    │       ├── depth_maps/
    │       └── normal_maps/
    ├── sparse_cloud.ply
    ├── dense_cloud.ply
    └── mesh_poisson.ply
```

`records/` 下还保存了各实验的独立截图和 SIFT 金字塔图表。以下目录是根目录中的运行结果样例。

| 路径 | 代表性文件 |
| --- | --- |
| [`harris_results/`](harris_results/) | 两张图像分别使用两档阈值得到的 4 张角点图。 |
| [`pnp_results/left13_left_d66hnmcc/`](pnp_results/left13_left_d66hnmcc/) | `pose_overlay.png` 展示投影的坐标轴，`pose_result.json` 保存位姿参数。 |
| [`stereo_results/20261216_153524_9g3el77z/`](stereo_results/20261216_153524_9g3el77z/) | 无标定重建示例。包括特征匹配、校正图、`03_disparity.png`、`disparity_pixels.npy` 和 `point_cloud.ply`。 |
| [`stereo_result_ptrlkubi/`](stereo_result_ptrlkubi/) | 包含 `rectification_check.png`、`disparity_color.png`、视差 `disparity_px.npy`、深度 `depth_z.npy` 和点云。 |

</details>

<details>
<summary>课程资料、报告、工具和本地文件</summary>

```text
课程资料/
├── 1_绪论.pdf
├── 2_图像滤波与几何变换.pdf
├── 3_图像边缘和特征点检测.pdf
├── 4_尺度不变的特征点检测.pdf
├── 5_图像配准.pdf
├── 6_多视几何与三维重构.pdf
├── images.zip
├── 完整程序开发的思考方法.mp4
├── 计算机视觉之三维重建篇(精简版)_课件/
└── 计算机视觉_北京理工大学/
    ├── LICENSE
    ├── README.md
    └── 计算机视觉之三维重建篇(精简版)_课件/

思路介绍与报告/
├── 实验一_扫描版.pdf                           # 另有实验二至八的扫描报告
├── 实验指导.pdf
├── Camera_Calibiration_Translation.pdf
├── Flexible Camera Calibration By Viewing a Plane From Unknown Orientations.pdf
├── 计算机视觉_实验三_标定理论文献参考.txt
└── 计算机视觉_实验三_标定理论问题(fx＆fy的含义_principle的含义).png

colmap-x64-windows-cuda/
├── COLMAP.bat
├── RUN_TESTS.bat
├── bin/
│   └── colmap.exe
└── plugins/
```

三维重建专题的两套目录包含相同的课件。`计算机视觉_北京理工大学/` 还附有原资料的许可和说明。

`14_/` 是当前本地工作区中的空目录，克隆后不会出现。`.gitignore` 排除了 `.venv/`、`colmap-x64-windows-cuda.zip` 和 `colmap-x64-windows-cuda/bin/onnxruntime_providers_cuda.dll`。

</details>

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

## 资料与许可

仓库根目录目前没有统一的许可证。课程资料、参考论文、示例图像和第三方工具各自适用其来源的许可或使用条件。`课程资料/计算机视觉_北京理工大学/` 中的 MIT 许可证属于该子目录所收录的资料。
