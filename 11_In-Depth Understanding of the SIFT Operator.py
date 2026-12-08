# -*- coding: utf-8 -*-
"""实验 11：深入理解 SIFT。按 PySIFT 的步骤独立实现并保存中间结果。

安装依赖：python -m pip install numpy scipy pillow matplotlib
运行方式：修改下方 IMAGE_PATHS 后运行本文件，也可以在命令行传入一张或多张图。
          python sift_exp11.py "D:\\images\\calib\\left\\left01.jpg"

阅读顺序：高斯金字塔 → DoG → 26 邻域极值 → 精定位与筛选 → 方向 → 描述子。
实验对照：
    1. 对照每组高斯图的相邻层，观察模糊增强后细小纹理如何消失。
    2. 对照六幅关键点图与统计表，看定位、对比度和边缘筛选各淘汰了多少点。
    3. 保持图像与其他参数不变，分别修改 --contrast 或 --edge，比较筛选结果。
    4. 同一位置和尺度可有多个稳定方向，因此最终方向数可能多于保留位置数。
    5. 这个实现使用 [0, 1] 浮点亮度和未量化描述子。插值、边界与数值细节
       也与 PySIFT 略有差异，逐点对比时关键点及向量数值可能不同。

参考：
    https://github.com/rmislam/PythonSIFT/blob/master/pysift.py
    https://blog.csdn.net/sakurakawa/article/details/120833167
    https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf
"""

import argparse
import csv
import math
from dataclasses import dataclass
from datetime import datetime
from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 直接保存图片，批量处理时无需弹出图形窗口。
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter


# 默认沿用实验 10 脚本的图片路径。若文件位置不同，请改成实际绝对路径。
# Windows 路径保留引号前的 r，避免反斜杠被当作转义符。
IMAGE_PATHS = [
    Path(r"D:\images\calib\left\left01.jpg"),
    Path(r"D:\images\harmadik2.jpg"),
]
OUTPUT_DIR = Path(__file__).resolve().parent / "sift_exp11_output"
ASSUMED_BLUR = 0.5    # 原图初始模糊的估计值，单位是原图像素。
BORDER = 5            # 在每组图像四周留出的极值搜索边界，单位是该组像素。
ORIENTATION_BINS = 36
PEAK_RATIO = 0.8      # 次方向峰至少达到最高峰的 80%，并且本身是局部峰。
GRID_WIDTH = 4
DESCRIPTOR_BINS = 8
DESCRIPTOR_SIZE = GRID_WIDTH * GRID_WIDTH * DESCRIPTOR_BINS


@dataclass(frozen=True)
class Point:
    # xy 和 sigma 先保存在当前 octave 的像素坐标中，便于直接访问相应的高斯图。
    # octave=0 对应 2 倍上采样图，因此坐标换算系数为 2**(octave-1)。
    x: float
    y: float
    octave: int
    layer: int
    scale_offset: float
    sigma: float
    dog_value: float  # 插值后的有符号 DoG 响应。强度排序时使用其绝对值。

    @property
    def pixel_scale(self):
        return 2.0 ** (self.octave - 1)


def gaussian_octaves(gray, sigma, intervals, max_octaves):
    """对应 PySIFT 的基图生成、高斯核生成和高斯金字塔构建。"""
    # 图像宽、高都扩大两倍，便于在细尺度上定位。原模糊量也换算成 2 倍。
    height, width = gray.shape
    expanded = Image.fromarray(gray).resize((2 * width, 2 * height), Image.Resampling.BILINEAR)
    base = np.asarray(expanded, dtype=np.float32)
    extra_blur = math.sqrt(max(0.0, sigma**2 - (2 * ASSUMED_BLUR)**2))
    if extra_blur > 0:
        base = gaussian_filter(base, extra_blur, mode="mirror")

    # 模糊连续叠加时方差相加。已有 sigma_old，要达到 sigma_new，
    # 应再卷积 sqrt(sigma_new² - sigma_old²) 的高斯核。
    # S=3 时一组有 S+3=6 张高斯图、S+2=5 张 DoG 图和 S=3 个可搜索层。
    local_scales = sigma * 2 ** (np.arange(intervals + 3) / intervals)
    extra_scales = np.sqrt(np.diff(local_scales**2))
    octave = 0
    while min(base.shape) > 2 * BORDER and (max_octaves is None or octave < max_octaves):
        gaussian = [base]
        for blur in extra_scales:
            gaussian.append(gaussian_filter(gaussian[-1], blur, mode="mirror"))

        # 对第 S 层隔点取样。该层 sigma 已翻倍，缩小后 sigma 恢复为下一组的起点。
        yield octave, local_scales, gaussian
        base = gaussian[intervals][::2, ::2].copy()
        octave += 1


