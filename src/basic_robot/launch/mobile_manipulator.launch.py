import os
import math

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare(package="basic_robot").find("basic_robot")
    pkg_ros_gz_sim = FindPackageShare(package="ros_gz_sim").find("ros_gz_sim")

    # Let Gazebo find the package:// meshes of the robot and the world models
    resource_path = os.environ.get("GZ_SIM_RESOURCE_PATH", "")
    for path in (os.path.join(pkg_share, "models"), os.path.join(pkg_share, "..")):
        resource_path += os.pathsep + path
    os.environ["GZ_SIM_RESOURCE_PATH"] = resource_path

    world_path = os.path.join(pkg_share, "worlds", "smalltown.sdf")
    rviz_config_path = os.path.join(pkg_share, "rviz", "mobile_manipulator.rviz")

    # Rover + arm description (URDF/xacro, also contains the ros2_control tags)
    robot_description = ParameterValue(
        Command([
            FindExecutable(name="xacro"), " ",
            PathJoinSubstitution([pkg_share, "models", "mobile_manipulator.urdf.xacro"]),
        ]),
        value_type=str,
    )

    # Gazebo with the world
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": "-r " + world_path}.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"use_sim_time": True, "robot_description": robot_description}],
        output="screen",
    )

    # Gazebo clock and the rover joint states (wheels, suspension) to ROS
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
        ],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-topic", "robot_description",
            "-name", "mobile_manipulator",
            "-x", "1.6",
            "-z", "0.35",
            "-Y", "{}".format(math.pi),
        ],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    def controller_spawner(name):
        return Node(
            package="controller_manager",
            executable="spawner",
            arguments=[name, "--controller-manager-timeout", "120"],
            parameters=[{"use_sim_time": True}],
            output="screen",
        )

    # Controllers are started after the robot has been spawned
    spawn_controllers = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_robot,
            on_exit=[
                controller_spawner("joint_state_broadcaster"),
                controller_spawner("joint_trajectory_controller"),
            ],
        )
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        arguments=["-d", rviz_config_path],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        bridge,
        spawn_robot,
        spawn_controllers,
        rviz,
    ])
