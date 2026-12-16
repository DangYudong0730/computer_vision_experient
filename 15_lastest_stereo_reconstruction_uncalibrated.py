# -*- coding: utf-8 -*-
"""实验 15：只输入左右两张图，用近似内参重建相对尺度的彩色点云。"""

from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp
import math
import sys

try:
    import cv2
    import numpy as np
except ImportError as error:
    raise SystemExit(
        '缺少依赖，请执行：python -m pip install "opencv-python-headless>=4.8,<5" numpy'
    ) from error


# 近似模型：两相机内参相同、主点位于图像中心、像素为正方形、忽略畸变。
HORIZONTAL_FOV_DEG = 60.0
MIN_INLIERS = 25


def read_image(side, expected_shape=None):
    """从终端接受路径。Path 读字节再解码，兼容 Windows 中文路径。"""
    while True:
        entered = input(f"请输入{side}图文件路径：").strip()
        if len(entered) >= 2 and entered[0] == entered[-1] and entered[0] in "\"'":
            entered = entered[1:-1]
        if not entered:
            print("请输入图片路径，可直接将图片拖入终端。")
            continue

        path = Path(entered).expanduser()
        try:
            data = np.frombuffer(path.read_bytes(), dtype=np.uint8)
            image = cv2.imdecode(data, cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
            if image is None:
                raise ValueError("无法解码图片")
            if min(image.shape[:2]) < 32 or image.shape[1] < 64:
                raise ValueError("图片太小，至少需要 64×32 像素")
            if expected_shape is not None and image.shape != expected_shape:
                raise ValueError("左右图尺寸必须一致，请检查是否输入了同一组图片")
        except (OSError, ValueError, cv2.error) as error:
            print(f"读取失败：{error}。请重新输入。")
            continue
        return path.resolve(), image


def save_png(path, image):
    """路径通过 Path 写入，避免 OpenCV 文件接口的 Unicode 路径限制。"""
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError(f"无法编码图片：{path.name}")
    path.write_bytes(encoded.tobytes())


def find_correspondences(left, right, output):
    """SIFT + 比值检验 + 基础矩阵 RANSAC，返回同名像素坐标。"""
    sift = cv2.SIFT_create(nfeatures=5000)
    left_gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
    right_gray = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)
    keys_l, desc_l = sift.detectAndCompute(left_gray, None)
    keys_r, desc_r = sift.detectAndCompute(right_gray, None)
    if desc_l is None or desc_r is None or min(len(desc_l), len(desc_r)) < 2:
        raise RuntimeError("图片中的可匹配特征太少，请选用有纹理且重叠充分的左右图。")

    matcher = cv2.BFMatcher(cv2.NORM_L2)
    neighbors = matcher.knnMatch(desc_l, desc_r, k=2)
    reverse = {m.queryIdx: m.trainIdx for m in matcher.match(desc_r, desc_l)}
    matches = [
        near for near, second in neighbors
        if near.distance < 0.75 * second.distance
        and reverse.get(near.trainIdx) == near.queryIdx
    ]
    if len(matches) < MIN_INLIERS:
        raise RuntimeError(f"可靠的特征匹配太少，共 {len(matches)} 对。")

    points_l = np.float32([keys_l[m.queryIdx].pt for m in matches])
    points_r = np.float32([keys_r[m.trainIdx].pt for m in matches])
    _, mask = cv2.findFundamentalMat(
        points_l, points_r, cv2.FM_RANSAC, 1.25, 0.999, 10000
    )
    if mask is None:
        raise RuntimeError("无法从匹配点估计基础矩阵。")
    inliers = mask.ravel().astype(bool)
    indices = np.flatnonzero(inliers)
    if len(indices) < MIN_INLIERS:
        raise RuntimeError(f"符合极线几何的匹配点太少，共 {len(indices)} 对。")

    # 只绘制一部分有效匹配，避免连线遮住整幅图。
    displayed = indices[np.linspace(0, len(indices) - 1, min(65, len(indices)), dtype=int)]
    match_image = cv2.drawMatches(
        left, keys_l, right, keys_r, [matches[i] for i in displayed], None,
        matchColor=(60, 225, 100), flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS,
    )
    save_png(output / "01_feature_matches.png", match_image)
    print(f"基础矩阵内点数：{len(indices)} / {len(matches)}")
    return points_l[inliers], points_r[inliers]


