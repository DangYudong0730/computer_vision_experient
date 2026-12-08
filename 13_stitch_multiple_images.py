"""实验 13：使用 OpenCV 将 3 张及以上照片拼接成一张全景图。"""

from pathlib import Path

import cv2
import numpy as np


# 将图片路径填在这里，每行一张。Windows 路径前面加 r，保留反斜杠。
# 相对路径以这个脚本所在目录为起点，也可以直接使用绝对路径。
IMAGE_PATHS = [
    # r"D:\实验13\01.jpg",
    # r"D:\实验13\02.jpg",
    # r"D:\实验13\03.jpg",
    r"E:\Desktop\computer_vision_experient\images\sImages\S1.jpg",
    r"E:\Desktop\computer_vision_experient\images\sImages\S2.jpg",
    r"E:\Desktop\computer_vision_experient\images\sImages\S3.jpg",
    r"E:\Desktop\computer_vision_experient\images\sImages\S5.jpg",
    r"E:\Desktop\computer_vision_experient\images\sImages\S6.jpg"
]

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = SCRIPT_DIR / "panorama_exp13.png"
STITCH_MODE = cv2.Stitcher_PANORAMA  # 相机转动拍摄的全景照片
# 如果素材是同一平面的扫描图或平移裁切图，可以改用 cv2.Stitcher_SCANS。


def read_image(path):
    """先用 Python 读取文件，再用 OpenCV 解码，兼容含中文的路径。"""
    data = path.read_bytes()
    if not data:
        raise ValueError(f"图片文件为空：{path}")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"无法解码图片，请确认文件格式和内容：{path}")
    return image


def stitch_images(paths, mode):
    if len(paths) < 3 or len(set(paths)) != len(paths):
        raise ValueError("请在 IMAGE_PATHS 中填写至少 3 张不同图片的路径。")

    images = [read_image(path) for path in paths]
    stitcher = cv2.Stitcher_create(mode)

    # 1. 检测并匹配特征点，利用重叠区域估计各图像的相对变换。
    status = stitcher.estimateTransform(images)
    errors = {
        cv2.Stitcher_ERR_NEED_MORE_IMGS: "有效匹配不足，请检查重叠区域和画面纹理。",
        cv2.Stitcher_ERR_HOMOGRAPHY_EST_FAIL: "几何变换估计失败，请检查照片是否属于同一场景。",
        cv2.Stitcher_ERR_CAMERA_PARAMS_ADJUST_FAIL: "参数优化失败，请检查是否存在明显视差或误匹配。",
    }
    if status != cv2.Stitcher_OK:
        raise RuntimeError(f"图像配准失败（状态码 {status}）。{errors.get(status, '')}")

    # OpenCV 可能只保留能连通的部分图像。实验要求拼完所选序列，因此检查参与索引。
    used_indices = set(stitcher.component())
    missing_paths = [
        str(path) for index, path in enumerate(paths) if index not in used_indices
    ]
    if missing_paths:
        names = "\n".join(missing_paths)
        raise RuntimeError(f"以下图片未能接入拼接序列，请补充与其重叠的图片：\n{names}")

    # 2. 将已配准的图像投影到同一画布，计算拼接缝并进行融合。
    status, panorama = stitcher.composePanorama()
    if status != cv2.Stitcher_OK or panorama is None:
        raise RuntimeError(f"全景图合成失败（状态码 {status}）。")
    return panorama


def show_panorama(panorama):
    """预览时等比例缩小，避免宽幅全景图超出屏幕。"""
    height, width = panorama.shape[:2]
    scale = min(1.0, 1400 / width, 800 / height)
    preview = panorama
    if scale < 1.0:
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        preview = cv2.resize(panorama, size, interpolation=cv2.INTER_AREA)
    cv2.imshow("Experiment 13 - Panorama", preview)
    print("在全景图窗口按任意键退出。")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def main():
    paths = [(SCRIPT_DIR / Path(path).expanduser()).resolve() for path in IMAGE_PATHS]
    panorama = stitch_images(paths, STITCH_MODE)

    # 3. 保存原尺寸 PNG。先编码再写入，输出路径同样支持中文。
    success, encoded = cv2.imencode(".png", panorama)
    if not success:
        raise RuntimeError("全景图 PNG 编码失败。")
    OUTPUT_PATH.write_bytes(encoded.tobytes())
    height, width = panorama.shape[:2]
    print(f"已拼接 {len(paths)} 张图片，输出尺寸为 {width} × {height} 像素。")
    print(f"全景图已保存：{OUTPUT_PATH}")
    show_panorama(panorama)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, cv2.error) as error:
        raise SystemExit(f"运行失败：{error}") from None