def find_candidates(dog, contrast, intervals):
    """在 DoG 的中间层搜索 3×3×3 邻域内的离散极值。"""
    # 8 个同层邻点 + 上层 9 点 + 下层 9 点 = 26 个邻点。
    # 这里用最大值、最小值滤波一次完成同样的邻域比较。
    # 使用 PySIFT 的 >= / <= 判据，允许相等邻点。弱响应先过一道较宽松的门槛。
    maximum = [maximum_filter(layer, size=3) for layer in dog]
    minimum = [minimum_filter(layer, size=3) for layer in dog]
    preliminary = 0.5 * contrast / intervals
    for scale in range(1, len(dog) - 1):
        center = dog[scale]
        maxima = (center > preliminary) & (
            center >= np.maximum.reduce(maximum[scale - 1:scale + 2])
        )
        minima = (center < -preliminary) & (
            center <= np.minimum.reduce(minimum[scale - 1:scale + 2])
        )
        interior = (maxima | minima)[BORDER:-BORDER, BORDER:-BORDER]
        for y, x in np.argwhere(interior):
            yield scale, int(y) + BORDER, int(x) + BORDER


def derivatives(cube):
    """由 DoG 邻域的中心差分得到一阶梯度 g 和三维 Hessian H。"""
    # cube 的轴顺序是 [s, y, x]，求解结果统一为 (x, y, s)。
    value = cube[1, 1, 1]
    axes = ((0, 0, 1), (0, 1, 0), (1, 0, 0))

    def sample(offset):
        return cube[tuple(1 + offset)]

    gradient = np.empty(3)
    hessian = np.empty((3, 3))
    for row, axis in enumerate(axes):
        direction = np.asarray(axis)
        before, after = sample(-direction), sample(direction)
        gradient[row] = (after - before) / 2
        hessian[row, row] = after - 2 * value + before
        for col in range(row):
            other = np.asarray(axes[col])
            mixed = (sample(direction + other) - sample(direction - other)
                     - sample(-direction + other) + sample(-direction - other)) / 4
            hessian[row, col] = hessian[col, row] = mixed
    return gradient, hessian


def refine_candidate(dog, seed, octave, sigma, intervals):
    """对候选位置做二次曲面拟合，获得亚像素位置和亚层尺度。"""
    scale, y, x = seed
    height, width = dog[0].shape
    for _ in range(5):
        if not (1 <= scale <= intervals and BORDER <= y < height - BORDER
                and BORDER <= x < width - BORDER):
            return None

        cube = np.stack([layer[y - 1:y + 2, x - 1:x + 2]
                         for layer in dog[scale - 1:scale + 2]]).astype(np.float64)
        gradient, hessian = derivatives(cube)

        # D(delta) ≈ D(0) + gᵀdelta + 0.5 deltaᵀH delta
        # 极值处一阶导数为零，所以求解 H delta = -g。
        offset, _, rank, _ = np.linalg.lstsq(hessian, -gradient, rcond=None)
        if rank < 3 or not np.all(np.isfinite(offset)):
            return None
        if np.max(np.abs(offset)) < 0.5:
            refined_value = cube[1, 1, 1] + 0.5 * (gradient @ offset)
            dx, dy, ds = map(float, offset)
            point = Point(
                x + dx, y + dy, octave, scale, ds,
                sigma * 2 ** ((scale + ds) / intervals), float(refined_value),
            )
            return point, hessian[:2, :2]

        # 偏移量达到半个采样间隔时，移动到更近的整数位置重新拟合。
        dx, dy, ds = (int(math.copysign(math.floor(abs(delta) + 0.5), delta))
                      for delta in offset)
        x, y, scale = x + dx, y + dy, scale + ds
    return None


