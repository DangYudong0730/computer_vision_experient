"""用 8×8 方格棋盘标定普通针孔相机。

安装：python -m pip install opencv-python-headless numpy
运行：python camera_calibration.py "D:\\标定照片" --square-mm 25
也可以直接运行脚本，再按提示输入图片文件夹和单格边长（mm）。
标注图保存到照片文件夹下的 annotated_corners 子目录。
使用 --check-only 可只输出角点和坐标方向，无需输入边长。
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


def read_image(path, flags):
    # 通过字节解码，支持 Windows 上带中文的文件名，并保留原始像素方向。
    try:
        image_bytes = np.fromfile(path, dtype=np.uint8)
        if image_bytes.size:
            return cv2.imdecode(image_bytes, flags | cv2.IMREAD_IGNORE_ORIENTATION)
    except (OSError, cv2.error):
        pass
    return None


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
        gray = read_image(path, cv2.IMREAD_GRAYSCALE)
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


def draw_annotation(image, corners, rms_px=None):
    cols, rows = PATTERN_SIZE
    height, width = image.shape[:2]
    scale = max(0.5, min(height, width) / 900)
    radius = max(2, round(3 * scale))
    thickness = max(1, round(2 * scale))
    font = cv2.FONT_HERSHEY_SIMPLEX
    outline = (20, 20, 20)
    line_type = cv2.LINE_AA
    grid = corners.reshape(rows, cols, 2)
    origin = tuple(np.rint(grid[0, 0]).astype(int))

    # 从原点沿第一行／第一列绘制方向，箭头在两个角点之间结束。
    axis_colors = (
        ("+X", grid[0, 2], (40, 80, 255)),
        ("+Y", grid[2, 0], (75, 245, 105)),
    )
    origin_color = (35, 220, 255)
    labels = [("O", origin, origin_color)]
    for label, point, color in axis_colors:
        tip = tuple(np.rint(grid[0, 0] + 0.8 * (point - grid[0, 0])).astype(int))
        cv2.arrowedLine(image, origin, tip, outline, thickness + 2, line_type, tipLength=0.18)
        cv2.arrowedLine(image, origin, tip, color, thickness, line_type, tipLength=0.18)
        labels.append((label, tip, color))

    for point in np.rint(grid.reshape(-1, 2)).astype(int):
        center = tuple(point)
        cv2.circle(image, center, radius + thickness, outline, -1, line_type)
        cv2.circle(image, center, radius, (240, 225, 30), -1, line_type)
    cv2.circle(image, origin, radius + thickness * 2, outline, thickness + 2, line_type)
    cv2.circle(image, origin, radius + thickness * 2, origin_color, thickness, line_type)

    for label, anchor, color in labels:
        text_size, _ = cv2.getTextSize(label, font, 0.65 * scale, thickness)
        label_x = max(0, min(anchor[0] + radius * 3, width - text_size[0]))
        label_y = max(text_size[1], anchor[1] - radius * 3)
        cv2.putText(image, label, (label_x, label_y), font, 0.65 * scale,
                    outline, thickness + 2, line_type)
        cv2.putText(image, label, (label_x, label_y), font, 0.65 * scale,
                    color, thickness, line_type)

    # 信息放在原图下方，角点在输出图里仍对应原始像素坐标。
    info = f"{cols} x {rows} inner corners ({len(corners)})  |  {width} x {height} px"
    status = "Corner check only" if rms_px is None else f"Reprojection RMS: {rms_px:.3f} px"
    footer_scale = min(0.8 * scale, max(width - 12, 1) / max(
        cv2.getTextSize(line, font, 1, thickness)[0][0] for line in (info, status)
    ))
    line_height = max(14, round(30 * footer_scale))
    annotated = cv2.copyMakeBorder(
        image, 0, line_height * 2 + 10, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30)
    )
    for index, line in enumerate((info, status), start=1):
        cv2.putText(annotated, line, (6, height + index * line_height), font, footer_scale,
                    (240, 240, 240), thickness, line_type)
    return annotated


def save_annotations(folder, observations, result):
    if not observations:
        return
    output_dir = folder / "annotated_corners"
    output_dir.mkdir(exist_ok=True)
    for filename, corners in observations.items():
        image = read_image(folder / filename, cv2.IMREAD_COLOR)
        if image is None:
            raise OSError(f"重新读取照片失败，无法生成标注图：{filename}")
        rms_px = None if result is None else result["views"][filename]["reprojection_rms_px"]
        annotated = draw_annotation(image, corners, rms_px)
        success, encoded = cv2.imencode(".png", annotated)
        if not success:
            raise OSError(f"无法编码标注图：{filename}")
        (output_dir / f"{filename}.corners.png").write_bytes(encoded.tobytes())
    print(f"角点标注图已保存到：{output_dir.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="用 8×8 方格棋盘照片标定相机。")
    parser.add_argument("image_folder", nargs="?", type=Path, help="标定照片文件夹")
    parser.add_argument("--square-mm", type=positive_mm, help="实测单格边长，单位 mm")
    parser.add_argument("--output", type=Path, help="结果 JSON 的保存路径")
    parser.add_argument("--check-only", action="store_true", help="只检测角点并保存标注图，无需边长")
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
            save_annotations(folder, observations, None)
            print(f"检测成功 {len(observations)} 张。")
            return 0 if observations else 1
        if len(observations) < 3:
            save_annotations(folder, observations, None)
            raise ValueError(
                f"只有 {len(observations)} 张有效照片。"
                "请至少提供 3 张不同视角的实拍图，建议拍 15–25 张。"
            )

        result = calibrate(image_size, observations, square_mm)
        save_annotations(folder, observations, result)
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
