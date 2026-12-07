from pathlib import Path

import cv2
import numpy as np


# ================= 修改这里 =================

# 原始参考图像
REFERENCE_PATH = r"E:\Desktop\computer_vision_experient\images\lena.jpg"

# 待评价图像，例如经过压缩或加噪后的图像
TEST_PATH = r"E:\Desktop\computer_vision_experient\images\lena_l.jpg"

# True：按照灰度图计算，与你提供的公式对应
# False：使用彩色图像的全部三个通道计算
USE_GRAYSCALE = False

# ============================================


def read_image(path):
    """读取图像，支持中文路径。"""
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")

    image = cv2.imdecode(
        np.fromfile(str(path), dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    if image is None:
        raise ValueError(f"图像读取失败：{path}")

    return image


def calculate_mse_psnr(reference, test):
    """计算均方误差 MSE 和峰值信噪比 PSNR。"""
    if reference.shape != test.shape:
        raise ValueError(
            "两幅图像的尺寸或通道数不一致，无法逐像素比较。\n"
            f"参考图像形状：{reference.shape}\n"
            f"待评价图像形状：{test.shape}"
        )

    # 转为浮点数，避免 uint8 做减法或平方时溢出
    reference = reference.astype(np.float64)
    test = test.astype(np.float64)

    # MSE：像素差的平方取平均
    mse = float(np.mean((reference - test) ** 2))

    # 两幅图像完全相同时，MSE = 0，PSNR 为正无穷
    if mse == 0:
        return mse, float("inf")

    # 本程序读取的是 8 位图像，最大可能像素值为 255
    max_pixel = 255.0
    psnr = 10.0 * np.log10((max_pixel ** 2) / mse)

    return mse, float(psnr)


def main():
    reference = read_image(REFERENCE_PATH)
    test = read_image(TEST_PATH)

    if USE_GRAYSCALE:
        reference = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
        test = cv2.cvtColor(test, cv2.COLOR_BGR2GRAY)

    mse, psnr = calculate_mse_psnr(reference, test)

    print("=" * 50)
    print(f"原始参考图像：{Path(REFERENCE_PATH).name}")
    print(f"待评价图像：{Path(TEST_PATH).name}")
    print(f"计算方式：{'灰度图像' if USE_GRAYSCALE else '彩色三通道'}")
    print("-" * 50)
    print(f"① 两幅图像的均方误差 MSE：{mse:.6f}")

    if np.isinf(psnr):
        print("② 待评价图像的峰值信噪比 PSNR：+∞ dB")
        print("参与计算的像素数值完全一致。")
    else:
        print(f"② 待评价图像的峰值信噪比 PSNR：{psnr:.4f} dB")

    print("=" * 50)


if __name__ == "__main__":
    main()