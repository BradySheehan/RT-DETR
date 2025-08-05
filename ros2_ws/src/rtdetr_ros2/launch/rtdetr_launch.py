import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():

    # Get the path to the rtdetr_ros2 package
    rtdetr_ros2_dir = get_package_share_directory('rtdetr_ros2')

    # Get the path to the rtdetrv2_pytorch directory (assuming it's at the root of the repo)
    rtdetrv2_pytorch_dir = os.path.join(rtdetr_ros2_dir, '..', '..', '..', 'rtdetrv2_pytorch')

    # Default paths
    default_config_path = os.path.join(rtdetrv2_pytorch_dir, 'configs', 'rtdetrv2', 'rtdetrv2_r18vd_120e_coco.yml')
    default_model_path = os.path.join(rtdetr_ros2_dir, 'rtdetrv2_r18vd_120e_coco_rerun_48.1.pth')

    return LaunchDescription([
        DeclareLaunchArgument(
            'config_file',
            default_value=default_config_path,
            description='Path to the model configuration file.'
        ),
        DeclareLaunchArgument(
            'model_file',
            default_value=default_model_path,
            description='Path to the model weights file.'
        ),
        DeclareLaunchArgument(
            'device',
            default_value='cuda:0',
            description='Device to run the model on.'
        ),
        DeclareLaunchArgument(
            'confidence_threshold',
            default_value='0.6',
            description='Confidence threshold for detections.'
        ),
        Node(
            package='rtdetr_ros2',
            executable='rtdetr_node',
            name='rtdetr_node',
            output='screen',
            parameters=[{
                'config_file': LaunchConfiguration('config_file'),
                'model_file': LaunchConfiguration('model_file'),
                'device': LaunchConfiguration('device'),
                'confidence_threshold': LaunchConfiguration('confidence_threshold'),
            }]
        ),
    ])
