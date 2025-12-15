#!/bin/bash
# TESTING STEP BY STEP

echo "════════════════════════════════════════════════════"
echo "  🧪 VACUUM ROBOT - STEP BY STEP TESTING"
echo "════════════════════════════════════════════════════"
echo ""

# Step 1
echo "📋 STEP 1: Kill old processes"
echo "────────────────────────────────────────────────────"
pkill -f "gz sim" 2>/dev/null
pkill -f "vacuum_" 2>/dev/null
sleep 2
echo "✅ Cleaned"
echo ""

# Step 2
echo "🚀 STEP 2: Launch Gazebo (will open in background)"
echo "────────────────────────────────────────────────────"
echo "Starting Gazebo... Please wait 10 seconds..."
gz sim vacuum_world.sdf -r > /tmp/gazebo.log 2>&1 &
GZ_PID=$!
sleep 10

# Check if Gazebo is running
if ps -p $GZ_PID > /dev/null; then
    echo "✅ Gazebo is running (PID: $GZ_PID)"
else
    echo "❌ Gazebo failed to start!"
    echo "Check log: cat /tmp/gazebo.log"
    exit 1
fi
echo ""

# Step 3
echo "📡 STEP 3: Check available topics"
echo "────────────────────────────────────────────────────"
gz topic -l
echo ""

# Step 4
echo "🎮 STEP 4: Test manual control"
echo "────────────────────────────────────────────────────"
echo "Sending forward command..."
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.3}" &
CMD_PID=$!
sleep 3
echo "Stopping robot..."
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.0}"
sleep 1
kill $CMD_PID 2>/dev/null
echo "✅ Manual control test complete"
echo ""

# Step 5
echo "📊 STEP 5: Monitor /odom for 3 seconds"
echo "────────────────────────────────────────────────────"
timeout 3 gz topic -e -t /odom 2>&1 | head -20
echo ""

# Step 6
echo "════════════════════════════════════════════════════"
echo "🎯 READY TO LAUNCH FULL SYSTEM!"
echo "════════════════════════════════════════════════════"
echo ""
echo "Gazebo is running in background (PID: $GZ_PID)"
echo ""
echo "Next steps:"
echo "  1. In NEW terminal, run:"
echo "     cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx"
echo "     python3 vacuum_goal_manager.py"
echo ""
echo "  2. In ANOTHER terminal, run:"
echo "     python3 vacuum_controller.py"
echo ""
echo "  OR use the automated script:"
echo "     ./run_vacuum.sh"
echo ""
echo "To stop Gazebo:"
echo "  kill $GZ_PID"
echo ""
echo "════════════════════════════════════════════════════"
