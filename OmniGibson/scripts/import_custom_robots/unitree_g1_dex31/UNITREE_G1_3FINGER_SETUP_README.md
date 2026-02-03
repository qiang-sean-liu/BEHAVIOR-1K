# Unitree G1 Humanoid Robot with 3-Finger Dexterous Hands Setup Guide

This guide explains how to complete the setup of the Unitree G1 humanoid robot with 3-finger dexterous hands in OmniGibson.

## What Has Been Done

1. ✅ Created setup script (`setup_unitree_g1_robot.sh`) to organize files
2. ✅ Created URDF examination script (`examine_unitree_g1_urdf.py`)
3. ✅ Created import config recreation script (`recreate_unitree_g1_import_config.py`)
4. ✅ Created URDF path fixing script (`fix_unitree_g1_urdf_paths.py`)

## Next Steps

### Step 1: Organize Files

Run the setup script to organize the Unitree G1 URDF and mesh files:

```bash
cd /mnt/nas26/qiang.liu/BEHAVIOR-1K
bash setup_unitree_g1_robot.sh
```

This will:
- Copy the URDF file from `/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf`
- Copy mesh files to the OmniGibson dataset directory
- Create the import configuration file

**Note:** The URDF file is already available at `/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf`

### Step 2: Fix URDF File Paths (If Needed)

The URDF file uses relative paths like `meshes/...` which should work, but you may need to adjust them. Check if paths need fixing:

```bash
python fix_unitree_g1_urdf_paths.py <path_to_urdf>
```

This script will:
- Check for `package://` URIs and convert them to relative paths
- Backup the original URDF file
- Update mesh file paths if needed

### Step 3: Examine URDF Structure

After organizing files, examine the URDF to get the correct link and joint names:

```bash
python examine_unitree_g1_urdf.py <path_to_g1_29dof_with_hand.urdf>
```

Or if the URDF is in the default location:
```bash
python examine_unitree_g1_urdf.py
```

This script will:
- Parse the URDF file
- Identify arm and leg structures
- Identify hand/finger structures (3-finger dexterous hand)
- Generate Python code suggestions for updating the robot class

### Step 4: Create/Update Robot Class

Create `OmniGibson/omnigibson/robots/unitree_g1.py` and update the following methods with the actual link/joint names from the URDF:

- `arm_link_names()` - List of links for each arm
- `arm_joint_names()` - List of joints for each arm
- `eef_link_names()` - End-effector link names (hand palm links)
- `hand_link_names()` - Hand and finger link names
- `hand_joint_names()` - Hand and finger joint names
- `leg_link_names()` - List of links for each leg
- `leg_joint_names()` - List of joints for each leg
- `base_link_names()` - Base/torso link names (pelvis, torso)
- `_default_joint_pos` - Default joint positions
- `disabled_collision_pairs()` - Links that should not collide

Use the output from `examine_unitree_g1_urdf.py` to fill in these values.

**Note:** The robot has 3-finger dexterous hands with:
- Thumb (3 joints: thumb_0, thumb_1, thumb_2)
- Index finger (2 joints: index_0, index_1)
- Middle finger (2 joints: middle_0, middle_1)

### Step 5: Register Robot Class

Add the robot to `OmniGibson/omnigibson/robots/__init__.py`:

```python
from omnigibson.robots.unitree_g1 import UnitreeG1

__all__ = [
    # ... existing robots ...
    "UnitreeG1",
]
```

### Step 6: Review Import Configuration

The import configuration can be created automatically:

```bash
python recreate_unitree_g1_import_config.py
```

Or manually create/edit:
```
<OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/import_config.yaml
```

**Recommended Configuration:**
- ✅ **collision.decompose_method**: `coacd` (good default for complex meshes)
- ✅ **collision.convex_links**: `["pelvis"]` (base link uses convex hull)
- ✅ **collision.coacd_links**: `[]` (all other links use CoACD)
- ✅ **eef_vis_links**: Add visual markers for left and right hand palm links
- ✅ **curobo.self_collision_ignore**: Configure pairs for stable physics

