#!/bin/bash
# Script to capture 10 images of the Unitree G1 robot from different camera poses

set -e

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

# Set headless mode
export OMNIGIBSON_HEADLESS=1
export ISAAC_SIM_HEADLESS=1
export DISPLAY=""
export RTX_DRIVER_VERIFICATION=0
export OMNI_DISABLE_RTX=1
export CARB_DISABLE_RTX=1
export OMNI_KIT_ACCEPT_EULA=YES

echo "=========================================="
echo "Capturing Unitree G1 Robot Images"
echo "=========================================="
echo ""

# Run the Python script
cd "$(dirname "$0")"
python3 capture_unitree_g1_video.py

exit_code=$?

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✓ Image capture completed successfully!"
    echo "=========================================="
else
    echo ""
    echo "=========================================="
    echo "✗ Image capture failed!"
    echo "=========================================="
    exit $exit_code
fi
