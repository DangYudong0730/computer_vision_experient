"""实验 12：使用 OpenCV 拼接两张图像。修改文件末尾的三个路径后运行。"""

from pathlib import Path

import cv2
import numpy as np


def read_image(filename):
    """读取彩色图像，支持含中文和空格的路径。"""
    path = Path(filename)
    data = path.read_bytes()
    if not data:
        raise ValueError(f"图像文件为空：{path}")

    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"无法解码图像，请检查格式或文件是否损坏：{path}")
    return image


def stitch_images(image1, image2):
    """检测和匹配特征，自动对齐两张图像并融合重叠区域。"""
    stitcher = cv2.Stitcher_create(cv2.Stitcher_PANORAMA)
    status, panorama = stitcher.stitch([image1, image2])
    if status == cv2.Stitcher_OK:
        return panorama

    messages = {
        cv2.Stitcher_ERR_NEED_MORE_IMGS: "有效特征匹配不足，请选用画面重叠明显、纹理清晰的图像。",
        cv2.Stitcher_ERR_HOMOGRAPHY_EST_FAIL: "无法估计图像之间的变换，请检查重叠区域和拍摄角度。",
        cv2.Stitcher_ERR_CAMERA_PARAMS_ADJUST_FAIL: "相机参数优化失败，请尝试拍摄位置和焦距更接近的图像。",
    }
    detail = messages.get(status, "OpenCV 返回了未知的拼接错误。")
    raise RuntimeError(f"拼接失败（错误码 {status}）。{detail}")


def save_image(filename, image):
    """按输出文件的扩展名编码图像，再写入支持中文的路径。"""
    path = Path(filename)
    extension = path.suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("输出文件名请使用 .jpg、.jpeg 或 .png 扩展名。")

    success, encoded = cv2.imencode(extension, image)
    if not success:
        raise RuntimeError(f"全景图编码失败：{path}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded.tobytes())


def main(image1_path, image2_path, output_path):
    # 读取两张具有重叠区域的图像，保留彩色信息用于融合。
    image1 = read_image(image1_path)
    image2 = read_image(image2_path)

    # OpenCV 会根据匹配关系估计布局，自动对齐和融合。
    panorama = stitch_images(image1, image2)

    # 先保存全分辨率结果，再打开窗口方便查看。
    save_image(output_path, panorama)
    height, width = panorama.shape[:2]
    print(f"拼接成功，输出尺寸为 {width} × {height} 像素。")
    print(f"全景图已保存到 {Path(output_path).resolve()}")
    print("在全景图窗口内按任意键退出。")

    window_name = "Experiment 12 - Panorama"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    scale = min(1.0, 1200 / width, 750 / height)
    cv2.resizeWindow(window_name, max(1, round(width * scale)), max(1, round(height * scale)))
    cv2.imshow(window_name, panorama)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    # ===== 只需要修改下面三个路径（前面的 r 请保留） =====
    IMAGE1_PATH = r"E:\Desktop\computer_vision_experient\records\experiment_12(自己找的图7).jpg"
    IMAGE2_PATH = r"E:\Desktop\computer_vision_experient\records\experiment_12(自己找的图6).jpg"
    OUTPUT_PATH = r"E:\Desktop\computer_vision_experient\images\输出\panorama.png"

    try:
        main(IMAGE1_PATH, IMAGE2_PATH, OUTPUT_PATH)
    except (OSError, ValueError, RuntimeError, cv2.error) as error:
        raise SystemExit(f"运行失败：{error}") from None
