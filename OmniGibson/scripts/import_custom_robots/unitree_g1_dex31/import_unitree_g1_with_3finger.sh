#!/bin/bash
# Script to import Unitree G1 robot and move files to proper location

set -e

export OMNIGIBSON_HEADLESS=1
export ISAAC_SIM_HEADLESS=1
export DISPLAY=""

# Determine dataset path
if [ -z "$OMNIGIBSON_DATA_PATH" ]; then
    DEFAULT_PATH="/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
    if [ -d "$DEFAULT_PATH" ]; then
        export OMNIGIBSON_DATA_PATH="$DEFAULT_PATH"
        echo "✓ Using default dataset path: $OMNIGIBSON_DATA_PATH"
    else
        # Try alternative path
        ALT_PATH="/home/users/qiang.liu/wrk/BEHAVIOR-1K/datasets"
        if [ -d "$ALT_PATH" ]; then
            export OMNIGIBSON_DATA_PATH="$ALT_PATH"
            echo "✓ Using alternative dataset path: $OMNIGIBSON_DATA_PATH"
        else
            echo "ERROR: OMNIGIBSON_DATA_PATH not set and default paths not found"
            echo "Please set OMNIGIBSON_DATA_PATH environment variable"
            exit 1
        fi
    fi
else
    echo "✓ Using OMNIGIBSON_DATA_PATH: $OMNIGIBSON_DATA_PATH"
fi

CONFIG_PATH="$OMNIGIBSON_DATA_PATH/omnigibson-robot-assets/models/unitree_g1/import_config.yaml"

echo "=========================================="
echo "Importing Unitree G1 Robot"
echo "=========================================="
echo "Config: $CONFIG_PATH"
echo ""

# Backup existing USD file BEFORE import (if it exists)
TARGET_DIR="$OMNIGIBSON_DATA_PATH/omnigibson-robot-assets/models/unitree_g1"
USD_FILE="$TARGET_DIR/usd/unitree_g1.usda"
if [ -f "$USD_FILE" ]; then
    echo "=========================================="
    echo "Backing up existing USD file"
    echo "=========================================="
    TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
    BACKUP_USD_FILE="${USD_FILE%.usda}_backup_${TIMESTAMP}.usda"
    echo "Renaming: $USD_FILE"
    echo "To: $BACKUP_USD_FILE"
    mv "$USD_FILE" "$BACKUP_USD_FILE"
    if [ $? -eq 0 ]; then
        echo "✓ Backup created: $BACKUP_USD_FILE"
    else
        echo "⚠ WARNING: Failed to create backup. Continuing anyway..."
    fi
    echo ""
fi

# Fix mesh path issue: URDF uses relative paths "meshes/..." but is in urdf/ subdirectory
# Create symlink from urdf/meshes to the actual meshes directory BEFORE import
TARGET_DIR="$OMNIGIBSON_DATA_PATH/omnigibson-robot-assets/models/unitree_g1"
URDF_MESHES_DIR="$TARGET_DIR/urdf/meshes"
ACTUAL_MESHES_DIR="$TARGET_DIR/meshes"

if [ -d "$ACTUAL_MESHES_DIR" ]; then
    if [ -L "$URDF_MESHES_DIR" ]; then
        echo "✓ Mesh symlink already exists"
    elif [ -d "$URDF_MESHES_DIR" ] || [ -e "$URDF_MESHES_DIR" ]; then
        echo "Removing existing urdf/meshes and creating symlink..."
        rm -rf "$URDF_MESHES_DIR"
        mkdir -p "$(dirname "$URDF_MESHES_DIR")"
        ln -s "../meshes" "$URDF_MESHES_DIR"
        echo "✓ Created symlink: $URDF_MESHES_DIR -> $ACTUAL_MESHES_DIR"
    else
        echo "Creating symlink for mesh path resolution..."
        mkdir -p "$(dirname "$URDF_MESHES_DIR")"
        ln -s "../meshes" "$URDF_MESHES_DIR"
        echo "✓ Created symlink: $URDF_MESHES_DIR -> $ACTUAL_MESHES_DIR"
    fi
else
    echo "⚠ WARNING: Actual meshes directory not found at: $ACTUAL_MESHES_DIR"
    echo "   Mesh files may not be accessible during import."
fi

# Run the import script
cd OmniGibson
python omnigibson/examples/robots/import_custom_robot.py --config "$CONFIG_PATH"

# Return to script directory
cd ..

# Copy USD file from custom_dataset to omnigibson-robot-assets/models/unitree_g1
# This is the expected structure for robots in OmniGibson
echo ""
echo "=========================================="
echo "Copying USD file to target location"
echo "=========================================="

# Determine source and target paths
SOURCE_USD_FILE="$OMNIGIBSON_DATA_PATH/custom_dataset/objects/robot/unitree_g1/usd/unitree_g1.usda"
TARGET_DIR="$OMNIGIBSON_DATA_PATH/omnigibson-robot-assets/models/unitree_g1"
TARGET_USD_FILE="$TARGET_DIR/usd/unitree_g1.usda"

# Check if source USD file exists
if [ ! -f "$SOURCE_USD_FILE" ]; then
    echo "⚠ WARNING: Source USD file not found: $SOURCE_USD_FILE"
    echo "   Import may have failed or file is in a different location"
    exit 1
fi

# Create target directory structure if it doesn't exist
mkdir -p "$TARGET_DIR/usd"

# Copy the USD file to target location
echo ""
echo "Copying USD file from $SOURCE_USD_FILE"
echo "To: $TARGET_USD_FILE"
cp "$SOURCE_USD_FILE" "$TARGET_USD_FILE"

if [ $? -eq 0 ]; then
    echo "✓ Copied USD file to $TARGET_USD_FILE"
    
    # Verify USD file
    if [ -f "$TARGET_USD_FILE" ]; then
        FILE_SIZE=$(du -h "$TARGET_USD_FILE" | cut -f1)
        echo "✓ USD file verified at: $TARGET_USD_FILE (size: $FILE_SIZE)"
    else
        echo "⚠ WARNING: USD file not found at: $TARGET_USD_FILE"
        exit 1
    fi
else
    echo "✗ ERROR: Failed to copy USD file"
    exit 1
fi

echo ""
echo "=========================================="
echo "Import complete!"
echo "=========================================="