**Optional Enhancements** (can be done later):
- Add more links to `convex_links` if physics is unstable
- Add more `self_collision_ignore` pairs if needed
- Configure `collision_spheres` for CuRobo motion planning (can be auto-generated)

### Step 7: Install CoACD (Required for Collision Decomposition)

**CoACD** (Convex Approximate Collision Detection) is required for collision mesh decomposition when using the `coacd` method.

Install it with:
```bash
pip install coacd
```

**Alternative:** If you prefer not to install CoACD, you can change the collision method in `import_config.yaml`:
```yaml
collision:
  decompose_method: convex  # or "null" - simpler but less accurate
```

### Step 8: Convert URDF to USD

**Why convert?** OmniGibson uses USD (Universal Scene Description) as its native format, not URDF. USD provides physics integration, rendering, and performance optimizations that URDF doesn't. The conversion is a one-time process that creates the USD file used for all simulations.

**What happens during conversion:**
- URDF links/joints → USD primitives and scene graph
- Mesh files → Optimized USD geometry
- Collision meshes → Convex decomposition for physics
- Physics properties → USD physics APIs
- Hand/finger joints → Articulated hand structure

Run the import script to convert URDF to USD format:

**For headless mode (recommended for servers without display):**
```bash
# Set headless environment variables
export OMNIGIBSON_HEADLESS=1
export ISAAC_SIM_HEADLESS=1
export DISPLAY=""

cd OmniGibson
python omnigibson/examples/robots/import_custom_robot.py \
    --config <OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/import_config.yaml
```

**For GUI mode (if you have a display):**
```bash
cd OmniGibson
python omnigibson/examples/robots/import_custom_robot.py \
    --config <OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/import_config.yaml
```

**Example:**
```bash
python OmniGibson/omnigibson/examples/robots/import_custom_robot.py \
    --config /mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets/omnigibson-robot-assets/models/unitree_g1/import_config.yaml
```

**Note:** Make sure the `import_config.yaml` has `headless: true` if you're running without a display, or `headless: false` if you have a GUI available.

This will:
- Convert URDF to USD format
- Perform collision decomposition
- Set up articulation root for physics
- Generate CuRobo configs (if specified)

**Note:** This requires Isaac Sim to be running. You may need to set up your environment first.

### Step 9: Fix Palm Visibility (Required)

**Problem:** The palm links (`left_hand_palm_link` and `right_hand_palm_link`) are set to `visibility = "invisible"` in the USD file, making them invisible in rendered images.

**Solution:** Runtime visibility fix scripts that automatically make palms visible when the robot loads.

**Scripts Created:**
1. **`fix_palm_visibility_runtime.py`** - Main fix function that:
   - Finds actual USD prim paths dynamically (handles scene structure variations)
   - Sets `link.visible = True` via OmniGibson API
   - Makes prims visible via USD API
   - Fixes visual mesh visibility at all levels
   - Sets purpose to "default" on prims and meshes

2. **`diagnose_palm_missing.py`** - Diagnostic script that:
   - Checks palm link existence and structure
   - Verifies visibility attributes
   - Finds actual prim paths
   - Tests visibility fixes
   - Captures a test image to verify palms are visible

**Usage:**

The fix is automatically applied in the capture script, but you can test it manually:

```bash
# Run diagnostic to check palm visibility
python diagnose_palm_missing.py

# The capture script automatically applies the fix
python capture_unitree_g1_image.py
```

**Integration:**

The `capture_unitree_g1_image.py` script automatically imports and calls the fix function:
```python
from fix_palm_visibility_runtime import fix_palm_visibility
fixes_applied = fix_palm_visibility(robot)
```

This ensures palms are visible in all captured images without manual intervention.

