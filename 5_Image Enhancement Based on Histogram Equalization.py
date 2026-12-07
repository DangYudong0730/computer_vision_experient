import cv2
import matplotlib.pyplot as plt

# 1. 读取图像

image_path = r"E:\Desktop\computer_vision_experient\images\aloeL.jpg"


image = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)

if image is None:
    raise FileNotFoundError(f"无法读取图像，请检查文件路径：{image_path}")

# 2. 进行直方图均衡化，并准备绘图所需的图像
if image.ndim == 2:
    # 灰度图直接均衡化
    original_display = original_gray = image
    enhanced_display = enhanced_gray = cv2.equalizeHist(image)
else:
    # 彩色图只均衡化 YCrCb 空间中的亮度通道 Y，以减少色偏
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
    enhanced = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)

    # 转为 RGB，供 Matplotlib 显示
    original_display = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    enhanced_display = cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB)

    # 分别将实际显示的原图和增强图转为灰度图，用于统计
    original_gray = cv2.cvtColor(original_display, cv2.COLOR_RGB2GRAY)
    enhanced_gray = cv2.cvtColor(enhanced_display, cv2.COLOR_RGB2GRAY)

# 3. 统计每个灰度级（0～255）对应的像素数
original_hist = cv2.calcHist([original_gray], [0], None, [256], [0, 256]).ravel()
enhanced_hist = cv2.calcHist([enhanced_gray], [0], None, [256], [0, 256]).ravel()
max_count = max(original_hist.max(), enhanced_hist.max())

# 4. 上排显示图像，下排显示对应的灰度直方图
fig, axes = plt.subplots(
    2, 2, figsize=(11, 7), gridspec_kw={"height_ratios": [2, 1]}
)

results = [
    (original_display, original_hist, "Original Image", "steelblue"),
    (enhanced_display, enhanced_hist, "Equalized Image", "darkorange"),
]

for col, (display_image, histogram, title, color) in enumerate(results):
    image_ax = axes[0, col]
    image_ax.imshow(display_image, cmap="gray", vmin=0, vmax=255)
    image_ax.set_title(title)
    image_ax.axis("off")

    hist_ax = axes[1, col]
    hist_ax.bar(range(256), histogram, width=1.0, color=color)
    hist_ax.set_title("Grayscale Histogram")
    hist_ax.set_xlabel("Gray Level")
    hist_ax.set_ylabel("Pixel Count")
    hist_ax.set_xlim(-0.5, 255.5)
    hist_ax.set_ylim(0, max_count * 1.05)
    hist_ax.set_xticks([0, 64, 128, 192, 255])

fig.tight_layout()
plt.show()