def rectify_pair(left, right, points_l, points_r):
    """已水平对齐时保留原像素，否则由近似内参估计相对位姿并校正。"""
    height, width = left.shape[:2]
    cx, cy = (width - 1) / 2, (height - 1) / 2
    focal = width / (2.0 * math.tan(math.radians(HORIZONTAL_FOV_DEG / 2.0)))
    camera_matrix = np.array([[focal, 0, cx], [0, focal, cy], [0, 0, 1]])
    initial_y_error = np.abs(points_l[:, 1] - points_r[:, 1])
    if np.median(initial_y_error) <= 0.35 and np.percentile(initial_y_error, 90) <= 0.85:
        disparity = points_l[:, 0] - points_r[:, 0]
        center = float(np.median(disparity))
        if abs(center) < 1.5 or np.mean(disparity * center > 0) < 0.8:
            raise RuntimeError("图像已经接近水平对齐，但横向视差太小或方向不一致。")

        # 设基线长度为 1，主点重合。允许有符号视差 d，Z = f / |d|。
        sign = math.copysign(1.0, center)
        q = np.array([[1, 0, 0, -cx], [0, 1, 0, -cy],
                      [0, 0, 0, focal], [0, 0, sign, 0]], dtype=np.float64)
        valid = np.ones((height, width), dtype=bool)
        return left, right, valid, valid, points_l, points_r, q, "原图已水平对齐", focal

    essential, ransac_mask = cv2.findEssentialMat(
        points_l, points_r, camera_matrix, method=cv2.RANSAC, prob=0.999, threshold=1.0
    )
    if essential is None or essential.shape != (3, 3) or ransac_mask is None:
        raise RuntimeError("近似内参下无法估计本质矩阵。请检查图片是否来自同一场景。")
    # 选择让足够多三角化点同时落在两相机前方的相对位姿。
    count, rotation, translation, _, _ = cv2.recoverPose(
        essential, points_l, points_r, camera_matrix,
        distanceThresh=1000.0, mask=ransac_mask.copy(),
    )
    if count < max(MIN_INLIERS, np.count_nonzero(ransac_mask) * 0.5):
        raise RuntimeError("相对位姿估计不稳定，图片可能重叠不足，或主要是相机转动。")

    size = (width, height)
    r_l, r_r, p_l, p_r, q, _, _ = cv2.stereoRectify(
        camera_matrix, None, camera_matrix, None, size, rotation, translation,
        flags=cv2.CALIB_ZERO_DISPARITY, alpha=0,
    )
    if abs(p_r[1, 3]) >= abs(p_r[0, 3]):
        raise RuntimeError("估计得到的基线主要为竖向，请使用横向拍摄的左右图对。")

    def warp_view(image, source, rot, projection):
        map_x, map_y = cv2.initUndistortRectifyMap(
            camera_matrix, None, rot, projection, size, cv2.CV_32FC1
        )
        rectified = cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR)
        pixels = cv2.undistortPoints(
            source[:, None], camera_matrix, None, R=rot, P=projection
        ).reshape(-1, 2)
        valid = (
            (map_x >= 0) & (map_x <= width - 1) & (map_y >= 0) & (map_y <= height - 1)
        )
        return rectified, valid, pixels

    rect_l, valid_l, pixels_l = warp_view(left, points_l, r_l, p_l)
    rect_r, valid_r, pixels_r = warp_view(right, points_r, r_r, p_r)
    return (
        rect_l, rect_r, valid_l, valid_r, pixels_l, pixels_r, q,
        "估计相对位姿后重新做立体校正", float(p_l[0, 0]),
    )