**Technical Details:**
- **Root Cause:** USD file has `token visibility = "invisible"` on palm link prims
- **Actual Prim Paths:** `/World/scene_0/controllable__unitreeg1__unitree_g1/{palm_name}`
- **Fix Location:** Applied at runtime after robot loads (step 2b in capture script)
- **Fix Levels:** Link object → USD prim → Visual meshes → Child prims

### Step 10: Test the Robot

Create test scripts to verify the robot loads correctly:

```bash
python test_unitree_g1_bot.py
python capture_unitree_g1_image.py
```

The capture script will automatically fix palm visibility before capturing images.

## Robot Specifications

- **Model**: Unitree G1
- **DOF**: 29 DOF (body) + 14 DOF (hands) = 43 DOF total
- **Hands**: 3-finger dexterous hands (thumb, index, middle)
- **Base Link**: `pelvis`
- **Torso Link**: `torso_link`
- **End Effectors**: `left_hand_palm_link`, `right_hand_palm_link`

## Troubleshooting

### URDF File Not Found
- Check that the URDF file is at `/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf`
- Verify `OMNIGIBSON_DATA_PATH` is set correctly
- Check file permissions

### Mesh Files Not Found
- Verify all mesh files referenced in URDF are present in the meshes directory
- Check that mesh file paths in URDF are correct (should be relative paths like `meshes/...`)
- The meshes should be in `<OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/meshes/`

### Import Script Fails / Segmentation Fault

**Common Error: Segmentation fault during import**

This usually happens when:
1. **Headless mode mismatch**: The config has `headless: false` but you're running without a display
2. **XR extensions not disabled**: XR extensions can cause segfaults in headless environments
3. **RTX driver issues**: Driver verification can fail in headless mode

**Solution 1: Use headless mode (recommended for servers)**
```bash
# Set environment variable before running
export OMNIGIBSON_HEADLESS=1
export ISAAC_SIM_HEADLESS=1
export DISPLAY=""

# Or update the import_config.yaml to have:
headless: true
```

**Solution 2: Run with GUI (if you have a display)**
```bash
# Make sure you have a display available
export DISPLAY=:0  # or your display number

# Update import_config.yaml to have:
headless: false
```

**Solution 3: Check XR extensions are disabled**
The import script should automatically disable XR extensions, but verify:
- Check that `--/app/extensions/omni.kit.xr.*/disabled=true` is in the command
- Verify environment variables: `OMNI_DISABLE_RTX=1`, `CARB_DISABLE_RTX=1`

**Solution 4: Recreate config with headless mode**
```bash
# This will create a config with headless: true by default
python recreate_unitree_g1_import_config.py
```

**Error Messages to Watch For:**
- `AttributeError: 'NoneType' object has no attribute 'get_keyboard'` → Set `headless: true`
- `Cannot setup ExternalDragDrop without a default window` → Set `headless: true`
- `Segmentation fault` → Usually headless mode issue or XR extension problem

### Robot Class Errors
- Verify all link/joint names match the URDF
- Check that required properties are defined
- Review error messages for missing methods/properties
- Ensure hand joints are properly configured

### Physics Instability
- Adjust collision decomposition settings
- Simplify collision meshes
- Check joint limits and damping
- Review inertia properties in URDF
- Consider adding more self-collision ignore pairs

### Hand/Finger Issues
- Verify hand joint names match the URDF (thumb_0, thumb_1, thumb_2, index_0, index_1, middle_0, middle_1)
- Check that hand links are properly connected in the URDF
- Ensure hand joints have proper limits defined

### Palm Visibility Issues

**Problem:** Palms are missing/invisible in rendered images.

**Symptoms:**
- Robot appears in images but palms are not visible
- Diagnostic shows `Link visible: False` and `USD visibility attribute: invisible`

**Solution:**
The fix is automatically applied in `capture_unitree_g1_image.py`. If you're using a custom script:

