from pathlib import Path

import cv2
import numpy as np
import matplotlib.pyplot as plt


# ================= 修改这里的图像路径 =================
IMAGE_PATH = r"E:\Desktop\computer_vision_experient\images/season.jpg"
# ====================================================


def read_image(path):
    """读取图像，支持中文路径。"""
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"图像文件不存在：{path}")

    image = cv2.imdecode(
        np.fromfile(str(path), dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    if image is None:
        raise ValueError("图像读取失败，请检查文件格式或文件是否损坏。")

    return image


def save_image(path, image):
    """以 PNG 格式保存图像，支持中文路径。"""
    success, encoded = cv2.imencode(".png", image)

    if not success:
        raise RuntimeError(f"图像编码失败：{path}")

    encoded.tofile(str(path))


def show_components(title, components):
    """在同一窗口显示三个分量，保留各分量的原始数值范围。"""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    fig.suptitle(title, fontsize=16)

    for ax, (name, channel, max_value) in zip(axes, components):
        display = ax.imshow(
            channel,
            cmap="gray",
            vmin=0,
            vmax=max_value
        )
        ax.set_title(name)
        ax.axis("off")
        fig.colorbar(display, ax=ax, fraction=0.046, pad=0.04)

    fig.tight_layout(rect=[0, 0, 1, 0.92])


def main():
    # OpenCV 默认以 BGR 顺序读取彩色图像
    image_bgr = read_image(IMAGE_PATH)

    # ① 灰度图像
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

    # ② RGB 图像及各分量
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    r, g, b = cv2.split(image_rgb)

    # ③ HSV 图像及各分量
    image_hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(image_hsv)

    # 在原图所在目录下创建输出文件夹
    output_dir = Path(IMAGE_PATH).parent / "opencv_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 保存七张单通道图像，PNG 格式不会损失分量数值
    results = {
        "01_Gray.png": gray,
        "02_RGB_R.png": r,
        "03_RGB_G.png": g,
        "04_RGB_B.png": b,
        "05_HSV_H.png": h,
        "06_HSV_S.png": s,
        "07_HSV_V.png": v,
    }

    for filename, channel in results.items():
        save_image(output_dir / filename, channel)

    # 显示原图和灰度图
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))

    axes[0].imshow(image_rgb)
    axes[0].set_title("Original Image")
    axes[0].axis("off")

    axes[1].imshow(gray, cmap="gray", vmin=0, vmax=255)
    axes[1].set_title("Grayscale")
    axes[1].axis("off")

    fig.tight_layout()

    # 显示 RGB 分量
    show_components(
        "RGB Components",
        [
            ("R - Red", r, 255),
            ("G - Green", g, 255),
            ("B - Blue", b, 255),
        ]
    )

    # 显示 HSV 分量
    show_components(
        "HSV Components",
        [
            ("H - Hue", h, 179),
            ("S - Saturation", s, 255),
            ("V - Value", v, 255),
        ]
    )

    print(f"处理完成！图像尺寸：{image_bgr.shape[1]} × {image_bgr.shape[0]}")
    print(f"结果保存位置：{output_dir.resolve()}")

    plt.show()


if __name__ == "__main__":
    main()