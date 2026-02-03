#!/usr/bin/env python3
"""
Script to capture a video of the Unitree G1 robot with 10 different poses,
rotating the camera around each pose to create 30 frames per pose.

Usage:
    conda activate behavior
    cd /mnt/nas26/qiang.liu/BEHAVIOR-1K
    python capture_unitree_g1_video.py
"""

import os
import sys
from pathlib import Path
import time

# CRITICAL: Set dataset path BEFORE importing omnigibson
if "OMNIGIBSON_DATA_PATH" not in os.environ:
    dataset_path = "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets"
    if os.path.exists(dataset_path):
        os.environ["OMNIGIBSON_DATA_PATH"] = dataset_path
        print(f"Set OMNIGIBSON_DATA_PATH: {dataset_path}")
    else:
        # Try alternative path
        alt_path = "/home/users/qiang.liu/wrk/BEHAVIOR-1K/datasets"
        if os.path.exists(alt_path):
            os.environ["OMNIGIBSON_DATA_PATH"] = alt_path
            print(f"Set OMNIGIBSON_DATA_PATH: {alt_path}")

# CRITICAL: Set headless mode and disable XR BEFORE importing omnigibson
os.environ["OMNIGIBSON_HEADLESS"] = "1"
os.environ["DISPLAY"] = ""
os.environ["ISAAC_SIM_HEADLESS"] = "1"
os.environ["RTX_DRIVER_VERIFICATION"] = "0"
os.environ["OMNI_DISABLE_RTX"] = "1"
os.environ["CARB_DISABLE_RTX"] = "1"
os.environ["OMNI_KIT_ACCEPT_EULA"] = "YES"

# Add Isaac Sim arguments to disable XR extensions
isaac_sim_args = [
    "--/app/extensions/omni.kit.xr.core/disabled=true",
    "--/app/extensions/omni.kit.xr.profile.vr/disabled=true",
    "--/app/extensions/omni.kit.xr/disabled=true",
    "--/rtx/verifyDriverVersion/enabled=false",
    "--/rtx/enabled=false",
]
sys.argv.extend(isaac_sim_args)

import omnigibson as og
from omnigibson.robots import UnitreeG1
import torch as th
import numpy as np
import imageio
import warnings

# Suppress warnings about missing background texture
warnings.filterwarnings("ignore", message=".*sky.jpg.*")
warnings.filterwarnings("ignore", message=".*DomeLight.*")