```python
from fix_palm_visibility_runtime import fix_palm_visibility
# After robot loads:
fixes_applied = fix_palm_visibility(robot)
```

**Diagnostic:**
Run the diagnostic script to check palm visibility:
```bash
python diagnose_palm_missing.py
```

This will:
- Show actual prim paths
- Check visibility attributes
- Apply fixes automatically
- Capture a test image to verify

**Common Issues:**
- Prim paths may vary based on scene structure - the fix script handles this automatically
- Materials may be missing - this is a separate issue from visibility
- If palms are still missing after fix, check materials and mesh geometry

## File Locations

- **Setup script**: `setup_unitree_g1_robot.sh`
- **URDF examination**: `examine_unitree_g1_urdf.py`
- **URDF path fixing**: `fix_unitree_g1_urdf_paths.py`
- **Import config recreation**: `recreate_unitree_g1_import_config.py`
- **Palm visibility fix**: `fix_palm_visibility_runtime.py`
- **Palm diagnostic**: `diagnose_palm_missing.py`
- **Image capture**: `capture_unitree_g1_image.py`
- **Robot class**: `OmniGibson/omnigibson/robots/unitree_g1.py`
- **Robot assets**: `<OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/`
- **Import config**: `<OMNIGIBSON_DATA_PATH>/omnigibson-robot-assets/models/unitree_g1/import_config.yaml`
- **Source URDF**: `/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf`

## Additional Resources

- OmniGibson custom robot import tutorial: https://behavior.stanford.edu/omnigibson/tutorials/custom_robot_import.html
- Unitree Robotics: https://www.unitree.com/
- Unitree ROS repository: https://github.com/unitreerobotics/unitree_ros
- See `ADDING_NEW_HUMANOID_ROBOT.md` for general guidance

## Working Scripts Summary

### Core Setup Scripts
1. **`setup_unitree_g1_robot.sh`** - Organizes URDF and mesh files
2. **`examine_unitree_g1_urdf.py`** - Analyzes URDF structure
3. **`fix_unitree_g1_urdf_paths.py`** - Fixes mesh paths in URDF
4. **`recreate_unitree_g1_import_config.py`** - Creates import configuration

### Palm Visibility Fix (Required)
5. **`fix_palm_visibility_runtime.py`** - Main fix function
   - Automatically fixes palm visibility when robot loads
   - Finds actual prim paths dynamically
   - Fixes visibility at multiple levels (link, prim, meshes)
   - Used by capture script automatically

6. **`diagnose_palm_missing.py`** - Diagnostic tool
   - Checks palm link structure and visibility
   - Finds actual USD prim paths
   - Applies fixes and captures test image
   - Run manually to verify palm visibility

### Image Capture
7. **`capture_unitree_g1_image.py`** - Main image capture script
   - Captures 10 images with different robot poses
   - Automatically fixes palm visibility (calls `fix_palm_visibility_runtime`)
   - Handles robot orientation (fixes upside-down loading)
   - Controls finger poses (straight, closed, etc.)
   - Moves camera around robot for different viewpoints
   - Saves images to `./robot_images/unitree_g1/`

**Usage:**
```bash
# Capture images (automatically fixes palm visibility)
python capture_unitree_g1_image.py
# or
bash capture_unitree_g1_image.sh

# Diagnose palm visibility issues
python diagnose_palm_missing.py
```

## Notes

- The robot class needs to be created with proper link/joint names from the URDF
- The 3-finger dexterous hand has 7 DOF per hand (3 for thumb, 2 each for index and middle)
- Some properties may need adjustment based on the robot's specific capabilities
- CuRobo configuration is optional but recommended for manipulation tasks
- The robot may need tuning of physics parameters for stable simulation
- Hand control will require careful configuration of finger joints
- **Palm visibility fix is automatically applied** - no manual intervention needed when using `capture_unitree_g1_image.py`