"""实验15：由一对立体图像生成彩色三维点云。

安装：python -m pip install numpy opencv-python
运行：python stereo_reconstruction.py
左右图路径可直接粘贴，也可按回车打开文件选择窗口（需要 tkinter）。
没有标定文件时，输入须为已经水平校正、左右顺序正确的立体图像。
"""

import json
from pathlib import Path
from tempfile import mkdtemp

try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise SystemExit("请先运行 python -m pip install numpy opencv-python") from exc


def choose_path(message, file_types, optional=False):
    """输入路径或打开文件选择窗口，兼容带引号和中文的路径。"""
    while True:
        tip = "回车跳过，输入 ? 选文件" if optional else "回车打开文件选择窗口"
        value = input(f"{message}（粘贴路径，{tip}）：").strip()
        if not value and optional:
            return None
        if not value or value == "?":
            try:
                import tkinter as tk
                from tkinter import filedialog
            except ImportError:
                print("当前 Python 无 tkinter，请粘贴文件路径。")
                continue
            try:
                root = tk.Tk()
                try:
                    root.withdraw()
                    value = filedialog.askopenfilename(
                        parent=root, title=message, filetypes=file_types
                    )
                finally:
                    root.destroy()
            except tk.TclError:
                print("当前环境无法打开窗口，请粘贴文件路径。")
                continue
            if not value:
                print("已取消选择。")
                continue

        path = Path(value.strip('"').strip("'")).expanduser()
        if path.is_file():
            return path.resolve()
        print(f"找不到文件：{path}")


def read_image(path):
    # 先由 Python 读取字节，避免 OpenCV 在部分 Windows 环境中的中文路径问题。
    flags = cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), flags)
    if image is None:
        raise ValueError(f"无法解码图像：{path}")
    return image


def prepare_stereo(left, right, calibration_path):
    """生成水平校正图、重投影矩阵 Q 和左右图的有效区域。"""
    height, width = left.shape[:2]
    size = (width, height)
    if calibration_path is None:
        # 课程示例使用已经水平校正的图像。近似焦距取图像宽度，基线取 1。
        # 主点取图像中心，假定校正后两侧主点重合。
        cx, cy = (width - 1) / 2, (height - 1) / 2
        q = np.array(
            [[1, 0, 0, -cx], [0, 1, 0, -cy], [0, 0, 0, width], [0, 0, 1, 0]],
            dtype=np.float64,
        )
        roi = (0, 0, width, height)
        return left, right, q, roi, roi, "baseline_units"

    data = json.loads(calibration_path.read_text(encoding="utf-8-sig"))
    if tuple(data["image_size_width_height"]) != size:
        raise ValueError("图像分辨率与标定文件不同。请使用标定分辨率下的原始双目图像。")

    k1, d1, k2, d2, rotation, translation = (
        np.asarray(data[key], dtype=np.float64)
        for key in ("K1", "D1", "K2", "D2", "R", "T")
    )
    if not np.isfinite(translation).all() or np.linalg.norm(translation) == 0:
        raise ValueError("标定文件中的平移向量 T 无效。")

    r1, r2, p1, p2, q, roi1, roi2 = cv2.stereoRectify(
        k1, d1, k2, d2, size, rotation, translation,
        flags=cv2.CALIB_ZERO_DISPARITY, alpha=0,
    )
    if abs(p2[0, 3]) <= abs(p2[1, 3]):
        raise ValueError("该标定对应竖直基线。本脚本适用于水平立体匹配。")

    map1x, map1y = cv2.initUndistortRectifyMap(k1, d1, r1, p1, size, cv2.CV_32FC1)
    map2x, map2y = cv2.initUndistortRectifyMap(k2, d2, r2, p2, size, cv2.CV_32FC1)
    left_rect = cv2.remap(left, map1x, map1y, cv2.INTER_LINEAR)
    right_rect = cv2.remap(right, map2x, map2y, cv2.INTER_LINEAR)
    unit = data.get("translation_unit", "calibration_translation_units")
    return left_rect, right_rect, q, roi1, roi2, unit


