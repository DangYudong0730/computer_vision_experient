from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np


# 把下面两条路径改成你电脑上的实际路径
IMAGE_PATHS = [
    Path(r"E:\Desktop\computer_vision_experient\images\calib\left\left01.jpg"),
    Path(r"E:\Desktop\computer_vision_experient\images\harmadik2.jpg"),
]


def main():
    sift = cv2.SIFT_create()
    orb = cv2.ORB_create(nfeatures=500)

    for path in IMAGE_PATHS:
        # 先读取文件字节，再用 OpenCV 解码，兼容中文路径
        try:
            data = path.read_bytes()
        except OSError as error:
            print(f"无法读取图片 {path}，请检查路径。{error}")
            continue

        image = None
        if data:
            image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            print(f"无法解码图片 {path}，请检查文件格式或文件是否损坏。")
            continue

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        figure, axes = plt.subplots(1, 2, figsize=(12, 6), layout="constrained")
        figure.suptitle(path.name)

        for axis, (name, detector) in zip(axes, [("SIFT", sift), ("ORB", orb)]):
            keypoints = detector.detect(gray, None)

            # 在原图上用绿色小圆圈标记特征点
            marked = cv2.drawKeypoints(image, keypoints, None, color=(0, 255, 0))
            axis.imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
            axis.set_title(f"{name} ({len(keypoints)} keypoints)")
            axis.axis("off")
            print(f"{path.name} | {name} 检测到 {len(keypoints)} 个特征点")

    plt.show()


if __name__ == "__main__":
    main()