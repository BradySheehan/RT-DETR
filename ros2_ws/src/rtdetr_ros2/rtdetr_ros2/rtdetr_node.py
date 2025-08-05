import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray, Detection2D, BoundingBox2D, ObjectHypothesisWithPose
from cv_bridge import CvBridge
import cv2
import torch
import torchvision.transforms as T
from PIL import Image as PILImage
import numpy as np
import sys
import os

# Add the path to the rtdetrv2_pytorch/src directory to the Python path
# This is a bit of a hack, but it's the easiest way to import the necessary modules
# without turning the rtdetr_pytorch directory into a proper python package.
rtdetr_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'rtdetrv2_pytorch')
sys.path.append(rtdetr_path)

from src.core import YAMLConfig
import torch.nn as nn

class RTDETRNode(Node):
    def __init__(self):
        super().__init__('rtdetr_node')

        # Declare parameters
        self.declare_parameter('config_file', os.path.join(rtdetr_path, 'configs/rtdetrv2/rtdetrv2_r18vd_120e_coco.yml'))
        self.declare_parameter('model_file', 'rtdetrv2_r18vd_120e_coco_rerun_48.1.pth') # Assumes model is downloaded
        self.declare_parameter('device', 'cuda:0')
        self.declare_parameter('confidence_threshold', 0.6)

        # Get parameters
        config_file = self.get_parameter('config_file').get_parameter_value().string_value
        model_file = self.get_parameter('model_file').get_parameter_value().string_value
        self.device = self.get_parameter('device').get_parameter_value().string_value
        self.threshold = self.get_parameter('confidence_threshold').get_parameter_value().double_value

        # Load model
        self.cfg = YAMLConfig(config_file)

        # Check if model file exists, if not, print a message and exit
        if not os.path.exists(model_file):
            self.get_logger().error(f"Model file '{model_file}' not found. Please download it first.")
            # TODO: Add instructions on how to download the model
            # For now, just exit
            sys.exit(1)

        checkpoint = torch.load(model_file, map_location='cpu')
        if 'ema' in checkpoint:
            state = checkpoint['ema']['module']
        else:
            state = checkpoint['model']

        self.cfg.model.load_state_dict(state)

        class Model(nn.Module):
            def __init__(self, model, postprocessor):
                super().__init__()
                self.model = model.deploy()
                self.postprocessor = postprocessor.deploy()

            def forward(self, images, orig_target_sizes):
                outputs = self.model(images)
                outputs = self.postprocessor(outputs, orig_target_sizes)
                return outputs

        self.model = Model(self.cfg.model, self.cfg.postprocessor).to(self.device)
        self.model.eval()

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Create subscriber and publishers
        self.subscription = self.create_subscription(
            Image,
            'image_raw',
            self.image_callback,
            10)
        self.detection_publisher = self.create_publisher(Detection2DArray, 'detections', 10)
        self.annotated_image_publisher = self.create_publisher(Image, 'annotated_image', 10)

        self.get_logger().info('RT-DETR ROS2 node started.')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            im_pil = PILImage.fromarray(cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB))
        except Exception as e:
            self.get_logger().error(f'Failed to convert image: {e}')
            return

        w, h = im_pil.size
        orig_size = torch.tensor([w, h])[None].to(self.device)

        transforms = T.Compose([
            T.Resize((640, 640)),
            T.ToTensor(),
        ])
        im_data = transforms(im_pil)[None].to(self.device)

        with torch.no_grad():
            output = self.model(im_data, orig_size)

        labels, boxes, scores = output

        # Create Detection2DArray message
        detection_array_msg = Detection2DArray()
        detection_array_msg.header = msg.header

        for i in range(len(labels)): # Should be only one image in the batch
            lab = labels[i]
            box = boxes[i]
            scr = scores[i]

            indices = scr > self.threshold
            lab = lab[indices]
            box = box[indices]
            scr = scr[indices]

            for j in range(len(lab)):
                detection = Detection2D()
                detection.header = msg.header

                hypothesis = ObjectHypothesisWithPose()
                hypothesis.hypothesis.class_id = str(lab[j].item())
                hypothesis.hypothesis.score = float(scr[j].item())
                detection.results.append(hypothesis)

                bbox = BoundingBox2D()
                # box format is [x1, y1, x2, y2]
                center_x = (box[j][0] + box[j][2]) / 2.0
                center_y = (box[j][1] + box[j][3]) / 2.0
                size_x = box[j][2] - box[j][0]
                size_y = box[j][3] - box[j][1]

                bbox.center.position.x = float(center_x)
                bbox.center.position.y = float(center_y)
                bbox.size_x = float(size_x)
                bbox.size_y = float(size_y)
                detection.bbox = bbox

                detection_array_msg.detections.append(detection)

                # Draw on image
                pt1 = (int(box[j][0]), int(box[j][1]))
                pt2 = (int(box[j][2]), int(box[j][3]))
                cv2.rectangle(cv_image, pt1, pt2, (0, 255, 0), 2)
                # TODO: Get class name from class ID
                class_name = str(lab[j].item())
                cv2.putText(cv_image, f'{class_name}: {scr[j]:.2f}', (pt1[0], pt1[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

        self.detection_publisher.publish(detection_array_msg)

        try:
            annotated_image_msg = self.bridge.cv2_to_imgmsg(cv_image, "bgr8")
            annotated_image_msg.header = msg.header
            self.annotated_image_publisher.publish(annotated_image_msg)
        except Exception as e:
            self.get_logger().error(f'Failed to convert annotated image: {e}')


def main(args=None):
    rclpy.init(args=args)
    rtdetr_node = RTDETRNode()
    rclpy.spin(rtdetr_node)
    rtdetr_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
