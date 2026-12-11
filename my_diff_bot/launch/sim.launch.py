import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('my_diff_bot')
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    urdf_path = os.path.join(pkg_share, 'urdf', 'robot.urdf.xacro')
    gz_bridge_config_path = os.path.join(pkg_share, 'config', 'gz_bridge.yaml')
    world_path = os.path.join(pkg_share, 'worlds', 'my_world.sdf')
    rviz_config_path = os.path.join(pkg_share, 'rviz', 'sim.rviz')

    # 1. Launch Gazebo (GZ Sim) with an empty world, running immediately (-r)
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_path}',
            'on_exit_shutdown': 'true',   
        }.items(),
    )

    # 2. Compile Xacro into URDF and publish /robot_description, /tf, /tf_static
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': ParameterValue(
                Command(['xacro ', urdf_path]),
                value_type=str
            ),
            'use_sim_time': True,
        }],
    )

    # 3. Spawn the robot into Gazebo by reading /robot_description
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=[
            '-name', 'my_diff_bot',
            '-topic', 'robot_description',
            '-z', '0.1',
        ],
    )

    # 4. Bridge topics between ROS 2 and Gazebo using our YAML config
    gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        output='screen',
        parameters=[{
            'config_file': gz_bridge_config_path,
            'use_sim_time': True,
        }],
    )

    # 5. Open RViz2
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        arguments=['-d', rviz_config_path],
        parameters=[{'use_sim_time': True}],
    )

    return LaunchDescription([
        gz_sim,
        robot_state_publisher,
        spawn_robot,
        gz_bridge,
        rviz,
    ])