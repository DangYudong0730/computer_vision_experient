import cv2
import numpy as np

# 三维点，每行一个 (X, Y, Z)
object_points = np.array([
    [100, 100, 100],
    [200, 200, 200],
    [300, 300, 300],
], dtype=np.float64)

# 相机内参矩阵
camera_matrix = np.array([
    [1000,    0, 640],
    [   0, 1000, 360],
    [   0,    0,   1],
], dtype=np.float64)

# 畸变系数，顺序为 [k1, k2, p1, p2, k3]
dist_coeffs = np.array([0.1, -0.1, 0, 0, 0], dtype=np.float64)

# 旋转向量和平移向量，写成 3×1 列向量
rvec = np.array([[0.1], [0.2], [0.3]], dtype=np.float64)
tvec = np.array([[0.5], [-0.5], [5.0]], dtype=np.float64)

# 第二个返回值是雅可比矩阵，本实验只取投影坐标
image_points, _ = cv2.projectPoints(
    object_points, rvec, tvec, camera_matrix, dist_coeffs
)

# 从 (N, 1, 2) 整理成 (N, 2)，每行一个 (u, v)
image_points = image_points.reshape(-1, 2)

for (x, y, z), (u, v) in zip(object_points, image_points):
    print(f"({x:g}, {y:g}, {z:g}) -> ({u:.3f}, {v:.3f})")