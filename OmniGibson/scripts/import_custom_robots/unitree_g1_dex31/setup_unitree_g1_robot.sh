#!/bin/bash
# Script to set up Unitree G1 humanoid robot with 3-finger dexterous hands for OmniGibson

set -e

echo "=========================================="
echo "Setting up Unitree G1 Humanoid Robot"
echo "=========================================="

# Determine dataset path
if [ -z "$OMNIGIBSON_DATA_PATH" ]; then
    DEFAULT_PATH="/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
    if [ -d "$DEFAULT_PATH" ]; then
        export OMNIGIBSON_DATA_PATH="$DEFAULT_PATH"
        echo "✓ Using default dataset path: $OMNIGIBSON_DATA_PATH"
    else
        echo "ERROR: OMNIGIBSON_DATA_PATH not set and default path not found"
        echo "Please set OMNIGIBSON_DATA_PATH environment variable"
        exit 1
    fi
else
    echo "✓ Using OMNIGIBSON_DATA_PATH: $OMNIGIBSON_DATA_PATH"
fi

# Robot assets path
ROBOT_ASSETS_PATH="$OMNIGIBSON_DATA_PATH/omnigibson-robot-assets"
UNITREE_G1_PATH="$ROBOT_ASSETS_PATH/models/unitree_g1"

# Source URDF location
SOURCE_URDF="/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf"
SOURCE_MESHES_DIR="/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/meshes"

echo ""
echo "Step 1: Checking source files..."
echo "----------------------------------------"

# Check if source URDF exists
if [ ! -f "$SOURCE_URDF" ]; then
    echo "ERROR: Source URDF file not found: $SOURCE_URDF"
    echo "Please ensure the unitree_ros repository is available at /mnt/nas26/qiang.liu/unitree_ros"
    exit 1
fi

echo "✓ Found source URDF: $SOURCE_URDF"

# Check if source meshes directory exists
if [ ! -d "$SOURCE_MESHES_DIR" ]; then
    echo "⚠️  Warning: Source meshes directory not found: $SOURCE_MESHES_DIR"
    echo "   Mesh files may need to be copied manually"
else
    echo "✓ Found source meshes directory: $SOURCE_MESHES_DIR"
fi

echo ""
echo "Step 2: Organizing files in OmniGibson dataset structure..."
echo "----------------------------------------"

# Create directory structure
mkdir -p "$UNITREE_G1_PATH/urdf"
mkdir -p "$UNITREE_G1_PATH/meshes"
mkdir -p "$UNITREE_G1_PATH/usd"
mkdir -p "$UNITREE_G1_PATH/curobo"

echo "✓ Created directory structure at: $UNITREE_G1_PATH"

# Copy URDF file
cp "$SOURCE_URDF" "$UNITREE_G1_PATH/urdf/g1_29dof_with_hand.urdf"
echo "✓ Copied URDF to: $UNITREE_G1_PATH/urdf/g1_29dof_with_hand.urdf"

