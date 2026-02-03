#!/usr/bin/env python3
"""
Direct USD rendering script - bypasses OmniGibson's robot loading to render USD file directly.
This helps determine if the palm rendering issue is in the USD file or OmniGibson's pipeline.

Usage:
    conda activate behavior
    python render_usd_direct.py                    # Headless mode (default)
    python render_usd_direct.py --no-headless      # With GUI
    python render_usd_direct.py --headless         # Explicitly headless
"""

import os
import sys
import argparse
from pathlib import Path
import numpy as np
import torch as th
from PIL import Image
import random

# CRITICAL: Set dataset path BEFORE importing anything
if "OMNIGIBSON_DATA_PATH" not in os.environ:
    dataset_path = "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
    if os.path.exists(dataset_path):
        os.environ["OMNIGIBSON_DATA_PATH"] = dataset_path
    else:
        alt_path = "/home/users/qiang.liu/wrk/BEHAVIOR-1K/datasets"
        if os.path.exists(alt_path):
            os.environ["OMNIGIBSON_DATA_PATH"] = alt_path

# Parse command-line arguments
parser = argparse.ArgumentParser(description="Render USD file directly using Isaac Sim")
parser.add_argument("--headless", action="store_true", default=None,
                    help="Run in headless mode (default: True)")
parser.add_argument("--no-headless", action="store_true",
                    help="Run with GUI (disable headless mode)")
args, unknown = parser.parse_known_args()

# Set headless mode based on arguments or environment variable
if args.no_headless:
    HEADLESS = False
elif args.headless is not None:
    HEADLESS = args.headless
else:
    # Default to headless unless explicitly disabled
    HEADLESS = os.environ.get("OMNIGIBSON_HEADLESS", "1").lower() in ("true", "1", "t")

if HEADLESS:
    os.environ["OMNIGIBSON_HEADLESS"] = "1"
    os.environ["ISAAC_SIM_HEADLESS"] = "1"
    os.environ["DISPLAY"] = ""
else:
    # Non-headless mode - allow GUI
    os.environ["OMNIGIBSON_HEADLESS"] = "0"
    os.environ["ISAAC_SIM_HEADLESS"] = "0"

os.environ["RTX_DRIVER_VERIFICATION"] = "0"
os.environ["OMNI_DISABLE_RTX"] = "1"
os.environ["CARB_DISABLE_RTX"] = "1"
os.environ["OMNI_KIT_ACCEPT_EULA"] = "YES"

# Add Isaac Sim arguments to disable RTX and XR extensions
isaac_sim_args = [
    "--/app/extensions/omni.kit.xr.core/disabled=true",
    "--/app/extensions/omni.kit.xr.profile.vr/disabled=true",
    "--/app/extensions/omni.kit.xr/disabled=true",
    "--/rtx/verifyDriverVersion/enabled=false",
    "--/rtx/enabled=false",
]
sys.argv.extend(isaac_sim_args)

# Import after setting environment variables
import omnigibson as og
import omnigibson.lazy as lazy
from omnigibson.sensors import VisionSensor
import omnigibson.utils.transform_utils as T