def passes_edge_filter(spatial_hessian, edge_ratio):
    # 只考察 x、y 平面中的曲率。稳定斑点在两个方向都弯曲明显，
    # 而细长边缘通常只在一个方向曲率很大。
    # 若允许的主曲率比上限为 r，则要求 det(Hxy)>0 且 tr²/det < (r+1)²/r。
    # --edge 越大越宽松，会保留更多接近边缘的响应。
    dxx, dxy = spatial_hessian[0]
    _, dyy = spatial_hessian[1]
    determinant = dxx * dyy - dxy**2
    return determinant > 0 and edge_ratio * (dxx + dyy)**2 < (edge_ratio + 1)**2 * determinant


def patch_gradients(image, point, radius):
    # 候选点从 DoG 找到，方向和描述子一律在对应层的高斯图上计算。
    # 以下采用图像坐标：x 向右、y 向下，因此 atan2 的正角方向在图上为顺时针。
    height, width = image.shape
    center_x, center_y = round(point.x), round(point.y)
    x = np.arange(max(1, center_x - radius), min(width - 1, center_x + radius + 1))
    y = np.arange(max(1, center_y - radius), min(height - 1, center_y + radius + 1))
    x, y = np.meshgrid(x, y)
    dx = image[y, x + 1] - image[y, x - 1]
    dy = image[y + 1, x] - image[y - 1, x]
    magnitude = np.hypot(dx, dy)
    angle = np.degrees(np.arctan2(dy, dx)) % 360
    return x - center_x, y - center_y, magnitude, angle


def assign_orientations(image, point):
    """用 36 档梯度直方图为关键点分配一个或多个方向。"""
    window_sigma = 1.5 * point.sigma
    dx, dy, magnitude, angle = patch_gradients(image, point, round(3 * window_sigma))
    # 越靠近关键点、梯度越强的像素，投票权重越大。首尾方向档环绕相接。
    weight = np.exp(-(dx**2 + dy**2) / (2 * window_sigma**2))
    step = 360 / ORIENTATION_BINS
    bins = np.rint(angle / step).astype(int) % ORIENTATION_BINS
    raw = np.bincount(bins.ravel(), weights=(magnitude * weight).ravel(),
                      minlength=ORIENTATION_BINS)
    smooth = (6 * raw + 4 * (np.roll(raw, 1) + np.roll(raw, -1))
              + np.roll(raw, 2) + np.roll(raw, -2)) / 16

    # 取最高局部峰及足够高的次峰，通过抛物线插值得到小于 10° 的方向分辨率。
    previous, following = np.roll(smooth, 1), np.roll(smooth, -1)
    peaks = np.flatnonzero((smooth > previous) & (smooth > following)
                           & (smooth >= PEAK_RATIO * smooth.max()))
    angles = []
    for peak in sorted(peaks, key=lambda index: smooth[index], reverse=True):
        left, center, right = previous[peak], smooth[peak], following[peak]
        delta = 0.5 * (left - right) / (left - 2 * center + right)
        angles.append(float(((peak + delta) * step) % 360))
    return angles, raw, smooth


def make_descriptor(image, point, orientation):
    """在旋转对齐的 4×4 网格上累计每格 8 个方向，生成 128 维向量。"""
    # 网格随关键点尺度放大或缩小，局部坐标和梯度角都相对关键点方向计算。
    cell_width = 3 * point.sigma
    radius = math.ceil(cell_width * math.sqrt(2) * (GRID_WIDTH + 1) / 2)
    dx, dy, magnitude, angle = patch_gradients(image, point, radius)
    theta = math.radians(orientation)
    cosine, sine = math.cos(theta), math.sin(theta)
    col = (cosine * dx + sine * dy) / cell_width
    row = (-sine * dx + cosine * dy) / cell_width
    spatial_sigma = GRID_WIDTH / 2
    weight = magnitude * np.exp(-(row**2 + col**2) / (2 * spatial_sigma**2))
    row += (GRID_WIDTH - 1) / 2
    col += (GRID_WIDTH - 1) / 2
    direction = ((angle - orientation) % 360) * (DESCRIPTOR_BINS / 360)
    valid = (row > -1) & (row < GRID_WIDTH) & (col > -1) & (col < GRID_WIDTH)
    coordinates = np.vstack((row[valid], col[valid], direction[valid]))
    lower = np.floor(coordinates).astype(int)
    fraction = coordinates - lower

    # 三线性投票：把一个像素的权重分给行、列、方向上最多 2×2×2 个邻档。
    # 空间维度各留一圈缓冲区，最后只取中央 4×4；方向维度首尾循环。
    histogram = np.zeros((GRID_WIDTH + 2, GRID_WIDTH + 2, DESCRIPTOR_BINS))
    for sy, sx, sa in product((0, 1), repeat=3):
        shift = np.array([[sy], [sx], [sa]])
        bins = lower + shift
        contribution = weight[valid] * np.prod(np.where(shift, fraction, 1 - fraction), axis=0)
        np.add.at(histogram, (bins[0] + 1, bins[1] + 1, bins[2] % DESCRIPTOR_BINS),
                  contribution)

    # L2 归一化减小整体亮度对比度变化的影响。把较大的分量截到 0.2 后
    # 再归一化，降低少数强梯度的支配作用。这里保存 float32 单位向量。
    vector = histogram[1:-1, 1:-1].reshape(DESCRIPTOR_SIZE)
    vector /= max(np.linalg.norm(vector), 1e-12)
    vector = np.minimum(vector, 0.2)
    vector /= max(np.linalg.norm(vector), 1e-12)
    return vector.astype(np.float32)


