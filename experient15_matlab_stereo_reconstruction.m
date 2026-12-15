%% 双目图像三维重构
% 需要 Computer Vision Toolbox 和 Image Processing Toolbox。
% 输入是同一场景的一对原始图像。顺序与标定时的 Camera 1、Camera 2 一致。
% 可分别填写绝对路径，例如 'D:/stereo/images/left.png'。

%% 1. 路径与参数配置
scriptDir = fileparts(mfilename('fullpath'));

leftImagePath  = 'E:/Desktop/computer_vision_experient/images/aloeL.jpg';
rightImagePath = 'E:/Desktop/computer_vision_experient/images/aloeR.jpg';
calibrationPath = "E:\Desktop\computer_vision_experient\records\experiment14_matlab标定的参数.mat.mat";

outputDir = 'E:\Desktop\computer_vision_experient\records';

disparityRange = [0, 128];  % 视差搜索范围，单位为像素
depthRange = [0, Inf];      % 保留的深度范围，单位与标定时一致

%% 2. 读取标定参数和原始图像
if exist('disparitySGM', 'file') == 0
    error('需要安装支持 disparitySGM 的 Computer Vision Toolbox。');
end

inputPaths = {leftImagePath, rightImagePath, calibrationPath};
for idx = 1:numel(inputPaths)
    if ~isfile(inputPaths{idx})
        error('找不到输入文件，请检查脚本开头的路径：%s', inputPaths{idx});
    end
end

calibration = load(calibrationPath);
variableNames = fieldnames(calibration);
isStereo = structfun(@(value) isa(value, 'stereoParameters'), calibration);
stereoNames = variableNames(isStereo);
if numel(stereoNames) ~= 1
    error(['标定文件应包含一个 stereoParameters 对象。当前找到 %d 个。', ...
        '请从 MATLAB Stereo Camera Calibrator 导出双目标定对象并单独保存。'], ...
        numel(stereoNames));
end
stereoParams = calibration.(stereoNames{1});
depthUnit = char(stereoParams.CameraParameters1.WorldUnits);

leftImage = readRgbImage(leftImagePath);
rightImage = readRgbImage(rightImagePath);
imageSize = [size(leftImage, 1), size(leftImage, 2)];
if ~isequal(imageSize, [size(rightImage, 1), size(rightImage, 2)])
    error('左右图像尺寸不同，请使用分辨率相同的一对原始图像。');
end
calibratedSizes = {stereoParams.CameraParameters1.ImageSize, ...
    stereoParams.CameraParameters2.ImageSize};
for cameraIndex = 1:numel(calibratedSizes)
    expectedSize = calibratedSizes{cameraIndex};
    if ~isempty(expectedSize) && all(expectedSize > 0) && any(imageSize ~= expectedSize)
        error(['输入图像为 %d×%d（宽×高），相机 %d 标定时为 %d×%d。', ...
            '请使用与标定分辨率一致且未经缩放或裁剪的原图。'], ...
            imageSize(2), imageSize(1), cameraIndex, expectedSize(2), expectedSize(1));
    end
end

%% 3. 去畸变和极线校正
% 取左右图像共同有效的区域，校正后同一物点应位于同一行附近。
[leftRectified, rightRectified, reprojectionMatrix] = rectifyStereoImages( ...
    leftImage, rightImage, stereoParams, 'OutputView', 'valid');
leftGray = rgb2gray(leftRectified);
rightGray = rgb2gray(rightRectified);
rectifiedWidth = size(leftGray, 2);

%% 4. 用半全局匹配计算视差（左图为参考）
validateattributes(disparityRange, {'numeric'}, {'real', 'finite', 'integer', 'size', [1, 2]});
if any(abs(disparityRange) >= rectifiedWidth) || diff(disparityRange) <= 0 || ...
        mod(diff(disparityRange), 8) ~= 0
    error(['请调整 disparityRange。边界的绝对值须小于校正图宽度 %d 像素，', ...
        '上限须大于下限，且差值须为 8 的倍数。'], rectifiedWidth);
end
disparityMap = disparitySGM(leftGray, rightGray, 'DisparityRange', disparityRange);

