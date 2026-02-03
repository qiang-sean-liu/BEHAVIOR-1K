"""
TienKung Humanoid Robot

A humanoid robot from the Open-X-Humanoid project.
"""

from functools import cached_property

import torch as th

from omnigibson.robots.manipulation_robot import ManipulationRobot
from omnigibson.robots.locomotion_robot import LocomotionRobot
from omnigibson.robots.active_camera_robot import ActiveCameraRobot
from omnigibson.utils.python_utils import classproperty
from omnigibson.utils.asset_utils import get_dataset_path
import os


class TienKung(ManipulationRobot, LocomotionRobot, ActiveCameraRobot):
    """
    TienKung Humanoid Robot from Open-X-Humanoid project
    
    This is a humanoid robot with bipedal locomotion and dual-arm manipulation capabilities.
    """

    def __init__(
        self,
        # Shared kwargs in hierarchy
        name,
        relative_prim_path=None,
        scale=None,
        visible=True,
        visual_only=False,
        self_collisions=True,
        link_physics_materials=None,
        load_config=None,
        # Unique to USDObject hierarchy
        abilities=None,
        # Unique to ControllableObject hierarchy
        control_freq=None,
        controller_config=None,
        action_type="continuous",
        action_normalize=True,
        reset_joint_pos=None,
        # Unique to BaseRobot
        obs_modalities=("rgb", "proprio"),
        include_sensor_names=None,
        exclude_sensor_names=None,
        proprio_obs="default",
        sensor_config=None,
        # Unique to ManipulationRobot
        grasping_mode="physical",
        disable_grasp_handling=False,
        finger_static_friction=None,
        finger_dynamic_friction=None,
        **kwargs,
    ):
        """
        Args:
            name (str): Name for the object. Names need to be unique per scene
            relative_prim_path (str): Scene-local prim path of the Prim to encapsulate or create.
            scale (None or float or 3-array): if specified, sets either the uniform (float) or x,y,z (3-array) scale
                for this object.
            visible (bool): whether to render this object or not in the stage
            visual_only (bool): Whether this object should be visual only (and not collide with any other objects)
            self_collisions (bool): Whether to enable self collisions for this object
            link_physics_materials (None or dict): If specified, dictionary mapping link name to kwargs used to generate
                a specific physical material for that link's collision meshes.
            load_config (None or dict): If specified, should contain keyword-mapped values that are relevant for
                loading this prim at runtime.
            abilities (None or dict): If specified, manually adds specific object states to this object.
            control_freq (float): control frequency (in Hz) at which to control the object.
            controller_config (None or dict): nested dictionary mapping controller name(s) to specific controller
                configurations for this object.
            action_type (str): one of {discrete, continuous} - what type of action space to use
            action_normalize (bool): whether to normalize inputted actions.
            reset_joint_pos (None or n-array): if specified, should be the joint positions that the object should
                be set to during a reset.
            obs_modalities (str or list of str): Observation modalities to use for this robot.
            include_sensor_names (None or list of str): If specified, substring(s) to check for in all raw sensor prim
                paths found on the robot.
            exclude_sensor_names (None or list of str): If specified, substring(s) to check against in all raw sensor
                prim paths found on the robot.
            proprio_obs (str or list of str): proprioception observation key(s) to use for generating proprioceptive
                observations.
            sensor_config (None or dict): nested dictionary mapping sensor class name(s) to specific sensor
                configurations for this object.
            grasping_mode (str): One of {"physical", "assisted", "sticky"}.
            disable_grasp_handling (bool): If True, will disable all grasp handling for this object.
            finger_static_friction (None or float): If specified, specific static friction to use for robot's fingers
            finger_dynamic_friction (None or float): If specified, specific dynamic friction to use for robot's fingers.
            kwargs (dict): Additional keyword arguments.
        """
        # Run super init
        super().__init__(
            relative_prim_path=relative_prim_path,
            name=name,
            scale=scale,
            visible=visible,
            visual_only=visual_only,
            self_collisions=self_collisions,
            link_physics_materials=link_physics_materials,
            load_config=load_config,
            abilities=abilities,
            control_freq=control_freq,
            controller_config=controller_config,
            action_type=action_type,
            action_normalize=action_normalize,
            reset_joint_pos=reset_joint_pos,
            obs_modalities=obs_modalities,
            include_sensor_names=include_sensor_names,
            exclude_sensor_names=exclude_sensor_names,
            proprio_obs=proprio_obs,
            sensor_config=sensor_config,
            grasping_mode=grasping_mode,
            disable_grasp_handling=disable_grasp_handling,
            finger_static_friction=finger_static_friction,
            finger_dynamic_friction=finger_dynamic_friction,
            **kwargs,
        )

    @property
    def model_name(self):
        """
        Returns:
            str: name of this robot model
        """
        return "TienKung"

    @property
    def urdf_path(self):
        """
        Returns:
            str: file path to the robot urdf file.
        """
        model = self.model_name.lower()
        return os.path.join(
            get_dataset_path("omnigibson-robot-assets"),
            f"models/{model}/urdf/{model}.urdf"
        )

    @property
    def usd_path(self):
        """
        Returns:
            str: file path to the robot USD file.
        """
        model = self.model_name.lower()
        return os.path.join(
            get_dataset_path("omnigibson-robot-assets"),
            f"models/{model}/usd/{model}.usda"
        )

    @classproperty
    def n_arms(cls):
        """
        Returns:
            int: Number of arms this robot has
        """
        return 2

    @classproperty
    def arm_names(cls):
        """
        Returns:
            list of str: Arm names for this robot
        """
        return ["left", "right"]

    @cached_property
    def arm_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of link names for that arm
        """
        return {
            "left": [
                "shoulder_pitch_l_link",
                "shoulder_roll_l_link",
                "shoulder_yaw_l_link",
                "elbow_pitch_l_link",
                "elbow_yaw_l_link",
                "wrist_pitch_l_link",
                "wrist_roll_l_link",
            ],
            "right": [
                "shoulder_pitch_r_link",
                "shoulder_roll_r_link",
                "shoulder_yaw_r_link",
                "elbow_pitch_r_link",
                "elbow_yaw_r_link",
                "wrist_pitch_r_link",
                "wrist_roll_r_link",
            ],
        }

    @cached_property
    def arm_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of joint names for that arm
        """
        # Note: Excluding fixed joints (left_hand_to_tcp, right_hand_to_tcp)
        return {
            "left": [
                "shoulder_pitch_l_joint",
                "shoulder_roll_l_joint",
                "shoulder_yaw_l_joint",
                "elbow_pitch_l_joint",
                "elbow_yaw_l_joint",
                "wrist_pitch_l_joint",
                "wrist_roll_l_joint",
            ],
            "right": [
                "shoulder_pitch_r_joint",
                "shoulder_roll_r_joint",
                "shoulder_yaw_r_joint",
                "elbow_pitch_r_joint",
                "elbow_yaw_r_joint",
                "wrist_pitch_r_joint",
                "wrist_roll_r_joint",
            ],
        }

    @cached_property
    def eef_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to end-effector link name
        """
        return {
            "left": "wrist_roll_l_link",
            "right": "wrist_roll_r_link",
        }

    @cached_property
    def finger_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of finger link names
        """
        # Finger links in TienKung URDF don't end with "_link" suffix
        # They follow patterns like: left_index_1, left_thumb_2, etc.
        return {
            "left": [
                "left_index_1",
                "left_index_2",
                "left_little_1",
                "left_little_2",
                "left_middle_1",
                "left_middle_2",
                "left_ring_1",
                "left_ring_2",
                "left_thumb_1",
                "left_thumb_2",
                "left_thumb_3",
                "left_thumb_4",
            ],
            "right": [
                "right_index_1",
                "right_index_2",
                "right_little_1",
                "right_little_2",
                "right_middle_1",
                "right_middle_2",
                "right_ring_1",
                "right_ring_2",
                "right_thumb_1",
                "right_thumb_2",
                "right_thumb_3",
                "right_thumb_4",
            ],
        }

    @cached_property
    def finger_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of finger joint names
        """
        # Discover finger joints dynamically from available joints
        # Finger joints typically have patterns like: {arm}_index_*, {arm}_thumb_*, {arm}_middle_*, etc.
        finger_joints = {arm: [] for arm in self.arm_names}
        
        # Get all available joint names
        all_joint_names = list(self.joints.keys())
        
        # Finger joint patterns to look for
        finger_patterns = ["index", "thumb", "middle", "ring", "little"]
        
        for arm in self.arm_names:
            arm_prefix = f"{arm}_"
            for joint_name in all_joint_names:
                # Check if joint name starts with arm prefix and contains a finger pattern
                if joint_name.startswith(arm_prefix):
                    joint_suffix = joint_name[len(arm_prefix):]
                    if any(pattern in joint_suffix.lower() for pattern in finger_patterns):
                        # Make sure it's actually a joint (ends with _joint)
                        if joint_name.endswith("_joint"):
                            # Only include driveable joints (controllers can only control driven joints)
                            joint = self.joints[joint_name]
                            if joint.driven:
                                finger_joints[arm].append(joint_name)
                            else:
                                print(f"[TienKung] Skipping non-driven finger joint: {joint_name}")
        
        # Sort for consistency
        for arm in self.arm_names:
            finger_joints[arm].sort()
            if finger_joints[arm]:
                print(f"[TienKung] Found {len(finger_joints[arm])} driveable finger joints for {arm}: {finger_joints[arm]}")
            else:
                print(f"[TienKung] No driveable finger joints found for {arm}")
        
        return finger_joints

    @cached_property
    def base_link_names(self):
        """
        Returns:
            list of str: List of link names that form the base of the robot
        """
        return ["pelvis", "L_base_link", "R_base_link"]  # Root link and base links from URDF

    @cached_property
    def leg_link_names(self):
        """
        Returns:
            dict: Dictionary mapping leg name to list of link names for that leg
        """
        return {
            "left": [
                "hip_roll_l_link",
                "hip_pitch_l_link",
                "hip_yaw_l_link",
                "knee_pitch_l_link",
                "ankle_pitch_l_link",
                "ankle_roll_l_link",
            ],
            "right": [
                "hip_roll_r_link",
                "hip_pitch_r_link",
                "hip_yaw_r_link",
                "knee_pitch_r_link",
                "ankle_pitch_r_link",
                "ankle_roll_r_link",
            ],
        }

    @cached_property
    def leg_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping leg name to list of joint names for that leg
        """
        return {
            "left": [
                "hip_roll_l_joint",
                "hip_pitch_l_joint",
                "hip_yaw_l_joint",
                "knee_pitch_l_joint",
                "ankle_pitch_l_joint",
                "ankle_roll_l_joint",
            ],
            "right": [
                "hip_roll_r_joint",
                "hip_pitch_r_joint",
                "hip_yaw_r_joint",
                "knee_pitch_r_joint",
                "ankle_pitch_r_joint",
                "ankle_roll_r_joint",
            ],
        }

    @property
    def _raw_controller_order(self):
        """
        Returns:
            list: Raw ordering of the controllers. Must include "base" for locomotion,
                "camera" for active camera, and arm/gripper controllers for manipulation.
        """
        controllers = ["base", "camera"]
        # Add arm and gripper controllers
        for arm in self.arm_names:
            controllers.append(f"arm_{arm}")
            if arm in self.finger_joint_names and len(self.finger_joint_names[arm]) > 0:
                controllers.append(f"gripper_{arm}")
        return controllers

    @property
    def _default_controllers(self):
        """
        Returns:
            dict: Dictionary mapping controller name to controller class name
        """
        controllers = super()._default_controllers
        # For humanoid locomotion, use joint controllers for legs
        # Note: TienKung is a bipedal humanoid, so base control may need special handling
        controllers["base"] = "JointController"  # For leg-based locomotion
        controllers["camera"] = "JointController"  # For camera control
        # Use IK controllers for arms
        for arm in self.arm_names:
            controllers[f"arm_{arm}"] = "InverseKinematicsController"
            if arm in self.finger_joint_names and len(self.finger_joint_names[arm]) > 0:
                controllers[f"gripper_{arm}"] = "MultiFingerGripperController"
        return controllers

    @property
    def _default_joint_pos(self):
        """
        Returns:
            n-array: Default joint positions for this robot
        """
        # TODO: Set appropriate default joint positions
        # This should be a zero array with appropriate default values
        return th.zeros(self.n_dof)

    @property
    def disabled_collision_pairs(self):
        """
        Returns:
            list of 2-tuples: List of link name pairs that should have collisions disabled
        """
        # TODO: Add pairs of links that should not collide (e.g., adjacent links)
        return []

    def _create_discrete_action_space(self):
        """
        Creates a discrete action space for this robot.
        
        Raises:
            ValueError: TienKung does not support discrete actions
        """
        raise ValueError("TienKung does not support discrete actions!")

    @cached_property
    def camera_joint_names(self):
        """
        Returns:
            list: Array of joint names corresponding to this robot's camera joints.
                For TienKung, these are the head joints that control the camera orientation.
        """
        # Head joints that control camera orientation
        return [
            "head_yaw_joint",
            "head_pitch_joint",
            "head_roll_joint",
        ]

    @cached_property
    def camera_link_names(self):
        """
        Returns:
            list: Array of link names corresponding to this robot's camera links.
        """
        # Camera links from URDF
        return [
            "head_yaw_link",
            "head_pitch_link",
            "head_roll_link",
            "camera_head_link",
            "camera_body_back_link",
            "camera_body_front_link",
        ]

    @cached_property
    def base_joint_names(self):
        """
        Returns:
            list: Array of joint names corresponding to this robot's base joints.
                For a humanoid robot, these are the leg joints and body/torso joints that control locomotion.
        """
        # Combine all leg joints for base control
        base_joints = []
        for leg in ["left", "right"]:
            base_joints.extend(self.leg_joint_names[leg])
        
        # Add body/torso joints to base control
        # Try to find body_yaw joint by pattern matching (joint name might vary)
        # Note: base_joint_names is a cached property, so it may be called before joints are loaded
        # We'll add the joint name and let base_control_idx validate it later
        try:
            # Try to access joints if available
            if hasattr(self, 'joints') and self.joints:
                joints_dict = self.joints
                all_joint_names = list(joints_dict.keys())
                
                # Debug: print to stdout (not logger, so it shows up immediately)
                print(f"[TienKung] base_joint_names: Checking {len(all_joint_names)} joints")
                body_yaw_candidates = [
                    "body_yaw_joint", 
                    "joint_body_yaw_joint", 
                    "body_yaw",
                    "joint_body_yaw"
                ]
                
                # Try exact match first
                body_yaw_found = False
                for candidate in body_yaw_candidates:
                    if candidate in joints_dict:
                        base_joints.append(candidate)
                        body_yaw_found = True
                        print(f"[TienKung] Found and added body_yaw joint: {candidate}")
                        break
                
                # If not found, try pattern matching
                if not body_yaw_found:
                    body_yaw_matches = [name for name in all_joint_names 
                                       if "body" in name.lower() and "yaw" in name.lower()]
                    if body_yaw_matches:
                        base_joints.append(body_yaw_matches[0])
                        print(f"[TienKung] Found body_yaw joint via pattern: {body_yaw_matches[0]}")
                        body_yaw_found = True
                    else:
                        print(f"[TienKung] WARNING: body_yaw joint not found in {len(all_joint_names)} joints")
                        print(f"[TienKung] All joints: {sorted(all_joint_names)[:20]}...")  # Print first 20
        except Exception as e:
            print(f"[TienKung] Exception in base_joint_names: {e}")
        
        # Always add body_yaw_joint (confirmed to exist in USD file)
        # The USD file shows: def PhysicsRevoluteJoint "body_yaw_joint"
        if "body_yaw_joint" not in base_joints:
            base_joints.append("body_yaw_joint")
            print(f"[TienKung] Added 'body_yaw_joint' to base_joint_names")
        
        print(f"[TienKung] Final base_joint_names: {base_joints}")
        
        return base_joints

    @cached_property
    def base_control_idx(self):
        """
        Returns:
            n-array: Indices in low-level control vector corresponding to base joints.
        """
        joint_names = list(self.joints.keys())
        print(f"[TienKung] base_control_idx: Looking for joints in {len(joint_names)} available joints")
        print(f"[TienKung] base_control_idx: base_joint_names = {self.base_joint_names}")
        
        indices = []
        for name in self.base_joint_names:
            if name in joint_names:
                idx = joint_names.index(name)
                indices.append(idx)
                print(f"[TienKung] base_control_idx: Found {name} at index {idx}")
            else:
                print(f"[TienKung] base_control_idx: WARNING - {name} not found in joints!")
                print(f"[TienKung] base_control_idx: Available joints containing 'body': {[n for n in joint_names if 'body' in n.lower()]}")
        
        print(f"[TienKung] base_control_idx: Returning indices: {indices}")
        return th.tensor(indices)

    def update_controller_mode(self):
        """
        Override to add debug output showing which controllers are using which DOFs
        """
        print(f"[TienKung] update_controller_mode: Starting with {len(self._controllers)} controllers")
        for name, controller in self._controllers.items():
            print(f"[TienKung] update_controller_mode: Controller '{name}' has dof_idx: {controller.dof_idx.tolist()}")
        
        # Call super method
        super().update_controller_mode()