def save_figure(figure, path):
    figure.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(figure)


def plot_pyramids(output, octave, scales, gaussian, dog):
    # 高斯图统一用原亮度范围；DoG 使用以 0 为中心的对称色标。
    # 每个 octave 的 DoG 共用同一色标。蓝色为负，红色为正，近白为接近零。
    count = len(gaussian)
    fig, axes = plt.subplots(2, count, figsize=(2.45 * count, 5.3), layout="constrained")
    fig.suptitle(f"Octave {octave} | {gaussian[0].shape[1]} x {gaussian[0].shape[0]} px")
    limit = max(1e-6, max(float(np.max(np.abs(layer))) for layer in dog))
    for axis in axes.ravel():
        axis.set_axis_off()
    for index, layer in enumerate(gaussian):
        axes[0, index].imshow(layer, cmap="gray", vmin=0, vmax=1)
        axes[0, index].set_title(f"G{index} | sigma={scales[index]:.2f} px")
    for index, layer in enumerate(dog):
        mapped = axes[1, index].imshow(layer, cmap="RdBu_r", vmin=-limit, vmax=limit)
        axes[1, index].set_title(f"D{index} = G{index + 1} - G{index}")
    fig.colorbar(mapped, ax=list(axes[1, :]), location="bottom", shrink=0.45)
    save_figure(fig, output / f"01_octave_{octave:02d}_gaussian_dog.png")


def plot_detection(output, rgb, candidates, localized, contrast, retained, oriented):
    fig, axes = plt.subplots(2, 3, figsize=(14, 9), layout="constrained")
    stages = (
        ("Input", []), ("DoG candidates", candidates), ("Subpixel localized", localized),
        ("Passed contrast", contrast), ("Passed edge filter + dedup", retained),
        ("Orientation assignments", [point for point, _ in oriented]),
    )
    for axis, (title, points) in zip(axes.ravel(), stages):
        axis.imshow(rgb)
        if points:
            x, y = np.asarray([(p.x * p.pixel_scale, p.y * p.pixel_scale)
                               for p in points]).T
            axis.scatter(x, y, s=3, c="#2dff81", alpha=0.7, linewidths=0)
        axis.set_title(f"{title} ({len(points)})" if title != "Input" else title)
        axis.set_axis_off()

    # 所有方向记录都画出点位，只为响应最强的前 150 项画箭头，避免重叠遮挡。
    # 箭头长度与尺度成正比，角度和尺度的精确数值可从 keypoints.csv 读取。
    arrows = sorted(oriented, key=lambda item: abs(item[0].dog_value), reverse=True)[:150]
    if arrows:
        x, y, u, v = [], [], [], []
        for point, angle in arrows:
            theta = math.radians(angle)
            length = 2 * point.sigma * point.pixel_scale
            x.append(point.x * point.pixel_scale)
            y.append(point.y * point.pixel_scale)
            u.append(length * math.cos(theta))
            v.append(length * math.sin(theta))
        axes[1, 2].quiver(x, y, u, v, angles="xy", scale_units="xy", scale=1,
                          color="#ffb020", width=0.003)
    save_figure(fig, output / "02_keypoint_stages.png")


