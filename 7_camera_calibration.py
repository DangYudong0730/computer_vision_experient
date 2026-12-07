"""用 8×8 方格棋盘标定普通针孔相机。

安装：python -m pip install opencv-python-headless numpy
运行：python 7_camera_calibration.py "D:\\标定照片" --square-mm 25
也可以直接运行脚本，再按提示输入图片文件夹和单格边长（mm）。
"""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np


PATTERN_SIZE = (7, 7)  # OpenCV 需要的是内角点数：(列数, 行数)
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def positive_mm(value):
    try:
        length = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("边长应为数字，例如 25 或 24.8。") from error
    if not math.isfinite(length) or length <= 0:
        raise argparse.ArgumentTypeError("边长应为大于 0 的有限数值。")
    return length


def find_corners(gray):
    flags = cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_ACCURACY
    found, corners = cv2.findChessboardCornersSB(gray, PATTERN_SIZE, flags)
    if found:
        return corners

    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    found, corners = cv2.findChessboardCorners(gray, PATTERN_SIZE, flags)
    if not found:
        return None
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    return cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), criteria)


def read_observations(folder, check_only):
    paths = sorted(
        path for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )
    if not paths:
        raise ValueError(f"文件夹中没有可读取的图片：{folder}")

    image_size = None
    observations = {}
    for path in paths:
        # 通过字节解码，支持 Windows 上带中文的文件名。
        try:
            image_bytes = np.fromfile(path, dtype=np.uint8)
            gray = cv2.imdecode(
                image_bytes, cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION
            ) if image_bytes.size else None
        except (OSError, cv2.error):
            gray = None

        if gray is None:
            print(f"[跳过] {path.name}：图片无法解码。")
            continue
        corners = find_corners(gray)
        if corners is None:
            print(f"[跳过] {path.name}：未找到完整的 7×7 内角点。")
            continue

        height, width = gray.shape
        size = (width, height)
        if not check_only and observations:
            if size != image_size:
                raise ValueError(
                    f"{path.name} 的分辨率为 {width}×{height}，"
                    f"此前照片为 {image_size[0]}×{image_size[1]}。"
                    "请把同一原始分辨率的照片放在同一组。"
                )
            if any(np.array_equal(corners, previous) for previous in observations.values()):
                print(f"[跳过] {path.name}：角点与已有照片完全相同。")
                continue

        image_size = size
        observations[path.name] = corners
        print(f"[成功] {path.name}：{len(corners)} 个内角点，{width}×{height} px。")
    return image_size, observations


def calibrate(image_size, observations, square_mm):
    cols, rows = PATTERN_SIZE
    # 棋盘在 Z=0 平面，相邻内角点相距一个实测边长。
    object_points = np.zeros((rows * cols, 3), dtype=np.float32)
    object_points[:, :2] = np.indices((rows, cols))[::-1].reshape(2, -1).T * square_mm

    image_points = list(observations.values())
    board_points = [object_points] * len(image_points)
    rms_px, camera_matrix, dist, rvecs, tvecs = cv2.calibrateCamera(
        board_points, image_points, image_size, None, None
    )
    if not (
        math.isfinite(rms_px)
        and np.isfinite(camera_matrix).all()
        and np.isfinite(dist).all()
    ):
        raise ValueError("标定结果包含无效值，请补拍不同倾斜角度的清晰照片。")

    result = {
        "image_size_px": list(image_size),  # [width, height]
        "inner_corners_cols_rows": list(PATTERN_SIZE),
        "square_size_mm": square_mm,
        "camera_matrix": camera_matrix.tolist(),
        "distortion_order": ["k1", "k2", "p1", "p2", "k3"],
        "distortion_coefficients": dist.ravel().tolist(),
        "overall_reprojection_rms_px": float(rms_px),
        "extrinsic_convention": "P_camera_mm = R @ P_board_mm + t_mm",
        "views": {},
    }

    for (filename, measured), rvec, tvec in zip(observations.items(), rvecs, tvecs):
        rotation, _ = cv2.Rodrigues(rvec)
        projected, _ = cv2.projectPoints(object_points, rvec, tvec, camera_matrix, dist)
        delta = measured.reshape(-1, 2) - projected.reshape(-1, 2)
        view_rms = float(np.sqrt(np.mean(np.sum(delta ** 2, axis=1))))
        result["views"][filename] = {
            "rvec": rvec.ravel().tolist(),  # Rodrigues 旋转向量
            "R": rotation.tolist(),
            "t_mm": tvec.ravel().tolist(),
            "board_origin_image_px": measured[0, 0].tolist(),
            "reprojection_rms_px": view_rms,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description="用 8×8 方格棋盘照片标定相机。")
    parser.add_argument("image_folder", nargs="?", type=Path, help="标定照片文件夹")
    parser.add_argument("--square-mm", type=positive_mm, help="实测单格边长，单位 mm")
    parser.add_argument("--output", type=Path, help="结果 JSON 的保存路径")
    parser.add_argument("--check-only", action="store_true", help="仅检查角点，无需输入边长")
    args = parser.parse_args()

    try:
        folder = args.image_folder
        if folder is None:
            folder_text = input("请输入棋盘照片文件夹：").strip().strip('"')
            if not folder_text:
                raise ValueError("请输入照片文件夹路径。")
            folder = Path(folder_text)
        folder = folder.expanduser()
        if not folder.is_dir():
            raise ValueError(f"文件夹不存在：{folder}")

        square_mm = args.square_mm
        if not args.check_only and square_mm is None:
            square_mm = positive_mm(input("请输入实测单格边长（mm）：").strip())

        image_size, observations = read_observations(folder, args.check_only)
        if args.check_only:
            print(f"检测成功 {len(observations)} 张。")
            return 0 if observations else 1
        if len(observations) < 3:
            raise ValueError(
                f"只有 {len(observations)} 张有效照片。"
                "请至少提供 3 张不同视角的实拍图，建议拍 15–25 张。"
            )

        result = calibrate(image_size, observations, square_mm)
        output_path = args.output or folder / "calibration_result.json"
        result_text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        output_path.write_text(result_text + "\n", encoding="utf-8")
        print(f"有效照片：{len(observations)} 张")
        print("相机内参矩阵 K（像素）：")
        print(np.asarray(result["camera_matrix"]))
        print(f"整体重投影 RMS：{result['overall_reprojection_rms_px']:.3f} px")
        print(f"畸变系数和每张照片的外参已保存到：{output_path.resolve()}")
        return 0
    except (ValueError, OSError, EOFError, argparse.ArgumentTypeError, cv2.error) as error:
        parser.exit(1, f"错误：{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
