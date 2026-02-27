"""
Unitree G1 Humanoid Robot with 3-Finger Dexterous Hands

A humanoid robot from Unitree Robotics with 3-finger dexterous hands.
"""

from functools import cached_property

import torch as th

from omnigibson.robots.manipulation_robot import ManipulationRobot
from omnigibson.robots.locomotion_robot import LocomotionRobot
from omnigibson.robots.active_camera_robot import ActiveCameraRobot
from omnigibson.utils.python_utils import classproperty
from omnigibson.utils.asset_utils import get_dataset_path
import os


class UnitreeG1(ManipulationRobot, LocomotionRobot, ActiveCameraRobot):
    """
    Unitree G1 Humanoid Robot with 3-Finger Dexterous Hands
    
    This is a humanoid robot with bipedal locomotion and dual-arm manipulation capabilities.
    The robot features 3-finger dexterous hands with thumb, index, and middle fingers.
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
        # Support run_omnigibson_g1_with_gr00t.py --g1_usd_variant: when load_config["usd_path"] is set
        # (e.g. to g1_29dof_with_hand_rev_1_0.usd for Isaac Lab parity), use it instead of default.
        self._usd_path_override = (load_config or {}).get("usd_path")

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

    def _initialize(self):
        super()._initialize()
        # Keep palm (EEF) links visible for Unitree G1; ManipulationRobot sets them invisible by default.
        for arm in self.arm_names:
            self._links[self.eef_link_names[arm]].visible = True

    @property
    def model_name(self):
        """
        Returns:
            str: name of this robot model
        """
        return "UnitreeG1"

    @property
    def urdf_path(self):
        """
        Returns:
            str: file path to the robot urdf file.
        """
        # Use unitree_g1 (with underscore) to match import config name
        model = "unitree_g1"
        return os.path.join(
            get_dataset_path("omnigibson-robot-assets"),
            f"models/{model}/urdf/g1_29dof_with_hand.urdf"
        )

    @property
    def usd_path(self):
        """
        Returns:
            str: file path to the robot USD file.
        """
        # Override when run_omnigibson_g1_with_gr00t.py sets load_config["usd_path"] for --g1_usd_variant
        # (e.g. g1_29dof_with_hand_rev_1_0.usd for Isaac Lab parity, or unitree_g1.usda).
        override = getattr(self, "_usd_path_override", None)
        if override:
            return override

        # Use unitree_g1 (with underscore) to match import config name
        model = "unitree_g1"

        # Prefer g1_29dof_with_hand_rev_1_0.usd when present (Isaac Lab parity)
        rev_path = os.path.join(
            get_dataset_path("omnigibson-robot-assets"),
            f"models/{model}/usd/g1_29dof_with_hand_rev_1_0.usd"
        )
        if os.path.exists(rev_path):
            return rev_path

        # Primary location: unitree_g1.usda
        primary_path = os.path.join(
            get_dataset_path("omnigibson-robot-assets"),
            f"models/{model}/usd/{model}.usda"
        )
        if os.path.exists(primary_path):
            return primary_path

        # Fallback: custom_dataset location (if files haven't been moved yet)
        fallback_path = os.path.join(
            get_dataset_path("custom_dataset"),
            f"objects/robot/{model}/usd/{model}.usda"
        )
        if os.path.exists(fallback_path):
            return fallback_path

        # Return primary path even if it doesn't exist (will raise error later)
        return primary_path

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

    @classproperty
    def leg_names(cls):
        """
        Returns:
            list of str: Leg names for this robot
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
                "left_shoulder_pitch_link",
                "left_shoulder_roll_link",
                "left_shoulder_yaw_link",
                "left_elbow_link",
                "left_wrist_roll_link",
                "left_wrist_pitch_link",
                "left_wrist_yaw_link",
            ],
            "right": [
                "right_shoulder_pitch_link",
                "right_shoulder_roll_link",
                "right_shoulder_yaw_link",
                "right_elbow_link",
                "right_wrist_roll_link",
                "right_wrist_pitch_link",
                "right_wrist_yaw_link",
            ],
        }

    @cached_property
    def arm_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of joint names for that arm
        """
        return {
            "left": [
                "left_shoulder_pitch_joint",
                "left_shoulder_roll_joint",
                "left_shoulder_yaw_joint",
                "left_elbow_joint",
                "left_wrist_roll_joint",
                "left_wrist_pitch_joint",
                "left_wrist_yaw_joint",
            ],
            "right": [
                "right_shoulder_pitch_joint",
                "right_shoulder_roll_joint",
                "right_shoulder_yaw_joint",
                "right_elbow_joint",
                "right_wrist_roll_joint",
                "right_wrist_pitch_joint",
                "right_wrist_yaw_joint",
            ],
        }

    @cached_property
    def eef_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to end-effector link name (hand palm link)
        """
        return {
            "left": "left_hand_palm_link",
            "right": "right_hand_palm_link",
        }

    @cached_property
    def hand_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to hand link structure (3-finger dexterous hand)
        """
        # The robot has 3-finger dexterous hands: thumb, index, middle
        return {
            "left": {
                "palm": "left_hand_palm_link",
                "thumb": [
                    "left_hand_thumb_0_link",
                    "left_hand_thumb_1_link",
                    "left_hand_thumb_2_link",
                ],
                "index": [
                    "left_hand_index_0_link",
                    "left_hand_index_1_link",
                ],
                "middle": [
                    "left_hand_middle_0_link",
                    "left_hand_middle_1_link",
                ],
            },
            "right": {
                "palm": "right_hand_palm_link",
                "thumb": [
                    "right_hand_thumb_0_link",
                    "right_hand_thumb_1_link",
                    "right_hand_thumb_2_link",
                ],
                "index": [
                    "right_hand_index_0_link",
                    "right_hand_index_1_link",
                ],
                "middle": [
                    "right_hand_middle_0_link",
                    "right_hand_middle_1_link",
                ],
            },
        }

    @cached_property
    def finger_link_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of finger link names
        """
        # Flatten hand_link_names structure for compatibility
        finger_links = {arm: [] for arm in self.arm_names}
        for arm in self.arm_names:
            hand_links = self.hand_link_names[arm]
            finger_links[arm].extend(hand_links["thumb"])
            finger_links[arm].extend(hand_links["index"])
            finger_links[arm].extend(hand_links["middle"])
        return finger_links

    @cached_property
    def hand_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to hand joint structure (3-finger dexterous hand)
        """
        return {
            "left": {
                "thumb": [
                    "left_hand_thumb_0_joint",
                    "left_hand_thumb_1_joint",
                    "left_hand_thumb_2_joint",
                ],
                "index": [
                    "left_hand_index_0_joint",
                    "left_hand_index_1_joint",
                ],
                "middle": [
                    "left_hand_middle_0_joint",
                    "left_hand_middle_1_joint",
                ],
            },
            "right": {
                "thumb": [
                    "right_hand_thumb_0_joint",
                    "right_hand_thumb_1_joint",
                    "right_hand_thumb_2_joint",
                ],
                "index": [
                    "right_hand_index_0_joint",
                    "right_hand_index_1_joint",
                ],
                "middle": [
                    "right_hand_middle_0_joint",
                    "right_hand_middle_1_joint",
                ],
            },
        }

    @cached_property
    def finger_joint_names(self):
        """
        Returns:
            dict: Dictionary mapping arm name to list of finger joint names
        """
        # Flatten hand_joint_names structure for compatibility
        finger_joints = {arm: [] for arm in self.arm_names}
        for arm in self.arm_names:
            hand_joints = self.hand_joint_names[arm]
            finger_joints[arm].extend(hand_joints["thumb"])
            finger_joints[arm].extend(hand_joints["index"])
            finger_joints[arm].extend(hand_joints["middle"])
        return finger_joints

    # Base link names for unitree_g1.usda (includes waist_support_link).
    # g1_29dof_with_hand_rev_1_0.usd does not have waist_support_link; we filter by loaded links.
    _BASE_LINK_NAMES_CANDIDATES = [
        "pelvis",
        "pelvis_contour_link",
        "waist_yaw_link",
        "waist_roll_link",
        "torso_link",
        "waist_support_link",  # only in unitree_g1.usda, not in g1_29dof_with_hand_rev_1_0.usd
        "imu_in_torso",
        "imu_in_pelvis",
    ]

    @cached_property
    def base_link_names(self):
        """
        Returns:
            list of str: List of link names that form the base of the robot.
            Only includes links that exist on the loaded USD (g1_29dof_with_hand_rev_1_0 has no waist_support_link).
        """
        return [name for name in self._BASE_LINK_NAMES_CANDIDATES if name in self._links]

    @cached_property
    def leg_link_names(self):
        """
        Returns:
            dict: Dictionary mapping leg name to list of link names for that leg
        """
        return {
            "left": [
                "left_hip_pitch_link",
                "left_hip_roll_link",
                "left_hip_yaw_link",
                "left_knee_link",
                "left_ankle_pitch_link",
                "left_ankle_roll_link",
            ],
            "right": [
                "right_hip_pitch_link",
                "right_hip_roll_link",
                "right_hip_yaw_link",
                "right_knee_link",
                "right_ankle_pitch_link",
                "right_ankle_roll_link",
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
                "left_hip_pitch_joint",
                "left_hip_roll_joint",
                "left_hip_yaw_joint",
                "left_knee_joint",
                "left_ankle_pitch_joint",
                "left_ankle_roll_joint",
            ],
            "right": [
                "right_hip_pitch_joint",
                "right_hip_roll_joint",
                "right_hip_yaw_joint",
                "right_knee_joint",
                "right_ankle_pitch_joint",
                "right_ankle_roll_joint",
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
        controllers["base"] = "JointController"  # For leg-based locomotion
        controllers["camera"] = "JointController"  # For camera control (if applicable)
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
        # TODO: Add pairs of links that should not collide (e.g., adjacent links, hand fingers)
        # Common pairs for humanoid robots:
        # - Adjacent arm links
        # - Adjacent leg links
        # - Hand fingers with each other (may need fine-tuning)
        return []

    def _create_discrete_action_space(self):
        """
        Creates a discrete action space for this robot.
        
        Raises:
            ValueError: UnitreeG1 does not support discrete actions
        """
        raise ValueError("UnitreeG1 does not support discrete actions!")

    @cached_property
    def camera_joint_names(self):
        """
        Returns:
            list: Array of joint names corresponding to this robot's camera joints.
                For UnitreeG1, cameras are fixed (d435_link, mid360_link), so this may be empty.
        """
        # Cameras are fixed in the URDF, so no camera joints
        return []

    @cached_property
    def camera_control_idx(self):
        """
        Returns:
            n-array: Indices in low-level control vector corresponding to camera joints.
                Override to ensure correct dtype (long/int) for indexing.
        """
        # For UnitreeG1, cameras are fixed, so return empty tensor with correct dtype
        if len(self.camera_joint_names) == 0:
            return th.tensor([], dtype=th.long)
        
        # If there were camera joints, find their indices
        joint_names = list(self.joints.keys())
        indices = [joint_names.index(name) for name in self.camera_joint_names if name in joint_names]
        return th.tensor(indices, dtype=th.long)

    @cached_property
    def camera_link_names(self):
        """
        Returns:
            list: Array of link names corresponding to this robot's camera links.
        """
        # Camera links from URDF
        return [
            "d435_link",
            "mid360_link",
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
        
        # Add waist/torso joints if they exist
        # TODO: Check URDF for waist_yaw_joint, waist_roll_joint, waist_pitch_joint
        waist_joints = ["waist_yaw_joint", "waist_roll_joint", "waist_pitch_joint"]
        # Only add if they exist in the robot
        if hasattr(self, 'joints') and self.joints:
            for joint_name in waist_joints:
                if joint_name in self.joints:
                    base_joints.append(joint_name)
        
        return base_joints

    @cached_property
    def base_control_idx(self):
        """
        Returns:
            n-array: Indices in low-level control vector corresponding to base joints.
        """
        joint_names = list(self.joints.keys())
        indices = []
        for name in self.base_joint_names:
            if name in joint_names:
                idx = joint_names.index(name)
                indices.append(idx)
            else:
                print(f"[UnitreeG1] WARNING: {name} not found in joints!")
        
        # Ensure dtype is long/int for indexing
        return th.tensor(indices, dtype=th.long)
