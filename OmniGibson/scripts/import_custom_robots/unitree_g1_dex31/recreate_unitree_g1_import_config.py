#!/usr/bin/env python3
"""
Script to recreate the missing import_config.yaml file for Unitree G1 robot.
"""

import os
from pathlib import Path


def find_urdf_file():
    """Find the Unitree G1 URDF file."""
    possible_locations = [
        "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets/omnigibson-robot-assets/models/unitree_g1/urdf/g1_29dof_with_hand.urdf",
        "/home/users/qiang.liu/wrk/BEHAVIOR-1K/datasets/omnigibson-robot-assets/models/unitree_g1/urdf/g1_29dof_with_hand.urdf",
        "/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf",
    ]
    
    for path in possible_locations:
        if os.path.exists(path):
            return path
    
    # Try common locations
    common_locations = [
        "/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/*.urdf",
    ]
    
    import glob
    for pattern in common_locations:
        matches = glob.glob(pattern)
        if matches:
            return matches[0]
    
    return None


def create_import_config(config_path, urdf_path, headless=True):
    """Create the import_config.yaml file."""
    config_content = f"""urdf_path: {urdf_path}
name: unitree_g1
headless: {str(headless).lower()}
overwrite: true
merge_fixed_joints: false

collision:
  decompose_method: coacd
  hull_count: 8
  coacd_links: []
  convex_links: ["pelvis"]
  no_decompose_links: []
  no_collision_links: []

base_motion:
  wheel_links: []
  wheel_joints: []
  use_sphere_wheels: false
  use_holonomic_joints: false

camera_links: []
lidar_links: []
eef_vis_links: []

curobo:
  eef_to_gripper_info: {{}}
  flip_joint_limits: []
  lock_joints: {{}}
  self_collision_ignore: {{}}
  collision_spheres: {{}}
"""
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    
    # Write config file
    with open(config_path, 'w') as f:
        f.write(config_content)
    
    print(f"✓ Created import_config.yaml at: {config_path}")
    print(f"  URDF path: {urdf_path}")


def main():
    print("=" * 80)
    print("Recreating Unitree G1 import_config.yaml")
    print("=" * 80)
    print()
    
    # Find URDF file
    urdf_path = find_urdf_file()
    if not urdf_path:
        print("✗ ERROR: Could not find Unitree G1 URDF file")
        print("   Please provide the path to the URDF file:")
        print("   python recreate_unitree_g1_import_config.py <path_to_urdf>")
        return False
    
    print(f"✓ Found URDF file: {urdf_path}")
    
    # Determine config path based on OMNIGIBSON_DATA_PATH
    if "OMNIGIBSON_DATA_PATH" in os.environ:
        base_path = os.environ["OMNIGIBSON_DATA_PATH"]
    else:
        base_path = "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
    
    config_path = os.path.join(
        base_path,
        "omnigibson-robot-assets",
        "models",
        "unitree_g1",
        "import_config.yaml"
    )
    
    # Create the config file (default to headless mode)
    create_import_config(config_path, urdf_path, headless=True)
    
    print("\n" + "=" * 80)
    print("✓ Import config recreated successfully!")
    print("=" * 80)
    print(f"\nYou can now run:")
    print(f"  cd OmniGibson")
    print(f"  python omnigibson/examples/robots/import_custom_robot.py --config {config_path}")
    
    return True


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        # Use provided URDF path
        urdf_path = sys.argv[1]
        if not os.path.exists(urdf_path):
            print(f"✗ ERROR: URDF file not found: {urdf_path}")
            sys.exit(1)
        
        if "OMNIGIBSON_DATA_PATH" in os.environ:
            base_path = os.environ["OMNIGIBSON_DATA_PATH"]
        else:
            base_path = "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
        
        config_path = os.path.join(
            base_path,
            "omnigibson-robot-assets",
            "models",
            "unitree_g1",
            "import_config.yaml"
        )
        
        create_import_config(config_path, urdf_path, headless=True)
    else:
        success = main()
        sys.exit(0 if success else 1)
