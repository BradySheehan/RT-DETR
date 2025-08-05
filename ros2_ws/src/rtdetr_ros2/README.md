# RT-DETR ROS2 Wrapper

This package is a ROS2 wrapper for the RT-DETR object detection model.

## Installation

### Dependencies

Install the required python packages:
```bash
pip install -r requirements.txt
```

### Model Weights

Download the pre-trained model weights and place them in the `rtdetr_ros2` package directory.

For example, to download the RT-DETRv2-S model:
```bash
wget https://github.com/lyuwenyu/storage/releases/download/v0.2/rtdetrv2_r18vd_120e_coco_rerun_48.1.pth
```
By default, the node will look for the file `rtdetrv2_r18vd_120e_coco_rerun_48.1.pth` in the current working directory from where you launch the ros2 node. It is recommended to launch the node from the package directory, or provide the full path to the model file using the `model_file` parameter.

## Usage

To run the node, use the provided launch file:

```bash
ros2 launch rtdetr_ros2 rtdetr_launch.py
```

You can change the model, config, and other parameters in the launch file.

### Parameters

*   `config_file`: Path to the model configuration file. Default: `rtdetrv2_pytorch/configs/rtdetrv2/rtdetrv2_r18vd_120e_coco.yml`.
*   `model_file`: Path to the model weights file. Default: `rtdetrv2_r18vd_120e_coco_rerun_48.1.pth`.
*   `device`: Device to run the model on. Default: `cuda:0`.
*   `confidence_threshold`: Confidence threshold for detections. Default: `0.6`.

### Subscribed Topics

*   `image_raw` (`sensor_msgs/Image`): Input image stream.

### Published Topics

*   `detections` (`vision_msgs/Detection2DArray`): Detected objects.
*   `annotated_image` (`sensor_msgs/Image`): Image with bounding boxes drawn.
