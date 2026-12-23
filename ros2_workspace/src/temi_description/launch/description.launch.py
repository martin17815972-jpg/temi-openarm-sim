from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
def generate_launch_description():
 share=Path(get_package_share_directory('temi_description'))
 return LaunchDescription([DeclareLaunchArgument('use_sim_time',default_value='true'),Node(package='robot_state_publisher',executable='robot_state_publisher',parameters=[{'robot_description':(share/'urdf/temi_openarm.urdf').read_text(),'use_sim_time':LaunchConfiguration('use_sim_time')}],output='screen')])
