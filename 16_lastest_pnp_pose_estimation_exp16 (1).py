"""实验 16：单目棋盘格 PnP 相对位姿估计。

Windows 安装：py -m pip install "opencv-python-headless>=4.8,<5" numpy
运行：py pnp_pose_estimation_exp16.py
macOS/Linux 可用 python3 代替 py。

输入实验 14 的 OpenCV 双目标定 JSON，以及同一相机拍摄的单张原始棋盘格图。
图像可以来自 calib/left 或 calib/right，分辨率应与标定时一致。
棋盘格规格读取自 JSON，格长单位为 mm。代码将每次结果保存到 pnp_results。
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise SystemExit(
        '请先安装依赖：py -m pip install "opencv-python-headless>=4.8,<5" numpy'
    ) from exc


def ask_file(prompt: str, default: Path | None = None) -> Path:
    """接受粘贴的路径，包括 Windows 资源管理器复制出的带引号路径。"""
    while True:
        answer = input(prompt).strip().strip('"\'')
        path = Path(os.path.expandvars(answer)).expanduser() if answer else default
        if path is not None and path.is_file():
            return path.resolve()
        print("请输入一个存在的文件路径。")


def choose_camera(image_path: Path) -> str:
    """先按父目录判断，再尝试从 left01.jpg 等文件名判断。"""
    default = next(
        (parent.name.lower() for parent in image_path.parents
         if parent.name.lower() in {"left", "right"}),
        None,
    )
    if default is None:
        match = re.match(r"^(left|right)(?:$|[\d_. -])", image_path.stem.lower())
        if match:
            default = match.group(1)

    hint = f" [回车选 {default}]" if default else ""
    while True:
        answer = input(f"选择相机（left/right）{hint}：").strip().lower() or default
        if answer in {"left", "right"}:
            return answer
        print("请输入 left 或 right。")


def load_calibration(path: Path, side: str):
    """原始图片使用 K1/D1 或 K2/D2，分别对应左右相机。"""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    index = 1 if side == "left" else 2
    try:
        camera_matrix = np.asarray(data[f"K{index}"], dtype=np.float64)
        distortion = np.asarray(data[f"D{index}"], dtype=np.float64).reshape(-1)
        width, height = data["image_size_width_height"]
        cols, rows = data["inner_corners_columns_rows"]
        square_mm = float(data["square_size_mm"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("标定文件格式不匹配，请选实验 14 的 OpenCV 标定 JSON。") from exc

    if (
        camera_matrix.shape != (3, 3)
        or not np.isfinite(camera_matrix).all()
        or camera_matrix[0, 0] <= 0
        or camera_matrix[1, 1] <= 0
        or distortion.size not in (4, 5, 8, 12, 14)
        or not np.isfinite(distortion).all()
    ):
        raise ValueError("标定文件中的相机内参或畸变系数无效。")
    if (
        any(type(n) is not int for n in (width, height, cols, rows))
        or min(width, height) < 1
        or min(cols, rows) < 3
        or not np.isfinite(square_mm)
        or square_mm <= 0
    ):
        raise ValueError("标定文件中的图像尺寸或棋盘格规格无效。")
    return camera_matrix, distortion, (width, height), (cols, rows), square_mm


def find_corners(gray: np.ndarray, pattern: tuple[int, int]) -> np.ndarray:
    """按列数、行数查找内角点，并细化到亚像素精度。"""
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    found, corners = cv2.findChessboardCorners(gray, pattern, flags)
    if found:
        criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
        return cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), criteria)

    # 常规检测失败时，尝试另一种自带亚像素定位的棋盘格检测。
    found, corners = cv2.findChessboardCornersSB(gray, pattern, cv2.CALIB_CB_NORMALIZE_IMAGE)
    if not found:
        raise ValueError(
            f"未检测到 {pattern[0]} × {pattern[1]} 个完整内角点。"
            "请确认选的是原始棋盘格照片，并检查遮挡、模糊和棋盘格规格。"
        )
    return corners


def euler_xyz_deg(rotation: np.ndarray) -> np.ndarray:
    """按 R = Rz(z) @ Ry(y) @ Rx(x) 分解，返回 (x, y, z)，单位为度。"""
    cos_y = np.hypot(rotation[0, 0], rotation[1, 0])
    y = np.arctan2(-rotation[2, 0], cos_y)
    if cos_y > 1e-8:
        x = np.arctan2(rotation[2, 1], rotation[2, 2])
        z = np.arctan2(rotation[1, 0], rotation[0, 0])
    else:
        # 俯仰接近 ±90° 时，X、Z 角耦合，取 Z=0 作为一组解。
        x = np.arctan2(-rotation[1, 2], rotation[1, 1])
        z = 0.0
    return np.rad2deg([x, y, z])


def main() -> None:
    print("实验 16 · 单目棋盘格 PnP 相对位姿估计")
    image_path = ask_file("请输入一张原始棋盘格图片的路径：")
    side = choose_camera(image_path)
    default_json = Path("stereo_calibration.json").resolve()
    if not default_json.is_file():
        default_json = Path(__file__).resolve().with_name(default_json.name)
    hint = f" [回车使用 {default_json.name}]" if default_json.is_file() else ""
    calibration_path = ask_file(
        f"请输入实验 14 标定 JSON 路径{hint}：",
        default_json if default_json.is_file() else None,
    )
    camera_matrix, distortion, image_size, pattern, square_mm = load_calibration(
        calibration_path, side
    )
    print(f"使用 {side} 相机，内角点 {pattern[0]} × {pattern[1]}，格长 {square_mm:g} mm。")

    # 从字节解码，兼容 Windows 上的中文路径。忽略 EXIF 旋转以保持原始像素坐标。
    image = cv2.imdecode(
        np.fromfile(image_path, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION
    )
    if image is None:
        raise ValueError("图片无法解码，请检查路径指向的文件格式。")
    height, width = image.shape[:2]
    if (width, height) != image_size:
        raise ValueError(
            f"图像为 {width}×{height}，标定为 {image_size[0]}×{image_size[1]}。"
            "请使用与标定分辨率一致、未经裁切和校正的原始棋盘格照片。"
        )
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    image_points = find_corners(gray, pattern)

    # 棋盘格平面 Z=0，首个被检测到的内角点为原点。
    # X 沿同一行角点递增，Y 沿下一行递增，Z 由右手定则确定。
    cols, rows = pattern
    grid_x, grid_y = np.meshgrid(np.arange(cols), np.arange(rows))
    board_points = np.zeros((cols * rows, 3), dtype=np.float64)
    board_points[:, 0] = grid_x.ravel() * square_mm
    board_points[:, 1] = grid_y.ravel() * square_mm

    # solvePnP 返回的是棋盘格坐标到相机坐标的变换。
    ok, rvec, tvec = cv2.solvePnP(
        board_points, image_points, camera_matrix, distortion, flags=cv2.SOLVEPNP_ITERATIVE
    )
    if not ok or not np.isfinite(rvec).all() or not np.isfinite(tvec).all():
        raise ValueError("PnP 求解失败，请检查角点对应关系和标定参数。")

    rotation, _ = cv2.Rodrigues(rvec)
    translation = tvec.ravel()
    camera_points = board_points @ rotation.T + translation
    if np.any(camera_points[:, 2] <= 0):
        raise ValueError("估计结果有角点落在相机后方，请检查照片和相机参数。")

    board_to_camera = np.eye(4)
    board_to_camera[:3, :3] = rotation
    board_to_camera[:3, 3] = translation
    camera_to_board = np.eye(4)
    camera_to_board[:3, :3] = rotation.T
    camera_position = -rotation.T @ translation
    camera_to_board[:3, 3] = camera_position

    projected, _ = cv2.projectPoints(board_points, rvec, tvec, camera_matrix, distortion)
    residuals = projected.reshape(-1, 2) - image_points.reshape(-1, 2)
    rms_px = float(np.sqrt(np.mean(np.sum(residuals ** 2, axis=1))))
    max_px = float(np.max(np.linalg.norm(residuals, axis=1)))
    angles = euler_xyz_deg(rotation)
    inverse_angles = euler_xyz_deg(rotation.T)
    distance = float(np.linalg.norm(translation))
    tilt = float(np.rad2deg(np.arccos(np.clip(abs(rotation[2, 2]), 0.0, 1.0))))

    print("\n棋盘格 → 相机的 4×4 矩阵（X_camera = R @ X_board + t）")
    print(np.array2string(board_to_camera, precision=6, suppress_small=True))
    print("\n相机 → 棋盘格的 4×4 矩阵")
    print(np.array2string(camera_to_board, precision=6, suppress_small=True))
    print(f"棋盘格原点在相机坐标系的位置 [mm]：{translation.round(3)}")
    print(f"相机光心在棋盘格坐标系的位置 [mm]：{camera_position.round(3)}")
    print(f"棋盘格 → 相机的欧拉角 (X, Y, Z) [°]：{angles.round(3)}")
    print(f"相机 → 棋盘格的欧拉角 (X, Y, Z) [°]：{inverse_angles.round(3)}")
    print("欧拉角约定：R = Rz(Z) @ Ry(Y) @ Rx(X)。")
    print(
        f"棋盘格原点沿光轴的深度 {translation[2]:.2f} mm，"
        f"到光心的直线距离 {distance:.2f} mm。"
    )
    print(f"棋盘格平面与成像平面的夹角 {tilt:.2f}°。")
    print(f"重投影误差 RMS {rms_px:.3f} px，最大值 {max_px:.3f} px。")

    # 用同一组内参和畸变系数画出坐标轴。OpenCV 用红、绿、蓝表示 X、Y、Z。
    overlay = image.copy()
    cv2.drawChessboardCorners(overlay, pattern, image_points, True)
    axis_length = min(2 * square_mm, float(camera_points[:, 2].min()) / 2)
    cv2.drawFrameAxes(overlay, camera_matrix, distortion, rvec, tvec, axis_length, 2)
    # 兼容 (N, 1, 2) 和 (N, 2) 两种角点数组形状。
    origin_pixel = image_points.reshape(-1, 2)[0]
    origin_center = tuple(np.rint(origin_pixel).astype(int).tolist())
    cv2.circle(overlay, origin_center, 4, (255, 255, 255), 1)
    label = f"{side} | RMS: {rms_px:.3f} px | X red, Y green, Z blue"
    cv2.putText(overlay, label, (9, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(overlay, label, (9, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

    output_root = Path.cwd() / "pnp_results"
    output_root.mkdir(exist_ok=True)
    output_dir = Path(tempfile.mkdtemp(prefix=f"{image_path.stem}_{side}_", dir=output_root))
    overlay_path = output_dir / "pose_overlay.png"
    encoded, buffer = cv2.imencode(".png", overlay)
    if not encoded:
        raise OSError("位姿叠加图编码失败。")
    buffer.tofile(overlay_path)
    result = {
        "image": str(image_path),
        "calibration": str(calibration_path),
        "camera": side,
        "pattern_columns_rows": list(pattern),
        "square_size_mm": square_mm,
        "board_origin_pixel_xy": origin_pixel.tolist(),
        "board_to_camera_R": rotation.tolist(),
        "board_to_camera_t_mm": translation.tolist(),
        "board_to_camera_4x4": board_to_camera.tolist(),
        "camera_to_board_4x4": camera_to_board.tolist(),
        "camera_center_in_board_mm": camera_position.tolist(),
        "euler_convention": "R = Rz(z) @ Ry(y) @ Rx(x)",
        "board_to_camera_euler_xyz_deg": angles.tolist(),
        "camera_to_board_euler_xyz_deg": inverse_angles.tolist(),
        "board_origin_depth_mm": float(translation[2]),
        "board_origin_distance_mm": distance,
        "board_plane_tilt_deg": tilt,
        "reprojection_rms_px": rms_px,
        "reprojection_max_px": max_px,
    }
    result_path = output_dir / "pose_result.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n位姿图：{overlay_path}\n位姿数据：{result_path}")
    if os.name == "nt":
        try:
            os.startfile(overlay_path)
        except OSError:
            print("请在文件资源管理器中打开已保存的位姿图。")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("\n已结束。") from None
    except (OSError, ValueError, cv2.error) as exc:
        raise SystemExit(f"\n运行失败：{exc}") from None