def render_usd_direct():
    """Render USD file directly using Isaac Sim, bypassing OmniGibson's robot loading."""
    print("=" * 80)
    print("Direct USD Rendering (Bypassing OmniGibson Robot Loading)")
    print("=" * 80)
    
    # Show configuration
    headless_status = os.environ.get("OMNIGIBSON_HEADLESS", "1")
    rtx_status = os.environ.get("OMNI_DISABLE_RTX", "1")
    print(f"Headless mode: {headless_status}")
    print(f"RTX disabled: {rtx_status}")
    
    # USD file path
    dataset_path = os.environ.get("OMNIGIBSON_DATA_PATH", 
                                   "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets")
    usd_path = os.path.join(
        dataset_path,
        "omnigibson-robot-assets/models/unitree_g1/usd/unitree_g1.usda"
    )
    
    if not os.path.exists(usd_path):
        print(f"ERROR: USD file not found at: {usd_path}")
        return False
    
    print(f"\nUSD file: {usd_path}")
    
    # Create output directory
    output_dir = Path("./robot_images/unitree_g1_usd_direct")
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir.absolute()}\n")
    
    try:
        # Initialize Isaac Sim via OmniGibson
        print("1. Initializing Isaac Sim...")
        
        # Create a minimal environment to initialize Isaac Sim (no floor)
        cfg = {
            "scene": {
                "type": "Scene",
                "use_floor_plane": False,  # No floor plane
                "use_skybox": True,
            },
            "robots": [],  # No robots - we'll load USD directly
            "render": {
                "viewer_width": 1920,
                "viewer_height": 1080,
            }
        }
        
        env = og.Environment(configs=cfg)
        print("   ✓ Environment created")
        
        # Disable RTX in renderer settings (additional safety)
        print("\n1a. Disabling RTX in renderer settings...")
        try:
            carb_settings = lazy.carb.settings.get_settings()
            carb_settings.set_bool("/rtx/enabled", False)
            carb_settings.set_bool("/rtx/verifyDriverVersion/enabled", False)
            # Also disable RTX features that might be enabled by default
            carb_settings.set_bool("/rtx/reflections/enabled", False)
            carb_settings.set_bool("/rtx/indirectDiffuse/enabled", False)
            carb_settings.set_bool("/rtx/ambientOcclusion/enabled", False)
            print("   ✓ RTX disabled in renderer settings")
        except Exception as e:
            print(f"   Note: Could not disable RTX in renderer settings: {e}")
        
        # Get the stage
        stage = og.sim.stage
        
        # Reference the robot USD file into the stage
        print("\n2. Loading USD file...")
        
        # First, check what the root prim of the USD file is
        print("   Checking USD file root prim...")
        temp_stage = lazy.pxr.Usd.Stage.Open(usd_path)
        if temp_stage:
            root_prim = temp_stage.GetDefaultPrim()
            if root_prim and root_prim.IsValid():
                root_prim_path = str(root_prim.GetPath())
                print(f"   USD file root prim: {root_prim_path}")
            else:
                # Check if there's a /unitree_g1 prim
                unitree_prim = temp_stage.GetPrimAtPath("/unitree_g1")
                if unitree_prim.IsValid():
                    root_prim_path = "/unitree_g1"
                    print(f"   Found /unitree_g1 prim in USD file")
                else:
                    root_prim_path = None
                    print(f"   ⚠ Could not determine root prim, using default")
            del temp_stage
        else:
            root_prim_path = None
            print(f"   ⚠ Could not open USD file to check root prim")
        
        # IMPORTANT: The USD file likely has root prim /unitree_g1
        # We need to reference it correctly. Try using Isaac Sim's utility function
        robot_prim_path = "/World/unitree_g1"
        try:
            # Use Isaac Sim's utility function (same as OmniGibson uses)
            lazy.isaacsim.core.utils.stage.add_reference_to_stage(
                usd_path=usd_path,
                prim_path=robot_prim_path
            )
            print(f"   ✓ USD file referenced using Isaac Sim utility at: {robot_prim_path}")
        except Exception as e:
            print(f"   ⚠ Isaac Sim utility failed: {e}")
            print(f"   Trying manual reference...")
            # Fallback to manual reference
            robot_prim = stage.GetPrimAtPath(robot_prim_path)
            if not robot_prim.IsValid():
                robot_prim = stage.DefinePrim(robot_prim_path, "Xform")
            refs = robot_prim.GetReferences()
            refs.ClearReferences()
            refs.AddReference(usd_path)
            print(f"   ✓ USD file manually referenced at: {robot_prim_path}")
        
        # Get the robot prim
        robot_prim = stage.GetPrimAtPath(robot_prim_path)
        if not robot_prim.IsValid():
            print(f"   ✗ ERROR: Robot prim not found at {robot_prim_path}")
            print(f"   Checking if robot is at root level...")
            # Check if robot is at root level
            root_prim = stage.GetPrimAtPath("/unitree_g1")
            if root_prim.IsValid():
                print(f"   ✓ Found robot at /unitree_g1, moving to /World/unitree_g1...")
                # Move it to World
                robot_prim_path = "/World/unitree_g1"
                robot_prim = stage.DefinePrim(robot_prim_path, "Xform")
                refs = robot_prim.GetReferences()
                refs.AddReference(usd_path)
            else:
                print(f"   ✗ Robot not found at root level either")
                return False
        
        # Make sure robot prim is visible
        imageable = lazy.pxr.UsdGeom.Imageable(robot_prim)
        imageable.MakeVisible()
        
        # Render multiple times to update stage and ensure robot is loaded
        print("   Rendering to load robot...")
        for _ in range(10):  # More renders to ensure loading
            og.sim.render()
        
        # Verify robot is loaded
        robot_prim = stage.GetPrimAtPath(robot_prim_path)
        if robot_prim.IsValid():
            print(f"   ✓ Robot prim is valid")
            # Check if robot has children (indicating it's loaded)
            children = list(robot_prim.GetChildren())
            print(f"   Robot has {len(children)} child prims")
            
            # Check bounding box to see if robot has geometry
            bbox_cache = lazy.pxr.UsdGeom.BBoxCache(
                lazy.pxr.Usd.TimeCode.Default(),
                includedPurposes=[lazy.pxr.UsdGeom.Tokens.default_]
            )
            bbox = bbox_cache.ComputeWorldBound(robot_prim)
            bbox_range = bbox.GetRange()
            print(f"   Robot bounding box: min={bbox_range.GetMin()}, max={bbox_range.GetMax()}")
            
            # Check if bounding box is valid (not empty)
            if bbox_range.IsEmpty():
                print(f"   ⚠ WARNING: Robot bounding box is empty! Robot may not have loaded correctly.")
            else:
                print(f"   ✓ Robot bounding box is valid")
        else:
            print(f"   ✗ ERROR: Robot prim is not valid after loading!")
            return False
        
        # CRITICAL: Explicitly ensure palm meshes are visible
        print("\n2b. Ensuring palm meshes are visible...")
        palm_link_names = ["left_hand_palm_link", "right_hand_palm_link"]
        palm_found_count = 0
        
        # Traverse the robot hierarchy to find palm meshes
        def find_and_make_visible(prim, target_name):
            """Recursively find prims matching target_name and make them visible."""
            found = False
            prim_path = str(prim.GetPath())
            
            # Check if this prim matches the target name
            if target_name in prim_path.split("/")[-1]:
                imageable = lazy.pxr.UsdGeom.Imageable(prim)
                if imageable:
                    imageable.MakeVisible()
                    visibility = imageable.GetVisibilityAttr().Get()
                    
                    # Check if it's a mesh
                    mesh = lazy.pxr.UsdGeom.Mesh(prim)
                    if mesh:
                        points_attr = mesh.GetPointsAttr()
                        if points_attr:
                            points = points_attr.Get()
                            if points:
                                print(f"   ✓ Found and made visible: {prim_path} ({len(points)} points)")
                                found = True
            
            # Recursively check children
            for child in prim.GetChildren():
                if find_and_make_visible(child, target_name):
                    found = True
            
            return found
        
        for palm_name in palm_link_names:
            if find_and_make_visible(robot_prim, palm_name):
                palm_found_count += 1
        
        if palm_found_count == len(palm_link_names):
            print(f"   ✓ All {palm_found_count} palm meshes found and made visible")
        else:
            print(f"   ⚠ Only {palm_found_count}/{len(palm_link_names)} palm meshes found")
        
        # Skip floor and robot positioning - robot stays at its default position
        print("\n2a. Skipping floor and robot positioning...")
        print("   Robot will remain at its default position")
        
        # Configure dark background
        print("\n3. Configuring scene...")
        try:
            if og.sim.skybox is not None:
                og.sim.skybox.intensity = 500.0
                og.sim.skybox.color = (0.0, 0.0, 0.0)
                print("   ✓ Skybox configured")
        except Exception as e:
            print(f"   Note: Could not configure skybox: {e}")
        
        # Use viewer camera (already set up and attached to viewport - this is the proven approach)
        print("\n4. Using viewer camera...")
        camera = og.sim.viewer_camera
        print("   ✓ Viewer camera ready (already initialized and attached to viewport)")
        
        # Test camera with a simple view first
        print("\n4a. Testing camera with initial view...")
        # Position camera to look at origin first
        test_pos = th.tensor([2.0, 0.0, 0.80])
        test_orientation = T.euler2quat(th.tensor([np.pi / 2.0, 0.0, np.pi / 2.0]))
        camera.set_position_orientation(position=test_pos, orientation=test_orientation)
        for _ in range(5):
            og.sim.render()
        
        # Check what camera sees
        test_obs, _ = camera.get_obs()
        if isinstance(test_obs, dict) and "rgb" in test_obs:
            test_img = test_obs["rgb"]
            if isinstance(test_img, th.Tensor):
                test_img_np = test_img.cpu().numpy()
                if len(test_img_np.shape) == 3:
                    print(f"   Test image shape: {test_img_np.shape}, mean: {test_img_np.mean():.2f}, min: {test_img_np.min()}, max: {test_img_np.max()}")
        
        # Verify robot is in the scene and visible
        print("\n4b. Verifying robot visibility...")
        robot_prim = stage.GetPrimAtPath(robot_prim_path)
        if robot_prim.IsValid():
            imageable = lazy.pxr.UsdGeom.Imageable(robot_prim)
            visibility = imageable.GetVisibilityAttr().Get()
            print(f"   Robot visibility: {visibility}")
            
            # Check if robot has geometry
            bbox_cache = lazy.pxr.UsdGeom.BBoxCache(
                lazy.pxr.Usd.TimeCode.Default(), 
                includedPurposes=[lazy.pxr.UsdGeom.Tokens.default_]
            )
            bbox = bbox_cache.ComputeWorldBound(robot_prim)
            bbox_range = bbox.GetRange()
            print(f"   Robot bounding box: min={bbox_range.GetMin()}, max={bbox_range.GetMax()}")
            
            # Make sure robot is visible
            imageable.MakeVisible()
            print(f"   ✓ Robot made visible")
        else:
            print(f"   ✗ Robot prim not found!")
        
        # Render a few times to settle
        print("\n5. Settling scene...")
        for _ in range(10):
            og.sim.render()
        print("   ✓ Scene settled")
        
        # Render images with fully random camera poses
        print("\n6. Rendering images from random camera poses...")
        num_images = 30
        max_trials_per_image = 10  # Maximum attempts per image
        
        # Set random seed for reproducibility (optional)
        random.seed(42)
        np.random.seed(42)
        
        successful_images = 0
        for img_idx in range(num_images):
            print(f"\n   Attempting image {img_idx + 1}/{num_images}...")
            
            # Try multiple random camera poses until we get a non-zero image
            for trial in range(max_trials_per_image):
                print(f"      Trial {trial + 1}/{max_trials_per_image}...")
                
                # Fully random camera position in 3D space
                camera_pos = th.tensor([
                    np.random.uniform(-5.0, 5.0),   # X: random between -5 and 5
                    np.random.uniform(-5.0, 5.0),   # Y: random between -5 and 5
                    np.random.uniform(-2.0, 3.0),   # Z: random between -2 and 3
                ])
                
                # Fully random camera orientation (pitch, roll, yaw)
                random_pitch = np.random.uniform(-np.pi/2, np.pi/2)  # -90° to +90°
                random_roll = np.random.uniform(-np.pi/2, np.pi/2)    # -90° to +90°
                random_yaw = np.random.uniform(0, 2 * np.pi)          # 0° to 360°
                
                # Camera orientation: Use euler2quat with random angles
                camera_orientation = T.euler2quat(
                    th.tensor([random_pitch + np.pi / 2.0, random_roll, random_yaw + np.pi / 2.0])
                )
                
                # Debug: Print camera setup
                print(f"        Camera position: [{camera_pos[0]:.2f}, {camera_pos[1]:.2f}, {camera_pos[2]:.2f}]")
                print(f"        Camera orientation: pitch={np.degrees(random_pitch):.1f}°, roll={np.degrees(random_roll):.1f}°, yaw={np.degrees(random_yaw):.1f}°")
                
                # Set camera position and orientation
                camera.set_position_orientation(
                    position=camera_pos,
                    orientation=camera_orientation
                )
                
                # Ensure camera is enabled and active
                if hasattr(camera, 'enabled'):
                    camera.enabled = True
                
                # Render many times to ensure camera view is updated and scene is stable
                for _ in range(30):
                    og.sim.render()
                
                # Capture image
                obs, info = camera.get_obs()
                
                if isinstance(obs, dict) and "rgb" in obs:
                    img = obs["rgb"]
                    if isinstance(img, th.Tensor):
                        img_np = img.cpu().numpy()
                        if len(img_np.shape) == 3:
                            if img_np.shape[2] == 4:  # RGBA
                                img_np = img_np[:, :, :3]
                            img_np = img_np.astype('uint8')
                            
                            # Check image statistics
                            img_mean = img_np.mean()
                            img_min = img_np.min()
                            img_max = img_np.max()
                            print(f"        Image stats: shape={img_np.shape}, mean={img_mean:.2f}, min={img_min}, max={img_max}")
                            
                            # If image mean is non-zero, save it and break
                            if img_mean > 0.0:
                                output_path = output_dir / f"unitree_g1_usd_direct_{successful_images + 1:02d}.png"
                                Image.fromarray(img_np).save(output_path)
                                print(f"        ✓ Saved: {output_path.name} (mean: {img_mean:.1f})")
                                successful_images += 1
                                break  # Success! Move to next image
                            else:
                                print(f"        ✗ Image mean is 0.0, trying different camera pose...")
                                if trial == max_trials_per_image - 1:
                                    print(f"        ⚠ Max trials reached for this image, skipping...")
                        else:
                            print(f"        ✗ Unexpected image shape: {img_np.shape}")
                    else:
                        print(f"        ✗ Unexpected image type: {type(img)}")
                else:
                    print(f"        ✗ Could not find RGB in observations. Keys: {obs.keys() if isinstance(obs, dict) else 'not a dict'}")
        
        print(f"\n   ✓ Captured {successful_images} images successfully (out of {num_images} attempts)!")
        
        print("\n" + "=" * 80)
        print("✓ Direct USD rendering completed!")
        print("=" * 80)
        print(f"\nImages saved to: {output_dir.absolute()}")
        print("\nCompare these images with the OmniGibson-rendered images to see if")
        print("the palms appear in direct USD rendering but not in OmniGibson rendering.")
        
        return True
        
    except Exception as e:
        print("\n" + "=" * 80)
        print(f"✗ Failed with error: {e}")
        print("=" * 80)
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Clean up
        if 'env' in locals():
            try:
                env.stop()
            except:
                pass
        try:
            og.shutdown()
        except:
            pass


if __name__ == "__main__":
    success = render_usd_direct()
    sys.exit(0 if success else 1)
