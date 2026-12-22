"""Launch file for single 3-DOF leg on MGN12H vertical test jig."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    use_sim_arg = DeclareLaunchArgument("use_sim", default_value="true")
    cfg = PathJoinSubstitution(
        [FindPackageShare("noah_leg_controllers"), "config", "single_leg_jig_controllers.yaml"]
    )
    return LaunchDescription(
        [
            use_sim_arg,
            Node(
                package="controller_manager",
                executable="ros2_control_node",
                parameters=[cfg, {"use_sim_time": LaunchConfiguration("use_sim")}],
                output="screen",
            ),
        ]
    )
