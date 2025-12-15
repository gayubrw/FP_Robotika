#!/bin/bash
# Script untuk debugging - cek apakah semua topic berfungsi

echo "🔍 Checking Gazebo Topics..."
echo "======================================"

echo ""
echo "📋 All available topics:"
gz topic -l

echo ""
echo "======================================"
echo "🔧 Testing critical topics:"
echo "======================================"

echo ""
echo "1️⃣  Checking /cmd_vel (velocity commands):"
timeout 2 gz topic -e -t /cmd_vel | head -n 5

echo ""
echo "2️⃣  Checking /odom (robot position):"
timeout 2 gz topic -e -t /odom | head -n 5

echo ""
echo "3️⃣  Checking /scan (lidar data):"
timeout 2 gz topic -e -t /scan | head -n 5

echo ""
echo "4️⃣  Checking /camera (camera feed):"
timeout 2 gz topic -e -t /camera | head -n 5

echo ""
echo "======================================"
echo "💡 Manual commands untuk debugging:"
echo "======================================"
echo "  gz topic -e -t /cmd_vel       # Monitor velocity commands"
echo "  gz topic -e -t /odom          # Monitor odometry"
echo "  gz model -l                   # List all models"
echo "  gz model -m vacuum_robot -i   # Info about robot"
echo ""
