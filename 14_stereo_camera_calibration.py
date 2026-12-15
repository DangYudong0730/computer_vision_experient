"""实验 14：双目相机标定。

安装依赖：py -m pip install "opencv-python-headless>=4.8,<5" numpy
运行：    py stereo_camera_calibration.py
macOS / Linux 上可用 python3 替代 py。

交互输入左右文件夹、棋盘格内角点列数和行数、实际格长（mm）。
图像名可为 left01.png / right01.jpg，或两个目录中的同名图像。
脚本使用 OpenCV 的针孔相机模型与 5 项畸变参数，适用于普通镜头。
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise SystemExit(
        '缺少依赖。请先运行：py -m pip install "opencv-python-headless>=4.8,<5" numpy'
    ) from exc


IMAGE_EXTENSIONS = {".bmp", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
MIN_PAIRS = 3


def parse_path(text: str) -> Path:
    # Windows 资源管理器的“复制文件地址”可能包含外层引号。
    return Path(os.path.expandvars(text.strip().strip('"\''))).expanduser().resolve()


def ask_folder(prompt: str, exclude: Path | None = None) -> Path:
    while True:
        text = input(prompt).strip()
        if text:
            folder = parse_path(text)
            if folder.is_dir() and folder != exclude:
                return folder
        print("请输入一个存在的文件夹路径，且左右文件夹应不同。")


def ask_int(prompt: str) -> int:
    while True:
        try:
            value = int(input(prompt))
            if value >= 3:
                return value
        except ValueError:
            pass
        print("请输入大于等于 3 的整数。")


def ask_square_mm() -> float:
    while True:
        try:
            value = float(input("棋盘格单个方格的实际边长（mm）："))
            if math.isfinite(value) and value > 0:
                return value
        except ValueError:
            pass
        print("请输入正数，例如 25 或 24.5。")


def index_images(folder: Path) -> dict[str, Path]:
    """优先取文件名末尾的编号，其余保留去掉左右前缀后的名称。"""
    by_key = {}
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.casefold() not in IMAGE_EXTENSIONS:
            continue
        stem = path.stem.casefold()
        number = re.search(r"[0-9]+$", stem)
        if number:
            key = str(int(number.group()))
        else:
            key = re.sub(r"^(left|right)[_ .-]+", "", stem) or stem
        if key in by_key:
            raise ValueError(
                f"{folder} 有重复配对键 {key}：{by_key[key].name} 和 {path.name}。"
                "请让同侧文件的配对名称或末尾编号保持唯一。"
            )
        by_key[key] = path
    return by_key


def read_image(path: Path) -> np.ndarray | None:
    # 先读取字节再解码，使图片路径可包含中文和空格。
    data = np.fromfile(path, dtype=np.uint8)
    if data.size == 0:
        return None
    flags = cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION
    return cv2.imdecode(data, flags)


def write_png(path: Path, image: np.ndarray) -> None:
    ok, data = cv2.imencode(".png", image)
    if not ok:
        raise ValueError(f"无法编码图片：{path.name}")
    data.tofile(path)


def find_corners(image: np.ndarray, pattern: tuple[int, int]) -> np.ndarray | None:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # SB 方法直接返回亚像素角点。检测失败时，再尝试经典检测 + 亚像素细化。
    found, points = cv2.findChessboardCornersSB(
        gray, pattern, flags=cv2.CALIB_CB_NORMALIZE_IMAGE
    )
    if found:
        return points

    found, points = cv2.findChessboardCorners(
        gray, pattern, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    )
    if not found:
        return None

    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    return cv2.cornerSubPix(gray, points, (5, 5), (-1, -1), criteria)


def collect_points(left_dir: Path, right_dir: Path, pattern: tuple[int, int]):
    left = index_images(left_dir)
    right = index_images(right_dir)
    for side, images, other in [("左", left, right), ("右", right, left)]:
        for key in sorted(images.keys() - other.keys()):
            print(f"  跳过 {side}图 {images[key].name}（缺少对应图片）")

    keys = sorted(
        left.keys() & right.keys(),
        key=lambda key: (0, int(key)) if key.isascii() and key.isdecimal() else (1, key),
    )
    if len(keys) < MIN_PAIRS:
        raise ValueError(f"只匹配到 {len(keys)} 对同编号图片，至少需要 {MIN_PAIRS} 对。")

    matched, left_points, right_points = [], [], []
    size = None
    for key in keys:
        left_path, right_path = left[key], right[key]
        label = f"{left_path.name} / {right_path.name}"
        try:
            left_image, right_image = read_image(left_path), read_image(right_path)
        except (OSError, cv2.error) as exc:
            print(f"  跳过 {label}（读取失败：{exc}）")
            continue
        if left_image is None or right_image is None:
            print(f"  跳过 {label}（无法解码）")
            continue

        width, height = left_image.shape[1], left_image.shape[0]
        pair_size = (width, height)
        if left_image.shape[:2] != right_image.shape[:2] or (
            size is not None and size != pair_size
        ):
            print(f"  跳过 {label}（图像尺寸不一致）")
            continue

        try:
            left_corners = find_corners(left_image, pattern)
            right_corners = find_corners(right_image, pattern)
        except cv2.error as exc:
            print(f"  跳过 {label}（角点检测出错：{exc.err}）")
            continue
        if left_corners is None or right_corners is None:
            sides = [side for side, corners in [("左", left_corners), ("右", right_corners)]
                     if corners is None]
            print(f"  跳过 {label}（{'、'.join(sides)}侧角点检测失败）")
            continue

        size = pair_size
        matched.append((left_path, right_path))
        left_points.append(left_corners)
        right_points.append(right_corners)
        print(f"  采用 {label}")

    if len(matched) < MIN_PAIRS:
        raise ValueError(f"有效图像只有 {len(matched)} 对。请核对内角点数并检查图像。")
    return matched, left_points, right_points, size


def align_corner_order(board, pattern, right_points, left_poses, right_poses):
    """用相机间位姿应保持固定的条件，统一左右棋盘格角点的编号。"""
    cols, rows = pattern
    grid = np.arange(len(board)).reshape(rows, cols)
    rotations = (0, 1, 2, 3) if cols == rows else (0, 2)
    grids = [np.rot90(source, k) for source in (grid, np.fliplr(grid)) for k in rotations]
    orders = [candidate.ravel() for candidate in grids]

    # 每种重排对应一个变换，把重排后的棋盘坐标变到原检测器的棋盘坐标。
    board_transforms = []
    for order in orders:
        origin = board[order[0]].astype(np.float64)
        x_axis = board[order[1]] - origin
        y_axis = board[order[cols]] - origin
        x_axis /= np.linalg.norm(x_axis)
        y_axis /= np.linalg.norm(y_axis)
        axes = np.column_stack((x_axis, y_axis, np.cross(x_axis, y_axis)))
        board_transforms.append((axes, origin))

    left_rvecs, left_tvecs = left_poses
    right_rvecs, right_tvecs = right_poses
    board_span = float(np.linalg.norm(board[-1]))
    candidates = []
    for lrvec, ltvec, rrvec, rtvec in zip(left_rvecs, left_tvecs, right_rvecs, right_tvecs):
        left_rot = cv2.Rodrigues(lrvec)[0]
        right_rot = cv2.Rodrigues(rrvec)[0]
        pair_candidates = []
        for axes, origin in board_transforms:
            relative_rot = right_rot @ axes @ left_rot.T
            relative_t = right_rot @ origin + rtvec.ravel() - relative_rot @ ltvec.ravel()
            # 按棋盘对角线归一化平移，让位姿比较与填写的物理单位无关。
            pair_candidates.append(np.r_[relative_rot.ravel(), relative_t / board_span])
        candidates.append(pair_candidates)
    candidates = np.asarray(candidates)

    # 找到在各图像对中最一致的候选位姿，再为每对选最接近它的角点顺序。
    best_score = (math.inf, math.inf)
    best_orders = None
    for reference in candidates.reshape(-1, candidates.shape[-1]):
        distances = np.linalg.norm(candidates - reference, axis=2)
        order_indices = distances.argmin(axis=1)
        nearest = distances[np.arange(len(candidates)), order_indices]
        score = (float(np.median(nearest)), float(np.mean(nearest)))
        if score < best_score:
            best_score = score
            best_orders = order_indices
    return [points[orders[index]] for points, index in zip(right_points, best_orders)]


def calibrate(pattern, square_mm, size, matched, left_points, right_points):
    cols, rows = pattern
    board = np.zeros((rows * cols, 3), dtype=np.float32)
    x, y = np.meshgrid(np.arange(cols), np.arange(rows))
    board[:, :2] = np.column_stack((x.ravel(), y.ravel())) * square_mm
    object_points = [board] * len(matched)

    left_rms, k1, d1, lrvecs, ltvecs = cv2.calibrateCamera(
        object_points, left_points, size, None, None
    )
    right_rms, k2, d2, rrvecs, rtvecs = cv2.calibrateCamera(
        object_points, right_points, size, None, None
    )
    right_points = align_corner_order(
        board, pattern, right_points, (lrvecs, ltvecs), (rrvecs, rtvecs)
    )

    # 先分别求内参，再固定内参拟合相机间的旋转 R 与平移 T。
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-7)
    stereo_rms, k1, d1, k2, d2, r, t, e, f = cv2.stereoCalibrate(
        object_points, left_points, right_points, k1, d1, k2, d2, size,
        flags=cv2.CALIB_FIX_INTRINSIC, criteria=criteria,
    )
    baseline_mm = float(np.linalg.norm(t))
    if not math.isfinite(baseline_mm) or baseline_mm <= 0:
        raise ValueError("无法估计双目基线。请检查是否导入了同一相机的两份图集。")

    r1, r2, p1, p2, q, roi1, roi2 = cv2.stereoRectify(
        k1, d1, k2, d2, size, r, t, flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
    )
    horizontal = abs(p2[0, 3]) >= abs(p2[1, 3])
    axis = 1 if horizontal else 0
    axis_name = "y" if horizontal else "x"

    pair_metrics = []
    for (left_path, right_path), left_uv, right_uv in zip(matched, left_points, right_points):
        rectified_left = cv2.undistortPoints(left_uv, k1, d1, R=r1, P=p1).reshape(-1, 2)
        rectified_right = cv2.undistortPoints(right_uv, k2, d2, R=r2, P=p2).reshape(-1, 2)
        residual = rectified_left[:, axis] - rectified_right[:, axis]
        pair_metrics.append({
            "left": left_path.name,
            "right": right_path.name,
            "rectified_alignment_rms_px": float(np.sqrt(np.mean(residual ** 2))),
        })

    matrices = dict(K1=k1, D1=d1, K2=k2, D2=d2, R=r, T=t, E=e, F=f,
                    R1=r1, R2=r2, P1=p1, P2=p2, Q=q)
    result = {
        "image_size_width_height": size,
        "inner_corners_columns_rows": pattern,
        "square_size_mm": square_mm,
        "transform": "X_right = R @ X_left + T",
        "distortion_order": ["k1", "k2", "p1", "p2", "k3"],
        "translation_unit": "mm",
        "baseline_mm": baseline_mm,
        "left_reprojection_rms_px": float(left_rms),
        "right_reprojection_rms_px": float(right_rms),
        "stereo_reprojection_rms_px": float(stereo_rms),
        "rectified_alignment_axis": axis_name,
        "rectified_alignment_rms_px": float(np.sqrt(np.mean([
            pair["rectified_alignment_rms_px"] ** 2 for pair in pair_metrics
        ]))),
        "roi1_xywh": roi1,
        "roi2_xywh": roi2,
        "pair_count": len(matched),
        "pairs": pair_metrics,
        **{name: values.tolist() for name, values in matrices.items()},
    }
    return result, matrices, right_points, horizontal


def save_previews(folder, pair, pattern, corners, size, matrices, horizontal):
    original = [read_image(path) for path in pair]
    annotated = [image.copy() for image in original]
    for image, points in zip(annotated, corners):
        cv2.drawChessboardCorners(image, pattern, points, True)
    write_png(folder / "detected_corners.png", np.hstack(annotated))

    rectified = []
    for index, image in enumerate(original, start=1):
        map_x, map_y = cv2.initUndistortRectifyMap(
            matrices[f"K{index}"], matrices[f"D{index}"],
            matrices[f"R{index}"], matrices[f"P{index}"], size, cv2.CV_32FC1,
        )
        rectified.append(cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR))
    width, height = size
    if horizontal:
        preview = np.hstack(rectified)
        for y in range(height // 12, height, max(1, height // 12)):
            cv2.line(preview, (0, y), (2 * width - 1, y), (0, 255, 0), 1)
    else:
        preview = np.vstack(rectified)
        for x in range(width // 12, width, max(1, width // 12)):
            cv2.line(preview, (x, 0), (x, 2 * height - 1), (0, 255, 0), 1)
    write_png(folder / "rectification_preview.png", preview)


def main() -> None:
    print("实验 14 · 双目相机棋盘格标定")
    print("请准备同一时刻拍摄的左右图像对，例如 left01.png 和 right01.png。")
    left_dir = ask_folder("左相机图集文件夹：")
    right_dir = ask_folder("右相机图集文件夹：", exclude=left_dir)
    print("内角点是棋盘格内部的十字交点。例如 10×7 个方格对应 9×6 个内角点。")
    cols = ask_int("内角点列数（横向）：")
    rows = ask_int("内角点行数（纵向）：")
    pattern = (cols, rows)
    square_mm = ask_square_mm()
    destination = input("输出目录（回车使用当前目录下的 stereo_calibration_output）：")
    destination = parse_path(destination) if destination.strip() else (
        Path.cwd() / "stereo_calibration_output"
    )

    print("\n正在配对图像并检测角点……")
    matched, left_points, right_points, size = collect_points(left_dir, right_dir, pattern)
    print(f"\n正在用 {len(matched)} 对图像计算标定参数……")
    result, matrices, right_points, horizontal = calibrate(
        pattern, square_mm, size, matched, left_points, right_points
    )

    # 每次运行单独建子目录，以便比较不同拍摄批次的结果。
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    destination.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run_", dir=destination))
    save_previews(
        folder, matched[0], pattern, (left_points[0], right_points[0]),
        size, matrices, horizontal,
    )
    (folder / "stereo_calibration.json").write_text(payload + "\n", encoding="utf-8")

    print("\n标定结果")
    print(f"有效图像：{len(matched)} 对，分辨率：{size[0]} × {size[1]} px")
    for key, label in [
        ("left_reprojection_rms_px", "左相机重投影 RMS"),
        ("right_reprojection_rms_px", "右相机重投影 RMS"),
        ("stereo_reprojection_rms_px", "双目重投影 RMS"),
        ("rectified_alignment_rms_px", f"校正后角点 {result['rectified_alignment_axis']} 偏差 RMS"),
    ]:
        print(f"{label}：{result[key]:.4f} px")
    print(f"双目基线：{result['baseline_mm']:.4f} mm")
    for name, description in [
        ("K1", "左相机内参"), ("D1", "左相机畸变"), ("K2", "右相机内参"),
        ("D2", "右相机畸变"), ("R", "左到右旋转"), ("T", "左到右平移，mm"),
    ]:
        formatted = np.array2string(matrices[name], precision=6, suppress_small=True)
        print(f"\n{name}（{description}）\n{formatted}")
    print(f"\n结果目录：{folder}")
    print("已保存参数 JSON、棋盘格角点图和带极线参考线的校正图。")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("\n已退出。") from None
    except (ValueError, OSError, cv2.error) as exc:
        raise SystemExit(f"\n标定未完成：{exc}") from None
