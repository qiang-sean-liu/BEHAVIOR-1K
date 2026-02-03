#!/usr/bin/env python3
"""
Diagnostic script to check if Unitree G1 robot is loaded upside down.
This will check the robot's bounding box, link positions, and orientation.
"""

import omnigibson as og
from omnigibson.macros import gm
import numpy as np
import torch as th

# Suppress warnings
import warnings
warnings.filterwarnings("ignore", message=".*DomeLight.*")

def check_robot_orientation():
    """Check if the Unitree G1 robot is loaded upside down."""
    print("=" * 80)
    print("CHECKING UNITREE G1 ROBOT ORIENTATION")
    print("=" * 80)
    
    try:
        # Create environment
        print("\n1. Creating environment...")
        cfg = {
            "scene": {"type": "Scene"},
            "robots": [{
                "type": "UnitreeG1", 
                "name": "unitree_g1",
                "position": [0.0, 0.0, 0.0],
                "orientation": [0.0, 0.0, 0.0, 1.0],  # Identity quaternion
                "load_config": {
                    "root_link_name": "pelvis",
                },
            }]
        }
        
        env = og.Environment(configs=cfg)
        print("   ✓ Environment created successfully")
        
        # Get robot
        robot = env.robots[0]
        print(f"\n2. Robot loaded: {robot.model_name}")
        
        # Get robot base position and orientation
        robot_pos, robot_ori = robot.get_position_orientation()
        print(f"\n3. Robot Base Position and Orientation:")
        print(f"   Position: [{robot_pos[0]:.4f}, {robot_pos[1]:.4f}, {robot_pos[2]:.4f}]")
        print(f"   Orientation (quaternion): [{robot_ori[0]:.4f}, {robot_ori[1]:.4f}, {robot_ori[2]:.4f}, {robot_ori[3]:.4f}]")
        
        # Get bounding box
        try:
            bbox_min, bbox_max = robot.aabb
            bbox_center = robot.aabb_center
            bbox_size = bbox_max - bbox_min
            
            print(f"\n4. Robot Bounding Box:")
            print(f"   Min: [{bbox_min[0]:.4f}, {bbox_min[1]:.4f}, {bbox_min[2]:.4f}]")
            print(f"   Max: [{bbox_max[0]:.4f}, {bbox_max[1]:.4f}, {bbox_max[2]:.4f}]")
            print(f"   Center: [{bbox_center[0]:.4f}, {bbox_center[1]:.4f}, {bbox_center[2]:.4f}]")
            print(f"   Size: [{bbox_size[0]:.4f}, {bbox_size[1]:.4f}, {bbox_size[2]:.4f}]")
            
            # Check if robot is upside down
            # If the robot is upright, the top (max Z) should be significantly higher than the base
            # If upside down, the base Z might be higher than expected
            z_range = bbox_max[2] - bbox_min[2]
            print(f"\n5. Orientation Analysis:")
            print(f"   Z range (height): {z_range:.4f}m")
            print(f"   Base Z position: {robot_pos[2]:.4f}m")
            print(f"   Bounding box bottom (min Z): {bbox_min[2]:.4f}m")
            print(f"   Bounding box top (max Z): {bbox_max[2]:.4f}m")
            print(f"   Bounding box center Z: {bbox_center[2]:.4f}m")
            
            # For a humanoid robot, if upright:
            # - Base should be near floor (Z ≈ 0 or slightly above)
            # - Top should be ~1.5-2m above base
            # - Center should be ~0.7-1m above base
            if bbox_center[2] < robot_pos[2]:
                print(f"\n   ⚠ WARNING: Bounding box center ({bbox_center[2]:.4f}m) is BELOW base position ({robot_pos[2]:.4f}m)")
                print(f"   This suggests the robot might be upside down!")
            elif bbox_center[2] > robot_pos[2] + 0.5:
                print(f"\n   ✓ Bounding box center ({bbox_center[2]:.4f}m) is above base ({robot_pos[2]:.4f}m)")
                print(f"   This suggests the robot is upright.")
            else:
                print(f"\n   ? Bounding box center is close to base position - need more analysis")
                
        except Exception as e:
            print(f"   ✗ Could not get bounding box: {e}")
        
        # Try to get key link positions
        print(f"\n6. Key Link Positions:")
        key_links = ["pelvis", "head", "left_foot", "right_foot", "left_hand", "right_hand"]
        link_positions = {}
        
        for link_name in key_links:
            try:
                # Try to find the link
                if hasattr(robot, 'links') and link_name in robot.links:
                    link = robot.links[link_name]
                    link_pos, _ = link.get_position_orientation()
                    link_positions[link_name] = link_pos
                    print(f"   {link_name:20s} Z: {link_pos[2]:8.4f}m")
                else:
                    # Try to find by partial match
                    found = False
                    if hasattr(robot, 'links'):
                        for full_name in robot.links.keys():
                            if link_name.lower() in full_name.lower():
                                link = robot.links[full_name]
                                link_pos, _ = link.get_position_orientation()
                                link_positions[link_name] = link_pos
                                print(f"   {link_name:20s} Z: {link_pos[2]:8.4f}m (found as '{full_name}')")
                                found = True
                                break
                    if not found:
                        print(f"   {link_name:20s} NOT FOUND")
            except Exception as e:
                print(f"   {link_name:20s} ERROR: {e}")
        
        # Analyze link positions
        if len(link_positions) >= 2:
            print(f"\n7. Link Position Analysis:")
            if "pelvis" in link_positions and "head" in link_positions:
                pelvis_z = link_positions["pelvis"][2]
                head_z = link_positions["head"][2]
                if head_z < pelvis_z:
                    print(f"   ⚠ WARNING: Head ({head_z:.4f}m) is BELOW pelvis ({pelvis_z:.4f}m)")
                    print(f"   This strongly suggests the robot is UPSIDE DOWN!")
                else:
                    print(f"   ✓ Head ({head_z:.4f}m) is above pelvis ({pelvis_z:.4f}m) - robot appears upright")
            
            if "pelvis" in link_positions and ("left_foot" in link_positions or "right_foot" in link_positions):
                pelvis_z = link_positions["pelvis"][2]
                foot_z = link_positions.get("left_foot", link_positions.get("right_foot"))[2]
                if foot_z > pelvis_z:
                    print(f"   ⚠ WARNING: Foot ({foot_z:.4f}m) is ABOVE pelvis ({pelvis_z:.4f}m)")
                    print(f"   This suggests the robot might be upside down!")
                else:
                    print(f"   ✓ Foot ({foot_z:.4f}m) is below pelvis ({pelvis_z:.4f}m) - appears correct")
        
        print(f"\n" + "=" * 80)
        print("DIAGNOSIS COMPLETE")
        print("=" * 80)
        
        # Clean up
        env.close()
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_robot_orientation()