# Copy mesh files
if [ -d "$SOURCE_MESHES_DIR" ]; then
    echo "Copying mesh files from $SOURCE_MESHES_DIR..."
    cp -r "$SOURCE_MESHES_DIR"/* "$UNITREE_G1_PATH/meshes/" 2>/dev/null || {
        echo "⚠️  Warning: Some mesh files may have failed to copy"
    }
    
    # Count copied files
    MESH_COUNT=$(find "$UNITREE_G1_PATH/meshes" -type f \( -name "*.stl" -o -name "*.STL" -o -name "*.dae" -o -name "*.obj" \) 2>/dev/null | wc -l)
    if [ "$MESH_COUNT" -gt 0 ]; then
        echo "✓ Copied $MESH_COUNT mesh files"
    else
        echo "⚠️  Warning: No mesh files found. You may need to copy them manually."
    fi
else
    echo "⚠️  Warning: Source meshes directory not found. Mesh files need to be copied manually."
    echo "   Expected location: $SOURCE_MESHES_DIR"
fi

# Also check for hand meshes in inspire_hand directory
INSPIRE_HAND_MESHES="/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/inspire_hand/meshes"
if [ -d "$INSPIRE_HAND_MESHES" ]; then
    echo "Copying hand mesh files from inspire_hand directory..."
    cp -r "$INSPIRE_HAND_MESHES"/* "$UNITREE_G1_PATH/meshes/" 2>/dev/null || true
    echo "✓ Copied hand mesh files"
fi

# Check for dexterous hand meshes
DEX_HAND_MESHES="/mnt/nas26/qiang.liu/unitree_ros/robots/dexterous_hand_description/dex3_1/meshes"
if [ -d "$DEX_HAND_MESHES" ]; then
    echo "Copying 3-finger dexterous hand mesh files..."
    cp -r "$DEX_HAND_MESHES"/* "$UNITREE_G1_PATH/meshes/" 2>/dev/null || true
    echo "✓ Copied 3-finger hand mesh files"
fi

echo ""
echo "Step 3: Fixing mesh path references..."
echo "----------------------------------------"

# Fix mesh path issue: URDF uses relative paths "meshes/..." but is in urdf/ subdirectory
# Create symlink from urdf/meshes to the actual meshes directory
# This allows the URDF to find meshes when it's located in urdf/ subdirectory
URDF_MESHES_DIR="$UNITREE_G1_PATH/urdf/meshes"
ACTUAL_MESHES_DIR="$UNITREE_G1_PATH/meshes"

if [ -d "$ACTUAL_MESHES_DIR" ]; then
    if [ -L "$URDF_MESHES_DIR" ]; then
        echo "✓ Mesh symlink already exists"
    elif [ -d "$URDF_MESHES_DIR" ] || [ -e "$URDF_MESHES_DIR" ]; then
        echo "Removing existing urdf/meshes and creating symlink..."
        rm -rf "$URDF_MESHES_DIR"
        ln -s "../meshes" "$URDF_MESHES_DIR"
        echo "✓ Created symlink: $URDF_MESHES_DIR -> $ACTUAL_MESHES_DIR"
    else
        echo "Creating symlink for mesh path resolution..."
        ln -s "../meshes" "$URDF_MESHES_DIR"
        echo "✓ Created symlink: $URDF_MESHES_DIR -> $ACTUAL_MESHES_DIR"
    fi
    echo "   This allows URDF (in urdf/) to find meshes using relative paths"
else
    echo "⚠️  Warning: Actual meshes directory not found at: $ACTUAL_MESHES_DIR"
    echo "   Mesh symlink will be created after meshes are copied."
fi

echo ""
echo "Step 4: Creating import configuration..."
echo "----------------------------------------"

# Create import config YAML
IMPORT_CONFIG="$UNITREE_G1_PATH/import_config.yaml"
cat > "$IMPORT_CONFIG" << 'EOF'
urdf_path: PLACEHOLDER_URDF_PATH
name: unitree_g1
headless: false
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

camera_links: ["d435_link", "mid360_link"]
lidar_links: []
eef_vis_links: ["left_hand_palm_link", "right_hand_palm_link"]

curobo:
  eef_to_gripper_info: {}
  flip_joint_limits: []
  lock_joints: {}
  self_collision_ignore: {}
  collision_spheres: {}
EOF

# Replace placeholder with actual path
sed -i "s|PLACEHOLDER_URDF_PATH|$UNITREE_G1_PATH/urdf/g1_29dof_with_hand.urdf|g" "$IMPORT_CONFIG"

echo "✓ Created import configuration: $IMPORT_CONFIG"
echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Review and edit the import config: $IMPORT_CONFIG"
echo "2. Check URDF file paths (should use relative paths like 'meshes/...')"
echo "   Note: Mesh symlink has been created so URDF can find meshes correctly"
echo "3. Run the URDF examination script:"
echo "   python examine_unitree_g1_urdf.py"
echo "4. Run the import script to convert URDF to USD:"
echo "   bash import_unitree_g1_with_3finger.sh"
echo "   OR manually:"
echo "   cd OmniGibson"
echo "   python omnigibson/examples/robots/import_custom_robot.py --config $IMPORT_CONFIG"
echo ""
echo "Files are located at: $UNITREE_G1_PATH"
