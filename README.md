# 计算机视觉

感谢哈工大曲老师在课程中的指导。仓库整理了 17 个传统计算机视觉实验和一个综合仿真实验，内容从图像处理、特征检测逐步扩展到图像拼接、相机标定、PnP 位姿估计和三维重建。

实验代码以 Python 和 OpenCV 为主，双目重建另有 MATLAB 实现，多视角重建使用 COLMAP / PyCOLMAP。报告和过程记录集中在 `思路介绍与报告/`、`课程资料/` 与 `records/`。

# 实验目录

## 部分实验结果展示

1. **实验 2：灰度和彩色图像**

   ![实验 2 拖动图像时的显示效果记录](records/experiment_2(拖动过程中出现明显卡顿_是因为这图是实时渲染的吗).png)

2. **实验 4：图像平滑滤波**

   ![实验 4 放大后的纹理记录](records/experiment_4(放大后的纹理).png)

3. **实验 11：深入理解 SIFT 算子**

   ![SIFT 的 DoG 金字塔](records/experiment_11实现详解sift_dog_pyramid.png)

4. **双目重建：视差结果**

   ![双目重建生成的视差图](records/experiment16_最终版结果记录/03_disparity.png)

5. **综合实验报告**

   ![综合实验报告记录图片](records/final_experiment/综合报告记录/NX记录转移/84b753bd75ae43f5f8b00af1100e647b.jpg)

## 实验与代码入口

| 编号 | 实验标题 | 主要入口文件 |
| --- | --- | --- |
| 1 | 视觉的 hello, world! | `1_basic(install＆helloworld).py` |
| 2 | 灰度和彩色图像 | `2_grayscale＆color.py` |
| 3 | 图像均方误差和信噪比 | `3_MSE(MeanSquaredError)＆SNR(SignalToNoiseRatio).py` |
| 4 | 图像平滑滤波 | `4_Image Smoothing Filtering.py` |
| 5 | 基于直方图均衡化的图像增强 | `5_Image Enhancement Based on Histogram Equalization.py` |
| 6 | 3D 点到 2D 投影（选做） | `6_3D-to-2D Point Projection.py` |
| 7 | 图像标定综合实验 | `7_camera_calibration.py`；`7_camera_calibration(output_processed_images).py` |
| 8 | 图像边缘检测实验 | `8_Image Edge Detection(Prewitt、Sobel、LoG、Canny).py` |
| 9 | Harris 角点检测实验 | `9_harris_corner_detection(complete path).py` |
| 10 | 图像特征点检测实验 | `10_image feature point detection(SIFT＆ORB detector).py` |
| 11 | 深入理解 SIFT 算子实验 | `11_In-Depth Understanding of the SIFT Operator.py`；`11_sift_step_by_step.py` |
| 12 | 二图拼接实验 | `12_stitch_two_images.py` |
| 13 | 多图拼接实验 | `13_stitch_multiple_images.py` |
| 14 | 双目相机标定 | `14_stereo_camera_calibration.py` |
| 15 | 立体三维重构 | `15_stereo_reconstruction.py`；`15_lastest_stereo_reconstruction_uncalibrated.py`；`experient15_matlab_stereo_reconstruction.m` |
| 16 | PnP 相对位姿估计 | `16_pnp_pose_estimation.py`；`16_lastest_pnp_pose_estimation_exp16 (1).py` |
| 17 | 多图三维重构 | `17_experiment17_multiview_reconstruction.py` |
| 综合实验 | 基于 OpenCV 实现三维重构 | `records/final_experiment/` 中的综合报告、图像和重建记录 |

## 仓库结构

