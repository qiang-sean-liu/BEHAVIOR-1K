#!/usr/bin/env python3
"""
Direct URDF rendering script - bypasses OmniGibson's robot loading to render URDF file directly.
This helps determine if the palm rendering issue is in the URDF/USD conversion or OmniGibson's pipeline.

Usage:
    conda activate behavior
    python render_urdf.py                    # Headless mode (default)
    python render_urdf.py --no-headless      # With GUI
    python render_urdf.py --headless         # Explicitly headless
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
parser = argparse.ArgumentParser(description="Render URDF file directly using Isaac Sim")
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


def render_urdf_direct():
    """Render URDF file directly using Isaac Sim, bypassing OmniGibson's robot loading."""
    print("=" * 80)
    print("Direct URDF Rendering (Bypassing OmniGibson Robot Loading)")
    print("=" * 80)
    
    # Show configuration
    headless_status = os.environ.get("OMNIGIBSON_HEADLESS", "1")
    rtx_status = os.environ.get("OMNI_DISABLE_RTX", "1")
    print(f"Headless mode: {headless_status}")
    print(f"RTX disabled: {rtx_status}")
    
    # URDF file path
    dataset_path = os.environ.get("OMNIGIBSON_DATA_PATH", 
                                   "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets")
    urdf_path = os.path.join(
        dataset_path,
        "omnigibson-robot-assets/models/unitree_g1/urdf/g1_29dof_with_hand.urdf"
    )
    
    if not os.path.exists(urdf_path):
        print(f"ERROR: URDF file not found at: {urdf_path}")
        return False
    
    print(f"\nURDF file: {urdf_path}")
    
    # Create output directory
    output_dir = Path("./robot_images/unitree_g1_urdf_direct")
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
            "robots": [],  # No robots - we'll load URDF directly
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
        
        # Import URDF file directly into the stage
        print("\n2. Loading URDF file...")
        robot_prim_path = "/World/unitree_g1"
        
        # Create URDF import config
        from omnigibson.utils.asset_conversion_utils import _create_urdf_import_config
        import_config = _create_urdf_import_config(
            use_convex_decomposition=False,
            merge_fixed_joints=False,
        )
        
        # Import URDF to a temporary USD file, then reference it
        import tempfile
        temp_usd_path = os.path.join(tempfile.gettempdir(), "unitree_g1_temp.usd")
        print(f"   Importing URDF from: {urdf_path}")
        print(f"   Creating temporary USD file: {temp_usd_path}")
        
        # Use Isaac Sim's URDF import command to convert URDF to USD
        lazy.omni.kit.commands.execute(
            "URDFParseAndImportFile",
            urdf_path=urdf_path,
            import_config=import_config,
            dest_path=temp_usd_path,
        )
        
        # Now reference the temporary USD file into the stage
        robot_prim = stage.GetPrimAtPath(robot_prim_path)
        if not robot_prim.IsValid():
            robot_prim = stage.DefinePrim(robot_prim_path, "Xform")
        
        refs = robot_prim.GetReferences()
        refs.ClearReferences()
        refs.AddReference(temp_usd_path)
        
        print(f"   ✓ URDF imported and referenced at: {robot_prim_path}")
        
        # Make sure robot prim is visible
        imageable = lazy.pxr.UsdGeom.Imageable(robot_prim)
        imageable.MakeVisible()
        
        # Render multiple times to update stage and ensure robot is loaded
        print("   Rendering to load robot...")
        for _ in range(5):
            og.sim.render()
        
        # Verify robot is loaded
        robot_prim = stage.GetPrimAtPath(robot_prim_path)
        if robot_prim.IsValid():
            print(f"   ✓ Robot prim is valid")
            # Check if robot has children (indicating it's loaded)
            children = list(robot_prim.GetChildren())
            print(f"   Robot has {len(children)} child prims")
        else:
            print(f"   ⚠ Warning: Robot prim may not be loaded correctly")
        
        # Skip floor and robot positioning - robot stays at its default position
        print("\n2a. Skipping floor and robot positioning...")
        print("   Robot will remain at its default position")
        
        # Configure scene with lighting
        print("\n3. Configuring scene...")
        try:
            if og.sim.skybox is not None:
                og.sim.skybox.intensity = 500.0
                og.sim.skybox.color = (0.0, 0.0, 0.0)
                print("   ✓ Skybox configured")
        except Exception as e:
            print(f"   Note: Could not configure skybox: {e}")
        
        # Add lighting to ensure the scene is lit
        print("   Adding lights...")
        try:
            stage = og.sim.stage
            
            # Add a dome light (ambient lighting from all directions)
            dome_light_path = "/World/DomeLight"
            if not stage.GetPrimAtPath(dome_light_path).IsValid():
                dome_light = lazy.pxr.UsdLux.DomeLight.Define(stage, dome_light_path)
                dome_light.CreateIntensityAttr(1.0)
                dome_light.CreateColorAttr(lazy.pxr.Gf.Vec3f(1.0, 1.0, 1.0))
                print("   ✓ Dome light added")
            
            # Add a directional light (sun-like)
            dir_light_path = "/World/DirectionalLight"
            if not stage.GetPrimAtPath(dir_light_path).IsValid():
                dir_light = lazy.pxr.UsdLux.DirectionalLight.Define(stage, dir_light_path)
                dir_light.CreateIntensityAttr(5.0)
                dir_light.CreateColorAttr(lazy.pxr.Gf.Vec3f(1.0, 1.0, 1.0))
                # Point light down (negative Z direction)
                light_xform = lazy.pxr.UsdGeom.Xformable(dir_light)
                light_xform.AddRotateXYZOp().Set(lazy.pxr.Gf.Vec3f(-45.0, 45.0, 0.0))
                print("   ✓ Directional light added")
            
            # Also try to enable default lighting if available
            try:
                # Force a render to update lighting
                for _ in range(5):
                    og.sim.render()
            except:
                pass
                
        except Exception as e:
            print(f"   Note: Could not add lights: {e}")
            import traceback
            traceback.print_exc()
        
        # Use viewer camera (already set up and attached to viewport - this is the proven approach)
        print("\n4. Using viewer camera...")
        camera = og.sim.viewer_camera
        print("   ✓ Viewer camera ready (already initialized and attached to viewport)")
        
        # Test camera with a simple view first - look at the floor/robot
        print("\n4a. Testing camera with initial view...")
        # Position camera to look at robot (should see floor at minimum)
        test_pos = th.tensor([2.0, 0.0, 1.0])  # Higher up to see more
        # Look down at origin where robot should be
        test_orientation = T.euler2quat(th.tensor([0.0, 0.0, np.pi / 2.0]))  # Look along -X axis
        camera.set_position_orientation(position=test_pos, orientation=test_orientation)
        
        # Render many times to ensure scene is stable
        print("   Rendering scene...")
        for i in range(30):
            og.sim.render()
            if i % 10 == 0:
                print(f"   Rendered {i+1}/30 times...")
        
        # Check what camera sees
        print("   Capturing test image...")
        test_obs, test_info = camera.get_obs()
        print(f"   Test obs type: {type(test_obs)}, keys: {test_obs.keys() if isinstance(test_obs, dict) else 'not a dict'}")
        print(f"   Test info type: {type(test_info)}")
        
        if isinstance(test_obs, dict) and "rgb" in test_obs:
            test_img = test_obs["rgb"]
            print(f"   Test img type: {type(test_img)}, shape: {test_img.shape if hasattr(test_img, 'shape') else 'no shape'}")
            if isinstance(test_img, th.Tensor):
                test_img_np = test_img.cpu().numpy()
                print(f"   Test img_np shape: {test_img_np.shape}, dtype: {test_img_np.dtype}")
                if len(test_img_np.shape) == 3:
                    if test_img_np.shape[2] == 4:
                        test_img_np = test_img_np[:, :, :3]
                    print(f"   Test image shape: {test_img_np.shape}, mean: {test_img_np.mean():.2f}, min: {test_img_np.min()}, max: {test_img_np.max()}")
                    if test_img_np.mean() < 0.1:
                        print("   ⚠ WARNING: Test image is very dark! Camera may not be rendering properly.")
                        print("   This suggests the scene may not be rendering correctly.")
                        print("   Possible issues:")
                        print("     - Scene not properly initialized")
                        print("     - Lighting not working")
                        print("     - Camera not attached to viewport")
                        print("     - Rendering pipeline not active")
                    else:
                        print("   ✓ Camera is working and capturing images!")
        else:
            print("   ⚠ Could not get test image from camera")
            print(f"   Obs keys: {list(test_obs.keys()) if isinstance(test_obs, dict) else 'not a dict'}")
        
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
                                output_path = output_dir / f"unitree_g1_urdf_direct_{successful_images + 1:02d}.png"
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
        print("✓ Direct URDF rendering completed!")
        print("=" * 80)
        print(f"\nImages saved to: {output_dir.absolute()}")
        print("\nCompare these images with the OmniGibson-rendered images to see if")
        print("the palms appear in direct URDF rendering but not in OmniGibson rendering.")
        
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
    success = render_urdf_direct()
    sys.exit(0 if success else 1)
