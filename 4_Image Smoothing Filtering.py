import cv2
import numpy as np
import matplotlib.pyplot as plt

# 修改图片路径
# ORIGINAL_PATH = r"E:\Desktop\computer_vision_experient\images\lena.jpg"      # 原始图像

ORIGINAL_PATH = r"E:\Desktop\b_940595650dc380d2aae21d0da2c9a55c.jpg"


# INPUT_PATH = r"E:\Desktop\computer_vision_experient\images\lena_l.jpg"       # 待去噪图像
INPUT_PATH = r"E:\Desktop\b_940595650dc380d2aae21d0da2c9a55c.jpg"

def read_image(path):
    """读取图片，支持中文路径。"""
    image = cv2.imdecode(
        np.fromfile(path, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )
    if image is None:
        raise ValueError(f"图片读取失败：{path}")
    return image


original = read_image(ORIGINAL_PATH)
image = read_image(INPUT_PATH)

# 三种平滑滤波，均使用 5×5 邻域
mean_result = cv2.blur(image, (5,5))                 # 均值滤波
gaussian_result = cv2.GaussianBlur(image, (1,5), 0)  # 高斯滤波
median_result = cv2.medianBlur(image, 5)              # 中值滤波

# 中文显示设置
plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False

images = [
    original, image,
    mean_result, gaussian_result, median_result
]
titles = [
    "原始图像", "待去噪图像",
    "均值滤波", "高斯滤波", "中值滤波"
]

fig, axes = plt.subplots(2, 3, figsize=(12, 8))

for ax, img, title in zip(axes.flat, images, titles):
    # OpenCV 使用 BGR，Matplotlib 显示需要转换为 RGB
    ax.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    ax.set_title(title)
    ax.axis("off")

axes.flat[5].axis("off")
plt.tight_layout()
plt.show()