def capture_robot_video():
    """Capture a video of the Unitree G1 robot with 10 different poses, rotating camera around each."""
    print("=" * 60)
    print("Capturing Unitree G1 Robot Video")
    print("=" * 60)
    
    # Create output directory
    output_dir = Path("./robot_videos")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Video output path
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    video_path = output_dir / f"unitree_g1_poses_{timestamp}.mp4"
    print(f"\nVideo will be saved to: {video_path.absolute()}")
    
    try:
        # Create environment with dark background
        print("\n1. Creating environment...")
        cfg = {
            "scene": {
                "type": "Scene",
                "floor_plane_color": [0.05, 0.05, 0.05],  # Very dark gray/black floor
                "use_skybox": True,  # Keep skybox but make it dark
            },
            "robots": [{
                "type": "UnitreeG1", 
                "name": "unitree_g1",
                "position": [0.0, 0.0, 0.0],
                "orientation": [0.0, 0.0, 0.0, 1.0],  # Start with no rotation
                "load_config": {
                    "root_link_name": "pelvis",  # Explicitly specify root link
                },
                "reset_joint_pos": None,  # Will be set after robot loads
            }],
            "render": {
                "viewer_width": 1920,
                "viewer_height": 1080,
            }
        }
        
        env = og.Environment(configs=cfg)
        print("   ✓ Environment created successfully")
        
        # Configure dark background
        print("\n1a. Configuring dark background...")
        try:
            if og.sim.skybox is not None:
                og.sim.skybox.intensity = 500.0  # Very low intensity
                og.sim.skybox.color = (0.0, 0.0, 0.0)  # Black color
                print(f"   ✓ Skybox configured: intensity={og.sim.skybox.intensity}, color=black")
        except Exception as e:
            print(f"   Note: Could not configure skybox: {e}")
        
        # Get robot
        robot = env.robots[0]
        print(f"\n2. Robot loaded: {robot.model_name}")
        
        # Check if robot is upside down and fix if needed
        print("\n2a. Checking robot orientation...")
        robot_pos, robot_ori = robot.get_position_orientation()
        try:
            bbox_min, bbox_max = robot.aabb
            bbox_center = robot.aabb_center
            z_range = bbox_max[2] - bbox_min[2]
            print(f"   Bounding box Z range: {z_range:.4f}m (expected ~1.5-2.0m for humanoid)")
            
            if bbox_center[2] < robot_pos[2] - 0.3 or z_range < 0.5:
                print(f"   ⚠ Robot may be upside down, trying to fix...")
                fix_orientation = th.tensor([0.0, 1.0, 0.0, 0.0], dtype=th.float32)
                robot.set_position_orientation(orientation=fix_orientation)
                for _ in range(5):
                    og.sim.step()
                print(f"   ✓ Applied orientation fix")
            else:
                print(f"   ✓ Robot orientation appears correct")
        except Exception as e:
            print(f"   Note: Could not check orientation: {e}")
        
        # Check and fix palm visibility issues
        # print("\n2b. Checking palm visibility...")
        # try:
        #     from fix_palm_visibility_runtime import fix_palm_visibility
        #     fixes_applied = fix_palm_visibility(robot)
        #     if fixes_applied:
        #         print(f"   ✓ Applied {len(fixes_applied)} palm visibility fixes")
        #     else:
        #         print(f"   ⚠ No palm fixes applied")
        # except Exception as e:
        #     print(f"   ⚠ Could not fix palm visibility: {e}")
        
        # Get joint names for pose setting
        joint_names = list(robot.joints.keys()) if hasattr(robot, 'joints') and robot.joints else []
        print(f"\n2c. Joint information:")
        print(f"   Total joints: {len(joint_names)}")
        
        # Define helper function to set robot pose
        def set_robot_pose(pose_config):
            """Set robot to a specific pose configuration."""
            try:
                joint_positions = robot.get_joint_positions().clone()
                joints_set = 0
                
                for joint_name, joint_value in pose_config.items():
                    if joint_name in joint_names:
                        joint_idx = joint_names.index(joint_name)
                        joint_positions[joint_idx] = joint_value
                        joints_set += 1
                
                if joints_set > 0:
                    robot.set_joint_positions(joint_positions)
                    return joints_set
                return 0
            except Exception as e:
                print(f"   ⚠ Warning: Could not set pose: {e}")
                return 0
        
        # Define finger configurations
        def get_finger_config(config_type="straight"):
            """Get finger joint configuration."""
            if config_type == "straight":
                return {
                    "left_hand_thumb_0_joint": 0.0, "left_hand_thumb_1_joint": 0.0, "left_hand_thumb_2_joint": 0.0,
                    "left_hand_index_0_joint": 0.0, "left_hand_index_1_joint": 0.0,
                    "left_hand_middle_0_joint": 0.0, "left_hand_middle_1_joint": 0.0,
                    "right_hand_thumb_0_joint": 0.0, "right_hand_thumb_1_joint": 0.0, "right_hand_thumb_2_joint": 0.0,
                    "right_hand_index_0_joint": 0.0, "right_hand_index_1_joint": 0.0,
                    "right_hand_middle_0_joint": 0.0, "right_hand_middle_1_joint": 0.0,
                }
            elif config_type == "closed":
                return {
                    "left_hand_thumb_0_joint": 1.0, "left_hand_thumb_1_joint": 0.8, "left_hand_thumb_2_joint": 0.6,
                    "left_hand_index_0_joint": 1.2, "left_hand_index_1_joint": 0.8,
                    "left_hand_middle_0_joint": 1.2, "left_hand_middle_1_joint": 0.8,
                    "right_hand_thumb_0_joint": 1.0, "right_hand_thumb_1_joint": 0.8, "right_hand_thumb_2_joint": 0.6,
                    "right_hand_index_0_joint": 1.2, "right_hand_index_1_joint": 0.8,
                    "right_hand_middle_0_joint": 1.2, "right_hand_middle_1_joint": 0.8,
                }
            else:  # "slightly_closed" (default)
                return {
                    "left_hand_thumb_0_joint": 0.3, "left_hand_thumb_1_joint": 0.2, "left_hand_thumb_2_joint": 0.1,
                    "left_hand_index_0_joint": 0.2, "left_hand_index_1_joint": 0.1,
                    "left_hand_middle_0_joint": 0.2, "left_hand_middle_1_joint": 0.1,
                    "right_hand_thumb_0_joint": 0.3, "right_hand_thumb_1_joint": 0.2, "right_hand_thumb_2_joint": 0.1,
                    "right_hand_index_0_joint": 0.2, "right_hand_index_1_joint": 0.1,
                    "right_hand_middle_0_joint": 0.2, "right_hand_middle_1_joint": 0.1,
                }
        
        # Define different robot poses for each image (same as capture_unitree_g1_image.py)
        def get_pose_config(pose_idx):
            """Get pose configuration for a given index."""
            base_hand = get_finger_config("straight")
            
            poses = [
                # Pose 0: Neutral standing pose (arms at sides)
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": 0.0, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": 0.0,
                    "right_shoulder_pitch_joint": 0.0, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": 0.0,
                },
                # Pose 1: Arms raised up
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -1.5, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -0.5,
                    "right_shoulder_pitch_joint": -1.5, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": -0.5,
                },
                # Pose 2: Arms extended forward
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -0.8, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -1.2,
                    "right_shoulder_pitch_joint": -0.8, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": -1.2,
                },
                # Pose 3: Arms to the sides (T-pose style)
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": 0.0, "left_shoulder_roll_joint": 1.5, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": 0.0,
                    "right_shoulder_pitch_joint": 0.0, "right_shoulder_roll_joint": -1.5, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": 0.0,
                },
                # Pose 4: Left arm up, right arm down
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -1.5, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -0.5,
                    "right_shoulder_pitch_joint": 0.5, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": 0.3,
                },
                # Pose 5: Arms crossed
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -0.5, "left_shoulder_roll_joint": 0.5, "left_shoulder_yaw_joint": 0.8,
                    "left_elbow_joint": -0.8,
                    "right_shoulder_pitch_joint": -0.5, "right_shoulder_roll_joint": -0.5, "right_shoulder_yaw_joint": -0.8,
                    "right_elbow_joint": -0.8,
                },
                # Pose 6: Arms forward and slightly up
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -1.0, "left_shoulder_roll_joint": 0.2, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -1.0,
                    "right_shoulder_pitch_joint": -1.0, "right_shoulder_roll_joint": -0.2, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": -1.0,
                },
                # Pose 7: One arm forward, one arm back
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -0.8, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -1.2,
                    "right_shoulder_pitch_joint": 0.8, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": 0.5,
                },
                # Pose 8: Arms in ready position (slightly bent, forward)
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -0.6, "left_shoulder_roll_joint": 0.0, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -0.8,
                    "right_shoulder_pitch_joint": -0.6, "right_shoulder_roll_joint": 0.0, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": -0.8,
                },
                # Pose 9: Arms wide and up (victory pose)
                {
                    **base_hand,
                    "left_shoulder_pitch_joint": -1.2, "left_shoulder_roll_joint": 0.8, "left_shoulder_yaw_joint": 0.0,
                    "left_elbow_joint": -0.3,
                    "right_shoulder_pitch_joint": -1.2, "right_shoulder_roll_joint": -0.8, "right_shoulder_yaw_joint": 0.0,
                    "right_elbow_joint": -0.3,
                },
            ]
            
            if 0 <= pose_idx < len(poses):
                return poses[pose_idx]
            else:
                return poses[0]
        
        # Step a few times to let everything settle first
        print("\n3. Initializing simulation...")
        action_dim = robot.action_dim
        print(f"   Robot action dimension: {action_dim}")
        zero_action = np.zeros(action_dim, dtype=np.float32)
        for i in range(10):
            env.step(zero_action)
            og.sim.render()
        
        # Get robot's bounding box to calculate center
        print("\n4. Calculating camera target...")
        robot_pos = robot.get_position()
        try:
            bbox_center = robot.aabb_center
            target_point = bbox_center
        except:
            target_point = th.tensor([
                robot_pos[0],
                robot_pos[1],
                robot_pos[2] + 0.8
            ])
        print(f"   Target point: [{target_point[0]:.2f}, {target_point[1]:.2f}, {target_point[2]:.2f}]")
        
        # Initialize video writer
        print("\n5. Initializing video recording...")
        fps = 5
        video_writer = imageio.get_writer(str(video_path), fps=fps)
        print(f"   ✓ Video writer initialized (FPS: {fps})")
        
        # Capture video: 10 poses, 30 frames per pose (camera rotation)
        print("\n6. Capturing video frames...")
        num_poses = 10
        frames_per_pose = 30
        camera_dist = 2.5
        
        import omnigibson.utils.transform_utils as T
        
        total_frames = 0
        for pose_idx in range(num_poses):
            print(f"\n   === Pose {pose_idx + 1}/{num_poses} ===")
            
            # Set robot to this pose
            print(f"   Setting robot pose {pose_idx + 1}...")
            pose_config = get_pose_config(pose_idx)
            joints_set = set_robot_pose(pose_config)
            if joints_set > 0:
                print(f"   ✓ Set {joints_set} joints to pose {pose_idx + 1}")
            
            # Let simulation settle after pose change
            for _ in range(15):
                env.step(zero_action)
                og.sim.render()
            
            # Recalculate target point (robot may have moved slightly)
            try:
                bbox_center = robot.aabb_center
                target_point = bbox_center
            except:
                robot_pos = robot.get_position()
                target_point = th.tensor([
                    robot_pos[0],
                    robot_pos[1],
                    robot_pos[2] + 0.8
                ])
            
            # Rotate camera around robot for 30 frames
            print(f"   Rotating camera around pose {pose_idx + 1}...")
            for frame_idx in range(frames_per_pose):
                # Calculate camera yaw: full 360 degrees over 30 frames
                camera_yaw = 2 * np.pi * frame_idx / frames_per_pose
                
                # Fixed pitch: looking down at -30 degrees
                camera_pitch_angle = -np.pi / 6  # -30 degrees
                pitch_abs = abs(camera_pitch_angle)
                
                # Calculate camera position using spherical coordinates
                horizontal_dist = camera_dist * np.cos(pitch_abs)
                vertical_dist = camera_dist * np.sin(pitch_abs)
                
                camera_pos = th.tensor([
                    target_point[0] + horizontal_dist * np.cos(camera_yaw),
                    target_point[1] + horizontal_dist * np.sin(camera_yaw),
                    target_point[2] + vertical_dist
                ])
                
                # Calculate camera orientation to look at target
                direction = target_point - camera_pos
                horizontal_dist_to_target = th.sqrt(direction[0]**2 + direction[1]**2)
                camera_pitch = -np.arctan2(vertical_dist, horizontal_dist_to_target)
                
                # Calculate orientation using euler angles
                camera_orientation = T.euler2quat(
                    th.tensor([camera_pitch + np.pi / 2.0, 0.0, camera_yaw + np.pi / 2.0])
                )
                
                # Set camera position and orientation
                og.sim.viewer_camera.set_position_orientation(
                    position=camera_pos,
                    orientation=camera_orientation
                )
                
                # Render to update camera view
                og.sim.render()
                
                # Capture frame
                try:
                    viewer_obs, viewer_info = og.sim.viewer_camera.get_obs()
                    if isinstance(viewer_obs, dict) and "rgb" in viewer_obs:
                        img = viewer_obs["rgb"]
                        if isinstance(img, th.Tensor):
                            img_np = img.cpu().numpy()
                            if len(img_np.shape) == 3 and img_np.shape[2] == 4:  # RGBA
                                img_np = img_np[:, :, :3]
                            if img_np.max() <= 1.0:
                                img_np = (img_np * 255).astype(np.uint8)
                            else:
                                img_np = img_np.astype(np.uint8)
                            video_writer.append_data(img_np)
                            total_frames += 1
                except Exception as e:
                    print(f"      ✗ ERROR capturing frame {frame_idx}: {e}")
                
                # Print progress every 10 frames
                if (frame_idx + 1) % 10 == 0:
                    print(f"      Captured {frame_idx + 1}/{frames_per_pose} frames for pose {pose_idx + 1}")
        
        # Close video writer
        video_writer.close()
        print(f"\n✓ Video saved to: {video_path.absolute()}")
        print(f"✓ Total frames captured: {total_frames} ({num_poses} poses × {frames_per_pose} frames)")
        
        print("\n" + "=" * 60)
        print("✓ Video capture completed successfully!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print("\n" + "=" * 60)
        print(f"✗ Failed with error: {e}")
        print("=" * 60)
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
    success = capture_robot_video()
    sys.exit(0 if success else 1)