def choose_disparity_range(width):
    """SGBM 的搜索跨度须为 16 的倍数，给匹配窗口留出横向空间。"""
    maximum = min(2032, (width - 5) // 16 * 16)
    if maximum < 16:
        raise ValueError("图像太窄，无法运行 StereoSGBM。")
    default = min(160, maximum)
    while True:
        value = input(f"视差搜索跨度（16 的倍数，回车用 {default}）：").strip()
        if not value:
            return default
        try:
            count = int(value)
            if 16 <= count <= maximum and count % 16 == 0:
                return count
        except ValueError:
            pass
        print(f"请输入 16 到 {maximum} 范围内的 16 的倍数。")


def reconstruct(left, right, q, roi1, roi2, disparity_count):
    """计算亚像素视差，并把有效像素反投影到校正后的左相机坐标系。"""
    block = 5
    # 常见左右安装对应正视差。Q 也可描述相反安装方向。
    min_disparity = 0 if q[3, 2] > 0 else 1 - disparity_count
    matcher = cv2.StereoSGBM_create(
        minDisparity=min_disparity,
        numDisparities=disparity_count,
        blockSize=block,
        P1=8 * block**2,  # 单通道匹配时的相邻像素平滑代价
        P2=32 * block**2,
        disp12MaxDiff=1,
        uniquenessRatio=10,
        speckleWindowSize=80,
        speckleRange=2,
        mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
    )
    gray_left = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
    gray_right = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)
    # OpenCV 的原始输出为放大 16 倍的定点整数。
    disparity = matcher.compute(gray_left, gray_right).astype(np.float32) / 16.0
    xyz = cv2.reprojectImageTo3D(disparity, q)
    height, width = disparity.shape
    row, col = np.ogrid[:height, :width]
    right_col = col - disparity
    x1, y1, w1, h1 = roi1
    x2, y2, w2, h2 = roi2
    radius = block // 2
    valid = (
        (disparity > min_disparity - 1)
        & (np.abs(disparity) >= 0.5)
        & (col >= x1 + radius) & (col < x1 + w1 - radius)
        & (row >= y1 + radius) & (row < y1 + h1 - radius)
        & (right_col >= x2 + radius) & (right_col < x2 + w2 - radius)
        & (row >= y2 + radius) & (row < y2 + h2 - radius)
        & np.isfinite(xyz).all(axis=2) & (xyz[:, :, 2] > 0)
    )
    if not valid.any():
        raise ValueError(
            "没有得到有效三维点。请检查左右图顺序、水平校正和视差搜索跨度。"
        )
    return disparity, xyz, valid


def write_ply(path, points, colors, unit):
    """保存二进制 PLY，每个顶点包含 XYZ 和 8 位 RGB。"""
    vertices = np.empty(len(points), dtype=[
        ("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
        ("red", "u1"), ("green", "u1"), ("blue", "u1"),
    ])
    vertices["x"], vertices["y"], vertices["z"] = points.T
    vertices["red"], vertices["green"], vertices["blue"] = colors.T
    safe_unit = str(unit).replace("\r", " ").replace("\n", " ")
    header = (
        f"ply\nformat binary_little_endian 1.0\ncomment coordinate_unit {safe_unit}\n"
        f"element vertex {len(vertices)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    )
    with path.open("wb") as output:
        output.write(header.encode("ascii", errors="replace"))
        vertices.tofile(output)


def write_png(path, image):
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise ValueError(f"无法编码输出图像：{path}")
    encoded.tofile(path)


def save_results(folder, left, right, disparity, xyz, valid, unit):
    # 直接从左图采样颜色，BGR 转为 PLY 要求的 RGB 顺序。
    write_ply(folder / "point_cloud.ply", xyz[valid], left[valid][:, ::-1], unit)
    np.save(folder / "disparity_px.npy", np.where(valid, disparity, np.nan))
    np.save(folder / "depth_z.npy", np.where(valid, xyz[:, :, 2], np.nan))

    # 百分位拉伸仅用于显示。数组和点云保留计算值。
    magnitude = np.abs(disparity[valid])
    low, high = np.percentile(magnitude, (2, 98))
    scaled = np.zeros(disparity.shape, dtype=np.uint8)
    scaled[valid] = np.clip(
        (magnitude - low) * 255 / max(float(high - low), 1.0), 0, 255
    ).astype(np.uint8)
    preview = cv2.applyColorMap(scaled, cv2.COLORMAP_TURBO)
    preview[~valid] = 0
    write_png(folder / "disparity_color.png", preview)

    alignment = np.hstack((left, right))
    spacing = max(12, left.shape[0] // 12)
    for y in range(spacing, left.shape[0], spacing):
        cv2.line(alignment, (0, y), (alignment.shape[1] - 1, y), (0, 255, 0), 1)
    write_png(folder / "rectification_check.png", alignment)


def main():
    print("实验15｜立体三维重构")
    image_types = [
        ("图像", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp"), ("所有文件", "*")
    ]
    left_path = choose_path("选择左图", image_types)
    right_path = choose_path("选择右图", image_types)
    if left_path == right_path:
        raise ValueError("左右视图需要来自不同的图像文件。")

    left, right = read_image(left_path), read_image(right_path)
    if left.shape != right.shape:
        raise ValueError("左右图的分辨率不同，请选择尺寸一致的图像。")

    calibration_path = choose_path(
        "选择实验14标定 JSON（仅用于同一套相机拍摄的原始图）",
        [("标定 JSON", "*.json"), ("所有文件", "*")],
        optional=True,
    )
    left, right, q, roi1, roi2, unit = prepare_stereo(left, right, calibration_path)
    count = choose_disparity_range(left.shape[1])
    print("正在计算视差与三维点云……")
    disparity, xyz, valid = reconstruct(left, right, q, roi1, roi2, count)

    # 在当前工作目录创建独立的结果目录，便于保留多次参数试验的结果。
    folder = Path(mkdtemp(prefix="stereo_result_", dir=Path.cwd()))
    save_results(folder, left, right, disparity, xyz, valid, unit)
    print(f"有效点数：{valid.sum():,} / {valid.size:,}")
    print(f"三维坐标单位：{'基线长度（相对尺度）' if unit == 'baseline_units' else unit}")
    print(f"结果目录：{folder}")
    print("可用 MeshLab 或 CloudCompare 打开 point_cloud.ply。")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n已取消。")
        raise SystemExit(130)
    except (OSError, ValueError, KeyError, TypeError, cv2.error) as exc:
        raise SystemExit(f"运行失败：{exc}") from None
