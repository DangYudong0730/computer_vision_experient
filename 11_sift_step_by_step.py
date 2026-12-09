#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验 11：逐步观察 SIFT（单张图像，Python 3.10+）。

安装：python -m pip install numpy scipy pillow matplotlib
运行：python sift_step_by_step.py
      python sift_step_by_step.py "D:\\实验10\\image.jpg"
      python sift_step_by_step.py --help

参考：Lowe, Distinctive Image Features from Scale-Invariant Keypoints (2004)。
https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf
步骤与参数参考 rmislam/PythonSIFT 及其实验讲解，核心流程在本文件中实现。
https://github.com/rmislam/PythonSIFT
https://blog.csdn.net/sakurakawa/article/details/120833167

约定：图像的 x 向右、y 向下，角度从右方开始顺时针增加。
首组为 octave -1，其像素间距为原图的 0.5 倍。层号从 0 开始。
图内标注为英文，便于在未安装中文绘图字体的环境中运行。
"""

import argparse
import csv
import math
import os
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

# 先输出 PNG，再由用户决定是否用系统看图软件打开。无需 GUI 绘图后端。
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Circle


@dataclass(frozen=True)
class Keypoint:
    group: int          # Python 列表中的组下标，0 对应 octave -1
    layer: int          # 用于梯度采样的整数高斯层号
    x: float            # 当前组内的亚像素坐标
    y: float
    layer_offset: float
    sigma: float        # 当前组像素单位下的亚尺度 σ
    response: float     # 插值后的有符号 DoG 响应

    @property
    def pixel_size(self):
        return 2.0 ** (self.group - 1)

    @property
    def original_xy(self):
        return self.x * self.pixel_size, self.y * self.pixel_size

    @property
    def original_sigma(self):
        return self.sigma * self.pixel_size


@dataclass(frozen=True)
class OrientedKeypoint:
    point_id: int       # 对应第 05 步 CSV 的 point_id，允许一个点有多个方向
    angle: float
    peak: float         # 平滑方向直方图的插值峰值


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def save_figure(fig, path):
    fig.savefig(path, dpi=145, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def open_path(path):
    """用系统默认应用打开 PNG 或结果文件夹。"""
    if sys.platform == "win32":
        os.startfile(str(path))
    else:
        command = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.run([command, str(path)], check=True)


def checkpoint(folder, preview, message, auto):
    """每步全部写盘后才提示。仅收到回车才进入下一步。"""
    print(f"  {message}")
    print(f"  已保存到 {folder}")
    print(f"  预览图 {preview.name}")
    if auto:
        return True
    while True:
        try:
            choice = input("  回车继续 / v 打开预览 / o 打开目录 / q 结束 > ").strip().lower()
        except EOFError:
            print("  输入已关闭，当前结果已保存。")
            return False
        if choice == "":
            return True
        if choice == "q":
            return False
        if choice in {"v", "o"}:
            try:
                open_path(preview if choice == "v" else folder)
            except (OSError, subprocess.CalledProcessError):
                print("  无法调用系统查看器，可手动打开上方路径。")
        else:
            print("  请输入 v、o、q，或直接按回车。")


def make_base(gray, sigma):
    # 01. 灰度已归一化到 [0, 1]。两轴各放大两倍，采用双线性插值。
    # 显式规定放大图的 (x,y) 对应原图 (x/2,y/2)，后续坐标可直接按比例还原。
    h, w = gray.shape
    doubled = ndimage.affine_transform(
        gray, matrix=(0.5, 0.5), output_shape=(2 * h, 2 * w), order=1, mode="nearest"
    )

    # 采用 PySIFT 常见的原图初始模糊 σ=0.5 假设。放大后在新像素单位下约为 1.0。
    # 串联高斯的方差相加，故只补 sqrt(sigma²-1²) 的模糊。
    extra_sigma = math.sqrt(sigma**2 - 1.0)
    base = ndimage.gaussian_filter(doubled, extra_sigma, mode="mirror")
    return doubled, base, extra_sigma


def build_gaussian_pyramid(base, sigma, intervals, border, octave_limit):
    # 02. 每组采样 s+3 张高斯图，相邻目标尺度比 k=2^(1/s)。
    # 多出的层让 DoG 有“上一层/下一层”可供极值比较。
    local_sigmas = sigma * 2.0 ** (np.arange(intervals + 3) / intervals)
    increments = np.sqrt(np.diff(local_sigmas**2))
    pyramid = []
    while len(pyramid) < octave_limit and min(base.shape) > 2 * border:
        images = [base]
        for extra_sigma in increments:
            images.append(ndimage.gaussian_filter(images[-1], extra_sigma, mode="mirror"))
        pyramid.append(np.stack(images))

        # 第 s 层的模糊恰为 2σ。隔点取样后像素间距翻倍，换算到新组后回到 σ。
        base = images[intervals][::2, ::2].copy()
    return pyramid, local_sigmas


def build_dog_pyramid(gaussian):
    # 03. 相邻高斯层作差 D_i=L_(i+1)-L_i。有符号 DoG 近似尺度归一化 LoG。
    # 保留浮点负值，避免 uint8 减法环绕或截断。
    return [np.diff(layers, axis=0) for layers in gaussian]


def find_candidates(dog, border, prelim_threshold):
    # 04. 一个像素与同层 8 个、相邻两层各 9 个像素比较。
    # 先剔除边界与极弱响应。严格大于或小于全部 26 邻点，舍弃平坦平台。
    neighborhood = np.ones((3, 3, 3), dtype=bool)
    neighborhood[1, 1, 1] = False
    candidates = []
    for layers in dog:
        region = np.s_[1:-1, border:-border, border:-border]
        values = layers[region]
        higher = ndimage.maximum_filter(layers, footprint=neighborhood)[region]
        lower = ndimage.minimum_filter(layers, footprint=neighborhood)[region]
        extrema = (values > higher) | (values < lower)
        enough_contrast = np.abs(values) >= prelim_threshold
        # 每行 [layer, y, x]。裁边后将数组下标平移回当前组的原坐标。
        points = np.argwhere(extrema & enough_contrast)
        points += (1, border, border)
        candidates.append(points)
    return candidates


def quadratic_terms(dog, layer, y, x):
    """在 3×3×3 邻域用中心差分近似 Taylor 展开的梯度和 Hessian。"""
    patch = dog[layer - 1:layer + 2, y - 1:y + 2, x - 1:x + 2].astype(np.float64)
    center = patch[1, 1, 1]
    dx = (patch[1, 1, 2] - patch[1, 1, 0]) / 2
    dy = (patch[1, 2, 1] - patch[1, 0, 1]) / 2
    ds = (patch[2, 1, 1] - patch[0, 1, 1]) / 2
    dxx = patch[1, 1, 2] + patch[1, 1, 0] - 2 * center
    dyy = patch[1, 2, 1] + patch[1, 0, 1] - 2 * center
    dss = patch[2, 1, 1] + patch[0, 1, 1] - 2 * center
    dxy = (patch[1, 2, 2] - patch[1, 2, 0] - patch[1, 0, 2] + patch[1, 0, 0]) / 4
    dxs = (patch[2, 1, 2] - patch[2, 1, 0] - patch[0, 1, 2] + patch[0, 1, 0]) / 4
    dys = (patch[2, 2, 1] - patch[2, 0, 1] - patch[0, 2, 1] + patch[0, 0, 1]) / 4
    gradient = np.array([dx, dy, ds])
    hessian = np.array([[dxx, dxy, dxs], [dxy, dyy, dys], [dxs, dys, dss]])
    return center, gradient, hessian


def refine_one(dog, group, seed, sigma, intervals, border, contrast, edge_ratio):
    # 05a. 二阶 Taylor 极值偏移满足 H*offset=-gradient。
    # 若任一维偏移达到半个采样间隔，就移动离散中心，再拟合一次。
    layer, y, x = map(int, seed)
    _, h, w = dog.shape
    for _ in range(5):
        center, gradient, hessian = quadratic_terms(dog, layer, y, x)
        try:
            offset = np.linalg.solve(hessian, -gradient)
        except np.linalg.LinAlgError:
            return "singular_hessian", None, None
        if not np.isfinite(offset).all():
            return "singular_hessian", None, None
        if np.max(np.abs(offset)) < 0.5:
            break
        shift = np.copysign(np.floor(np.abs(offset) + 0.5), offset)
        new_x, new_y, new_layer = np.array([x, y, layer]) + shift
        if not (border <= new_x < w - border and border <= new_y < h - border
                and 1 <= new_layer <= intervals):
            return "outside", None, None
        x, y, layer = int(new_x), int(new_y), int(new_layer)
    else:
        return "no_convergence", None, None

    # 05b. 先检查插值响应，再检查空间 Hessian 的主曲率比。
    # Tr²/Det >= (r+1)²/r 或 Det<=0 时删除边缘型响应。
    response = float(center + 0.5 * (gradient @ offset))
    if abs(response) < contrast / intervals:
        return "low_contrast", None, None
    dxx, dyy, dxy = hessian[0, 0], hessian[1, 1], hessian[0, 1]
    determinant = dxx * dyy - dxy**2
    if determinant <= 0 or (dxx + dyy)**2 >= determinant * (edge_ratio + 1)**2 / edge_ratio:
        return "edge_response", None, None

    dx, dy, ds = offset
    local_sigma = sigma * 2.0 ** ((layer + ds) / intervals)
    keypoint = Keypoint(group, layer, float(x + dx), float(y + dy),
                        float(ds), float(local_sigma), response)
    return "kept", keypoint, (group, layer, y, x)


def refine_candidates(dog, candidates, args, border):
    # 05c. 多个候选可能迭代到同一离散位置。保留绝对响应最大的点并记录重复项。
    decisions = []
    best_by_position = {}
    for group, seeds in enumerate(candidates):
        for seed in seeds:
            status, keypoint, position = refine_one(
                dog[group], group, seed, args.sigma, args.intervals,
                border, args.contrast, args.edge_ratio
            )
            layer, y, x = map(int, seed)
            index = len(decisions)
            decisions.append([group - 1, layer, x, y, status])
            if keypoint is None:
                continue
            previous = best_by_position.get(position)
            if previous is None:
                best_by_position[position] = (keypoint, index)
            elif abs(keypoint.response) > abs(previous[0].response):
                decisions[previous[1]][-1] = "duplicate"
                best_by_position[position] = (keypoint, index)
            else:
                decisions[index][-1] = "duplicate"

    points = sorted(
        (point for point, _ in best_by_position.values()),
        key=lambda point: -abs(point.response)
    )
    return points, decisions


def sample_gradients(image, point, radius):
    """取关键点周围的局部梯度。窗口截到图内，边上留 1 像素给中心差分。"""
    h, w = image.shape
    center_x, center_y = round(point.x), round(point.y)
    y, x = np.mgrid[
        max(1, center_y - radius):min(h - 1, center_y + radius + 1),
        max(1, center_x - radius):min(w - 1, center_x + radius + 1),
    ]
    dx = image[y, x + 1] - image[y, x - 1]
    dy = image[y + 1, x] - image[y - 1, x]
    magnitude = np.hypot(dx, dy)
    angle = np.degrees(np.arctan2(dy, dx)) % 360
    return x - point.x, y - point.y, magnitude, angle


def orientation_histogram(image, point):
    # 06a. 在对应高斯层取梯度，用 σ_w=1.5σ 的高斯窗提高邻近像素权重。
    # 36 个角度箱每箱 10°。用循环卷积平滑，0° 和 360° 处相接。
    window_sigma = 1.5 * point.sigma
    radius = round(3 * window_sigma)
    x_offset, y_offset, magnitude, angle = sample_gradients(image, point, radius)
    weight = np.exp(-(x_offset**2 + y_offset**2) / (2 * window_sigma**2))
    angle_bin = np.floor(angle / 10 + 0.5).astype(int) % 36
    raw = np.bincount(angle_bin.ravel(), weights=(magnitude * weight).ravel(), minlength=36)
    smooth = (6 * raw + 4 * (np.roll(raw, 1) + np.roll(raw, -1))
              + np.roll(raw, 2) + np.roll(raw, -2)) / 16
    return raw, smooth, radius


def assign_orientations(points, gaussian):
    # 06b. 取平滑直方图的最大峰及达到最大值 80% 的局部峰。
    # 峰顶用左右相邻箱做抛物线插值。同一位置可对应多个角度和描述子。
    directions = []
    histograms = []
    for point_id, point in enumerate(points):
        image = gaussian[point.group][point.layer]
        raw, smooth, radius = orientation_histogram(image, point)
        histograms.append((raw, smooth, radius))
        dominant = int(np.argmax(smooth))
        if smooth[dominant] <= 0:
            continue
        left, right = np.roll(smooth, 1), np.roll(smooth, -1)
        peaks = (smooth > left) & (smooth > right) & (smooth >= 0.8 * smooth[dominant])
        # 若最高峰恰好落成平顶，仍选一个确定的主方向。
        peaks[dominant] = True
        for index in sorted(np.flatnonzero(peaks), key=lambda index: -smooth[index]):
            center = smooth[index]
            curvature = left[index] - 2 * center + right[index]
            offset = 0.5 * (left[index] - right[index]) / curvature if curvature < 0 else 0.0
            angle = float(((index + offset) * 10) % 360)
            peak = float(center - 0.25 * (left[index] - right[index]) * offset)
            directions.append(OrientedKeypoint(point_id, angle, peak))
    return directions, histograms


def describe_one(image, point, direction):
    # 07a. 在方向对齐的坐标系中布置 4×4 个子区，每个子区宽 3σ。
    # 梯度方向也减去关键点方向，使描述子随局部图案一起旋转。
    cells, bins = 4, 8
    cell_width = 3 * point.sigma
    radius = math.ceil(math.sqrt(2) * cell_width * (cells + 1) / 2)
    x, y, magnitude, angle = sample_gradients(image, point, radius)
    theta = math.radians(direction.angle)
    cosine, sine = math.cos(theta), math.sin(theta)
    col_rotated = (cosine * x + sine * y) / cell_width
    row_rotated = (-sine * x + cosine * y) / cell_width
    cols = col_rotated + cells / 2 - 0.5
    rows = row_rotated + cells / 2 - 0.5
    angles = ((angle - direction.angle) % 360) * bins / 360
    weights = magnitude * np.exp(
        -(col_rotated**2 + row_rotated**2) / (2 * (0.5 * cells)**2)
    )

    # 07b. 对空间行、空间列、角度三个方向做三线性分配。
    # 每个像素最多投票给 2×2×2 个箱；角度循环，超出 4×4 空间网格的票舍弃。
    inside = (rows > -1) & (rows < cells) & (cols > -1) & (cols < cells)
    rows, cols, angles, weights = (value[inside] for value in (rows, cols, angles, weights))
    row0, col0, angle0 = (np.floor(value).astype(int) for value in (rows, cols, angles))
    row_frac, col_frac, angle_frac = rows - row0, cols - col0, angles - angle0
    histogram = np.zeros((cells, cells, bins), dtype=np.float64)
    for row_step, row_weight in enumerate((1 - row_frac, row_frac)):
        row_idx = row0 + row_step
        for col_step, col_weight in enumerate((1 - col_frac, col_frac)):
            col_idx = col0 + col_step
            valid = (row_idx >= 0) & (row_idx < cells) & (col_idx >= 0) & (col_idx < cells)
            for angle_step, angle_weight in enumerate((1 - angle_frac, angle_frac)):
                angle_idx = (angle0 + angle_step) % bins
                vote = weights * row_weight * col_weight * angle_weight
                np.add.at(histogram, (row_idx[valid], col_idx[valid], angle_idx[valid]), vote[valid])

    # 07c. 4×4×8 展平为 128 维，依次 L2 归一化、截断到 0.2、再次 L2 归一化。
    # 实验输出浮点向量，便于绘图以及直接比较各维数值。
    descriptor = histogram.ravel()
    norm = np.linalg.norm(descriptor)
    if norm > 0:
        descriptor = np.minimum(descriptor / norm, 0.2)
        descriptor /= np.linalg.norm(descriptor)
    return descriptor.astype(np.float32)


def prepare_image(path):
    # 01a. 读取任意绝对路径，自动应用 EXIF 旋转。保留彩色原图用于特征点叠加。
    with Image.open(path) as source:
        rgb = np.asarray(ImageOps.exif_transpose(source).convert("RGB"))
    gray = (rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)) / 255.0
    return rgb, gray


def plot_preparation(path, rgb, gray, doubled, base, sigma, extra_sigma):
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), layout="constrained")
    titles = ["Original RGB", "Grayscale", "2x bilinear interpolation",
              f"Base image: sigma={sigma:.2f}, extra blur={extra_sigma:.2f}"]
    for ax, image, title in zip(axes.flat, (rgb, gray, doubled, base), titles):
        ax.imshow(image, cmap="gray", vmin=0, vmax=1)
        h, w = image.shape[:2]
        ax.set_title(f"{title} ({w} x {h})")
        ax.axis("off")
    save_figure(fig, path)


def save_pyramid(folder, pyramid, sigmas, dog=False, candidates=None, save_arrays=False):
    """每组单独保存一张逐层拼版图。候选极值叠在所属的 DoG 层。"""
    if dog:
        # 所有组、所有层共用同一个以 0 为中心的色标。
        limit = max(float(np.max(np.abs(layers))) for layers in pyramid) or 1.0

    for group, layers in enumerate(pyramid):
        layer_numbers = range(1, len(layers) - 1) if candidates is not None else range(len(layers))
        rows = math.ceil(len(layer_numbers) / 3)
        fig, axes = plt.subplots(rows, 3, figsize=(12, 3.1 * rows), squeeze=False,
                                 layout="constrained")
        pixel_size = 2.0 ** (group - 1)
        h, w = layers.shape[1:]
        kind = "DoG extrema after preliminary threshold" if candidates is not None else (
            "Difference of Gaussians" if dog else "Gaussian pyramid"
        )
        fig.suptitle(f"{kind} | octave {group - 1} | {w} x {h} | "
                     f"pixel spacing = {pixel_size:g} original px")
        for ax in axes.flat:
            ax.axis("off")
        for ax, layer in zip(axes.flat, layer_numbers):
            image = layers[layer]
            if dog:
                render = ax.imshow(image, cmap="RdBu_r", vmin=-limit, vmax=limit)
                title = f"D{layer} = L{layer + 1} - L{layer}"
            else:
                ax.imshow(image, cmap="gray", vmin=0, vmax=1)
                title = f"L{layer}: sigma={sigmas[layer]:.2f} ({sigmas[layer] * pixel_size:.2f} original px)"
            if candidates is not None:
                points = candidates[group]
                _, y, x = points[points[:, 0] == layer].T
                positive = image[y, x] > 0
                ax.scatter(x[positive], y[positive], s=11, facecolors="none",
                           edgecolors="#f57c00", linewidths=0.65)
                ax.scatter(x[~positive], y[~positive], s=11, facecolors="none",
                           edgecolors="#01a0df", linewidths=0.65)
                title += f" | {len(x)} points"
            ax.set_title(title, fontsize=9)
        if dog:
            fig.colorbar(render, ax=list(axes.flat), shrink=0.76, label="Signed DoG response")
        if candidates is not None:
            fig.supxlabel("Orange rings: positive DoG    Cyan rings: zero or negative DoG", fontsize=10)
        save_figure(fig, folder / f"octave_{group - 1}.png")
        if save_arrays:
            np.save(folder / f"octave_{group - 1}.npy", layers)


def plot_refinement(path, rgb, points, decisions):
    # 05 的拼图把离散候选、亚像素保留点和各类筛选结果放在一起。
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), layout="constrained")
    before, after, counts = axes
    for ax in (before, after):
        ax.imshow(rgb)
        ax.axis("off")
    if decisions:
        initial_xy = [(x * 2.0**octave, y * 2.0**octave) for octave, _, x, y, _ in decisions]
        before.scatter(*zip(*initial_xy), s=8, c="#f08036", linewidths=0)
    if points:
        after.scatter(*zip(*(point.original_xy for point in points)),
                      s=12, facecolors="none", edgecolors="#0a9cd4", linewidths=0.75)
    before.set_title(f"Discrete candidates: {len(decisions)}")
    after.set_title(f"Refined keypoints: {len(points)}")
    summary = Counter(row[-1] for row in decisions)
    statuses = ["kept", "low contrast", "edge response", "outside",
                "no convergence", "singular Hessian", "duplicate"]
    values = [summary[label.lower().replace(" ", "_")] for label in statuses]
    bars = counts.barh(statuses, values, color=["#0a9cd4"] + ["#f08036"] * 6)
    counts.invert_yaxis()
    counts.bar_label(bars, padding=3)
    counts.set_xlim(0, max(1, max(values)) * 1.22)
    counts.set_xlabel("Number of candidates")
    save_figure(fig, path)


def plot_keypoint_map(path, rgb, points, directions, draw_scale):
    fig, ax = plt.subplots(figsize=(11, 7), layout="constrained")
    ax.imshow(rgb)
    ax.set_title(f"{len(directions)} oriented keypoints")
    if directions:
        selected = [points[direction.point_id] for direction in directions]
        x, y = np.asarray([point.original_xy for point in selected]).T
        theta = np.radians([direction.angle for direction in directions])
        scale = np.array([point.original_sigma for point in selected])
        if draw_scale:
            # 画 2σ 半径参考圆，箭头长度也取 2σ，起点为关键点中心。
            circles = [Circle(point.original_xy, 2 * point.original_sigma) for point in points]
            ax.add_collection(PatchCollection(
                circles, facecolors="none", edgecolors="#00d6ff", linewidths=0.7, alpha=0.85
            ))
            lengths = 2 * scale
            ax.scatter(x, y, color="#00d6ff", s=3, linewidths=0)
        else:
            lengths = np.maximum(3 * scale, 8.0)
        ax.quiver(x, y, lengths * np.cos(theta), lengths * np.sin(theta),
                  color="#ffb000", angles="xy", scale_units="xy", scale=1,
                  width=0.0016, headwidth=3, minshaft=1, minlength=0)
    if draw_scale:
        fig.supxlabel("Cyan circles: radius 2 sigma    Orange arrows: assigned orientations")
    else:
        fig.supxlabel("Arrow length is enlarged for readability at small scales.")
    h, w = rgb.shape[:2]
    ax.set(xlim=(-0.5, w - 0.5), ylim=(h - 0.5, -0.5))
    ax.axis("off")
    save_figure(fig, path)


def plot_orientation(path, points, directions, gaussian, histograms):
    fig, (patch, hist) = plt.subplots(1, 2, figsize=(12, 4.7), layout="constrained")
    if not directions:
        patch.axis("off")
        hist.axis("off")
        hist.text(0.5, 0.5, "No orientations found", ha="center", va="center")
        save_figure(fig, path)
        return

    # 选择最强的、具有有效方向的关键点，局部图与角度直方图一一对应。
    point_id = directions[0].point_id
    point = points[point_id]
    image = gaussian[point.group][point.layer]
    raw, smooth, radius = histograms[point_id]
    h, w = image.shape
    x, y = round(point.x), round(point.y)
    x0, x1 = max(0, x - radius), min(w, x + radius + 1)
    y0, y1 = max(0, y - radius), min(h, y + radius + 1)
    patch.imshow(image[y0:y1, x0:x1], cmap="gray", vmin=0, vmax=1,
                 extent=(x0 - 0.5, x1 - 0.5, y1 - 0.5, y0 - 0.5))
    patch.set_title(f"Point {point_id}: octave {point.group - 1}, L{point.layer}")
    patch.axis("off")
    bins = np.arange(36) * 10
    hist.bar(bins, raw, width=8, color="#adc8db", label="Weighted gradient votes")
    hist.plot(np.r_[bins, 360], np.r_[smooth, smooth[0]], color="#214c79", label="Smoothed")
    selected = [direction for direction in directions if direction.point_id == point_id]
    for index, direction in enumerate(selected):
        angle = math.radians(direction.angle)
        color = "#eb811a" if index == 0 else "#00aacc"
        patch.quiver(point.x, point.y, radius * 0.7 * math.cos(angle), radius * 0.7 * math.sin(angle),
                     angles="xy", scale_units="xy", scale=1, color=color, width=0.012)
        hist.scatter(direction.angle, direction.peak, s=35, color=color, zorder=4,
                     label=f"{'Primary' if index == 0 else 'Secondary'}: {direction.angle:.1f} deg")
    patch.set(xlim=(x0 - 0.5, x1 - 0.5), ylim=(y1 - 0.5, y0 - 0.5))
    hist.set(xlabel="Angle (degrees, clockwise)", ylabel="Weighted magnitude",
             xlim=(-6, 366), xticks=np.arange(0, 361, 60))
    hist.legend(fontsize=8)
    save_figure(fig, path)


def plot_descriptor(path, descriptor, direction):
    fig, (grid, bars) = plt.subplots(1, 2, figsize=(13, 5), layout="constrained")
    if direction is None:
        grid.axis("off")
        bars.axis("off")
        bars.text(0.5, 0.5, "No descriptors found", ha="center", va="center")
        save_figure(fig, path)
        return

    # 4×4 的每个格子画 8 根方向箭头，长度表示该方向分量。
    # 右图把同一组 16×8 的数据按行展开，便于理解索引与拼接顺序。
    values = descriptor.reshape(4, 4, 8)
    angles = np.arange(8) * (np.pi / 4)
    y, x, _ = np.indices(values.shape)
    scaled = values / (values.max() or 1) * 0.44
    grid.quiver(x.ravel() + 0.5, y.ravel() + 0.5,
                (scaled * np.cos(angles)).ravel(), (scaled * np.sin(angles)).ravel(),
                angles="xy", scale_units="xy", scale=1, color="#246b99", width=0.005,
                minlength=0)
    grid.set(xlim=(0, 4), ylim=(4, 0), aspect="equal",
             xticks=range(5), yticks=range(5), xticklabels=[], yticklabels=[])
    grid.grid(color="#ccd7e0")
    grid.set_title("4 x 4 cells, 8 directions per cell")

    colors = np.repeat(["#226f9b", "#359c8a", "#b97832", "#76559d"], 32)
    bars.bar(np.arange(128), descriptor, color=colors, width=0.9)
    for boundary in np.arange(8, 128, 8):
        bars.axvline(boundary - 0.5, color="gray", linewidth=0.55, alpha=0.45)
    bars.set(xlabel="Component index (row, column, direction)", ylabel="Normalized value",
             xlim=(-1, 128), xticks=np.arange(0, 128, 16))
    fig.suptitle(f"Descriptor 0 | point {direction.point_id} | orientation {direction.angle:.1f} deg")
    save_figure(fig, path)


def run_experiment(image_path, args):
    border = 5
    rgb, gray = prepare_image(image_path)
    if min(gray.shape) * 2 <= 2 * border:
        raise ValueError("输入图像短边至少需要 6 像素。")
    output_parent = args.output if args.output else image_path.parent / "sift_results"
    output_parent = output_parent.expanduser().resolve()
    output_parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(tempfile.mkdtemp(prefix=f"{image_path.stem[:48]}_{timestamp}_", dir=output_parent))
    print(f"实验输出目录 {output}")

    # 主流程逐段计算，每个 checkpoint 都在本阶段的所有结果写完以后执行。
    stage = output / "01_preprocessing"
    stage.mkdir()
    doubled, base, extra = make_base(gray, args.sigma)
    plot_preparation(stage / "preprocessing.png", rgb, gray, doubled, base, args.sigma, extra)
    octave_limit = args.octaves or max(1, round(math.log2(min(base.shape)) - 1))
    del doubled, gray
    print("\n[01/07] 灰度化、二倍放大、补足初始模糊")
    if not checkpoint(stage, stage / "preprocessing.png", f"初始尺度 σ={args.sigma:g}", args.auto):
        return output, False

    stage = output / "02_gaussian_pyramid"
    stage.mkdir()
    gaussian, sigmas = build_gaussian_pyramid(base, args.sigma, args.intervals, border, octave_limit)
    del base
    save_pyramid(stage, gaussian, sigmas, save_arrays=args.save_arrays)
    write_csv(stage / "gaussian_scales.csv",
              ("octave", "layer", "width", "height", "sigma_octave_px", "sigma_original_px"),
              ((group - 1, layer, layers.shape[2], layers.shape[1], sigma, sigma * 2.0**(group - 1))
               for group, layers in enumerate(gaussian) for layer, sigma in enumerate(sigmas)))
    print("\n[02/07] 构建高斯金字塔")
    if not checkpoint(stage, stage / "octave_-1.png",
                      f"共 {len(gaussian)} 组，每组 {args.intervals + 3} 张高斯图。", args.auto):
        return output, False

    stage = output / "03_dog_pyramid"
    stage.mkdir()
    dog = build_dog_pyramid(gaussian)
    save_pyramid(stage, dog, sigmas, dog=True, save_arrays=args.save_arrays)
    print("\n[03/07] 构建 DoG 金字塔")
    if not checkpoint(stage, stage / "octave_-1.png",
                      f"每组 {args.intervals + 2} 张 DoG 图，红正、蓝负、白近零。", args.auto):
        return output, False

    stage = output / "04_extrema_candidates"
    stage.mkdir()
    preliminary = 0.5 * args.contrast / args.intervals
    candidates = find_candidates(dog, border, preliminary)
    save_pyramid(stage, dog, sigmas, dog=True, candidates=candidates)
    candidate_header = ("octave", "dog_layer", "x_octave_px", "y_octave_px")
    write_csv(stage / "candidates.csv", (*candidate_header, "dog_response"),
              ((group - 1, layer, x, y, dog[group][layer, y, x])
               for group, seeds in enumerate(candidates) for layer, y, x in seeds))
    print("\n[04/07] 与 26 个邻点比较，找离散候选极值")
    if not checkpoint(stage, stage / "octave_-1.png",
                      f"初筛阈值 {preliminary:.5g}，候选极值 {sum(map(len, candidates))} 个。",
                      args.auto):
        return output, False

    stage = output / "05_keypoint_refinement"
    stage.mkdir()
    points, decisions = refine_candidates(dog, candidates, args, border)
    del dog, candidates
    write_csv(stage / "candidate_decisions.csv", (*candidate_header, "decision"), decisions)
    write_csv(stage / "keypoints.csv",
              ("point_id", "octave", "gaussian_layer", "layer_offset", "x_octave_px", "y_octave_px",
               "x_original_px", "y_original_px", "sigma_octave_px", "sigma_original_px", "dog_response"),
              ((point_id, point.group - 1, point.layer, point.layer_offset, point.x, point.y,
                *point.original_xy, point.sigma, point.original_sigma, point.response)
               for point_id, point in enumerate(points)))
    plot_refinement(stage / "refinement.png", rgb, points, decisions)
    print("\n[05/07] 亚像素与亚尺度定位、低对比度和边缘响应筛选")
    status_counts = Counter(row[-1] for row in decisions)
    if not checkpoint(stage, stage / "refinement.png",
                      f"保留 {len(points)} 个点。低对比度 {status_counts['low_contrast']} 个，"
                      f"边缘响应 {status_counts['edge_response']} 个。", args.auto):
        return output, False

    stage = output / "06_orientation_assignment"
    stage.mkdir()
    directions, histograms = assign_orientations(points, gaussian)
    orientation_header = ("descriptor_id", "point_id", "angle_deg_clockwise", "peak")
    orientation_rows = [
        (index, direction.point_id, direction.angle, direction.peak)
        for index, direction in enumerate(directions)
    ]
    write_csv(stage / "orientations.csv", orientation_header, orientation_rows)
    write_csv(stage / "smoothed_orientation_histograms.csv",
              ("point_id", *(f"deg_{index * 10}" for index in range(36))),
              ((point_id, *smooth) for point_id, (_, smooth, _) in enumerate(histograms)))
    plot_orientation(stage / "orientation_histogram.png", points, directions, gaussian, histograms)
    plot_keypoint_map(stage / "orientation_map.png", rgb, points, directions, draw_scale=False)
    print("\n[06/07] 方向分配")
    if not checkpoint(stage, stage / "orientation_histogram.png",
                      f"得到 {len(directions)} 个带方向的关键点。"
                      "在 orientation_map.png 查看全图方向分布。", args.auto):
        return output, False

    stage = output / "07_descriptors"
    stage.mkdir()
    descriptors = np.empty((len(directions), 128), dtype=np.float32)
    for index, direction in enumerate(directions):
        point = points[direction.point_id]
        descriptors[index] = describe_one(gaussian[point.group][point.layer], point, direction)
    np.save(stage / "descriptors.npy", descriptors)
    write_csv(stage / "oriented_keypoints.csv",
              (*orientation_header, "x_original_px", "y_original_px", "sigma_original_px"),
              ((*row, *points[row[1]].original_xy, points[row[1]].original_sigma)
               for row in orientation_rows))
    example = descriptors[0] if directions else None
    example_direction = directions[0] if directions else None
    plot_descriptor(stage / "descriptor_example.png", example, example_direction)
    plot_keypoint_map(stage / "sift_keypoints.png", rgb, points, directions, draw_scale=True)
    print("\n[07/07] 生成 128 维描述子与最终关键点图")
    checkpoint(stage, stage / "descriptor_example.png",
               f"描述子矩阵形状 {descriptors.shape}。"
               "在 sift_keypoints.png 查看尺度圆和方向箭头。", args.auto)
    return output, True


def main():
    parser = argparse.ArgumentParser(description="实验 11：交互式 SIFT 分步演示")
    parser.add_argument("image", nargs="?", help="图像路径，可用 Windows 中文绝对路径")
    parser.add_argument("--output", type=Path, help="输出总目录，默认在输入图像旁创建 sift_results")
    parser.add_argument("--sigma", type=float, default=1.6, help="基础图像尺度，默认 1.6，须大于 1")
    parser.add_argument("--intervals", type=int, default=3, help="每组的尺度间隔数，默认 3")
    parser.add_argument("--contrast", type=float, default=0.04, help="对比度阈值参数，默认 0.04")
    parser.add_argument("--edge-ratio", type=float, default=10.0, help="主曲率比上限，默认 10")
    parser.add_argument("--octaves", type=int, help="组数上限，默认按图像尺寸估计")
    parser.add_argument("--save-arrays", action="store_true", help="额外保存完整高斯和 DoG 浮点数组")
    parser.add_argument("--auto", action="store_true", help="自动完成所有阶段，仍保存全部结果")
    args = parser.parse_args()

    if not (math.isfinite(args.sigma) and args.sigma > 1):
        parser.error("--sigma 须为有限数且大于 1")
    if not (math.isfinite(args.contrast) and 0 <= args.contrast <= 1):
        parser.error("--contrast 须在 [0, 1] 内")
    if not (math.isfinite(args.edge_ratio) and args.edge_ratio > 1):
        parser.error("--edge-ratio 须为有限数且大于 1")
    if args.intervals < 1 or (args.octaves is not None and args.octaves < 1):
        parser.error("--intervals 和 --octaves 须为正整数")

    try:
        raw_path = args.image if args.image is not None else input("请输入实验 10 图像的路径 > ")
        raw_path = raw_path.strip()
        if len(raw_path) >= 2 and raw_path[0] == raw_path[-1] and raw_path[0] in "\"'":
            raw_path = raw_path[1:-1]
        if not raw_path:
            parser.error("请输入图像路径。")
        image_path = Path(raw_path).expanduser().resolve()
        if not image_path.is_file():
            parser.error(f"找不到图像文件 {image_path}")
        output, completed = run_experiment(image_path, args)
    except (OSError, ValueError) as error:
        print(f"运行失败：{error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\n已结束，之前保存的结果可以继续查看。")
        return 130
    print(f"\n{'实验完成' if completed else '已提前结束'}。结果目录 {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