def plot_example(output, rgb, point, chosen_angle, raw, smooth, angles, descriptor):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    x, y = point.x * point.pixel_scale, point.y * point.pixel_scale
    length = 3 * point.sigma * point.pixel_scale
    theta = math.radians(chosen_angle)
    axes[0, 0].imshow(rgb)
    axes[0, 0].quiver(x, y, length * math.cos(theta), length * math.sin(theta),
                      angles="xy", scale_units="xy", scale=1, color="#ffb020", width=0.012)
    margin = max(12, 4 * length)
    axes[0, 0].set_xlim(max(-0.5, x - margin), min(rgb.shape[1] - 0.5, x + margin))
    axes[0, 0].set_ylim(min(rgb.shape[0] - 0.5, y + margin), max(-0.5, y - margin))
    axes[0, 0].set_title(f"Example at ({x:.2f}, {y:.2f}) | angle={chosen_angle:.1f} deg")

    centers = np.arange(ORIENTATION_BINS) * 360 / ORIENTATION_BINS
    axes[0, 1].bar(centers, raw, width=8, alpha=0.55, label="Raw")
    axes[0, 1].plot(np.r_[centers, 360], np.r_[smooth, smooth[0]], label="Smoothed")
    for index, direction in enumerate(angles):
        axes[0, 1].axvline(direction, color="#ad2d26", linestyle="--",
                           label="Accepted peaks" if index == 0 else None)
    axes[0, 1].set(xlim=(-5, 365), xlabel="Clockwise angle (deg)", title="Orientation histogram")
    axes[0, 1].legend()

    matrix = axes[1, 0].imshow(descriptor.reshape(16, 8), aspect="auto", cmap="viridis")
    axes[1, 0].set(xlabel="Direction bin", ylabel="Spatial cell (row-major)",
                   title="4 x 4 cells | 8 bins per cell")
    fig.colorbar(matrix, ax=axes[1, 0])
    axes[1, 1].bar(np.arange(DESCRIPTOR_SIZE), descriptor, width=1)
    axes[1, 1].set(xlabel="Vector index", title="128-dimensional descriptor")
    save_figure(fig, output / "03_orientation_descriptor_example.png")


def load_image(path):
    with Image.open(path) as image:
        # Pillow 直接接收 Path，可读取含中文或空格的绝对路径。
        # 按 EXIF 旋转后同步生成 RGB 图和灰度图，确保关键点坐标与输出图一致。
        upright = ImageOps.exif_transpose(image)
        rgb = np.asarray(upright.convert("RGB"))
        gray = np.asarray(upright.convert("L"), dtype=np.float32) / 255
    return rgb, gray


