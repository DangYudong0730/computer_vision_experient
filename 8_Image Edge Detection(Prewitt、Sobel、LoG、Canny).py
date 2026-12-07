"""实验 8：用 OpenCV 比较 Prewitt、Sobel、LoG 和 Canny 边缘检测。"""

import argparse
from pathlib import Path

import cv2
import numpy as np


DEFAULT_IMAGE = Path(__file__).resolve().parent / "images" / "lena.jpg"
GAUSSIAN_KERNEL = (5, 5)
GAUSSIAN_SIGMA = 1.2
LOG_THRESHOLD = 8.0
CANNY_LOW = 50
CANNY_HIGH = 150


def gradient_image(gx, gy):
    """合成水平和竖直梯度，生成用于显示的 8 位边缘强度图。"""
    magnitude = cv2.magnitude(gx, gy)
    return cv2.normalize(magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)


def log_edges(smoothed):
    """在高斯平滑图上求有符号拉普拉斯，再找横向和纵向零交叉。"""
    response = cv2.Laplacian(smoothed, cv2.CV_32F, ksize=1)
    edges = np.zeros(response.shape, dtype=np.uint8)

    # 转置后用同一段代码检查纵向相邻像素，保留离零更近的一侧。
    for values, mask in ((response, edges), (response.T, edges.T)):
        left, right = values[:, :-1], values[:, 1:]
        changes_sign = (left < 0) != (right < 0)
        crossing = changes_sign & (np.abs(left - right) >= LOG_THRESHOLD)
        closer_left = np.abs(left) <= np.abs(right)
        mask[:, :-1][crossing & closer_left] = 255
        mask[:, 1:][crossing & ~closer_left] = 255

    return edges


def detect_edges(gray):
    # 四个算子使用相同的高斯预处理，便于观察算子本身的差异。
    smoothed = cv2.GaussianBlur(gray, GAUSSIAN_KERNEL, GAUSSIAN_SIGMA)

    prewitt_x = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float32)
    px = cv2.filter2D(smoothed, cv2.CV_32F, prewitt_x)
    py = cv2.filter2D(smoothed, cv2.CV_32F, prewitt_x.T)

    sx = cv2.Sobel(smoothed, cv2.CV_32F, 1, 0, ksize=3)
    sy = cv2.Sobel(smoothed, cv2.CV_32F, 0, 1, ksize=3)

    return {
        "Prewitt": gradient_image(px, py),
        "Sobel": gradient_image(sx, sy),
        "LoG": log_edges(smoothed),
        "Canny": cv2.Canny(smoothed, CANNY_LOW, CANNY_HIGH, L2gradient=True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", type=Path, default=DEFAULT_IMAGE,
                        help="输入图片路径，默认读取脚本旁的 images/lena.jpg")
    parser.add_argument("--out", type=Path, default=Path("edge_results"),
                        help="结果目录，默认是当前工作目录下的 edge_results")
    parser.add_argument("--no-show", action="store_true", help="只保存结果，不弹窗")
    args = parser.parse_args()

    # 从字节读取图片，兼容 Windows 上含中文的路径。
    try:
        data = args.image.read_bytes()
        gray = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    except (OSError, cv2.error) as exc:
        parser.error(f"无法读取图片 {args.image}：{exc}")
    if gray is None:
        parser.error(f"无法解码图片 {args.image}")

    results = detect_edges(gray)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, edges in results.items():
        path = args.out / f"{name.lower()}.png"
        ok, encoded = cv2.imencode(".png", edges)
        if not ok:
            raise OSError(f"无法保存结果：{path}")
        path.write_bytes(encoded.tobytes())
        print(f"{name}: {path.resolve()}")

    if not args.no_show:
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(2, 2, figsize=(9, 8), constrained_layout=True)
        for ax, (name, edges) in zip(axes.flat, results.items()):
            ax.imshow(edges, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            ax.set_title(name)
            ax.axis("off")
        plt.show()


if __name__ == "__main__":
    main()
