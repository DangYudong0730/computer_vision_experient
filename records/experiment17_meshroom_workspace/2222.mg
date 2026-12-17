{
    "header": {
        "pipelineVersion": "2.2",
        "releaseVersion": "2023.3.0",
        "fileVersion": "1.1",
        "template": false,
        "nodesVersions": {
            "Texturing": "6.0",
            "PrepareDenseScene": "3.1",
            "DepthMap": "5.0",
            "StructureFromMotion": "3.3",
            "FeatureMatching": "2.0",
            "FeatureExtraction": "1.3",
            "MeshFiltering": "3.0",
            "ImageMatching": "2.0",
            "DepthMapFilter": "4.0",
            "Meshing": "7.0",
            "CameraInit": "9.0"
        }
    },
    "graph": {
        "Texturing_1": {
            "nodeType": "Texturing",
            "position": [
                2000,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 1,
                "split": 1
            },
            "uids": {
                "0": "4796f1bda4c0fe950bd9dce290685baf5eb906d4"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{Meshing_1.output}",
                "imagesFolder": "{DepthMap_1.imagesFolder}",
                "inputMesh": "{MeshFiltering_1.outputMesh}",
                "inputRefMesh": "",
                "textureSide": 8192,
                "downscale": 2,
                "outputMeshFileType": "obj",
                "colorMapping": {
                    "enable": true,
                    "colorMappingFileType": "exr"
                },
                "bumpMapping": {
                    "enable": true,
                    "bumpType": "Normal",
                    "normalFileType": "exr",
                    "heightFileType": "exr"
                },
                "displacementMapping": {
                    "enable": true,
                    "displacementMappingFileType": "exr"
                },
                "unwrapMethod": "Basic",
                "useUDIM": true,
                "fillHoles": false,
                "padding": 5,
                "multiBandDownscale": 4,
                "multiBandNbContrib": {
                    "high": 1,
                    "midHigh": 5,
                    "midLow": 10,
                    "low": 0
                },
                "useScore": true,
                "bestScoreThreshold": 0.1,
                "angleHardThreshold": 90.0,
                "workingColorSpace": "sRGB",
                "outputColorSpace": "AUTO",
                "correctEV": true,
                "forceVisibleByAllVertices": false,
                "flipNormals": false,
                "visibilityRemappingMethod": "PullPush",
                "subdivisionTargetRatio": 0.8,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/",
                "outputMesh": "{cache}/{nodeType}/{uid0}/texturedMesh.{outputMeshFileTypeValue}",
                "outputMaterial": "{cache}/{nodeType}/{uid0}/texturedMesh.mtl",
                "outputTextures": "{cache}/{nodeType}/{uid0}/texture_*.exr"
            }
        },
        "Meshing_1": {
            "nodeType": "Meshing",
            "position": [
                1600,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 1,
                "split": 1
            },
            "uids": {
                "0": "78ac736eb54d7813082dae55893c82cf0174c7ff"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{DepthMapFilter_1.input}",
                "depthMapsFolder": "{DepthMapFilter_1.output}",
                "outputMeshFileType": "obj",
                "useBoundingBox": false,
                "boundingBox": {
                    "bboxTranslation": {
                        "x": 0.0,
                        "y": 0.0,
                        "z": 0.0
                    },
                    "bboxRotation": {
                        "x": 0.0,
                        "y": 0.0,
                        "z": 0.0
                    },
                    "bboxScale": {
                        "x": 1.0,
                        "y": 1.0,
                        "z": 1.0
                    }
                },
                "estimateSpaceFromSfM": true,
                "estimateSpaceMinObservations": 3,
                "estimateSpaceMinObservationAngle": 10.0,
                "maxInputPoints": 50000000,
                "maxPoints": 5000000,
                "maxPointsPerVoxel": 1000000,
                "minStep": 2,
                "partitioning": "singleBlock",
                "repartition": "multiResolution",
                "angleFactor": 15.0,
                "simFactor": 15.0,
                "minVis": 2,
                "pixSizeMarginInitCoef": 2.0,
                "pixSizeMarginFinalCoef": 4.0,
                "voteMarginFactor": 4.0,
                "contributeMarginFactor": 2.0,
                "simGaussianSizeInit": 10.0,
                "simGaussianSize": 10.0,
                "minAngleThreshold": 1.0,
                "refineFuse": true,
                "helperPointsGridSize": 10,
                "densify": false,
                "densifyNbFront": 1,
                "densifyNbBack": 1,
                "densifyScale": 20.0,
                "nPixelSizeBehind": 4.0,
                "fullWeight": 1.0,
                "voteFilteringForWeaklySupportedSurfaces": true,
                "addLandmarksToTheDensePointCloud": false,
                "invertTetrahedronBasedOnNeighborsNbIterations": 10,
                "minSolidAngleRatio": 0.2,
                "nbSolidAngleFilteringIterations": 2,
                "colorizeOutput": false,
                "addMaskHelperPoints": false,
                "maskHelperPointsWeight": 1.0,
                "maskBorderSize": 4,
                "maxNbConnectedHelperPoints": 50,
                "saveRawDensePointCloud": false,
                "exportDebugTetrahedralization": false,
                "seed": 0,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "outputMesh": "{cache}/{nodeType}/{uid0}/mesh.{outputMeshFileTypeValue}",
                "output": "{cache}/{nodeType}/{uid0}/densePointCloud.abc"
            }
        },
        "DepthMapFilter_1": {
            "nodeType": "DepthMapFilter",
            "position": [
                1400,
                0
            ],
            "parallelization": {
                "blockSize": 24,
                "size": 47,
                "split": 2
            },
            "uids": {
                "0": "eb6f62708f4012533cb8e356ecd3cd148a2a8f9f"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{DepthMap_1.input}",
                "depthMapsFolder": "{DepthMap_1.output}",
                "minViewAngle": 2.0,
                "maxViewAngle": 70.0,
                "nNearestCams": 10,
                "minNumOfConsistentCams": 3,
                "minNumOfConsistentCamsWithLowSimilarity": 4,
                "pixToleranceFactor": 2.0,
                "pixSizeBall": 0,
                "pixSizeBallWithLowSimilarity": 0,
                "computeNormalMaps": false,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/",
                "depth": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_depthMap.exr",
                "sim": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_simMap.exr"
            }
        },
        "ImageMatching_1": {
            "nodeType": "ImageMatching",
            "position": [
                400,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 47,
                "split": 1
            },
            "uids": {
                "0": "f1f06ec35dc64b55aa582f01e852edf7e377850d"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{FeatureExtraction_1.input}",
                "featuresFolders": [
                    "{FeatureExtraction_1.output}"
                ],
                "method": "SequentialAndVocabularyTree",
                "tree": "${ALICEVISION_VOCTREE}",
                "weights": "",
                "minNbImages": 200,
                "maxDescriptors": 500,
                "nbMatches": 40,
                "nbNeighbors": 5,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/imageMatches.txt"
            }
        },
        "FeatureExtraction_1": {
            "nodeType": "FeatureExtraction",
            "position": [
                200,
                0
            ],
            "parallelization": {
                "blockSize": 40,
                "size": 47,
                "split": 2
            },
            "uids": {
                "0": "94be620df411951723e4fe658824389ec8f93f6a"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{CameraInit_1.output}",
                "masksFolder": "",
                "maskExtension": "png",
                "maskInvert": false,
                "describerTypes": [
                    "sift",
                    "akaze"
                ],
                "describerPreset": "normal",
                "maxNbFeatures": 0,
                "describerQuality": "normal",
                "contrastFiltering": "GridSort",
                "relativePeakThreshold": 0.01,
                "gridFiltering": true,
                "workingColorSpace": "sRGB",
                "forceCpuExtraction": true,
                "maxThreads": 0,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/"
            }
        },
        "StructureFromMotion_1": {
            "nodeType": "StructureFromMotion",
            "position": [
                800,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 47,
                "split": 1
            },
            "uids": {
                "0": "af94cd67779376cc5bef79c4580e68b2151fdfd6"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{FeatureMatching_1.input}",
                "featuresFolders": "{FeatureMatching_1.featuresFolders}",
                "matchesFolders": [
                    "{FeatureMatching_1.output}"
                ],
                "describerTypes": "{FeatureMatching_1.describerTypes}",
                "localizerEstimator": "acransac",
                "observationConstraint": "Scale",
                "localizerEstimatorMaxIterations": 4096,
                "localizerEstimatorError": 0.0,
                "lockScenePreviouslyReconstructed": false,
                "useLocalBA": true,
                "localBAGraphDistance": 1,
                "nbFirstUnstableCameras": 30,
                "maxImagesPerGroup": 30,
                "bundleAdjustmentMaxOutliers": 50,
                "maxNumberOfMatches": 0,
                "minNumberOfMatches": 0,
                "minInputTrackLength": 2,
                "minNumberOfObservationsForTriangulation": 2,
                "minAngleForTriangulation": 3.0,
                "minAngleForLandmark": 2.0,
                "maxReprojectionError": 4.0,
                "minAngleInitialPair": 5.0,
                "maxAngleInitialPair": 40.0,
                "useOnlyMatchesFromInputFolder": false,
                "useRigConstraint": true,
                "rigMinNbCamerasForCalibration": 20,
                "lockAllIntrinsics": false,
                "minNbCamerasToRefinePrincipalPoint": 3,
                "filterTrackForks": false,
                "computeStructureColor": true,
                "useAutoTransform": true,
                "initialPairA": "",
                "initialPairB": "",
                "interFileExtension": ".abc",
                "logIntermediateSteps": false,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/sfm.abc",
                "outputViewsAndPoses": "{cache}/{nodeType}/{uid0}/cameras.sfm",
                "extraInfoFolder": "{cache}/{nodeType}/{uid0}/"
            }
        },
        "PrepareDenseScene_1": {
            "nodeType": "PrepareDenseScene",
            "position": [
                1000,
                0
            ],
            "parallelization": {
                "blockSize": 40,
                "size": 47,
                "split": 2
            },
            "uids": {
                "0": "0d885245b092f68872633a0b636ee273f9892c55"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{StructureFromMotion_1.output}",
                "imagesFolders": [],
                "masksFolders": [],
                "maskExtension": "png",
                "outputFileType": "exr",
                "saveMetadata": true,
                "saveMatricesTxtFiles": false,
                "evCorrection": false,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/",
                "undistorted": "{cache}/{nodeType}/{uid0}/<VIEW_ID>.{outputFileTypeValue}"
            }
        },
        "CameraInit_1": {
            "nodeType": "CameraInit",
            "position": [
                0,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 47,
                "split": 1
            },
            "uids": {
                "0": "0cbe2b28950454c00aff2c700c081da75d2557a9"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "viewpoints": [
                    {
                        "viewId": 32223923,
                        "poseId": 32223923,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0018.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:40\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 67459266,
                        "poseId": 67459266,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0017.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:35\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 85130141,
                        "poseId": 85130141,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0041.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:50:41\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 93321595,
                        "poseId": 93321595,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0012.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:08\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 120129172,
                        "poseId": 120129172,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0011.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:03\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 121993769,
                        "poseId": 121993769,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0014.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:18\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 154402479,
                        "poseId": 154402479,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0015.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:24\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 169818070,
                        "poseId": 169818070,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0037.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:44\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 202927666,
                        "poseId": 202927666,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0022.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:01\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 213625762,
                        "poseId": 213625762,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0013.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:13\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 266848959,
                        "poseId": 266848959,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0016.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:29\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 472069487,
                        "poseId": 472069487,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0009.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:53\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 491252715,
                        "poseId": 491252715,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0026.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:22\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 525491715,
                        "poseId": 525491715,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0042.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:51:36\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 558099967,
                        "poseId": 558099967,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0030.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:44\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 567913777,
                        "poseId": 567913777,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0021.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:56\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 603822388,
                        "poseId": 603822388,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0034.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:29\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 640345370,
                        "poseId": 640345370,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0043.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:51:42\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 661622504,
                        "poseId": 661622504,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0020.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:51\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 671883229,
                        "poseId": 671883229,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0035.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:34\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 687199723,
                        "poseId": 687199723,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0033.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:23\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 734093365,
                        "poseId": 734093365,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0039.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:55\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 839268047,
                        "poseId": 839268047,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0038.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:50\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 863839090,
                        "poseId": 863839090,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0032.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:18\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 864896992,
                        "poseId": 864896992,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0031.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:50\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 870347192,
                        "poseId": 870347192,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0047.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:52:03\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 926868152,
                        "poseId": 926868152,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0023.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:06\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1058204589,
                        "poseId": 1058204589,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0025.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:17\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1112079355,
                        "poseId": 1112079355,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0029.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:39\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1119776090,
                        "poseId": 1119776090,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0028.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:33\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1184214705,
                        "poseId": 1184214705,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0036.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:49:39\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1260392593,
                        "poseId": 1260392593,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0046.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:51:58\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1311009511,
                        "poseId": 1311009511,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0045.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:51:52\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1343567088,
                        "poseId": 1343567088,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0002.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:15\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1389041624,
                        "poseId": 1389041624,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0001.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:10\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1428661861,
                        "poseId": 1428661861,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0003.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:21\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1463388933,
                        "poseId": 1463388933,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0044.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:51:47\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1475215769,
                        "poseId": 1475215769,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0007.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:42\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1650808646,
                        "poseId": 1650808646,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0027.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:28\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1661033002,
                        "poseId": 1661033002,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0004.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:26\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1666440882,
                        "poseId": 1666440882,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0010.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:58\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1765420854,
                        "poseId": 1765420854,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0019.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:18:45\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1854434347,
                        "poseId": 1854434347,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0024.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:19:12\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1895834274,
                        "poseId": 1895834274,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0040.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:50:36\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 1960674283,
                        "poseId": 1960674283,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0006.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:37\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 2013866510,
                        "poseId": 2013866510,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0008.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:48\", \"oiio:ColorSpace\": \"sRGB\"}"
                    },
                    {
                        "viewId": 2098503725,
                        "poseId": 2098503725,
                        "path": "E:/Desktop/computer_vision_experient/images/\u4e09\u7ef4\u91cd\u5efa\u6570\u636e\u96c6/\u539f\u59cb\u6570\u636e\u96c6/templeR0005.png",
                        "intrinsicId": 1718037718,
                        "rigId": -1,
                        "subPoseId": -1,
                        "metadata": "{\"DateTime\": \"2005:09:01 22:17:32\", \"oiio:ColorSpace\": \"sRGB\"}"
                    }
                ],
                "intrinsics": [
                    {
                        "intrinsicId": 1718037718,
                        "initialFocalLength": -1.0,
                        "focalLength": 43.45584412271571,
                        "pixelRatio": 1.0,
                        "pixelRatioLocked": true,
                        "type": "radial3",
                        "width": 640,
                        "height": 480,
                        "sensorWidth": 36.0,
                        "sensorHeight": 24.0,
                        "serialNumber": "E:/Desktop/computer_vision_experient/images",
                        "principalPoint": {
                            "x": 0.0,
                            "y": 0.0
                        },
                        "initializationMode": "unknown",
                        "distortionInitializationMode": "none",
                        "distortionParams": [
                            0.0,
                            0.0,
                            0.0
                        ],
                        "undistortionOffset": {
                            "x": 0.0,
                            "y": 0.0
                        },
                        "undistortionParams": [],
                        "locked": false
                    }
                ],
                "sensorDatabase": "${ALICEVISION_SENSOR_DB}",
                "lensCorrectionProfileInfo": "${ALICEVISION_LENS_PROFILE_INFO}",
                "lensCorrectionProfileSearchIgnoreCameraModel": true,
                "defaultFieldOfView": 45.0,
                "groupCameraFallback": "folder",
                "allowedCameraModels": [
                    "pinhole",
                    "radial1",
                    "radial3",
                    "brown",
                    "fisheye4",
                    "fisheye1",
                    "3deanamorphic4",
                    "3deradial4",
                    "3declassicld"
                ],
                "rawColorInterpretation": "LibRawWhiteBalancing",
                "colorProfileDatabase": "${ALICEVISION_COLOR_PROFILE_DB}",
                "errorOnMissingColorProfile": true,
                "viewIdMethod": "metadata",
                "viewIdRegex": ".*?(\\d+)",
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/cameraInit.sfm"
            }
        },
        "DepthMap_1": {
            "nodeType": "DepthMap",
            "position": [
                1200,
                0
            ],
            "parallelization": {
                "blockSize": 12,
                "size": 47,
                "split": 4
            },
            "uids": {
                "0": "04b34da498df6ad3082ebc24a780e4e10abbdc05"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{PrepareDenseScene_1.input}",
                "imagesFolder": "{PrepareDenseScene_1.output}",
                "downscale": 2,
                "minViewAngle": 2.0,
                "maxViewAngle": 70.0,
                "tiling": {
                    "tileBufferWidth": 1024,
                    "tileBufferHeight": 1024,
                    "tilePadding": 64,
                    "autoAdjustSmallImage": true
                },
                "chooseTCamsPerTile": true,
                "maxTCams": 10,
                "sgm": {
                    "sgmScale": 2,
                    "sgmStepXY": 2,
                    "sgmStepZ": -1,
                    "sgmMaxTCamsPerTile": 4,
                    "sgmWSH": 4,
                    "sgmUseSfmSeeds": true,
                    "sgmSeedsRangeInflate": 0.2,
                    "sgmDepthThicknessInflate": 0.0,
                    "sgmMaxSimilarity": 1.0,
                    "sgmGammaC": 5.5,
                    "sgmGammaP": 8.0,
                    "sgmP1": 10.0,
                    "sgmP2Weighting": 100.0,
                    "sgmMaxDepths": 1500,
                    "sgmFilteringAxes": "YX",
                    "sgmDepthListPerTile": true,
                    "sgmUseConsistentScale": false
                },
                "refine": {
                    "refineEnabled": true,
                    "refineScale": 1,
                    "refineStepXY": 1,
                    "refineMaxTCamsPerTile": 4,
                    "refineSubsampling": 10,
                    "refineHalfNbDepths": 15,
                    "refineWSH": 3,
                    "refineSigma": 15.0,
                    "refineGammaC": 15.5,
                    "refineGammaP": 8.0,
                    "refineInterpolateMiddleDepth": false,
                    "refineUseConsistentScale": false
                },
                "colorOptimization": {
                    "colorOptimizationEnabled": true,
                    "colorOptimizationNbIterations": 100
                },
                "customPatchPattern": {
                    "sgmUseCustomPatchPattern": false,
                    "refineUseCustomPatchPattern": false,
                    "customPatchPatternSubparts": [],
                    "customPatchPatternGroupSubpartsPerLevel": false
                },
                "intermediateResults": {
                    "exportIntermediateDepthSimMaps": false,
                    "exportIntermediateNormalMaps": false,
                    "exportIntermediateVolumes": false,
                    "exportIntermediateCrossVolumes": false,
                    "exportIntermediateTopographicCutVolumes": false,
                    "exportIntermediateVolume9pCsv": false,
                    "exportTilePattern": false
                },
                "nbGPUs": 0,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/",
                "depth": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_depthMap.exr",
                "sim": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_simMap.exr",
                "tilePattern": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_tilePattern.obj",
                "depthSgm": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_depthMap_sgm.exr",
                "depthSgmUpscaled": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_depthMap_sgmUpscaled.exr",
                "depthRefined": "{cache}/{nodeType}/{uid0}/<VIEW_ID>_depthMap_refinedFused.exr"
            }
        },
        "MeshFiltering_1": {
            "nodeType": "MeshFiltering",
            "position": [
                1800,
                0
            ],
            "parallelization": {
                "blockSize": 0,
                "size": 1,
                "split": 1
            },
            "uids": {
                "0": "eb71bd71aa582bb14b422bf4c5a8bfe7b09324cb"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "inputMesh": "{Meshing_1.outputMesh}",
                "outputMeshFileType": "obj",
                "keepLargestMeshOnly": false,
                "smoothingSubset": "all",
                "smoothingBoundariesNeighbours": 0,
                "smoothingIterations": 5,
                "smoothingLambda": 1.0,
                "filteringSubset": "all",
                "filteringIterations": 1,
                "filterLargeTrianglesFactor": 60.0,
                "filterTrianglesRatio": 0.0,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "outputMesh": "{cache}/{nodeType}/{uid0}/mesh.{outputMeshFileTypeValue}"
            }
        },
        "FeatureMatching_1": {
            "nodeType": "FeatureMatching",
            "position": [
                600,
                0
            ],
            "parallelization": {
                "blockSize": 20,
                "size": 47,
                "split": 3
            },
            "uids": {
                "0": "7edc795447054d926db3030c3b18ea3d26240404"
            },
            "internalFolder": "{cache}/{nodeType}/{uid0}/",
            "inputs": {
                "input": "{ImageMatching_1.input}",
                "featuresFolders": "{ImageMatching_1.featuresFolders}",
                "imagePairsList": "{ImageMatching_1.output}",
                "describerTypes": "{FeatureExtraction_1.describerTypes}",
                "photometricMatchingMethod": "ANN_L2",
                "geometricEstimator": "acransac",
                "geometricFilterType": "fundamental_matrix",
                "distanceRatio": 0.8,
                "maxIteration": 2048,
                "geometricError": 0.0,
                "knownPosesGeometricErrorMax": 5.0,
                "minRequired2DMotion": -1.0,
                "maxMatches": 0,
                "savePutativeMatches": false,
                "crossMatching": false,
                "guidedMatching": false,
                "matchFromKnownCameraPoses": false,
                "exportDebugFiles": false,
                "verboseLevel": "info"
            },
            "internalInputs": {
                "invalidation": "",
                "comment": "",
                "label": "",
                "color": ""
            },
            "outputs": {
                "output": "{cache}/{nodeType}/{uid0}/"
            }
        }
    }
}