def run_experiment(path, output, args):
    rgb, gray = load_image(path)
    if 2 * min(gray.shape) <= 2 * BORDER:
        raise ValueError("图片太小，放大后仍无法在搜索边界内检测极值。")
    output.mkdir(parents=True)

    all_candidates, all_localized, all_contrast, all_retained = [], [], [], []
    oriented, descriptors, statistics = [], [], []
    example = None

    for octave, scales, gaussian in gaussian_octaves(gray, args.sigma, args.intervals, args.octaves):
        # 保留带正负号的浮点差值。DoG 近似尺度归一化 LoG，可突出特定大小的斑点。
        dog = [blurrier - previous for previous, blurrier in zip(gaussian, gaussian[1:])]
        plot_pyramids(output, octave, scales, gaussian, dog)

        seeds = list(find_candidates(dog, args.contrast, args.intervals))
        localized, contrast_passed, edge_passed = [], [], []
        for layer, y, x in seeds:
            all_candidates.append(Point(x, y, octave, layer, 0.0, scales[layer],
                                        float(dog[layer][y, x])))
            result = refine_candidate(dog, (layer, y, x), octave, args.sigma, args.intervals)
            if result is None:
                continue
            point, spatial_hessian = result
            localized.append(point)

            # 与初筛不同，此处使用插值后的响应。提高 --contrast 会更严格地排除弱点。
            if abs(point.dog_value) * args.intervals < args.contrast:
                continue
            contrast_passed.append(point)
            if passes_edge_filter(spatial_hessian, args.edge):
                edge_passed.append(point)

        # 不同离散候选可能收敛到同一个极值。同组内先合并完全重合的精定位点，
        # 然后为保留点分配方向，避免重复计算；同一点的多个有效方向仍各自保留。
        retained = list(dict.fromkeys(edge_passed))
        all_localized.extend(localized)
        all_contrast.extend(contrast_passed)
        all_retained.extend(retained)

        before = len(oriented)
        points_with_angle = 0
        for point in retained:
            image = gaussian[point.layer]
            angles, raw, smooth = assign_orientations(image, point)
            points_with_angle += bool(angles)
            for angle in angles:
                descriptor = make_descriptor(image, point, angle)
                oriented.append((point, angle))
                descriptors.append(descriptor)
                if example is None or abs(point.dog_value) > abs(example[0].dog_value):
                    example = (point, angle, raw, smooth, angles, descriptor)

        statistics.append((octave, gaussian[0].shape[1], gaussian[0].shape[0],
                           len(seeds), len(localized), len(contrast_passed), len(edge_passed),
                           len(retained), points_with_angle, len(oriented) - before))

    # 坐标统一换回输入图像尺度，便于对照实验 10 的关键点叠加图。
    plot_detection(output, rgb, all_candidates, all_localized, all_contrast, all_retained, oriented)
    if example is not None:
        plot_example(output, rgb, *example)

    # 描述子矩阵第 i 行对应 CSV 中 index=i 的记录，索引从 0 开始。
    # 没有特征点时仍保存 (0, 128) 矩阵和带表头的 CSV，便于后续读取。
    matrix = np.asarray(descriptors, dtype=np.float32).reshape(-1, DESCRIPTOR_SIZE)
    np.save(output / "descriptors.npy", matrix)
    with (output / "keypoints.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("index", "x_px", "y_px", "sigma_px", "angle_clockwise_deg",
                         "octave_index", "dog_layer", "layer_offset", "dog_response"))
        for index, (point, angle) in enumerate(oriented):
            factor = point.pixel_scale
            writer.writerow((index, point.x * factor, point.y * factor, point.sigma * factor,
                             angle, point.octave, point.layer, point.scale_offset, point.dog_value))

    with (output / "stage_counts.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("octave_index", "width", "height", "dog_candidates", "localized",
                         "passed_contrast", "passed_edge", "after_dedup",
                         "points_with_orientation", "orientation_assignments"))
        writer.writerows(statistics)

    print(f"图片：{path.name} | DoG 候选 {len(all_candidates)} → 定位 {len(all_localized)}"
          f" → 对比度通过 {len(all_contrast)} → 边缘筛选及去重后 {len(all_retained)}"
          f" → 方向与描述子 {len(oriented)}")
    if example is None:
        print("此图未得到可分配方向的关键点，示例图为空缺，其余结果照常保存。")
    print(f"结果目录：{output}")


def main():
    parser = argparse.ArgumentParser(description="实验 11：逐步观察 SIFT 特征提取")
    parser.add_argument("images", nargs="*", type=Path, help="一张或多张输入图像的路径")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR, help="结果根目录")
    parser.add_argument("--sigma", type=float, default=1.6, help="高斯基图的尺度")
    parser.add_argument("--intervals", type=int, default=3, help="每组的尺度采样间隔数 S")
    parser.add_argument("--octaves", type=int, help="最多处理的 octave 数，默认按尺寸自动决定")
    parser.add_argument("--contrast", type=float, default=0.04, help="对比度阈值，越大越严格")
    parser.add_argument("--edge", type=float, default=10.0, help="主曲率比上限，越大越宽松")
    args = parser.parse_args()
    if not math.isfinite(args.sigma) or args.sigma < 2 * ASSUMED_BLUR:
        parser.error(f"--sigma 必须是有限数且不小于 {2 * ASSUMED_BLUR}")
    if args.intervals < 1 or (args.octaves is not None and args.octaves < 1):
        parser.error("--intervals 和 --octaves 必须为正整数")
    if not math.isfinite(args.contrast) or args.contrast <= 0:
        parser.error("--contrast 必须是有限正数")
    if not math.isfinite(args.edge) or args.edge <= 1:
        parser.error("--edge 必须是大于 1 的有限数")

    paths = args.images or IMAGE_PATHS
    run_root = args.output.expanduser().resolve() / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    successes = 0
    for index, path in enumerate(paths, start=1):
        path = path.expanduser()
        try:
            run_experiment(path, run_root / f"{index:02d}_{path.stem}", args)
        except (OSError, ValueError) as error:
            print(f"处理失败：{path}。{error}")
        else:
            successes += 1
    return 0 if successes == len(paths) else 1


if __name__ == "__main__":
    raise SystemExit(main())
