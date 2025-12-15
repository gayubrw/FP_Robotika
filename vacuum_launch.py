#!/usr/bin/env python3
"""
Launch file untuk Vacuum Robot System
Menjalankan Gazebo Sim + semua ROS 2 nodes
"""

from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node
import os

def generate_launch_description():
    
    # Path ke world file (sesuaikan dengan lokasi Anda)
    world_file = os.path.join(os.getcwd(), 'vacuum_world.sdf')
    
    return LaunchDescription([
        
        # 1. Launch Gazebo Sim dengan world custom
        ExecuteProcess(
            cmd=['gz', 'sim', world_file, '-r'],
            output='screen',
            name='gazebo'
        ),
        
        # 2. Goal Manager (mulai setelah 3 detik)
        TimerAction(
            period=3.0,
            actions=[
                Node(
                    package='vacuum_robot',  # Ganti dengan nama package Anda
                    executable='vacuum_goal_manager.py',
                    name='goal_manager',
                    output='screen',
                    parameters=[{
                        'use_sim_time': True
                    }]
                )
            ]
        ),
        
        # 3. Vacuum Controller (main brain)
        TimerAction(
            period=4.0,
            actions=[
                Node(
                    package='vacuum_robot',
                    executable='vacuum_controller.py',
                    name='vacuum_controller',
                    output='screen',
                    parameters=[{
                        'use_sim_time': True
                    }]
                )
            ]
        ),
        
        # 4. RViz2 untuk visualisasi (optional)
        TimerAction(
            period=5.0,
            actions=[
                Node(
                    package='rviz2',
                    executable='rviz2',
                    name='rviz2',
                    output='screen',
                    arguments=['-d', os.path.join(os.getcwd(), 'vacuum_config.rviz')]
                )
            ]
        ),
    ])