def compute_disparity(left, right, mask_l, mask_r, sample, q):
    """从稀疏匹配推断视差范围，用两次 SGBM 做左右一致性检查。"""
    width = left.shape[1]
    low, high = np.percentile(sample, [1, 99])
    margin = max(8.0, 0.15 * (high - low))
    minimum = max(-width + 1, math.floor(low - margin))
    maximum = min(width - 1, math.ceil(high + margin))
    num_disparities = 16 * max(1, math.ceil((maximum - minimum + 1) / 16))
    left_gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
    right_gray = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)
    block_size = 5

    def match(first, second, min_disparity):
        # OpenCV 的 SGBM 输出按 16 倍定点数存储；还原为像素单位。
        if width - max(min_disparity + num_disparities, 0) + min(min_disparity, 0) <= block_size:
            raise RuntimeError("视差搜索范围相对图像过宽，请选用重叠区域更多的图像。")
        matcher = cv2.StereoSGBM_create(
            minDisparity=min_disparity, numDisparities=num_disparities,
            blockSize=block_size, P1=8 * block_size**2, P2=32 * block_size**2,
            uniquenessRatio=10, speckleWindowSize=80, speckleRange=2,
            disp12MaxDiff=1, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
        )
        return matcher.compute(first, second).astype(np.float32) / 16.0

    disparity = match(left_gray, right_gray, minimum)
    reverse_min = -(minimum + num_disparities - 1)
    reverse = match(right_gray, left_gray, reverse_min)
    # 校验左图像素 (x, y) 对应到右图 (x - d, y)，两方向视差之和应接近零。
    rows, columns = np.ogrid[:left.shape[0], :width]
    target = np.rint(columns - disparity).astype(np.int32)
    inside = (target >= 0) & (target < width)
    target = np.clip(target, 0, width - 1)
    back = reverse[rows, target]
    window = np.ones((block_size, block_size), dtype=np.uint8)
    safe_l = cv2.erode(mask_l.astype(np.uint8), window, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    safe_r = cv2.erode(mask_r.astype(np.uint8), window, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    valid = (
        inside & safe_l.astype(bool) & safe_r[rows, target].astype(bool)
        & (disparity > minimum - 1) & (back > reverse_min - 1)
        & (np.abs(disparity + back) <= 1.5)
        & (disparity * q[3, 2] + q[3, 3] > 0.5 * abs(q[3, 2]))
    )
    print(f"左图视差搜索范围：{minimum} 到 {minimum + num_disparities - 1} px")
    return disparity, valid


def save_ply(path, xyz, rgb):
    """二进制小端 PLY，每个顶点包含三维坐标和 RGB 颜色。"""
    vertices = np.empty(len(xyz), dtype=[
        ("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
        ("red", "u1"), ("green", "u1"), ("blue", "u1"),
    ])
    for field, values in zip(("x", "y", "z"), xyz.T):
        vertices[field] = values
    for field, values in zip(("red", "green", "blue"), rgb.T):
        vertices[field] = values
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        "comment approximate reconstruction with unit baseline\n"
        f"element vertex {len(vertices)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    )
    with path.open("wb") as file:
        file.write(header.encode("ascii"))
        vertices.tofile(file)


def reconstruct(left, right, output):
    points_l, points_r = find_correspondences(left, right, output)
    left, right, mask_l, mask_r, pixels_l, pixels_r, q, mode, focal = rectify_pair(
        left, right, points_l, points_r
    )
    height, width = left.shape[:2]
    rectified = np.hstack((left, right))
    for row in range(20, height, max(20, height // 12)):
        cv2.line(rectified, (0, row), (2 * width - 1, row), (0, 220, 0), 1)
    save_png(output / "02_rectified_pair.png", rectified)

    inside = (
        np.isfinite(pixels_l).all(axis=1) & np.isfinite(pixels_r).all(axis=1)
        & ((pixels_l >= 0) & (pixels_l < [width, height])).all(axis=1)
        & ((pixels_r >= 0) & (pixels_r < [width, height])).all(axis=1)
    )
    if np.count_nonzero(inside) < MIN_INLIERS:
        raise RuntimeError("校正后，画面重叠范围内的可靠匹配太少。")
    vertical_error = np.abs(pixels_l[inside, 1] - pixels_r[inside, 1])
    median, p90 = np.percentile(vertical_error, [50, 90])
    print(f"{mode}，对应点纵向误差中位数 {median:.2f} px，P90 {p90:.2f} px。")
    if median > 0.8 or p90 > 2.0:
        raise RuntimeError("校正后纵向误差偏大，请检查校正对照图和图像配对。")

    sparse_disparity = pixels_l[inside, 0] - pixels_r[inside, 0]
    disparity, valid = compute_disparity(left, right, mask_l, mask_r, sparse_disparity, q)
    xyz = cv2.reprojectImageTo3D(disparity, q)
    valid &= np.isfinite(xyz).all(axis=2) & (xyz[:, :, 2] > 0)
    if not np.any(valid):
        raise RuntimeError("没有通过一致性和深度检查的点，无法生成点云。")

    # 彩图用于展示，NPY 保存原始浮点视差（像素），无效位置为 NaN。
    low, high = np.percentile(disparity[valid], [2, 98])
    preview = np.zeros(disparity.shape, dtype=np.uint8)
    preview[valid] = np.rint(
        np.clip((disparity[valid] - low) / max(float(high - low), 1e-6), 0, 1) * 255
    ).astype(np.uint8)
    disparity_color = cv2.applyColorMap(preview, cv2.COLORMAP_TURBO)
    disparity_color[~valid] = 0
    save_png(output / "03_disparity.png", disparity_color)
    np.save(output / "disparity_pixels.npy", np.where(valid, disparity, np.nan))
    save_ply(output / "point_cloud.ply", xyz[valid], left[valid][:, ::-1])
    print(f"生成彩色点云：{np.count_nonzero(valid):,} 点，占左图像素 {np.mean(valid):.1%}。")
    print(f"重投影所用焦距约为 {focal:.2f} px，基线归一为 1，坐标为相对单位。")


def main():
    print("实验 15 · 双目三维重构")
    try:
        left_path, left = read_image("左")
        while True:
            right_path, right = read_image("右", expected_shape=left.shape)
            if right_path != left_path and not np.array_equal(left, right):
                break
            print("两张图内容相同，请重新输入右图。")

        root = Path.cwd() / "stereo_results"
        root.mkdir(exist_ok=True)
        output = Path(mkdtemp(prefix=datetime.now().strftime("%Y%m%d_%H%M%S_"), dir=root))
        print(f"本次结果目录：{output}")
        reconstruct(left, right, output)
    except (KeyboardInterrupt, EOFError):
        print("\n已退出。")
        return 1
    except (OSError, RuntimeError, cv2.error) as error:
        print(f"重构中止：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
