"""
实验 17：多图三维重构

安装：python -m pip install pycolmap==4.2.1
运行：python experiment17_multiview_reconstruction.py
输入：同一物体或静态场景的多张照片。运行后粘贴图片目录，或按回车打开目录选择窗口。
输出：彩色稀疏点云与 COLMAP 相机模型；可选 CUDA 稠密点云和 Poisson 三角网格。
未提供标定尺度、基线或控制点时，重建坐标没有绝对长度单位。
"""

import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".ppm", ".pgm"}
CPU_THREADS = min(8, os.cpu_count() or 1)
DENSE_MAX_IMAGE_SIZE = 1600  # 稠密阶段图像长边上限。显存不足时可将其调低。


def path_from_input(value):
    """允许粘贴文件资源管理器中复制的、带一对引号的路径。"""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return Path(os.path.expandvars(value)).expanduser().resolve()


def open_folder_dialog():
    """无桌面或未安装 Tk 时，仍可在命令行粘贴路径。"""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        print("当前 Python 缺少 Tk，请直接粘贴目录路径。")
        return ""

    try:
        root = tk.Tk()
    except tk.TclError:
        print("当前环境无法打开目录窗口，请直接粘贴目录路径。")
        return ""

    try:
        root.withdraw()
        return filedialog.askdirectory(parent=root, title="选择多视角照片数据集", mustexist=True)
    finally:
        root.destroy()


def choose_dataset():
    while True:
        value = input("请输入图片目录（回车打开目录窗口）：").strip()
        value = value or open_folder_dialog()
        if not value:
            continue

        directory = path_from_input(value)
        if not directory.is_dir():
            print(f"目录不存在：{directory}")
            continue

        # 传入相对路径清单，COLMAP 只读取受支持的图片，跳过 .par 等数据集附带文件。
        image_names = sorted(
            image.relative_to(directory).as_posix()
            for image in directory.rglob("*")
            if image.suffix.lower() in IMAGE_EXTENSIONS and image.is_file()
        )
        if len(image_names) < 3:
            print(f"只找到 {len(image_names)} 张图片，请选择含至少 3 张多视角照片的目录。")
            continue
        return directory, image_names


def reconstruct_sparse(pycolmap, dataset, image_names, result_dir, camera_mode):
    database = result_dir / "database.db"
    models_dir = result_dir / "sfm_models"
    models_dir.mkdir()

    print("\n[1/3] 提取 SIFT 特征", flush=True)
    pycolmap.extract_features(
        database,
        dataset,
        image_names=image_names,
        camera_mode=camera_mode,
        extraction_options=pycolmap.FeatureExtractionOptions(num_threads=CPU_THREADS),
        device=pycolmap.Device.cpu,
    )

    print("\n[2/3] 对图像全配对匹配，并进行几何验证", flush=True)
    pycolmap.match_exhaustive(
        database,
        matching_options=pycolmap.FeatureMatchingOptions(num_threads=CPU_THREADS),
        device=pycolmap.Device.cpu,
    )

    print("\n[3/3] 增量式 SfM：相机位姿估计、三角化和光束法平差", flush=True)
    options = pycolmap.IncrementalPipelineOptions(num_threads=CPU_THREADS, min_model_size=3)
    models = pycolmap.incremental_mapping(database, dataset, models_dir, options=options)
    candidates = [
        model for model in models.values() if model.num_reg_images() >= 3 and model.num_points3D() > 0
    ]
    if not candidates:
        raise RuntimeError("未重建出包含至少 3 个已注册视角的模型。请检查相邻照片是否有足够重叠、视差和纹理。")

    # 匹配图不连通时，SfM 可能返回多个坐标独立的模型。选注册视角最多的模型。
    best_model = max(candidates, key=lambda model: (model.num_reg_images(), model.num_points3D()))
    sparse_dir = result_dir / "sparse"
    sparse_dir.mkdir()
    best_model.write(sparse_dir)
    best_model.export_PLY(result_dir / "sparse_cloud.ply")
    return best_model, sparse_dir


def choose_colmap_executable():
    """Windows 解压版可直接输入解压目录，程序寻找其中的 bin/colmap.exe。"""
    executable = shutil.which("colmap.exe" if os.name == "nt" else "colmap")
    if executable:
        print(f"PATH 中的 COLMAP：{executable}")
    enter_action = "回车使用 PATH 中的程序" if executable else "回车仅保留稀疏结果"

    while True:
        value = input(f"请输入 CUDA 版 COLMAP 的解压目录或可执行文件路径（{enter_action}）：")
        if not value.strip():
            return Path(executable).resolve() if executable else None
        path = path_from_input(value)
        if os.name == "nt":
            candidates = (path / "bin" / "colmap.exe", path / "colmap.exe") if path.is_dir() else (path,)
            for candidate in candidates:
                if candidate.is_file() and candidate.suffix.lower() == ".exe":
                    return candidate
        elif path.is_file() and os.access(path, os.X_OK):
            return path
        print("未找到 COLMAP 可执行文件，请重新输入。")