```text
.
├── README.md
├── .gitignore
├── .gitattributes
├── .idea/                                      # PyCharm 项目配置
├── .vscode/                                    # VS Code 工作区配置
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
├── 15_stereo_reconstruction.py
├── 15_lastest_stereo_reconstruction_uncalibrated.py
├── experient15_matlab_stereo_reconstruction.m
├── experient15_matlab_stereo_reconstruction.asv
├── 16_pnp_pose_estimation.py
├── 16_lastest_pnp_pose_estimation_exp16 (1).py
├── 17_experiment17_multiview_reconstruction.py
├── harris_results/                             # Harris 角点检测结果
├── images/
│   ├── calib/                                  # 标定实验输入与结果
│   ├── opencv_output/                          # OpenCV 图像处理输出
│   ├── season/                                 # 颜色通道实验素材
│   ├── sImages/                                # 图像拼接素材
│   ├── 三维重建数据集/
│   │   ├── apple/
│   │   ├── cat_images/
│   │   ├── dataset_monstree-master/
│   │   ├── dinoRing/
│   │   ├── 原始数据集/
│   │   └── 三维重建结果/
│   ├── 双目标定/
│   │   ├── left/
│   │   ├── right/
│   │   └── stereo_calibration_output/
│   └── 输出/panorama.png
├── records/
│   ├── experiment_2(拖动过程中出现明显卡顿_是因为这图是实时渲染的吗).png
│   ├── experiment_4(放大后的纹理).png
│   ├── experiment_11实现详解sift_dog_pyramid.png
│   ├── experiment13合成图像.png
│   ├── experiment16_pnp.png
│   ├── experiment14_opencv标定的参数_stereo_calibration.json
│   ├── experiment14_matlab标定的参数.mat.mat
│   ├── experiment15_teacher.ply
│   ├── experiment15_dyd)self.ply
│   ├── experiment16_最终版结果记录/
│   │   ├── 01_feature_matches.png
│   │   ├── 02_rectified_pair.png
│   │   ├── 03_disparity.png
│   │   ├── disparity_pixels.npy
│   │   └── point_cloud.ply
│   ├── experiment17_三维重建结果/
│   │   ├── database.db
│   │   ├── sfm_models/
│   │   ├── sparse/
│   │   ├── mvs/
│   │   ├── sparse_cloud.ply
│   │   ├── dense_cloud.ply
│   │   └── mesh_poisson.ply
│   ├── experiment_2_output(单通道图像)/         # 灰度、RGB 与 HSV 通道结果
│   ├── experiment_7(Matlab做的)/                # MATLAB 标定结果
│   ├── experiment_7(用opencv和py实现)/          # OpenCV 标定结果
│   ├── experiment_8(比较 Prewitt、Sobel、LoG 和 Canny算子边缘检测效果)/
│   ├── experiment_11实现详解sift_results/       # SIFT 分阶段输出
│   ├── experiment14_利用openCV库双目标定/       # 双目标定运行记录
│   ├── experiment16_pnp位姿估计/                # pose_overlay.png 与 pose_result.json
│   └── final_experiment/
│       ├── room_GewuBuilding/
│       └── 综合报告记录/
│           ├── exp17_20261229_134000_6p93ke9j/   # 综合实验运行结果
│           ├── NX记录转移/                       # 报告记录图片
│           └── 实验17_房间环绕多视图重建记录.md
├── 思路介绍与报告/
│   ├── 实验指导.pdf
│   ├── 实验一_扫描版.pdf 至 实验八_扫描版.pdf
│   ├── Camera_Calibiration_Translation.pdf
│   └── Flexible Camera Calibration By Viewing a Plane From Unknown Orientations.pdf
├── 课程资料/
│   ├── 1_绪论.pdf 至 6_多视几何与三维重构.pdf
│   ├── images.zip
│   ├── 完整程序开发的思考方法.mp4
│   ├── 计算机视觉_北京理工大学/
│   └── 计算机视觉之三维重建篇(精简版)_课件/
├── colmap-x64-windows-cuda/
└── colmap-x64-windows-cuda.zip
```

## 报告与数据位置

- 实验指导、实验一至实验八扫描报告和相机标定参考资料位于 `思路介绍与报告/`。
- 课程讲义、三维重建课件、示例压缩包和课程视频位于 `课程资料/`。
- 双目标定图像位于 `images/双目标定/left/` 和 `images/双目标定/right/`。
- 双目重建的视差、视差数组和点云位于 `records/experiment16_最终版结果记录/`。
- 实验 17 的 COLMAP 模型、稀疏/稠密点云和 Poisson 网格位于 `records/experiment17_三维重建结果/`。
- 综合实验报告和房间多视图重建记录位于 `records/final_experiment/综合报告记录/`。
