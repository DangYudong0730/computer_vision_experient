"""实验 9：对两张图分别使用两组阈值进行 Harris 角点检测。"""

import argparse
from pathlib import Path

import cv2
import numpy as np


THRESHOLD_RATIOS = (0.01, 0.05)


def prompt_image_path(default_name):
    """读取粘贴的路径，按 Enter 使用当前目录下的默认文件名。"""
    try:
        value = input(f"请输入 {default_name} 的图像路径（回车使用默认文件名）：").strip()
    except EOFError:
        return Path(default_name)

    # Windows 的“复制文件地址”可能会在路径两侧加上双引号。
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        value = value[1:-1]

    return Path(value or default_name).expanduser()


def read_image(path):
    """读取彩色图像，支持含中文的路径。"""
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise ValueError(f"无法解码图像：{path}")
    return image


def harris_response(image):
    """将 BGR 图像转为灰度，计算每个像素的 Harris 响应值。"""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return cv2.cornerHarris(gray, blockSize=2, ksize=3, k=0.04)


def find_corners(response, ratio):
    """按相对阈值筛选响应，并在 5×5 邻域内保留局部峰值。"""
    peak = float(response.max())
    if peak <= 0:
        return np.empty((0, 2), dtype=np.int32)

    kernel = np.ones((5, 5), dtype=np.uint8)
    local_max = cv2.dilate(response, kernel)
    mask = (response > ratio * peak) & (response == local_max)

    # 并列峰值可能形成相邻像素块，每个连通块只保留一点。
    _, labels = cv2.connectedComponents(mask.astype(np.uint8))
    y, x = np.nonzero(mask)
    _, indices = np.unique(labels[y, x], return_index=True)
    return np.column_stack((x[indices], y[indices])).astype(np.int32)


def mark_corners(image, corners):
    marked = image.copy()
    for x, y in corners:
        cv2.circle(marked, (int(x), int(y)), 4, (0, 0, 255), 1, cv2.LINE_AA)
    return marked


def make_preview(image, title):
    """在统一尺寸的预览区中等比缩放图像，并标明实验条件。"""
    panel_width, panel_height, title_height = 520, 330, 32
    height, width = image.shape[:2]
    scale = min(panel_width / width, panel_height / height, 1.0)
    new_width = max(1, round(width * scale))
    new_height = max(1, round(height * scale))
    resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)

    panel = np.full((panel_height + title_height, panel_width, 3), 30, np.uint8)
    x = (panel_width - new_width) // 2
    y = title_height + (panel_height - new_height) // 2
    panel[y:y + new_height, x:x + new_width] = resized
    cv2.putText(panel, title, (10, 22), cv2.FONT_HERSHEY_SIMPLEX,
                0.52, (255, 255, 255), 1, cv2.LINE_AA)
    return panel


def main():
    parser = argparse.ArgumentParser(description="Harris 角点检测实验")
    parser.add_argument("left", nargs="?", type=Path, help="left01.jpg 的路径，省略时提示输入")
    parser.add_argument("other", nargs="?", type=Path, help="harmadik2.jpg 的路径，省略时提示输入")
    parser.add_argument("--output", default="harris_results", type=Path, help="结果目录")
    parser.add_argument("--no-show", action="store_true", help="只保存图片，不弹出窗口")
    args = parser.parse_args()
    input_paths = (
        args.left if args.left is not None else prompt_image_path("left01.jpg"),
        args.other if args.other is not None else prompt_image_path("harmadik2.jpg"),
    )

    try:
        images = [read_image(path) for path in input_paths]
        args.output.mkdir(parents=True, exist_ok=True)
        preview_rows = []

        for number, (path, image) in enumerate(zip(input_paths, images), start=1):
            response = harris_response(image)
            panels = []
            for ratio in THRESHOLD_RATIOS:
                corners = find_corners(response, ratio)
                marked = mark_corners(image, corners)
                output_path = args.output / f"{number}_{path.stem}_harris_{ratio:.2f}.png"
                ok, encoded = cv2.imencode(".png", marked)
                if not ok:
                    raise ValueError(f"无法编码结果：{output_path}")
                encoded.tofile(output_path)
                print(f"{path.name}  阈值比例={ratio:.2f}  角点数={len(corners)}  {output_path}")

                if not args.no_show:
                    title = f"Image {number} | threshold {ratio:.2f} | {len(corners)} corners"
                    panels.append(make_preview(marked, title))

            if panels:
                preview_rows.append(np.hstack(panels))

        if not args.no_show:
            window = "Harris corner detection - press any key to close"
            cv2.namedWindow(window, cv2.WINDOW_NORMAL)
            cv2.imshow(window, np.vstack(preview_rows))
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    except (OSError, ValueError, cv2.error) as error:
        parser.exit(1, f"运行失败：{error}\n")


if __name__ == "__main__":
    main()