%% 5. 将视差反投影为三维坐标并生成彩色点云
% 坐标原点位于左相机光心，坐标轴采用校正后的左相机方向。
% 直接使用校正函数返回的矩阵，保留焦距、基线及像素坐标变换。
validateattributes(depthRange, {'numeric'}, {'real', 'nonnan', 'size', [1, 2]});
if depthRange(1) < 0 || depthRange(1) >= depthRange(2)
    error('depthRange 应为 [最小深度, 最大深度]，且 0 ≤ 最小深度 < 最大深度。');
end
xyzImage = reconstructScene(disparityMap, reprojectionMatrix);
depthMap = xyzImage(:, :, 3);
validMask = isfinite(disparityMap) & all(isfinite(xyzImage), 3) & ...
    depthMap > 0 & depthMap >= depthRange(1) & depthMap <= depthRange(2);
if ~any(validMask(:))
    error(['没有得到有效三维点。请检查左右图像顺序及是否成对，', ...
        '再检查 disparityRange 和 depthRange 的设置。']);
end
depthMap(~validMask) = NaN;

% 两次 reshape 采用相同的像素排列，保证每个三维点获得对应的左图颜色。
xyz = reshape(xyzImage, [], 3);
colors = reshape(leftRectified, [], 3);
cloud = pointCloud(xyz(validMask(:), :), 'Color', colors(validMask(:), :));

%% 6. 保存结果
if ~isfolder(outputDir)
    mkdir(outputDir);
end
rectificationOverlay = cat(3, leftGray, rightGray, rightGray);
imwrite(leftRectified, fullfile(outputDir, 'left_rectified.png'));
imwrite(rightRectified, fullfile(outputDir, 'right_rectified.png'));
imwrite(rectificationOverlay, fullfile(outputDir, 'rectification_overlay.png'));
pcwrite(cloud, fullfile(outputDir, 'point_cloud.ply'), 'Encoding', 'binary');
save(fullfile(outputDir, 'reconstruction_data.mat'), 'disparityMap', ...
    'depthMap', 'validMask', 'reprojectionMatrix', 'disparityRange', 'depthRange', 'depthUnit');
fprintf('已读取标定变量 %s，深度单位为 %s。\n', stereoNames{1}, depthUnit);
fprintf('有效三维点 %d 个（%.1f%%），结果目录：%s\n', ...
    cloud.Count, 100 * nnz(validMask) / numel(validMask), outputDir);

%% 7. 显示校正效果、视差、深度和点云
figure('Name', '双目重构中间结果', 'Color', 'w');
subplot(1, 3, 1);
imshow(rectificationOverlay);
title('极线校正叠加图');

ax = subplot(1, 3, 2);
h = imagesc(ax, disparityMap, disparityRange);
set(h, 'AlphaData', isfinite(disparityMap));
axis(ax, 'image');
title(ax, '视差图（px）');
colorbar(ax);

ax = subplot(1, 3, 3);
h = imagesc(ax, depthMap);
set(h, 'AlphaData', validMask);
axis(ax, 'image');
title(ax, sprintf('深度图（%s）', depthUnit), 'Interpreter', 'none');
colorbar(ax);

figure('Name', '彩色三维点云', 'Color', 'w');
pcshow(cloud);
xlabel(sprintf('X (%s)', depthUnit), 'Interpreter', 'none');
ylabel(sprintf('Y (%s)', depthUnit), 'Interpreter', 'none');
zlabel(sprintf('Z (%s)', depthUnit), 'Interpreter', 'none');
title('双目重构点云');

function rgb = readRgbImage(path)
% 将常见索引色、灰度或 RGB 图像统一为 uint8 RGB。
[pixels, palette] = imread(path);
if ~isempty(palette)
    pixels = ind2rgb(pixels, palette);
elseif ismatrix(pixels)
    pixels = repmat(pixels, [1, 1, 3]);
end
if size(pixels, 3) ~= 3
    error('图像应为灰度、索引色或 RGB 格式：%s', path);
end
rgb = im2uint8(pixels);
end