def count_ply_element(path, element):
    """验证 PLY 中是否真的有点或面，避免把空文件当作成功结果。"""
    prefix = f"element {element} ".encode("ascii")
    with path.open("rb") as ply_file:
        if ply_file.readline(128).strip() != b"ply":
            raise RuntimeError(f"文件格式无效：{path.name}")
        for line in ply_file:
            if line.strip() == b"end_header":
                break
            if line.startswith(prefix):
                return int(line[len(prefix):].strip())
    return 0


def reconstruct_dense(pycolmap, dataset, sparse_dir, result_dir, colmap_executable):
    workspace = result_dir / "mvs"
    workspace.mkdir()

    # 校正每张已注册图像的畸变，为多视角深度估计准备相机和图像。
    print("\n[MVS 1/4] 生成去畸变图像", flush=True)
    pycolmap.undistort_images(
        workspace,
        sparse_dir,
        dataset,
        num_patch_match_src_images=12,
        undistort_options=pycolmap.UndistortCameraOptions(max_image_size=DENSE_MAX_IMAGE_SIZE),
        num_threads=CPU_THREADS,
    )

    print("\n[MVS 2/4] PatchMatch Stereo：计算各视角的深度图和法线图", flush=True)
    if colmap_executable is None:
        pycolmap.patch_match_stereo(workspace, options=pycolmap.PatchMatchOptions(geom_consistency=True))
    else:
        env = os.environ.copy()
        env["PATH"] = str(colmap_executable.parent) + os.pathsep + env.get("PATH", "")
        subprocess.run(
            [
                str(colmap_executable), "patch_match_stereo",
                "--workspace_path", str(workspace),
                "--workspace_format", "COLMAP",
                "--PatchMatchStereo.geom_consistency", "1",
            ],
            env=env,
            check=True,
        )

    print("\n[MVS 3/4] 融合深度图，生成彩色稠密点云", flush=True)
    dense_cloud = result_dir / "dense_cloud.ply"
    pycolmap.stereo_fusion(
        dense_cloud,
        workspace,
        input_type="geometric",
        output_type="ply",
        options=pycolmap.StereoFusionOptions(num_threads=CPU_THREADS, min_num_pixels=3),
    )
    if count_ply_element(dense_cloud, "vertex") == 0:
        raise RuntimeError("深度融合没有得到有效三维点，请检查照片重叠和纹理。")
    print(f"稠密点云：{dense_cloud}")

    print("\n[MVS 4/4] Poisson 曲面重建，生成三角网格", flush=True)
    mesh = result_dir / "mesh_poisson.ply"
    # 关闭按密度裁剪，避免较小的数据集被阈值裁空。低密度区域的面可能来自插值。
    pycolmap.poisson_meshing(
        dense_cloud, mesh, options=pycolmap.PoissonMeshingOptions(depth=10, trim=0.0, num_threads=CPU_THREADS)
    )
    if count_ply_element(mesh, "face") == 0:
        raise RuntimeError("Poisson 没有生成有效的面，可先查看已经导出的稠密点云。")
    print(f"三角网格：{mesh}")


def main():
    try:
        import pycolmap
    except ImportError as error:
        raise RuntimeError("无法导入 PyCOLMAP，请运行 python -m pip install pycolmap==4.2.1") from error

    print("实验 17  多图三维重构")
    dataset, image_names = choose_dataset()
    print(f"已找到 {len(image_names)} 张图片。")
    while True:
        same_camera = input("照片是否来自同一相机、同一焦距和分辨率？[Y/n]：").strip().lower()
        if same_camera in {"", "y", "n"}:
            break
    camera_mode = pycolmap.CameraMode.AUTO if same_camera == "n" else pycolmap.CameraMode.SINGLE

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_dir = Path(mkdtemp(prefix=f"exp17_{stamp}_", dir=dataset.parent))
    print(f"输出目录：{result_dir}", flush=True)
    model, sparse_dir = reconstruct_sparse(pycolmap, dataset, image_names, result_dir, camera_mode)

    print(f"已注册图像：{model.num_reg_images()} / {len(image_names)}")
    print(f"稀疏三维点：{model.num_points3D():,}")
    print(f"平均重投影误差：{model.compute_mean_reprojection_error():.3f} 像素")
    print(f"彩色稀疏点云：{result_dir / 'sparse_cloud.ply'}")

    while True:
        dense = input("\n继续生成稠密点云和网格？需要 CUDA。[y/N]：").strip().lower()
        if dense in {"", "y", "n"}:
            break
    if dense != "y":
        return 0

    executable = None
    if not pycolmap.has_cuda:
        executable = choose_colmap_executable()
        if executable is None:
            print("已保留稀疏点云与相机模型。")
            return 0
    try:
        reconstruct_dense(pycolmap, dataset, sparse_dir, result_dir, executable)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"稠密阶段未完成：{error}\n已保留此前生成的结果：{result_dir}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (EOFError, KeyboardInterrupt):
        sys.exit("\n已结束运行。")
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"重建未完成：{error}")
