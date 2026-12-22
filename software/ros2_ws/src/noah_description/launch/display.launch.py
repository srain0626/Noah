"""RViz2 display launch file for Noah Xacro description."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    payload_arg = DeclareLaunchArgument(
        "payload",
        default_value="none",
        description="Upper ModPort payload variant: none | arm_5dof | turret",
    )
    xacro_path = PathJoinSubstitution(
        [FindPackageShare("noah_description"), "urdf", "noah.urdf.xacro"]
    )
    robot_description = Command(["xacro ", xacro_path, " payload:=", LaunchConfiguration("payload")])

    return LaunchDescription(
        [
            payload_arg,
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[{"robot_description": robot_description}],
                output="screen",
            ),
            Node(
                package="joint_state_publisher_gui",
                executable="joint_state_publisher_gui",
                output="screen",
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                output="screen",
            ),
        ]
    )
